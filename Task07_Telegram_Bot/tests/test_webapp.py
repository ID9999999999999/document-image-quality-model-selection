from __future__ import annotations

import io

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


def test_upload_returns_pipeline_result_and_safe_filename():
    pipeline = FakePipeline()
    client = create_app(pipeline=pipeline).test_client()
    response = client.post(
        "/api/analyze",
        data={"file": (io.BytesIO(b"image bytes"), "my document.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert response.json["status"] == "accepted"
    assert response.json["file"] == "my_document.png"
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
