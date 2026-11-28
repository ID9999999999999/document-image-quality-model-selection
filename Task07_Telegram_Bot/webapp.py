"""Small web interface for the document quality and type pipeline."""

from __future__ import annotations

import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

from pipeline import ALLOWED_EXTENSIONS, DocumentPipeline, PipelineError


def create_app(pipeline: Any | None = None, *, eager: bool = False) -> Flask:
    app = Flask(__name__)
    app.logger.setLevel("INFO")
    upload_limit = int(os.getenv("MAX_UPLOAD_BYTES", "10000000"))
    app.config["MAX_UPLOAD_BYTES"] = upload_limit
    # Permit multipart headers and boundaries in addition to the image bytes.
    app.config["MAX_CONTENT_LENGTH"] = upload_limit + 64 * 1024
    if eager and pipeline is None:
        pipeline = DocumentPipeline(os.getenv("PIPELINE_CONFIG", "config.yaml"))
        if pipeline.model_load_error:
            raise PipelineError(pipeline.model_load_error)
    app.extensions["document_pipeline"] = pipeline
    app.extensions["analysis_executor"] = ThreadPoolExecutor(
        max_workers=1, thread_name_prefix="document-analysis"
    )
    app.extensions["analysis_jobs"] = {}
    app.extensions["analysis_jobs_lock"] = threading.Lock()

    def get_pipeline() -> DocumentPipeline:
        current = app.extensions.get("document_pipeline")
        if current is None:
            current = DocumentPipeline(os.getenv("PIPELINE_CONFIG", "config.yaml"))
            app.extensions["document_pipeline"] = current
        return current

    def run_analysis(image_bytes: bytes, filename: str, queued_at: float) -> dict[str, Any]:
        started = time.perf_counter()
        pipeline_instance = get_pipeline()
        ready = time.perf_counter()
        result = pipeline_instance.run(image_bytes)
        app.logger.info("PROFILE stage=web_analysis queue_ms=%.3f setup_ms=%.3f total_ms=%.3f",
                        (started - queued_at) * 1000, (ready - started) * 1000,
                        (time.perf_counter() - queued_at) * 1000)
        result["file"] = filename
        if result.get("status") == "error" and result.get("error"):
            # Keep internal model/runtime details in server logs only.
            app.logger.error("Pipeline rejected request: %s", result["error"])
            result.pop("error", None)
            result["reason"] = result.get("reason") or "processing_error"
        return result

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
            job_id = uuid.uuid4().hex
            future = app.extensions["analysis_executor"].submit(
                run_analysis, image_bytes, filename, time.perf_counter()
            )
            if eager:
                return jsonify(future.result(timeout=110)), 200
            jobs = app.extensions["analysis_jobs"]
            lock = app.extensions["analysis_jobs_lock"]
            now = time.monotonic()
            with lock:
                # Keep recent completed jobs so a brief polling network error can be retried.
                for old_id, (created_at, old_future) in list(jobs.items()):
                    if now - created_at > 600 and old_future.done():
                        jobs.pop(old_id, None)
                jobs[job_id] = (now, future)
            return jsonify({"job_id": job_id, "status": "processing"}), 202
        except PipelineError:
            app.logger.exception("Pipeline setup failed")
            return jsonify({"error": "The analysis engine could not start."}), 503
        except Exception:
            app.logger.exception("Could not queue image analysis")
            return jsonify({"error": "Analysis could not be started. Please try again."}), 500

    @app.get("/api/analyze/<job_id>")
    def analysis_status(job_id: str):
        jobs = app.extensions["analysis_jobs"]
        with app.extensions["analysis_jobs_lock"]:
            job = jobs.get(job_id)
        if job is None:
            return jsonify({"error": "This analysis is no longer available. Please upload the image again."}), 404

        _created_at, future = job
        if not future.done():
            return jsonify({"job_id": job_id, "status": "processing"}), 200
        try:
            return jsonify(future.result()), 200
        except Exception:
            app.logger.exception("Image analysis failed for job %s", job_id)
            return jsonify({"error": "Analysis failed. Please try another image."}), 500

    @app.errorhandler(413)
    def too_large(_error):
        limit_mb = app.config["MAX_UPLOAD_BYTES"] // 1_000_000
        return jsonify({"error": f"The image is larger than the {limit_mb} MB limit."}), 413

    return app


app = create_app(eager=os.getenv("DOCUCHECK_EAGER") == "1")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
