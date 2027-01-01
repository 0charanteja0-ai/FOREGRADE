"""Prediction validation and model-loading utilities for FOREGRADE."""

from collections.abc import Callable, Mapping
from pathlib import Path
import math
import numbers

import joblib
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "foregrade_best_model.joblib"

FEATURE_COLUMNS = (
    "school", "sex", "age", "address", "famsize", "Pstatus", "Medu", "Fedu",
    "Mjob", "Fjob", "reason", "guardian", "traveltime", "studytime",
    "failures", "schoolsup", "famsup", "paid", "activities", "nursery",
    "higher", "internet", "romantic", "famrel", "freetime", "goout", "Dalc",
    "Walc", "health", "absences",
)

QUICK_MODEL_PATH = PROJECT_ROOT / "models" / "foregrade_quick_model.joblib"
QUICK_COLUMNS = (
    "age", "Medu", "Fedu", "studytime", "failures", "schoolsup", "famsup",
    "higher", "goout", "absences",
)

FORBIDDEN_COLUMNS = frozenset(("G1", "G2", "G3"))

NUMERIC_RANGES = {
    "age": (15, 22),
    "Medu": (0, 4),
    "Fedu": (0, 4),
    "traveltime": (1, 4),
    "studytime": (1, 4),
    "failures": (0, 3),
    "famrel": (1, 5),
    "freetime": (1, 5),
    "goout": (1, 5),
    "Dalc": (1, 5),
    "Walc": (1, 5),
    "health": (1, 5),
    "absences": (0, 93),
}

CATEGORICAL_VALUES = {
    "school": frozenset(("GP", "MS")),
    "sex": frozenset(("F", "M")),
    "address": frozenset(("U", "R")),
    "famsize": frozenset(("LE3", "GT3")),
    "Pstatus": frozenset(("A", "T")),
    "Mjob": frozenset(("at_home", "health", "other", "services", "teacher")),
    "Fjob": frozenset(("at_home", "health", "other", "services", "teacher")),
    "reason": frozenset(("course", "home", "other", "reputation")),
    "guardian": frozenset(("father", "mother", "other")),
    "schoolsup": frozenset(("yes", "no")),
    "famsup": frozenset(("yes", "no")),
    "paid": frozenset(("yes", "no")),
    "activities": frozenset(("yes", "no")),
    "nursery": frozenset(("yes", "no")),
    "higher": frozenset(("yes", "no")),
    "internet": frozenset(("yes", "no")),
    "romantic": frozenset(("yes", "no")),
}


class PredictionError(Exception):
    """Base exception for prediction-stage failures."""


class InvalidPredictionInput(PredictionError):
    """Raised when prediction input does not match the required schema."""


class ModelUnavailableError(PredictionError):
    """Raised when the model file cannot be found or is empty."""


class ModelLoadError(PredictionError):
    """Raised when a present model file cannot be loaded."""


class PredictionExecutionError(PredictionError):
    """Raised when the loaded model cannot produce valid prediction output."""


def load_model(model_path=DEFAULT_MODEL_PATH):
    """Load a complete fitted pipeline without importing Scikit-learn directly."""
    path = Path(model_path)
    if not path.is_file():
        raise ModelUnavailableError(f"Model file not found: {path}")
    if path.stat().st_size == 0:
        raise ModelUnavailableError(f"Model file is empty: {path}")

    try:
        model = joblib.load(path)
    except Exception as exc:
        raise ModelLoadError(f"Could not load model from {path}: {exc}") from exc

    if not callable(getattr(model, "predict", None)):
        raise ModelLoadError("Loaded model does not provide a callable predict method.")
    return model


def _validate_payload(payload: Mapping, columns=FEATURE_COLUMNS) -> dict:
    if not isinstance(payload, Mapping):
        raise InvalidPredictionInput("Prediction input must be a JSON object.")

    supplied = set(payload)
    forbidden = supplied.intersection(FORBIDDEN_COLUMNS)
    if forbidden:
        raise InvalidPredictionInput(
            f"Forbidden leakage columns are not accepted: {', '.join(sorted(forbidden))}"
        )

    expected = set(columns)
    missing = expected.difference(supplied)
    extra = supplied.difference(expected)
    if missing:
        raise InvalidPredictionInput(
            f"Missing required features: {', '.join(sorted(missing))}"
        )
    if extra:
        raise InvalidPredictionInput(
            f"Unexpected features: {', '.join(sorted(str(name) for name in extra))}"
        )

    validated = {}
    for column in columns:
        value = payload[column]
        if column in NUMERIC_RANGES:
            if isinstance(value, bool) or not isinstance(value, numbers.Real):
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be a numeric value."
                )
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be finite."
                )
            minimum, maximum = NUMERIC_RANGES[column]
            if numeric_value < minimum or numeric_value > maximum:
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be between {minimum} and {maximum}."
                )
            if not numeric_value.is_integer():
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be a whole number."
                )
            validated[column] = int(numeric_value)
        else:
            if not isinstance(value, str) or not value:
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be a non-empty string."
                )
            if value not in CATEGORICAL_VALUES[column]:
                allowed = ", ".join(sorted(CATEGORICAL_VALUES[column]))
                raise InvalidPredictionInput(
                    f"Feature '{column}' must be one of: {allowed}"
                )
            validated[column] = value
    return validated


def build_prediction_frame(payload: Mapping, columns=FEATURE_COLUMNS) -> pd.DataFrame:
    """Validate input and build a one-row DataFrame in pipeline feature order."""
    validated = _validate_payload(payload, columns)
    return pd.DataFrame([validated], columns=columns)


def predict_grade(
    payload: Mapping,
    *,
    model_loader: Callable = load_model,
    columns=FEATURE_COLUMNS,
    model_path=DEFAULT_MODEL_PATH,
) -> float:
    """Validate input, load the configured pipeline, and return G3 as a float."""
    frame = build_prediction_frame(payload, columns)

    try:
        model = model_loader(model_path)
    except (ModelUnavailableError, ModelLoadError):
        raise
    except Exception as exc:
        raise ModelLoadError(f"Model loader failed: {exc}") from exc

    if not callable(getattr(model, "predict", None)):
        raise ModelLoadError("Loaded model does not provide a callable predict method.")

    try:
        output = model.predict(frame)
    except Exception as exc:
        raise PredictionExecutionError(f"Model prediction failed: {exc}") from exc

    if isinstance(output, (str, bytes)) or output is None:
        raise PredictionExecutionError("Model returned malformed prediction output.")
    try:
        if len(output) != 1:
            raise PredictionExecutionError(
                "Model must return exactly one prediction."
            )
        raw_prediction = output[0]
    except (TypeError, IndexError) as exc:
        raise PredictionExecutionError(
            "Model returned malformed prediction output."
        ) from exc

    if isinstance(raw_prediction, (bool, str, bytes)):
        raise PredictionExecutionError("Model prediction must be numerical.")
    try:
        prediction = float(raw_prediction)
    except (TypeError, ValueError) as exc:
        raise PredictionExecutionError(
            "Model prediction must be numerical."
        ) from exc

    if not math.isfinite(prediction):
        raise PredictionExecutionError("Model prediction must be finite.")
    if prediction < 0 or prediction > 20:
        raise PredictionExecutionError(
            f"Model prediction {prediction} is outside the valid G3 domain 0-20."
        )
    return float(prediction)
