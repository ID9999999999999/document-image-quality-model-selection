"""Small web interface for the document quality and type pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

from pipeline import ALLOWED_EXTENSIONS, DocumentPipeline, PipelineError


def create_app(pipeline: Any | None = None) -> Flask:
    app = Flask(__name__)
    upload_limit = int(os.getenv("MAX_UPLOAD_BYTES", "10000000"))
    app.config["MAX_UPLOAD_BYTES"] = upload_limit
    # Permit multipart headers and boundaries in addition to the image bytes.
    app.config["MAX_CONTENT_LENGTH"] = upload_limit + 64 * 1024
    app.extensions["document_pipeline"] = pipeline

    def get_pipeline() -> DocumentPipeline:
        current = app.extensions.get("document_pipeline")
        if current is None:
            current = DocumentPipeline(os.getenv("PIPELINE_CONFIG", "config.yaml"))
            app.extensions["document_pipeline"] = current
        return current

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/api/analyze")
    def analyze():
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            return jsonify({"error": "Choose an image first."}), 400

        filename = secure_filename(Path(upload.filename).name)
        if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
            return jsonify({"error": "Use a JPG, PNG, WEBP, BMP, or TIFF image."}), 400

        limit = app.config["MAX_UPLOAD_BYTES"]
        image_bytes = upload.stream.read(limit + 1)
        if not image_bytes:
            return jsonify({"error": "The selected file is empty."}), 400
        if len(image_bytes) > limit:
            return jsonify({"error": f"The image is larger than the {limit // 1_000_000} MB limit."}), 413

        try:
            pipeline_instance = get_pipeline()
            result = pipeline_instance.run(image_bytes)
            result["file"] = filename
            if result.get("status") == "error" and result.get("error"):
                # Keep internal model/runtime details in server logs only.
                app.logger.error("Pipeline rejected request: %s", result["error"])
                result.pop("error", None)
                result["reason"] = result.get("reason") or "processing_error"
            return jsonify(result)
        except PipelineError:
            app.logger.exception("Pipeline setup failed")
            return jsonify({"error": "The analysis engine could not start."}), 503
        except Exception:
            app.logger.exception("Image analysis failed")
            return jsonify({"error": "Analysis failed. Please try another image."}), 500

    @app.errorhandler(413)
    def too_large(_error):
        limit_mb = app.config["MAX_UPLOAD_BYTES"] // 1_000_000
        return jsonify({"error": f"The image is larger than the {limit_mb} MB limit."}), 413

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
