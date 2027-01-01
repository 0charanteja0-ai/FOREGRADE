import hashlib
import json
import os
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, send_from_directory

from src.prediction import (
    InvalidPredictionInput,
    ModelLoadError,
    ModelUnavailableError,
    PredictionExecutionError,
    DEFAULT_MODEL_PATH,
    FEATURE_COLUMNS,
    QUICK_COLUMNS,
    QUICK_MODEL_PATH,
    load_model,
    predict_grade,
)
from src.site_content import FORM_STEPS, GRADE_COUNTS, TOP_FACTORS

PROJECT_ROOT = Path(__file__).resolve().parent
SITE_URL = "https://foregrade.vercel.app"
PUBLIC_PATHS = ("/", "/model", "/privacy")
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def _asset_versions():
    """Short content hashes so static files can be cached for a long time."""
    static = PROJECT_ROOT / "static"
    return {
        path.relative_to(static).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()[:10]
        for folder in ("css", "js", "img")
        for path in (static / folder).glob("*")
    }


def _error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def create_app(model_loader=None):
    application = Flask(__name__)
    loader = model_loader or load_model
    application.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    model_cache = {}
    versions = _asset_versions()
    metadata = json.loads(
        (PROJECT_ROOT / "models" / "model_metadata.json").read_text(encoding="utf-8")
    )

    def asset(filename):
        return f"/static/{filename}?v={versions[filename]}"

    @application.context_processor
    def shared_values():
        return {
            "site_url": SITE_URL,
            "asset": asset,
            "grade_counts": GRADE_COUNTS,
            "total": sum(GRADE_COUNTS),
            "factors": TOP_FACTORS,
        }

    @application.after_request
    def add_headers(response):
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if request.path.startswith("/static/") and response.status_code in (200, 304):
            if request.args.get("v"):
                response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            elif request.path.startswith("/static/fonts/"):
                response.headers["Cache-Control"] = "public, max-age=2592000"
        return response

    @application.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    @application.errorhandler(413)
    def too_large(_error):
        return _error_response(413, "payload_too_large", "The request is too large.")

    quick_metadata = json.loads(
        (PROJECT_ROOT / "models" / "quick_model_metadata.json").read_text(encoding="utf-8")
    )

    def get_model(path):
        if path not in model_cache:
            model_cache[path] = loader(path)
        return model_cache[path]

    @application.route("/")
    def home():
        return render_template(
            "index.html", steps=FORM_STEPS, quick=QUICK_COLUMNS,
            quick_test=quick_metadata["test_metrics"],
        )

    @application.route("/model")
    def model_card():
        return render_template(
            "model.html",
            test=metadata["test_metrics"],
            baseline=metadata["baseline_test_metrics"],
            quick_test=quick_metadata["test_metrics"],
        )

    @application.route("/privacy")
    def privacy():
        return render_template("privacy.html")

    @application.route("/favicon.ico")
    def favicon():
        return send_from_directory(PROJECT_ROOT / "static" / "img", "favicon.ico", max_age=86400)

    @application.route("/robots.txt")
    def robots():
        content = """User-agent: *
Allow: /

Sitemap: https://foregrade.vercel.app/sitemap.xml
"""
        return Response(content, mimetype="text/plain")

    @application.route("/sitemap.xml")
    def sitemap():
        urls = "".join(
            f"  <url>\n    <loc>{SITE_URL}{path}</loc>\n  </url>\n" for path in PUBLIC_PATHS
        )
        content = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{urls}</urlset>\n"
        )
        return Response(content, mimetype="application/xml")

    @application.route("/health")
    def health():
        return {"status": "healthy", "application": "FOREGRADE"}

    @application.route("/predict", methods=["POST"])
    def predict():
        return estimate(FEATURE_COLUMNS, DEFAULT_MODEL_PATH)

    @application.route("/predict/quick", methods=["POST"])
    def predict_quick():
        return estimate(QUICK_COLUMNS, QUICK_MODEL_PATH)

    def estimate(columns, model_path):
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _error_response(
                400, "invalid_input", "Request body must be a JSON object."
            )

        try:
            prediction = predict_grade(
                payload, model_loader=get_model, columns=columns, model_path=model_path
            )
            return jsonify({"prediction": prediction})
        except InvalidPredictionInput as exc:
            return _error_response(400, "invalid_input", str(exc))
        except (ModelUnavailableError, ModelLoadError) as exc:
            # Details can contain server paths, so they are logged, not returned.
            application.logger.error("Model unavailable: %s", exc)
            code = (
                "model_unavailable" if isinstance(exc, ModelUnavailableError)
                else "model_load_error"
            )
            return _error_response(
                503, code, "The model is unavailable right now. Please try again later."
            )
        except PredictionExecutionError as exc:
            application.logger.error("Prediction failed: %s", exc)
            return _error_response(
                500, "prediction_failed", "The estimate could not be calculated."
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
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
