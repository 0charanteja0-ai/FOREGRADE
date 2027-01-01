import json
import re
from pathlib import Path
from xml.etree import ElementTree

import pandas as pd
import pytest

from app import PUBLIC_PATHS, app
from src.prediction import CATEGORICAL_VALUES, FEATURE_COLUMNS, NUMERIC_RANGES
from src.site_content import FORM_STEPS, GRADE_COUNTS

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client():
    return app.test_client()


@pytest.mark.parametrize("path", PUBLIC_PATHS)
def test_public_pages_have_unique_seo_tags(client, path):
    html = client.get(path).get_data(as_text=True)

    assert html.count("<h1") == 1
    assert f'<link rel="canonical" href="https://foregrade.vercel.app{path}">' in html
    assert 'content="index, follow"' in html
    assert "google-site-verification" in html
    assert "noindex" not in html
    assert 'style="' not in html  # would be blocked by the content security policy


def test_internal_links_resolve(client):
    for page in PUBLIC_PATHS:
        html = client.get(page).get_data(as_text=True)
        for link in set(re.findall(r'(?:href|src)="(/[^"#]*)', html)):
            with client.get(link) as response:
                assert response.status_code == 200, f"{page} -> {link}"


def test_sitemap_and_robots(client):
    tree = ElementTree.fromstring(client.get("/sitemap.xml").data)
    locations = [node.text for node in tree.iter() if node.tag.endswith("loc")]
    assert locations == [f"https://foregrade.vercel.app{path}" for path in PUBLIC_PATHS]

    robots = client.get("/robots.txt").get_data(as_text=True)
    assert "Allow: /" in robots and "Disallow" not in robots
    assert "Sitemap: https://foregrade.vercel.app/sitemap.xml" in robots


def test_missing_page_is_a_noindex_404(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert b'content="noindex"' in response.data


def test_security_headers_and_size_limit(client):
    response = client.get("/")
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    big = client.post("/predict", data="x" * 20000, content_type="application/json")
    assert big.status_code == 413


def test_form_matches_the_model_schema():
    fields = [field for step in FORM_STEPS for field in step["fields"]]
    assert sorted(f["name"] for f in fields) == sorted(FEATURE_COLUMNS)
    for field in fields:
        if field.get("number"):
            assert (field["min"], field["max"]) == NUMERIC_RANGES[field["name"]]
            continue
        values = {option["value"] for option in field["options"]}
        if field["name"] in CATEGORICAL_VALUES:
            assert values == CATEGORICAL_VALUES[field["name"]]
        else:
            low, high = NUMERIC_RANGES[field["name"]]
            assert values == {str(n) for n in range(low, high + 1)}


def test_published_figures_match_the_dataset():
    grades = pd.read_csv(ROOT / "data" / "student-mat.csv", sep=";")["G3"]
    assert GRADE_COUNTS == [int((grades == n).sum()) for n in range(21)]
    assert round(grades.mean(), 1) == 10.4
    metadata = json.loads((ROOT / "models" / "model_metadata.json").read_text())
    assert round(metadata["test_metrics"]["MAE"]) == 3


def test_quick_prediction_uses_the_committed_model(client):
    payload = {
        "age": 17, "Medu": 4, "Fedu": 4, "studytime": 2, "failures": 0,
        "schoolsup": "no", "famsup": "yes", "higher": "yes", "goout": 3, "absences": 4,
    }
    response = client.post("/predict/quick", json=payload)
    assert response.status_code == 200
    assert 0 <= response.get_json()["prediction"] <= 20

    assert client.post("/predict/quick", json={**payload, "sex": "F"}).status_code == 400
    payload.pop("age")
    assert client.post("/predict/quick", json=payload).status_code == 400


def test_quick_model_matches_its_published_metrics():
    from src.train_quick import QUICK_METADATA_PATH, train_quick

    published = json.loads(QUICK_METADATA_PATH.read_text())["test_metrics"]
    _, metrics = train_quick()
    assert metrics["MAE"] == pytest.approx(published["MAE"], abs=0.05)
