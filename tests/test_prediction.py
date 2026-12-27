import math

import pandas as pd
import pytest

from src.prediction import (
    FEATURE_COLUMNS,
    InvalidPredictionInput,
    ModelLoadError,
    ModelUnavailableError,
    PredictionExecutionError,
    build_prediction_frame,
    load_model,
    predict_grade,
)


VALID_INPUT = {
    "school": "GP",
    "sex": "F",
    "age": 17,
    "address": "U",
    "famsize": "GT3",
    "Pstatus": "T",
    "Medu": 4,
    "Fedu": 4,
    "Mjob": "other",
    "Fjob": "teacher",
    "reason": "course",
    "guardian": "mother",
    "traveltime": 1,
    "studytime": 2,
    "failures": 0,
    "schoolsup": "no",
    "famsup": "yes",
    "paid": "no",
    "activities": "yes",
    "nursery": "yes",
    "higher": "yes",
    "internet": "yes",
    "romantic": "no",
    "famrel": 4,
    "freetime": 3,
    "goout": 3,
    "Dalc": 1,
    "Walc": 2,
    "health": 3,
    "absences": 4,
}


class MockModel:
    def __init__(self, output=12.5):
        self.output = output
        self.frame = None

    def predict(self, frame):
        self.frame = frame.copy()
        if isinstance(self.output, Exception):
            raise self.output
        return self.output


def mock_loader(model):
    return lambda _path: model


def test_valid_prediction_and_feature_order():
    model = MockModel([12.5])

    prediction = predict_grade(VALID_INPUT, model_loader=mock_loader(model))

    assert prediction == 12.5
    assert isinstance(prediction, float)
    assert model.frame.columns.tolist() == list(FEATURE_COLUMNS)
    assert model.frame.shape == (1, 30)


@pytest.mark.parametrize("column", ["G1", "G2", "G3"])
def test_leakage_columns_are_rejected(column):
    payload = dict(VALID_INPUT)
    payload[column] = 10

    with pytest.raises(InvalidPredictionInput, match="Forbidden"):
        predict_grade(payload, model_loader=mock_loader(MockModel([10])))


def test_missing_feature_is_rejected():
    payload = dict(VALID_INPUT)
    payload.pop("age")

    with pytest.raises(InvalidPredictionInput, match="Missing"):
        predict_grade(payload, model_loader=mock_loader(MockModel([10])))


def test_extra_feature_is_rejected():
    payload = dict(VALID_INPUT)
    payload["unexpected"] = 1

    with pytest.raises(InvalidPredictionInput, match="Unexpected"):
        predict_grade(payload, model_loader=mock_loader(MockModel([10])))


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("age", "17"),
        ("age", 14),
        ("age", 17.5),
        ("absences", -1),
        ("studytime", 5),
    ],
)
def test_invalid_numeric_values_are_rejected(column, value):
    payload = dict(VALID_INPUT)
    payload[column] = value

    with pytest.raises(InvalidPredictionInput):
        predict_grade(payload, model_loader=mock_loader(MockModel([10])))


def test_invalid_categorical_value_is_rejected():
    payload = dict(VALID_INPUT)
    payload["sex"] = "unknown"

    with pytest.raises(InvalidPredictionInput):
        predict_grade(payload, model_loader=mock_loader(MockModel([10])))


def test_prediction_frame_has_exact_schema():
    frame = build_prediction_frame(VALID_INPUT)

    assert isinstance(frame, pd.DataFrame)
    assert frame.columns.tolist() == list(FEATURE_COLUMNS)
    assert frame.shape == (1, 30)


@pytest.mark.parametrize(
    "output",
    [
        [],
        [1, 2],
        ["10"],
        [math.inf],
        [-1],
        [21],
    ],
)
def test_malformed_or_out_of_domain_outputs_are_rejected(output):
    with pytest.raises(PredictionExecutionError):
        predict_grade(VALID_INPUT, model_loader=mock_loader(MockModel(output)))


def test_missing_model_file(tmp_path):
    with pytest.raises(ModelUnavailableError):
        load_model(tmp_path / "missing.joblib")


def test_empty_model_file(tmp_path):
    path = tmp_path / "empty.joblib"
    path.touch()

    with pytest.raises(ModelUnavailableError):
        load_model(path)


def test_model_loading_error(tmp_path):
    path = tmp_path / "broken.joblib"
    path.write_bytes(b"not a joblib payload")

    with pytest.raises(ModelLoadError):
        load_model(path)


def test_model_loader_exception_is_wrapped():
    def broken_loader(_path):
        raise RuntimeError("load failed")

    with pytest.raises(ModelLoadError):
        predict_grade(VALID_INPUT, model_loader=broken_loader)
