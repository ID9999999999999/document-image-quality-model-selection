from __future__ import annotations

import io
import json

import pytest
from PIL import Image

from pipeline import DocumentPipeline


def image_bytes(fmt="PNG"):
    out = io.BytesIO()
    Image.new("RGB", (16, 16), "white").save(out, format=fmt)
    return out.getvalue()


def make_pipeline(tmp_path, p_good=0.99, label="INN", doc_conf=0.91, threshold=0.5):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "quality_model: q.pt\n"
        "doctype_model: d.keras\n"
        f"quality_threshold: {threshold}\n"
        "model_versions: {quality: q-v1, doctype: d-v1}\n",
        encoding="utf-8",
    )
    return DocumentPipeline(
        cfg,
        quality_predictor=lambda _im: (p_good, max(p_good, 1 - p_good)),
        doctype_predictor=lambda _im: (label, doc_conf),
    )


def test_good_image_is_accepted_and_classified(tmp_path):
    result = make_pipeline(tmp_path).run(image_bytes())
    assert result["status"] == "accepted"
    assert result["quality"] == "good"
    assert result["document_type"] == "INN"
    assert 0 <= result["quality_confidence"] <= 1


def test_low_quality_is_rejected_without_doctype_inference(tmp_path):
    called = []
    pipe = make_pipeline(tmp_path, p_good=0.2)
    pipe.doctype_predictor = lambda _im: called.append(True) or ("INN", 0.8)
    result = pipe.run(image_bytes())
    assert result["status"] == "rejected"
    assert result["reason"] == "poor_quality"
    assert result["document_type"] is None
    assert called == []


def test_threshold_setting_changes_boundary_decision(tmp_path):
    low = make_pipeline(tmp_path, p_good=0.60, threshold=0.50).run(image_bytes())
    high = make_pipeline(tmp_path, p_good=0.60, threshold=0.70).run(image_bytes())
    assert low["status"] == "accepted"
    assert high["status"] == "rejected"


def test_unsupported_extension_returns_structured_error(tmp_path):
    path = tmp_path / "not-image.txt"
    path.write_text("hello")
    result = make_pipeline(tmp_path).run(path)
    assert result["status"] == "error"
    assert result["reason"] == "unsupported_file"
    assert result["document_type"] is None


def test_corrupt_image_returns_structured_error(tmp_path):
    path = tmp_path / "corrupt.png"
    path.write_bytes(b"not a real image")
    result = make_pipeline(tmp_path).run(path)
    assert result["status"] == "error"
    assert result["reason"] == "unsupported_file"
    assert "timestamp" in result


def test_missing_path_returns_structured_error(tmp_path):
    result = make_pipeline(tmp_path).run(tmp_path / "missing.jpg")
    assert result["status"] == "error"
    assert result["reason"] == "unsupported_file"


def test_schema_is_json_serializable_and_has_versions(tmp_path):
    result = make_pipeline(tmp_path).run(image_bytes())
    decoded = json.loads(json.dumps(result))
    assert decoded["quality"] == "good"
    assert result["model_versions"] == {"quality": "q-v1", "doctype": "d-v1"}
    assert result["latency_ms"] >= 0


def test_schema_fields_and_types_match_contract(tmp_path):
    result = make_pipeline(tmp_path).run(image_bytes())
    assert set(("file", "status", "quality", "quality_confidence",
                "document_type", "document_type_confidence", "reason",
                "model_versions", "latency_ms", "timestamp")) <= set(result)
    assert isinstance(result["file"], str)
    assert result["status"] in {"accepted", "rejected", "error"}
    assert result["quality"] in {"good", "bad"}
    assert isinstance(result["quality_confidence"], float)
    assert isinstance(result["document_type"], str)
    assert isinstance(result["document_type_confidence"], float)
    assert isinstance(result["latency_ms"], float)
    assert isinstance(result["timestamp"], str)


def test_bad_document_label_becomes_structured_inference_error(tmp_path):
    result = make_pipeline(tmp_path, label="OTHER").run(image_bytes())
    assert result["status"] == "error"
    assert result["document_type"] is None


def test_quality_threshold_must_be_between_zero_and_one(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("quality_threshold: 1.1\n")
    with pytest.raises(Exception, match="quality_threshold"):
        DocumentPipeline(cfg, quality_predictor=lambda _im: (1, 1), doctype_predictor=lambda _im: ("INN", 1))


def test_missing_model_is_returned_as_structured_error(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("quality_model: absent.pt\ndoctype_model: absent.keras\n")
    result = DocumentPipeline(cfg).run(image_bytes())
    assert result["status"] == "error"
    assert result["reason"] is None
    assert "model is missing" in result["error"]


def test_keras_single_image_call_matches_predict():
    """Check the real deployed classifier on deterministic synthetic inputs."""
    from pathlib import Path
    import numpy as np
    tf = pytest.importorskip("tensorflow")
    model_path = Path(__file__).resolve().parents[1] / "models" / "document_type.keras"
    assert model_path.is_file()
    model = tf.keras.models.load_model(model_path, compile=False)
    rng = np.random.default_rng(42)
    for batch in (np.zeros((1, 224, 224, 3), dtype=np.float32),
                  rng.integers(0, 256, (1, 224, 224, 3)).astype(np.float32)):
        expected = model.predict(batch, verbose=0)
        actual = np.asarray(model(batch, training=False))
        np.testing.assert_allclose(actual, expected, rtol=1e-5, atol=1e-6)
        assert np.argmax(actual) == np.argmax(expected)


@pytest.mark.parametrize("p_good,status", [(0.899,"rejected"), (0.90,"rejected"), (0.901,"accepted")])
def test_bonus_5b_threshold_boundary(tmp_path, p_good, status):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("quality_threshold: 0.90\nchosen_threshold: 0.10\nthreshold_positive_class: bad\n")
    calls = []
    pipe = DocumentPipeline(cfg, quality_predictor=lambda _im: (p_good,p_good),
                            doctype_predictor=lambda _im: calls.append(True) or ("INN",0.95))
    result = pipe.run(image_bytes())
    assert result["status"] == status
    assert bool(calls) == (status == "accepted")
    assert result["quality_confidence"] == pytest.approx(p_good if status == "accepted" else 1-p_good)

def test_bonus_threshold_config_mismatch(tmp_path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text("quality_threshold: 0.50\nchosen_threshold: 0.10\nthreshold_positive_class: bad\n")
    with pytest.raises(Exception, match="quality_threshold must equal"):
        DocumentPipeline(cfg, quality_predictor=lambda _im: (1,1))
