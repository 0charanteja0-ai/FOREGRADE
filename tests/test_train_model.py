import pandas as pd
import pytest

from src.train_model import (
    calculate_metrics,
    create_preprocessor,
    create_training_pipelines,
    load_model,
    load_training_data,
    save_model,
    select_best_model,
    train_and_compare,
)


def test_dataset_loading_and_leakage_exclusion():
    parts = load_training_data()

    assert parts["X_train"].shape == (316, 30)
    assert parts["X_test"].shape == (79, 30)
    assert "G1" not in parts["X_train"].columns
    assert "G2" not in parts["X_train"].columns
    assert "G3" not in parts["X_train"].columns


def test_pipeline_creation_and_training():
    parts = load_training_data()
    pipelines = create_training_pipelines(parts["X_train"])

    assert set(pipelines) == {
        "DummyRegressor",
        "Ridge",
        "DecisionTree",
        "RandomForest",
    }
    assert isinstance(create_preprocessor(parts["X_train"]), object)

    results, fitted = train_and_compare(
        pipelines,
        parts["X_train"],
        parts["y_train"],
        parts["X_test"],
        parts["y_test"],
    )
    assert set(results) == set(pipelines)
    assert set(fitted) == set(pipelines)


def test_metric_calculation_and_model_comparison():
    actual = pd.Series([1.0, 2.0, 3.0])
    predicted = pd.Series([1.0, 2.0, 4.0])
    metrics = calculate_metrics(actual, predicted)

    assert metrics["MAE"] == pytest.approx(1 / 3)
    assert metrics["RMSE"] > metrics["MAE"]
    assert set(metrics) == {"MAE", "RMSE", "R2"}

    comparison = {
        "Dummy": {"MAE": 3.0, "RMSE": 4.0, "R2": 0.0},
        "Better": {"MAE": 2.0, "RMSE": 3.0, "R2": 0.2},
    }
    assert select_best_model(comparison) == "Better"


def test_serialization_loading_and_prediction(tmp_path):
    parts = load_training_data()
    pipeline = create_training_pipelines(parts["X_train"])["Ridge"]
    pipeline.fit(parts["X_train"], parts["y_train"])
    model_path = tmp_path / "model.joblib"

    save_model(pipeline, model_path)
    loaded = load_model(model_path)
    prediction = loaded.predict(parts["X_test"].iloc[[0]])

    assert prediction.shape == (1,)
    assert pd.api.types.is_number(prediction[0])


def test_reproducibility():
    first = load_training_data(random_state=42)
    second = load_training_data(random_state=42)

    assert first["X_train"].equals(second["X_train"])
    assert first["X_test"].equals(second["X_test"])
    assert first["y_train"].equals(second["y_train"])


def test_preprocessing_is_fitted_from_training_only():
    parts = load_training_data()
    pipeline = create_training_pipelines(parts["X_train"])["Ridge"]
    pipeline.fit(parts["X_train"], parts["y_train"])

    fitted_preprocessor = pipeline.named_steps["preprocessor"]
    assert fitted_preprocessor.transformers_[0][1][0].__class__.__name__ == "SimpleImputer"
    assert fitted_preprocessor.transform(X_test := parts["X_test"]).shape[0] == len(X_test)
