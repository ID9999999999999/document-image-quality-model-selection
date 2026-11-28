from __future__ import annotations

import io
import time

from webapp import create_app


class FakePipeline:
    def __init__(self):
        self.seen = None

    def run(self, source):
        self.seen = source
        return {
            "file": "upload",
            "status": "accepted",
            "quality": "good",
            "quality_confidence": 0.98,
            "document_type": "INN",
            "document_type_confidence": 0.91,
            "reason": None,
            "model_versions": {"quality": "q1", "doctype": "d1"},
            "latency_ms": 12.0,
            "timestamp": "2026-01-01T00:00:00+00:00",
        }


def test_health_does_not_load_models():
    client = create_app().test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_upload_queues_analysis_and_returns_result_by_job_id():
    pipeline = FakePipeline()
    client = create_app(pipeline=pipeline).test_client()
    response = client.post(
        "/api/analyze",
        data={"file": (io.BytesIO(b"image bytes"), "my document.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 202
    assert response.json["status"] == "processing"
    job_id = response.json["job_id"]
    deadline = time.monotonic() + 2
    while True:
        result_response = client.get(f"/api/analyze/{job_id}")
        if result_response.json.get("status") != "processing":
            break
        assert time.monotonic() < deadline
        time.sleep(0.01)
    assert result_response.status_code == 200
    assert result_response.json["status"] == "accepted"
    assert result_response.json["file"] == "my_document.png"
    assert pipeline.seen == b"image bytes"


def test_upload_rejects_unsupported_extension_before_inference():
    pipeline = FakePipeline()
    client = create_app(pipeline=pipeline).test_client()
    response = client.post(
        "/api/analyze",
        data={"file": (io.BytesIO(b"text"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert pipeline.seen is None


def test_early_upload_errors_preserve_full_contract():
    client = create_app(pipeline=FakePipeline(), eager=True).test_client()
    for payload in ({}, {"file": (io.BytesIO(b"text"), "notes.txt")}, {"file": (io.BytesIO(b""), "empty.png")}):
        response = client.post("/api/analyze", data=payload, content_type="multipart/form-data")
        assert response.status_code == 400
        result = response.json
        assert {"file", "status", "quality", "quality_confidence", "document_type", "document_type_confidence", "reason", "model_versions", "latency_ms", "timestamp"} <= result.keys()
        assert result["status"] == "error"
        assert result["reason"] == "unsupported_file"
        assert result["document_type"] is None
