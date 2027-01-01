"""Train the 10-question "quick estimate" model.

Run from the project root: python -m src.train_quick
The questions were chosen to be quick to answer and to leave out sex,
relationship status, alcohol use and health.
"""

import json

import joblib

from src.prediction import QUICK_COLUMNS, QUICK_MODEL_PATH
from src.train_model import (
    PROJECT_ROOT,
    calculate_metrics,
    create_training_pipelines,
    load_training_data,
)

QUICK_METADATA_PATH = PROJECT_ROOT / "models" / "quick_model_metadata.json"


def train_quick():
    parts = load_training_data()
    columns = list(QUICK_COLUMNS)
    pipeline = create_training_pipelines(parts["X_train"][columns])["RandomForest"]
    pipeline.set_params(model__min_samples_leaf=3, model__n_jobs=1)
    pipeline.fit(parts["X_train"][columns], parts["y_train"])
    metrics = calculate_metrics(parts["y_test"], pipeline.predict(parts["X_test"][columns]))
    return pipeline, metrics


if __name__ == "__main__":
    model, test_metrics = train_quick()
    joblib.dump(model, QUICK_MODEL_PATH, compress=3)
    QUICK_METADATA_PATH.write_text(
        json.dumps({"feature_columns": list(QUICK_COLUMNS), "test_metrics": test_metrics}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(test_metrics)
