"""Quality-gated document classification with a stable JSON result schema."""

from __future__ import annotations

import io
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
DOCUMENT_CLASSES = {"INN", "PASSPORT", "SNILS"}
_INFERENCE_LOCK = threading.Lock()
_PROFILE_LOG = logging.getLogger("gunicorn.error")


@contextmanager
def _profile(stage: str):
    started = time.perf_counter()
    try:
        yield
    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000
        rss_kib = None
        try:
            with open("/proc/self/status", encoding="utf-8") as stream:
                for line in stream:
                    if line.startswith("VmRSS:"):
                        rss_kib = int(line.split()[1])
                        break
        except (OSError, ValueError):
            pass
        _PROFILE_LOG.info("PROFILE stage=%s elapsed_ms=%.3f process_rss_kib=%s", stage, elapsed_ms, rss_kib)


class PipelineError(RuntimeError):
    """An expected pipeline setup or inference failure."""


def _version_for(path: str) -> str:
    return Path(path).stem


class DocumentPipeline:
    """Runs quality-gated document classification with isolated model runtimes.

    Models and predictors are injectable for unit tests. Production models run
    in short-lived subprocesses to avoid holding TensorFlow and PyTorch in RAM
    at the same time on small hosts.
    """

    def __init__(
        self,
        config_path: str | Path = "config.yaml",
        *,
        quality_model: Any | None = None,
        doctype_model: Any | None = None,
        doctype_predictor: Callable[[Image.Image], tuple[str, float]] | None = None,
        quality_predictor: Callable[[Image.Image], tuple[float, float]] | None = None,
    ) -> None:
        self.config_path = Path(config_path)
        try:
            with self.config_path.open("r", encoding="utf-8") as stream:
                self.config = yaml.safe_load(stream) or {}
        except (OSError, yaml.YAMLError) as exc:
            raise PipelineError(f"Cannot read config: {exc}") from exc

        self.threshold = float(self.config.get("quality_threshold", 0.5))
        if not 0.0 <= self.threshold <= 1.0:
            raise PipelineError("quality_threshold must be between 0 and 1")
        # Bonus 5B defines the positive class as bad, with rejection at equality.
        self.chosen_threshold = self.config.get("chosen_threshold")
        if self.chosen_threshold is not None:
            self.chosen_threshold = float(self.chosen_threshold)
            if self.config.get("threshold_positive_class") != "bad":
                raise PipelineError("chosen_threshold requires threshold_positive_class: bad")
            if not 0.0 <= self.chosen_threshold <= 1.0:
                raise PipelineError("chosen_threshold must be between 0 and 1")
            if abs(self.threshold - (1.0 - self.chosen_threshold)) > 1e-9:
                raise PipelineError("quality_threshold must equal 1 - chosen_threshold")
        self.max_upload_bytes = int(self.config.get("max_upload_bytes", 10_000_000))
        self.model_versions = self.config.get("model_versions", {})
        self.doctype_labels = [str(x).upper() for x in self.config.get(
            "doctype_labels", ["INN", "PASSPORT", "SNILS"]
        )]

        base_dir = self.config_path.parent
        self.quality_model_path = self._resolve(base_dir, self.config.get("quality_model"))
        self.doctype_model_path = self._resolve(base_dir, self.config.get("doctype_model"))

        self.quality_predictor = quality_predictor
        self.doctype_predictor = doctype_predictor
        self.quality_model = quality_model
        self.doctype_model = doctype_model
        # Cache both production models in this worker for reuse across requests.
        self._isolated_runtimes = False
        self.model_load_error: str | None = None

        if self.config.get("runtime") == "openvino" and self.quality_predictor is None and self.doctype_predictor is None and self.quality_model is None and self.doctype_model is None:
            for model_path in (self.quality_model_path, self.doctype_model_path):
                if not model_path.is_file():
                    self.model_load_error = f"Model is missing: {model_path}"
                    return
            try:
                from runtime_openvino import OpenVINOModels
                with _profile("openvino_startup"):
                    self._optimized = OpenVINOModels(
                        self.quality_model_path, self.doctype_model_path,
                        self.doctype_labels, int(self.config.get("image_size", 224)),
                        orientation_retry=self.config.get("doctype_orientation_retry", False))
                self.quality_predictor = self._optimized.predict_quality
                self.doctype_predictor = self._optimized.predict_doctype
            except Exception as exc:
                self.model_load_error = f"Could not load OpenVINO models: {exc}"
            return

        if self._isolated_runtimes:
            for label, model_path in (("Quality", self.quality_model_path),
                                      ("Document-type", self.doctype_model_path)):
                if not model_path.is_file():
                    self.model_load_error = f"{label} model is missing: {model_path}"
                    break

        if not self._isolated_runtimes and self.quality_predictor is None and self.quality_model is None:
            if not self.quality_model_path.is_file():
                self.model_load_error = f"Quality model is missing: {self.quality_model_path}"
            else:
                try:
                    with _profile("quality_import"):
                        from ultralytics import YOLO
                    with _profile("quality_load"):
                        self.quality_model = YOLO(str(self.quality_model_path))
                except Exception as exc:
                    self.model_load_error = f"Could not load quality model: {exc}"

        if not self._isolated_runtimes and self.doctype_predictor is None and self.doctype_model is None:
            if not self.doctype_model_path.is_file():
                self.model_load_error = self.model_load_error or (
                    f"Document-type model is missing: {self.doctype_model_path}"
                )
            else:
                try:
                    with _profile("doctype_import"):
                        from tensorflow import keras
                    with _profile("doctype_load"):
                        self.doctype_model = keras.models.load_model(
                            self.doctype_model_path, compile=False
                        )
                except Exception as exc:
                    self.model_load_error = self.model_load_error or (
                        f"Could not load document-type model: {exc}"
                    )

    @staticmethod
    def _resolve(base_dir: Path, value: str | None) -> Path:
        if not value:
            return base_dir / "missing-model"
        candidate = Path(value)
        return candidate if candidate.is_absolute() else base_dir / candidate

    def run(self, source: str | Path | bytes | bytearray) -> dict[str, Any]:
        started = time.perf_counter()
        filename = self._source_name(source)
        result = self._empty_result(filename)

        try:
            with _profile("image_decode"):
                image = self._open_image(source)
        except ValueError as exc:
            result.update(status="error", reason="unsupported_file", error=str(exc))
            return self._finish(result, started)
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
            result.update(status="error", reason="unsupported_file", error=f"Invalid image: {exc}")
            return self._finish(result, started)

        if self.model_load_error:
            result.update(status="error", reason=None, error=self.model_load_error)
            return self._finish(result, started)

        try:
            with _profile("quality_inference"):
                p_good, quality_confidence = self._predict_quality(image)
            # For the binary softmax P(bad) = 1 - P(good).
            # Bonus policy rejects P(bad) >= chosen_threshold, so equality rejects.
            accepted = (p_good > self.threshold if self.chosen_threshold is not None
                        else p_good >= self.threshold)
            result["quality"] = "good" if accepted else "bad"
            result["quality_confidence"] = (p_good if accepted else 1.0 - p_good)
            if not accepted:
                result.update(status="rejected", reason="poor_quality")
                return self._finish(result, started)

            with _profile("doctype_inference"):
                document_type, confidence = self._predict_doctype(image)
            result.update(
                status="accepted",
                reason=None,
                document_type=document_type,
                document_type_confidence=confidence,
            )
            return self._finish(result, started)
        except Exception as exc:
            result.update(status="error", reason=None, error=f"Inference failed: {exc}")
            return self._finish(result, started)

    def _source_name(self, source: str | Path | bytes | bytearray) -> str:
        if isinstance(source, (str, Path)):
            return Path(source).name
        return "upload"

    def _empty_result(self, filename: str) -> dict[str, Any]:
        return {
            "file": filename,
            "status": "error",
            "quality": None,
            "quality_confidence": None,
            "document_type": None,
            "document_type_confidence": None,
            "reason": None,
            "model_versions": {
                "quality": self.model_versions.get("quality", _version_for(str(self.quality_model_path))),
                "doctype": self.model_versions.get("doctype", _version_for(str(self.doctype_model_path))),
            },
            "latency_ms": 0.0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def _open_image(self, source: str | Path | bytes | bytearray) -> Image.Image:
        if isinstance(source, (str, Path)):
            path = Path(source)
            if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                raise ValueError("Unsupported image extension")
            if not path.is_file():
                raise OSError("Image file does not exist")
            if path.stat().st_size > self.max_upload_bytes:
                raise ValueError("Image exceeds the upload size limit")
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                return image.convert("RGB")
        if not isinstance(source, (bytes, bytearray)):
            raise ValueError("Expected an image path or image bytes")
        if len(source) > self.max_upload_bytes:
            raise ValueError("Image exceeds the upload size limit")
        try:
            with Image.open(io.BytesIO(source)) as image:
                image.verify()
            with Image.open(io.BytesIO(source)) as image:
                return image.convert("RGB")
        except (UnidentifiedImageError, OSError) as exc:
            raise UnidentifiedImageError(str(exc)) from exc

    def _predict_quality(self, image: Image.Image) -> tuple[float, float]:
        if self._isolated_runtimes:
            payload = self._run_worker("quality", image)
            return self._probability(payload["p_good"]), self._probability(payload["confidence"])
        if self.quality_predictor is not None:
            p_good, confidence = self.quality_predictor(image)
            return self._probability(p_good), self._probability(confidence)

        predictions = self.quality_model.predict(image, verbose=False)
        if not predictions or predictions[0].probs is None:
            raise PipelineError("Quality model did not return class probabilities")
        probs = predictions[0].probs.data.tolist()
        names = predictions[0].names
        names_by_id = {int(index): str(name).lower() for index, name in names.items()}
        good_index = next((index for index, name in names_by_id.items() if name == "good"), None)
        bad_index = next((index for index, name in names_by_id.items() if name == "bad"), None)
        if good_index is None or bad_index is None or max(good_index, bad_index) >= len(probs):
            raise PipelineError("Quality model classes must include 'good' and 'bad'")
        return self._probability(probs[good_index]), self._probability(max(probs))

    def _predict_doctype(self, image: Image.Image) -> tuple[str, float]:
        if self.doctype_predictor is not None:
            label, confidence = self.doctype_predictor(image)
        elif self._isolated_runtimes:
            payload = self._run_worker("doctype", image)
            label, confidence = payload["label"], payload["confidence"]
        else:
            import numpy as np
            size = int(self.config.get("image_size", 224))
            resized = image.resize((size, size))
            batch = np.asarray(resized, dtype="float32")[None, ...]
            # Single-image inference does not require the Keras predict data adapter.
            probs = np.asarray(self.doctype_model(batch, training=False))[0].tolist()
            if len(probs) != len(self.doctype_labels):
                raise PipelineError("Document classifier output count does not match labels")
            index = max(range(len(probs)), key=probs.__getitem__)
            label, confidence = self.doctype_labels[index], probs[index]
        label = str(label).upper()
        if label not in DOCUMENT_CLASSES:
            raise PipelineError(f"Unsupported document class returned: {label}")
        return label, self._probability(confidence)

    def _run_worker(self, task: str, image: Image.Image) -> dict[str, Any]:
        """Run one framework at a time and release its memory on process exit."""
        worker = Path(__file__).with_name("inference_worker.py")
        if not worker.is_file():
            raise PipelineError(f"Inference worker is missing: {worker}")
        model_path = self.quality_model_path if task == "quality" else self.doctype_model_path
        size = int(self.config.get("image_size", 224))
        with tempfile.NamedTemporaryFile(suffix=".png") as image_file:
            image.save(image_file, format="PNG")
            image_file.flush()
            env = os.environ.copy()
            env.update({
                "CUDA_VISIBLE_DEVICES": "-1",
                "OMP_NUM_THREADS": "1",
                "TF_NUM_INTRAOP_THREADS": "1",
                "TF_NUM_INTEROP_THREADS": "1",
                "OPENBLAS_NUM_THREADS": "1",
                "NUMEXPR_MAX_THREADS": "1",
            })
            with _INFERENCE_LOCK:
                try:
                    completed = subprocess.run(
                        [sys.executable, str(worker), task, str(model_path), image_file.name,
                         str(size), json.dumps(self.doctype_labels)],
                        check=False, capture_output=True, text=True, timeout=105, env=env,
                    )
                except subprocess.TimeoutExpired as exc:
                    raise PipelineError(f"{task} model timed out") from exc
        lines = completed.stdout.strip().splitlines()
        if completed.returncode != 0 or not lines:
            detail = (completed.stderr or completed.stdout).strip().splitlines()
            message = detail[-1][-500:] if detail else "worker returned no output"
            raise PipelineError(f"{task} model failed: {message}")
        try:
            payload = json.loads(lines[-1])
        except json.JSONDecodeError as exc:
            raise PipelineError(f"{task} model returned invalid output") from exc
        if "error" in payload:
            raise PipelineError(str(payload["error"]))
        return payload

    @staticmethod
    def _probability(value: Any) -> float:
        value = float(value)
        if not 0.0 <= value <= 1.0:
            raise PipelineError("Model returned a value outside [0, 1]")
        return value

    @staticmethod
    def _finish(result: dict[str, Any], started: float) -> dict[str, Any]:
        result["latency_ms"] = round((time.perf_counter() - started) * 1000.0, 3)
        _PROFILE_LOG.info("PROFILE stage=pipeline_total elapsed_ms=%.3f status=%s", result["latency_ms"], result["status"])
        return result

