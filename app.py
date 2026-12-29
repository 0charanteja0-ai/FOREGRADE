from flask import Flask, Response, jsonify, render_template, request

from src.prediction import (
    InvalidPredictionInput,
    ModelLoadError,
    ModelUnavailableError,
    PredictionExecutionError,
    DEFAULT_MODEL_PATH,
    load_model,
    predict_grade,
)


def _error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def create_app(model_loader=None):
    application = Flask(__name__)
    loader = model_loader or load_model
    model_cache = {}

    def get_model():
        if "model" not in model_cache:
            model_cache["model"] = loader(DEFAULT_MODEL_PATH)
        return model_cache["model"]

    @application.route("/")
    def home():
        return render_template("index.html")

    @application.route("/robots.txt")
    def robots():
        content = """User-agent: *
Allow: /

Sitemap: https://foregrade.vercel.app/sitemap.xml
"""
        return Response(content, mimetype="text/plain")

    @application.route("/sitemap.xml")
    def sitemap():
        content = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://foregrade.vercel.app/</loc>
  </url>
</urlset>
"""
        return Response(content, mimetype="application/xml")

    @application.route("/health")
    def health():
        return {"status": "healthy", "application": "FOREGRADE"}

    @application.route("/predict", methods=["POST"])
    def predict():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _error_response(
                400, "invalid_input", "Request body must be a JSON object."
            )

        try:
            prediction = predict_grade(payload, model_loader=lambda _path: get_model())
            return jsonify({"prediction": prediction})
        except InvalidPredictionInput as exc:
            return _error_response(400, "invalid_input", str(exc))
        except (ModelUnavailableError,) as exc:
            return _error_response(503, "model_unavailable", str(exc))
        except ModelLoadError as exc:
            return _error_response(503, "model_load_error", str(exc))
        except PredictionExecutionError as exc:
            return _error_response(
                500, "prediction_failed", str(exc)
            )
        except Exception:
            application.logger.exception("Unexpected prediction failure")
            return _error_response(
                500,
                "unexpected_error",
                "An unexpected prediction failure occurred.",
            )

    return application


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
