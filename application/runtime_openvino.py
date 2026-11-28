"""Single-thread, persistent OpenVINO CPU inference. No training frameworks."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
import openvino as ov

CPU_CONFIG = {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": 1,
              "NUM_STREAMS": 1, "INFERENCE_PRECISION_HINT": "f32"}

def quality_input(image, spec):
    # Reproduce the exact deterministic transforms stored in the checkpoint.
    value = image.convert("RGB")
    for step in spec:
        kind = step["kind"]
        if kind == "Resize":
            w, h = value.size
            size = step["size"]
            if len(size) == 1:
                short, long = min(w, h), max(w, h)
                new_short, new_long = size[0], int(size[0] * long / short)
                limit = step.get("max_size")
                if limit is not None and new_long > limit:
                    new_short, new_long = int(limit * new_short / new_long), limit
                target = (new_short, new_long) if w <= h else (new_long, new_short)
            else:
                target = (size[1], size[0])
            value = value.resize(target, Image.Resampling[step["interpolation"]])
        elif kind == "CenterCrop":
            h, w = step["size"]
            iw, ih = value.size
            dw, dh = max(0, w-iw), max(0, h-ih)
            if dw or dh:
                value = ImageOps.expand(value, (dw//2, dh//2, (dw+1)//2, (dh+1)//2), fill=0)
            iw, ih = value.size
            left, top = int(round((iw-w)/2.0)), int(round((ih-h)/2.0))
            value = value.crop((left, top, left+w, top+h))
        elif kind == "ToTensor":
            value = (np.asarray(value, dtype=np.float32) / np.float32(255.0)).transpose(2,0,1)
        elif kind == "Normalize":
            value = (value - np.asarray(step["mean"], dtype=np.float32)[:,None,None]) / np.asarray(step["std"], dtype=np.float32)[:,None,None]
        else:
            raise ValueError(f"Unsupported preprocessing operation: {kind}")
    return np.ascontiguousarray(value[None], dtype=np.float32)

def doctype_input(image, size=224):
    return np.asarray(image.resize((size, size)), dtype=np.float32)[None]

class OpenVINOModels:
    def __init__(self, quality_path, doctype_path, labels, size=224, orientation_retry=False):
        self.core = ov.Core()
        self.quality = self.core.compile_model(str(quality_path), "CPU", CPU_CONFIG)
        self.doctype = self.core.compile_model(str(doctype_path), "CPU", CPU_CONFIG)
        self.quality_request = self.quality.create_infer_request()
        self.doctype_request = self.doctype.create_infer_request()
        self.names = json.loads(Path(quality_path).with_suffix(".labels.json").read_text())
        self.good = self.names.index("good")
        self.quality_spec = json.loads(Path(quality_path).with_suffix(".preprocess.json").read_text())
        self.labels = labels
        self.size = size
        self.orientation_retry = bool(orientation_retry)
        # Warm both models before accepting requests.
        self.predict_quality(Image.new("RGB", (size, size)))
        self.predict_doctype(Image.new("RGB", (size, size)))

    def predict_quality(self, image):
        p = self.quality_request.infer({0: quality_input(image, self.quality_spec)})[self.quality.output(0)].reshape(-1)
        if p.size != len(self.names) or not np.isfinite(p).all():
            raise ValueError("Invalid quality output")
        return float(p[self.good]), float(p.max())

    def _doctype_once(self, image):
        p = self.doctype_request.infer({0: doctype_input(image, self.size)})[self.doctype.output(0)].reshape(-1)
        if p.size != len(self.labels) or not np.isfinite(p).all():
            raise ValueError("Invalid document output")
        index = int(p.argmax())
        return self.labels[index], float(p[index])

    def predict_doctype(self, image):
        if not self.orientation_retry:
            return self._doctype_once(image)
        return classify_with_orientation_retry(image, self._doctype_once)


def classify_with_orientation_retry(image, predict):
    """Confidence-gated rotation search, not a calibrated orientation estimator.

    Preserve high-confidence original predictions. For uncertain predictions
    evaluate all other right-angle rotations and require a substantial gain
    before changing the output. The same model and labels are used throughout.
    """
    original = predict(image)
    if original[1] >= 0.90:
        return original
    best = original
    for rotation in (Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_270,
                     Image.Transpose.ROTATE_180):
        candidate = predict(image.transpose(rotation))
        if candidate[1] > best[1]:
            best = candidate
    if best[1] >= 0.90 and best[1] - original[1] >= 0.05:
        return best
    return original
