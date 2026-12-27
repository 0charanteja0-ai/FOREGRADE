"""Training and evaluation pipeline for FOREGRADE Stage 4."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

from src.data_processing import DEFAULT_LEAKAGE_COLUMNS, DEFAULT_TARGET_COLUMN, process_dataset


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "student-mat.csv"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "foregrade_student_model.joblib"
RANDOM_STATE = 42


def load_training_data(
    dataset_path=DEFAULT_DATASET_PATH,
    *,
    target_column=DEFAULT_TARGET_COLUMN,
    leakage_columns=DEFAULT_LEAKAGE_COLUMNS,
    test_size=0.2,
    random_state=RANDOM_STATE,
) -> dict:
    """Load the dataset and create the reproducible train/test partitions."""
    parts = process_dataset(
        dataset_path,
        target_column=target_column,
        leakage_columns=leakage_columns,
        test_size=test_size,
        random_state=random_state,
    )
    for column in leakage_columns or ():
        if column in parts["X_train"].columns or column in parts["X_test"].columns:
            raise AssertionError(f"Leakage column '{column}' remains in feature data.")
    return parts


def create_preprocessor(features: pd.DataFrame) -> ColumnTransformer:
    """Create train-fitted preprocessing for numeric and categorical features."""
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    categorical_columns = [
        column for column in features.columns if column not in numeric_columns
    ]

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "encoder",
                OneHotEncoder(handle_unknown="ignore", sparse_output=True),
            ),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, numeric_columns),
            ("categorical", categorical_pipeline, categorical_columns),
        ]
    )


def create_training_pipelines(features: pd.DataFrame) -> dict[str, Pipeline]:
    """Create the baseline and candidate regression pipelines."""
    preprocessor = create_preprocessor(features)
    return {
        "DummyRegressor": Pipeline(
            [("preprocessor", preprocessor), ("model", DummyRegressor(strategy="mean"))]
        ),
        "Ridge": Pipeline(
            [
                ("preprocessor", create_preprocessor(features)),
                ("model", Ridge(alpha=1.0, random_state=RANDOM_STATE)),
            ]
        ),
        "DecisionTree": Pipeline(
            [
                ("preprocessor", create_preprocessor(features)),
                (
                    "model",
                    DecisionTreeRegressor(random_state=RANDOM_STATE),
                ),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("preprocessor", create_preprocessor(features)),
                (
                    "model",
                    RandomForestRegressor(
                        n_estimators=200,
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def calculate_metrics(actual, predicted) -> dict[str, float]:
    """Calculate MAE, RMSE, and R-squared for a prediction set."""
    return {
        "MAE": float(mean_absolute_error(actual, predicted)),
        "RMSE": float(root_mean_squared_error(actual, predicted)),
        "R2": float(r2_score(actual, predicted)),
    }


def train_and_compare(
    pipelines: dict[str, Pipeline],
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
) -> tuple[dict[str, dict[str, float]], dict[str, Pipeline]]:
    """Fit each pipeline once on training data and evaluate it once on test data."""
    results = {}
    fitted = {}
    for name, pipeline in pipelines.items():
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        results[name] = calculate_metrics(y_test, predictions)
        fitted[name] = pipeline
    return results, fitted


def select_best_model(
    results: dict[str, dict[str, float]],
    criterion: str = "RMSE",
) -> str:
    """Select the model with the lowest requested error metric."""
    if criterion not in ("MAE", "RMSE"):
        raise ValueError("Model selection criterion must be MAE or RMSE.")
    return min(results, key=lambda name: results[name][criterion])


def save_model(pipeline: Pipeline, model_path=DEFAULT_MODEL_PATH) -> Path:
    """Serialize the complete fitted preprocessing and prediction pipeline."""
    path = Path(model_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, path)
    return path


def load_model(model_path=DEFAULT_MODEL_PATH) -> Pipeline:
    """Load a serialized FOREGRADE pipeline."""
    return joblib.load(Path(model_path))


def run_training(
    dataset_path=DEFAULT_DATASET_PATH,
    model_path=DEFAULT_MODEL_PATH,
) -> dict:
    """Run Stage 4 training, comparison, selection, and serialization."""
    parts = load_training_data(dataset_path)
    pipelines = create_training_pipelines(parts["X_train"])
    results, fitted = train_and_compare(
        pipelines,
        parts["X_train"],
        parts["y_train"],
        parts["X_test"],
        parts["y_test"],
    )
    best_name = select_best_model(results)
    saved_path = save_model(fitted[best_name], model_path)
    return {
        "results": results,
        "best_model": best_name,
        "model_path": saved_path,
        "train_rows": len(parts["X_train"]),
        "test_rows": len(parts["X_test"]),
    }


def main() -> None:
    outcome = run_training()
    print(f"Train/test rows: {outcome['train_rows']}/{outcome['test_rows']}")
    print("Model comparison:")
    for name, metrics in outcome["results"].items():
        print(
            f"  {name}: MAE={metrics['MAE']:.4f}, "
            f"RMSE={metrics['RMSE']:.4f}, R2={metrics['R2']:.4f}"
        )
    print(f"Selected model: {outcome['best_model']} (lowest test RMSE)")
    print(f"Saved model: {outcome['model_path']}")


if __name__ == "__main__":
    main()