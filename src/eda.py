"""Exploratory data analysis for the FOREGRADE Mathematics dataset.

This module describes observed data only. It does not train or evaluate a
machine-learning model.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.data_processing import DataValidationError, load_dataset


LIGHT = {
    "background": "#F8FAFC",
    "card": "#FFFFFF",
    "border": "#E2E8F0",
    "primary": "#4F46E5",
    "secondary": "#0EA5E9",
    "text": "#0F172A",
    "muted": "#64748B",
}

DARK = {
    "background": "#0B0F19",
    "card": "#131B2E",
    "border": "#1E293B",
    "primary": "#6366F1",
    "secondary": "#2DD4BF",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
}

EDA_COLUMNS = ("studytime", "absences", "failures", "G1", "G2", "G3")


def dataset_overview(frame: pd.DataFrame) -> dict:
    """Return aggregate dataset and missing-value information."""
    if not isinstance(frame, pd.DataFrame):
        raise DataValidationError("Dataset must be a pandas DataFrame.")
    if frame.empty:
        raise DataValidationError("Dataset is empty.")

    missing = frame.isna().sum()
    return {
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "missing_values": int(missing.sum()),
        "missing_by_column": missing[missing > 0].to_dict(),
    }


def numeric_summary(frame: pd.DataFrame, columns=None) -> pd.DataFrame:
    """Return descriptive statistics for selected numeric columns."""
    selected = list(columns or EDA_COLUMNS)
    missing = [column for column in selected if column not in frame.columns]
    if missing:
        raise DataValidationError(
            f"Missing required EDA columns: {', '.join(missing)}"
        )
    for column in selected:
        if not pd.api.types.is_numeric_dtype(frame[column]):
            raise DataValidationError(f"EDA column '{column}' must be numeric.")
    return frame[selected].describe().transpose()


def g3_distribution(frame: pd.DataFrame) -> pd.DataFrame:
    """Return ordered G3 counts and percentages."""
    if "G3" not in frame.columns:
        raise DataValidationError("Missing required EDA column: G3")
    counts = frame["G3"].value_counts().sort_index()
    return pd.DataFrame(
        {
            "G3": counts.index,
            "count": counts.to_numpy(),
            "percentage": counts.div(len(frame)).mul(100).to_numpy(),
        }
    )


def g3_correlations(frame: pd.DataFrame) -> pd.Series:
    """Return Pearson correlations of selected variables with G3."""
    required = {"studytime", "absences", "failures", "G1", "G2", "G3"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise DataValidationError(
            f"Missing required EDA columns: {', '.join(missing)}"
        )
    correlations = frame[list(EDA_COLUMNS)].corr(numeric_only=True)["G3"]
    return correlations.drop(labels=["G3"]).sort_values()


def run_eda(
    dataset_path,
    output_dir="static/outputs/eda",
) -> dict:
    """Load and analyse the dataset, then write professional EDA charts."""
    frame = load_dataset(dataset_path)
    required = set(EDA_COLUMNS)
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise DataValidationError(
            f"Missing required EDA columns: {', '.join(missing)}"
        )

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    overview = dataset_overview(frame)
    summary = numeric_summary(frame)
    grade_distribution = g3_distribution(frame)
    correlations = g3_correlations(frame)

    sns.set_theme(style="whitegrid")
    _style_axes(LIGHT)

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(frame["G3"], bins=range(-1, 22), kde=False, ax=ax,
                 color=LIGHT["primary"], edgecolor=LIGHT["card"])
    ax.set_title("G3 final grade distribution")
    ax.set_xlabel("G3 grade")
    ax.set_ylabel("Student count")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(output / "g3_distribution.png", dpi=180, facecolor=LIGHT["background"])
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    relationship_frame = frame[
        ["studytime", "absences", "failures", "G1", "G2", "G3"]
    ].copy()
    correlation = relationship_frame.corr(numeric_only=True)
    sns.heatmap(
        correlation,
        annot=True,
        fmt=".2f",
        cmap=sns.light_palette(LIGHT["primary"], as_cmap=True),
        vmin=-1,
        vmax=1,
        square=True,
        ax=ax,
        linewidths=.5,
        linecolor=LIGHT["border"],
    )
    ax.set_title("Selected-variable correlation matrix")
    fig.tight_layout()
    fig.savefig(output / "selected_correlations.png", dpi=180,
                facecolor=LIGHT["background"])
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    sns.scatterplot(data=frame, x="G1", y="G3", ax=axes[0, 0],
                    color=LIGHT["primary"], alpha=.65)
    axes[0, 0].set_title("G1 vs G3")
    sns.scatterplot(data=frame, x="G2", y="G3", ax=axes[0, 1],
                    color=LIGHT["secondary"], alpha=.65)
    axes[0, 1].set_title("G2 vs G3")
    sns.boxplot(data=frame, x="studytime", y="G3", ax=axes[1, 0],
                color=LIGHT["primary"])
    axes[1, 0].set_title("Study time vs G3")
    sns.boxplot(data=frame, x="failures", y="G3", ax=axes[1, 1],
                color=LIGHT["secondary"])
    axes[1, 1].set_title("Past failures vs G3")
    for axis in axes.flat:
        axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Selected relationships with G3", fontsize=16, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output / "g3_relationships.png", dpi=180,
                facecolor=LIGHT["background"])
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.scatterplot(data=frame, x="absences", y="G3", ax=ax,
                    color=LIGHT["primary"], alpha=.65)
    ax.set_title("Absences vs G3")
    ax.set_xlabel("Absences")
    ax.set_ylabel("G3 grade")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(output / "absences_vs_g3.png", dpi=180,
                facecolor=LIGHT["background"])
    plt.close(fig)

    return {
        "overview": overview,
        "numeric_summary": summary,
        "g3_distribution": grade_distribution,
        "g3_correlations": correlations,
        "output_directory": str(output),
    }


def _style_axes(palette):
    plt.rcParams.update({
        "axes.facecolor": palette["card"],
        "figure.facecolor": palette["background"],
        "axes.edgecolor": palette["border"],
        "axes.labelcolor": palette["text"],
        "xtick.color": palette["muted"],
        "ytick.color": palette["muted"],
        "text.color": palette["text"],
    })


if __name__ == "__main__":
    run_eda("data/student-mat.csv")
