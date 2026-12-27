import pandas as pd
import pytest

from src.data_processing import (
    DataValidationError,
    handle_missing_values,
    load_dataset,
    missing_value_report,
    separate_features_target,
    split_dataset,
    validate_dataset,
)


@pytest.fixture
def synthetic_frame():
    return pd.DataFrame(
        {
            "age": [16, 17, 16, 18, 17, 16],
            "studytime": [2, 3, 2, 1, 3, 2],
            "sex": ["F", "M", "F", "M", "F", "M"],
            "G1": [10, 12, 9, 8, 11, 10],
            "G2": [11, 13, 9, 8, 12, 10],
            "G3": [11, 13, 9, 8, 12, 10],
        }
    )


def test_load_dataset_semicolon_csv(tmp_path):
    csv_path = tmp_path / "synthetic.csv"
    pd.DataFrame({"age": [16, 17], "G3": [10, 12]}).to_csv(
        csv_path, sep=";", index=False
    )

    loaded = load_dataset(csv_path, required_columns=("age", "G3"))

    assert list(loaded.columns) == ["age", "G3"]
    assert loaded.shape == (2, 2)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.csv")


def test_validate_dataset_reports_missing_required_columns(synthetic_frame):
    with pytest.raises(DataValidationError, match="Missing required columns"):
        validate_dataset(
            synthetic_frame,
            required_columns=("age", "not_in_fixture"),
        )


def test_validate_dataset_rejects_empty_frame():
    with pytest.raises(DataValidationError, match="empty"):
        validate_dataset(pd.DataFrame())


def test_validate_dataset_rejects_missing_target(synthetic_frame):
    frame = synthetic_frame.copy()
    frame.loc[0, "G3"] = None

    with pytest.raises(DataValidationError, match="Target column"):
        validate_dataset(frame)


def test_missing_value_report_is_aggregate(synthetic_frame):
    frame = synthetic_frame.copy()
    frame.loc[0, "age"] = None
    frame.loc[1, "sex"] = None

    report = missing_value_report(frame)

    age_row = report.loc[report["column"] == "age"].iloc[0]
    sex_row = report.loc[report["column"] == "sex"].iloc[0]
    assert age_row["missing_count"] == 1
    assert sex_row["missing_count"] == 1


def test_handle_missing_values_median_and_mode(synthetic_frame):
    frame = synthetic_frame.copy()
    frame.loc[0, "age"] = None
    frame.loc[1, "sex"] = None

    cleaned = handle_missing_values(frame)

    assert cleaned["age"].isna().sum() == 0
    assert cleaned["sex"].isna().sum() == 0
    assert cleaned["age"].iloc[0] == cleaned["age"].median()


def test_separate_features_excludes_target_and_default_leakage(synthetic_frame):
    features, target = separate_features_target(synthetic_frame)

    assert "G3" not in features.columns
    assert "G1" not in features.columns
    assert "G2" not in features.columns
    assert target.equals(synthetic_frame["G3"])


def test_separate_features_can_include_configured_leakage(synthetic_frame):
    features, _ = separate_features_target(synthetic_frame, leakage_columns=())

    assert "G1" in features.columns
    assert "G2" in features.columns


def test_split_dataset_is_reproducible(synthetic_frame):
    features, target = separate_features_target(synthetic_frame)

    first = split_dataset(features, target, test_size=1/3, random_state=7)
    second = split_dataset(features, target, test_size=1/3, random_state=7)

    assert first[0].equals(second[0])
    assert first[1].equals(second[1])
    assert first[2].equals(second[2])
    assert first[3].equals(second[3])
