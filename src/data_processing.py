"""Dataset loading and preparation utilities for FOREGRADE.

This module contains data-processing foundations only; it does not train or
run a predictive model.
"""

from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd
import numpy as np
from pandas.api.types import is_numeric_dtype


UCI_STUDENT_MAT_COLUMNS = (
    "school", "sex", "age", "address", "famsize", "Pstatus", "Medu", "Fedu",
    "Mjob", "Fjob", "reason", "guardian", "traveltime", "studytime",
    "failures", "schoolsup", "famsup", "paid", "activities", "nursery",
    "higher", "internet", "romantic", "famrel", "freetime", "goout", "Dalc",
    "Walc", "health", "absences", "G1", "G2", "G3",
)

DEFAULT_LEAKAGE_COLUMNS = ("G1", "G2")
DEFAULT_TARGET_COLUMN = "G3"


class DataValidationError(ValueError):
    """Raised when dataset structure or values violate the processing policy."""


def load_dataset(
    file_path,
    *,
    sep=";",
    encoding="utf-8",
    required_columns: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Load a CSV and validate its basic structure."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    try:
        frame = pd.read_csv(path, sep=sep, encoding=encoding)
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as exc:
        raise DataValidationError(f"Could not parse dataset CSV: {exc}") from exc

    validate_dataset(frame, required_columns=required_columns)
    return frame


def validate_dataset(
    frame: pd.DataFrame,
    *,
    required_columns: Iterable[str] | None = None,
    target_column: str = DEFAULT_TARGET_COLUMN,
) -> pd.DataFrame:
    """Validate shape, duplicate columns, and required/target columns."""
    if not isinstance(frame, pd.DataFrame):
        raise DataValidationError("Dataset must be a pandas DataFrame.")
    if frame.empty:
        raise DataValidationError("Dataset is empty.")

    duplicate_columns = frame.columns[frame.columns.duplicated()].tolist()
    if duplicate_columns:
        raise DataValidationError(
            f"Duplicate dataset columns: {', '.join(map(str, duplicate_columns))}"
        )

    required = list(required_columns or ())
    missing_required = [column for column in required if column not in frame.columns]
    if missing_required:
        raise DataValidationError(
            f"Missing required columns: {', '.join(missing_required)}"
        )

    if target_column in frame.columns and frame[target_column].isna().any():
        raise DataValidationError(
            f"Target column '{target_column}' contains missing values."
        )

    if target_column in frame.columns:
        try:
            pd.to_numeric(frame[target_column], errors="raise")
        except (TypeError, ValueError) as exc:
            raise DataValidationError(
                f"Target column '{target_column}' must contain numeric values."
            ) from exc

    return frame


def missing_value_report(frame: pd.DataFrame) -> pd.DataFrame:
    """Return aggregate missing-value counts and percentages for every column."""
    if not isinstance(frame, pd.DataFrame):
        raise DataValidationError("Dataset must be a pandas DataFrame.")

    counts = frame.isna().sum()
    percentages = (
        counts.div(len(frame)).mul(100) if len(frame) > 0 else counts.astype(float)
    )
    return pd.DataFrame(
        {
            "column": frame.columns,
            "missing_count": counts.to_numpy(),
            "missing_percentage": percentages.to_numpy(),
        }
    )


def handle_missing_values(
    frame: pd.DataFrame,
    *,
    numeric_strategy="median",
    categorical_strategy="mode",
    numeric_constant=0,
    categorical_constant="Unknown",
    target_column: str = DEFAULT_TARGET_COLUMN,
) -> pd.DataFrame:
    """Apply explicit missing-value policies without mutating the input."""
    validate_dataset(frame, target_column=target_column)
    result = frame.copy()

    numeric_strategies = {"median", "constant", "drop_rows"}
    categorical_strategies = {"mode", "constant", "drop_rows"}
    if numeric_strategy not in numeric_strategies:
        raise ValueError(f"Unsupported numeric missing-value strategy: {numeric_strategy}")
    if categorical_strategy not in categorical_strategies:
        raise ValueError(
            f"Unsupported categorical missing-value strategy: {categorical_strategy}"
        )

    for column in result.columns:
        if column == target_column:
            continue
        missing = result[column].isna()
        if not missing.any():
            continue

        if is_numeric_dtype(result[column]):
            if numeric_strategy == "drop_rows":
                continue
            if numeric_strategy == "median":
                fill_value = result[column].median()
                if pd.isna(fill_value):
                    raise DataValidationError(
                        f"Cannot median-impute '{column}': it has no observed values."
                    )
            else:
                fill_value = numeric_constant
        else:
            if categorical_strategy == "drop_rows":
                continue
            if categorical_strategy == "mode":
                modes = result[column].dropna().mode()
                if modes.empty:
                    raise DataValidationError(
                        f"Cannot mode-impute '{column}': it has no observed values."
                    )
                fill_value = modes.iloc[0]
            else:
                fill_value = categorical_constant

        result.loc[missing, column] = fill_value

    if numeric_strategy == "drop_rows" or categorical_strategy == "drop_rows":
        result = result.dropna()

    if target_column in result.columns and result[target_column].isna().any():
        raise DataValidationError(
            f"Target column '{target_column}' contains missing values."
        )
    return result


def separate_features_target(
    frame: pd.DataFrame,
    *,
    target_column: str = DEFAULT_TARGET_COLUMN,
    leakage_columns: Sequence[str] | None = DEFAULT_LEAKAGE_COLUMNS,
) -> tuple[pd.DataFrame, pd.Series]:
    """Separate target and features, optionally excluding configured columns."""
    validate_dataset(frame, target_column=target_column)
    if target_column not in frame.columns:
        raise DataValidationError(f"Missing target column: '{target_column}'")

    excluded = {target_column}
    if leakage_columns:
        excluded.update(leakage_columns)

    missing_exclusions = [
        column for column in (leakage_columns or ()) if column not in frame.columns
    ]
    if missing_exclusions:
        raise DataValidationError(
            f"Configured leakage columns not found: {', '.join(missing_exclusions)}"
        )

    features = frame.drop(columns=list(excluded & set(frame.columns)))
    target = frame[target_column].copy()
    if features.shape[1] == 0:
        raise DataValidationError("Feature selection produced no feature columns.")
    return features, target


def split_dataset(
    features: pd.DataFrame,
    target: pd.Series,
    *,
    test_size=0.2,
    random_state=42,
    stratify=False,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Create reproducible train/test splits."""
    if len(features) != len(target):
        raise DataValidationError("Features and target have different lengths.")
    if len(features) < 2:
        raise DataValidationError("At least two rows are required for splitting.")
    if not 0 < test_size < 1:
        raise DataValidationError("test_size must be between 0 and 1.")

    rng = np.random.RandomState(random_state)
    indices = np.arange(len(features))

    if stratify:
        counts = target.value_counts()
        if counts.min() < 2:
            raise DataValidationError(
                "Stratified splitting requires at least two rows in every target class."
            )

        test_indices = []
        remaining_test = max(1, int(round(len(features) * test_size)))
        for target_value, count in counts.items():
            class_indices = indices[np.asarray(target == target_value)]
            class_test_count = int(round(count * test_size))
            class_test_count = min(class_test_count, count - 1)
            class_test_count = min(class_test_count, remaining_test)
            shuffled = rng.permutation(class_indices)
            test_indices.extend(shuffled[:class_test_count].tolist())
            remaining_test -= class_test_count
            if remaining_test <= 0:
                break

        test_indices = np.asarray(test_indices, dtype=int)
        train_indices = np.asarray(
            [index for index in indices if index not in set(test_indices.tolist())],
            dtype=int,
        )
    else:
        shuffled = rng.permutation(indices)
        test_count = max(1, int(round(len(features) * test_size)))
        test_count = min(test_count, len(features) - 1)
        test_indices = shuffled[:test_count]
        train_indices = shuffled[test_count:]

    return (
        features.iloc[train_indices].copy(),
        features.iloc[test_indices].copy(),
        target.iloc[train_indices].copy(),
        target.iloc[test_indices].copy(),
    )


def process_dataset(
    file_path,
    *,
    target_column: str = DEFAULT_TARGET_COLUMN,
    leakage_columns: Sequence[str] | None = DEFAULT_LEAKAGE_COLUMNS,
    test_size=0.2,
    random_state=42,
    stratify=False,
    numeric_strategy="median",
    categorical_strategy="mode",
) -> dict:
    """Load, validate, clean, separate, and split a dataset."""
    frame = load_dataset(file_path)
    validate_dataset(
        frame,
        required_columns=UCI_STUDENT_MAT_COLUMNS,
        target_column=target_column,
    )
    cleaned = handle_missing_values(
        frame,
        numeric_strategy=numeric_strategy,
        categorical_strategy=categorical_strategy,
        target_column=target_column,
    )
    features, target = separate_features_target(
        cleaned,
        target_column=target_column,
        leakage_columns=leakage_columns,
    )
    X_train, X_test, y_train, y_test = split_dataset(
        features,
        target,
        test_size=test_size,
        random_state=random_state,
        stratify=stratify,
    )
    return {
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
    }
