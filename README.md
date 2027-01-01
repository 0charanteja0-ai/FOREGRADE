# FOREGRADE

FOREGRADE is a web app that estimates a student's final maths grade (0 to 20)
from 10 quick questions, or all 30, using Random Forest models. It is for learning and exploration only.

**Live site:** https://foregrade.vercel.app/

Built with Flask, scikit-learn, plain HTML, CSS and JavaScript, and hosted on
Vercel. Pages: `/` (predictor), `/model` (data, accuracy and limits) and
`/privacy`. To add a public page, add its route in `app.py` and its path to
`PUBLIC_PATHS`, which builds the sitemap.

On 79 unseen students the model's average error was about 3 marks (R² 0.29).

## Installation

Use Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

Run the Flask application:

```powershell
python app.py
```

The application is available at `http://127.0.0.1:5000/` and provides `/`,
`/model`, `/privacy`, `/health`, `POST /predict` (30 features) and `POST /predict/quick` (10 features).

Retrain the quick model with `python -m src.train_quick`.

## Prediction endpoint

`POST /predict` accepts a JSON object containing exactly the following 30
features, in any object-key order:

```text
school, sex, age, address, famsize, Pstatus, Medu, Fedu, Mjob, Fjob, reason,
guardian, traveltime, studytime, failures, schoolsup, famsup, paid,
activities, nursery, higher, internet, romantic, famrel, freetime, goout,
Dalc, Walc, health, absences
```

`G1`, `G2`, and `G3` must not be supplied. They are excluded from prediction
input; `G3` is the numerical regression target.

For valid input, the endpoint returns a numerical G3 estimate:

```json
{"prediction": 12.5}
```

Invalid schemas or values return appropriate 400 responses. Missing/unavailable
model files return 503 responses. Unexpected prediction failures return 500
responses.

## Trained model artifact

The trained complete Scikit-learn Pipeline is located at:

```text
models/foregrade_best_model.joblib
```

The file must be provided locally and must not be assumed to be loadable on
every Windows workstation. Windows Application Control may block Scikit-learn
compiled extensions; this project does not disable or bypass those security
controls. Real local inference requires a compatible permitted runtime and
successful loading of the artifact.

The training environment recorded for the validated Colab model was Python
3.13.18 with NumPy 2.4.6, Pandas 2.2.3, SciPy 1.16.3, Scikit-learn 1.6.1,
and Joblib 1.6.0.

The held-out test metrics recorded for the selected Random Forest Regressor
were:

- MAE: 3.034815257000384
- RMSE: 3.808368715471638
- R²: 0.2926779400518279

Mock-based prediction and application tests verify backend validation,
routing, and error handling. They do **not** load or validate real model
inference. Real `.joblib` loading and sample prediction must be tested separately
in a compatible environment permitted to execute the required binaries.

## Tests

Run the complete test suite from the project root:

```powershell
python -m pytest -q
```

The test suite uses synthetic data fixtures for data-processing tests and
does not contain identifiable real student records.

## UCI Student Performance dataset

FOREGRADE uses the UCI Machine Learning Repository's
[Student Performance dataset](https://archive.ics.uci.edu/dataset/320/student+performance).

The official archive URL is:

`https://archive.ics.uci.edu/static/public/320/student%2Bperformance.zip`

The verified Mathematics CSV structure is:

- Semicolon-separated fields.
- Quoted text values.
- UTF-8 text.
- 33 columns.
- A final `G3` target column.

The first row/column sequence is:

```text
school;sex;age;address;famsize;Pstatus;Medu;Fedu;Mjob;Fjob;reason;guardian;
traveltime;studytime;failures;schoolsup;famsup;paid;activities;nursery;
higher;internet;romantic;famrel;freetime;goout;Dalc;Walc;health;absences;
G1;G2;G3
```

### Manual dataset setup

1. Download the official UCI archive using the URL above.
2. Extract `student-mat.csv`.
3. Place it in `data/student-mat.csv`.
4. Confirm redistribution and usage terms applicable to the source dataset
   before committing or publishing the data.

The project does not download or fabricate records automatically.

## Data-processing foundation

`src/data_processing.py` provides:

- Semicolon-CSV loading with `pandas`.
- Dataset shape, duplicate-column, required-column, and target validation.
- Aggregate missing-value counts and percentages.
- Configurable numeric/categorical missing-value policies.
- Feature/target separation.
- Configurable leakage-column exclusion.
- Reproducible train/test splitting.

Example:

```python
from src.data_processing import process_dataset

parts = process_dataset(
    "data/student-mat.csv",
    target_column="G3",
    leakage_columns=("G1", "G2"),
    test_size=0.2,
    random_state=42,
)

X_train = parts["X_train"]
X_test = parts["X_test"]
y_train = parts["y_train"]
y_test = parts["y_test"]
```

The CSV is read with semicolon separation. `G3` is the target.

### G1/G2 feature policy

`G1` and `G2` are strongly correlated with `G3` because they are earlier
period grades. By default, they are excluded as configured leakage columns.
This produces a more challenging and potentially more useful prediction
setup for forecasting final performance from non-final-period features.

Callers may configure `leakage_columns=()` to include G1/G2, or provide another
explicit list. The selected policy should be documented for future modelling
work. Excluding G1/G2 is the default and should not be silently changed.

### Missing-value handling

The defaults use median imputation for numeric columns and mode imputation
for categorical columns. Target missing values are rejected. Alternative
numeric/categorical strategies are `constant` or `drop_rows`; constants can
be supplied through `numeric_constant` and `categorical_constant`. Dropping
rows is explicit and may remove more data than expected. Preprocessing
configuration should be reviewed and tested before any future model stage.

## Educational-use limitations

FOREGRADE is for educational and research exploration. It must not be
presented as an operational student assessment or used as the sole basis for
academic decisions. Dataset records can reflect historical and contextual
bias. No model accuracy or individual prediction should be inferred from this
data-processing foundation.

No personally identifiable real student records should be added to tests,
documentation, or this repository.

## Exploratory data analysis

Stage 3 provides read-only EDA in `src/eda.py`. It does not train or evaluate
a model.

Run it against the installed Mathematics dataset:

```powershell
.venv\Scripts\python.exe -m src.eda
```

This writes charts to `static/outputs/eda/`:

- `g3_distribution.png`
- `selected_correlations.png`
- `g3_relationships.png`
- `absences_vs_g3.png`

The module can also be called from Python:

```python
from src.eda import run_eda

results = run_eda(
    "data/student-mat.csv",
    "static/outputs/eda",
)
```

### Findings from the actual Mathematics dataset

The installed UCI CSV contains 395 rows and 33 columns, with no missing
values. The following are observed descriptive results:

- G3 mean: 10.4152; median: 11; standard deviation: 4.5814.
- G3 minimum: 0; maximum: 20.
- G3 has 38 records at grade 0, which is the largest individual grade count.
- Study time mean: 2.0354; median: 2.
- Absences mean: 5.7089; median: 4; maximum: 75.
- Past failures mean: 0.3342; median: 0.
- G1 mean: 10.9089; median: 11.
- G2 mean: 10.7139; median: 11.

Pearson correlations with G3 in the dataset were:

- G1: 0.8015
- G2: 0.9049
- study time: 0.0978
- absences: 0.0342
- past failures: -0.3604

These values describe associations in this dataset; they do not establish
causation or a model performance result. The high G1/G2 relationships are
consistent with earlier-grade information and should be considered in relation
to the documented G1/G2 leakage policy. No conclusions about real students'
ability or future should be inferred.
