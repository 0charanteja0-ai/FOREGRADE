import pandas as pd
import pytest

from src.data_processing import DataValidationError
from src.eda import (
    g3_correlations,
    g3_distribution,
    dataset_overview,
    numeric_summary,
    run_eda,
)


@pytest.fixture
def synthetic_eda_frame():
    return pd.DataFrame(
        {
            "studytime": [1, 2, 3, 2, 4],
            "absences": [8, 2, 0, 4, 1],
            "failures": [1, 0, 0, 0, 0],
            "G1": [8, 10, 14, 12, 16],
            "G2": [7, 11, 13, 12, 17],
            "G3": [7, 11, 13, 12, 17],
        }
    )


def test_dataset_overview(synthetic_eda_frame):
    overview = dataset_overview(synthetic_eda_frame)

    assert overview["rows"] == 5
    assert overview["columns"] == 6
    assert overview["missing_values"] == 0


def test_numeric_summary(synthetic_eda_frame):
    summary = numeric_summary(synthetic_eda_frame)

    assert "G3" in summary.index
    assert summary.loc["G3", "mean"] == pytest.approx(12.0)


def test_g3_distribution(synthetic_eda_frame):
    distribution = g3_distribution(synthetic_eda_frame)

    assert distribution["count"].sum() == 5
    assert distribution["percentage"].sum() == pytest.approx(100)


def test_g3_correlations(synthetic_eda_frame):
    correlations = g3_correlations(synthetic_eda_frame)

    assert "G1" in correlations.index
    assert "G2" in correlations.index
    assert correlations["G1"] > 0
    assert correlations["G2"] > correlations["G1"]


def test_missing_eda_columns_raise(synthetic_eda_frame):
    with pytest.raises(DataValidationError, match="Missing required EDA"):
        numeric_summary(synthetic_eda_frame, ["G3", "not_present"])


def test_run_eda_creates_charts(tmp_path, synthetic_eda_frame):
    dataset = tmp_path / "synthetic.csv"
    synthetic_eda_frame.to_csv(dataset, sep=";", index=False)
    output = tmp_path / "eda"

    results = run_eda(dataset, output)

    assert (output / "g3_distribution.png").is_file()
    assert (output / "selected_correlations.png").is_file()
    assert (output / "g3_relationships.png").is_file()
    assert (output / "absences_vs_g3.png").is_file()
    assert results["overview"]["rows"] == 5
