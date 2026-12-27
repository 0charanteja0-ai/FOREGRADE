import pytest

from app import app, create_app
from src.prediction import ModelLoadError, ModelUnavailableError


class MockAppModel:
    def predict(self, frame):
        assert frame.shape == (1, 30)
        return [12.5]


VALID_APP_INPUT = {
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


@pytest.fixture
def mock_app():
    application = create_app(lambda _path: MockAppModel())
    return application.test_client()


def test_home_page_renders():
    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.content_type.startswith("text/html")
    assert b"FOREGRADE" in response.data


def test_health_route():
    with app.test_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "healthy",
        "application": "FOREGRADE",
    }


def test_static_assets_are_available():
    with app.test_client() as client:
        css_response = client.get("/static/css/style.css")
        js_response = client.get("/static/js/app.js")

    assert css_response.status_code == 200
    assert js_response.status_code == 200


def test_successful_prediction(mock_app):
    response = mock_app.post("/predict", json=VALID_APP_INPUT)

    assert response.status_code == 200
    assert response.get_json() == {"prediction": 12.5}


def test_invalid_prediction_input(mock_app):
    payload = dict(VALID_APP_INPUT)
    payload.pop("age")

    response = mock_app.post("/predict", json=payload)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_input"


def test_non_object_request(mock_app):
    response = mock_app.post("/predict", json=[1, 2, 3])

    assert response.status_code == 400


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ModelUnavailableError("missing model"), 503),
        (ModelLoadError("could not load model"), 503),
    ],
)
def test_model_unavailable_responses(error, status):
    def failing_loader(_path):
        raise error

    client = create_app(failing_loader).test_client()
    response = client.post("/predict", json=VALID_APP_INPUT)

    assert response.status_code == status


class UnexpectedOutput:
    def __len__(self):
        raise RuntimeError("unexpected output handling")


class UnexpectedOutputModel:
    def predict(self, frame):
        return UnexpectedOutput()


def test_unexpected_prediction_failure():
    client = create_app(lambda _path: UnexpectedOutputModel()).test_client()

    response = client.post("/predict", json=VALID_APP_INPUT)

    assert response.status_code == 500
    assert response.get_json()["error"]["code"] == "unexpected_error"
