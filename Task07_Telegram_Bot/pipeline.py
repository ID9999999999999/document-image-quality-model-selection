"""Quality-gated document classification with a stable JSON result schema."""

from __future__ import annotations

import io
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

import yaml
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
DOCUMENT_CLASSES = {"INN", "PASSPORT", "SNILS"}


class PipelineError(RuntimeError):
    """An expected pipeline setup or inference failure."""


def _version_for(path: str) -> str:
    return Path(path).stem


class DocumentPipeline:
    """Loads both models once and returns one structured result per image.

    ``quality_model`` and ``doctype_model`` are injectable for unit tests. The
    quality model follows the Ultralytics classification API; the document
    model is a Keras softmax classifier whose output order is in config.yaml.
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
        self.model_load_error: str | None = None

        if self.quality_predictor is None and self.quality_model is None:
            if not self.quality_model_path.is_file():
                self.model_load_error = f"Quality model is missing: {self.quality_model_path}"
            else:
                try:
                    from ultralytics import YOLO
                    self.quality_model = YOLO(str(self.quality_model_path))
                except Exception as exc:
                    self.model_load_error = f"Could not load quality model: {exc}"

        if self.doctype_predictor is None and self.doctype_model is None:
            if not self.doctype_model_path.is_file():
                self.model_load_error = self.model_load_error or (
                    f"Document-type model is missing: {self.doctype_model_path}"
                )
            else:
                try:
                    from tensorflow import keras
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
            p_good, quality_confidence = self._predict_quality(image)
            result["quality"] = "good" if p_good >= self.threshold else "bad"
            result["quality_confidence"] = quality_confidence
            if p_good < self.threshold:
                result.update(status="rejected", reason="poor_quality")
                return self._finish(result, started)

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
        else:
            import numpy as np
            size = int(self.config.get("image_size", 224))
            resized = image.resize((size, size))
            batch = np.asarray(resized, dtype="float32")[None, ...]
            probs = self.doctype_model.predict(batch, verbose=0)[0].tolist()
            if len(probs) != len(self.doctype_labels):
                raise PipelineError("Document classifier output count does not match labels")
            index = max(range(len(probs)), key=probs.__getitem__)
            label, confidence = self.doctype_labels[index], probs[index]
        label = str(label).upper()
        if label not in DOCUMENT_CLASSES:
            raise PipelineError(f"Unsupported document class returned: {label}")
        return label, self._probability(confidence)

    @staticmethod
    def _probability(value: Any) -> float:
        value = float(value)
        if not 0.0 <= value <= 1.0:
            raise PipelineError("Model returned a value outside [0, 1]")
        return value

    @staticmethod
    def _finish(result: dict[str, Any], started: float) -> dict[str, Any]:
        result["latency_ms"] = round((time.perf_counter() - started) * 1000.0, 3)
        return result

