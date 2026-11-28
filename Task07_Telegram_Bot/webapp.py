"""Small web interface for the document quality and type pipeline."""

from __future__ import annotations

import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone
import yaml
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

    def error_response(message: str, reason: str, code: int, filename: str = ""):
        current = app.extensions.get("document_pipeline")
        versions = getattr(current, "model_versions", None)
        if not versions:
            try:
                cfg = yaml.safe_load(Path(os.getenv("PIPELINE_CONFIG", "config.yaml")).read_text()) or {}
                versions = cfg.get("model_versions", {})
            except (OSError, yaml.YAMLError):
                versions = {}
        payload = {"file": filename, "status": "error", "quality": None,
                   "quality_confidence": None, "document_type": None,
                   "document_type_confidence": None, "reason": reason,
                   "model_versions": {"quality": versions.get("quality", "unknown"),
                                      "doctype": versions.get("doctype", "unknown")},
                   "latency_ms": 0.0, "timestamp": datetime.now(timezone.utc).isoformat(),
                   "error": message}
        return jsonify(payload), code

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
            return error_response("Choose an image first.", "unsupported_file", 400)

        filename = secure_filename(Path(upload.filename).name)
        if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
            return error_response("Use a JPG, PNG, WEBP, BMP, or TIFF image.", "unsupported_file", 400, filename)

        limit = app.config["MAX_UPLOAD_BYTES"]
        image_bytes = upload.stream.read(limit + 1)
        if not image_bytes:
            return error_response("The selected file is empty.", "unsupported_file", 400, filename)
        if len(image_bytes) > limit:
            return error_response(f"The image is larger than the {limit // 1_000_000} MB limit.", "unsupported_file", 413, filename)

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
            return error_response("The analysis engine could not start.", "processing_error", 503, filename)
        except Exception:
            app.logger.exception("Could not queue image analysis")
            return error_response("Analysis could not be started. Please try again.", "processing_error", 500, filename)

    @app.get("/api/analyze/<job_id>")
    def analysis_status(job_id: str):
        jobs = app.extensions["analysis_jobs"]
        with app.extensions["analysis_jobs_lock"]:
            job = jobs.get(job_id)
        if job is None:
            return error_response("This analysis is no longer available. Please upload the image again.", "processing_error", 404)

        _created_at, future = job
        if not future.done():
            return jsonify({"job_id": job_id, "status": "processing"}), 200
        try:
            return jsonify(future.result()), 200
        except Exception:
            app.logger.exception("Image analysis failed for job %s", job_id)
            return error_response("Analysis failed. Please try another image.", "processing_error", 500)

    @app.errorhandler(413)
    def too_large(_error):
        limit_mb = app.config["MAX_UPLOAD_BYTES"] // 1_000_000
        return error_response(f"The image is larger than the {limit_mb} MB limit.", "unsupported_file", 413)

    return app


app = create_app(eager=os.getenv("DOCUCHECK_EAGER") == "1")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
