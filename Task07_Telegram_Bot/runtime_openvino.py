"""Single-thread, persistent OpenVINO CPU inference. No training frameworks."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import openvino as ov

CPU_CONFIG = {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": 1,
              "NUM_STREAMS": 1, "INFERENCE_PRECISION_HINT": "f32"}

def quality_input(image, size=224):
    # Equivalent to torchvision Resize(short edge), CenterCrop, ToTensor.
    w, h = image.size
    if w <= h:
        target = (size, int(size * h / w))
    else:
        target = (int(size * w / h), size)
    resized = image.resize(target, Image.Resampling.BILINEAR)
    left = int(round((target[0] - size) / 2.0))
    top = int(round((target[1] - size) / 2.0))
    arr = np.asarray(resized.crop((left, top, left + size, top + size)), dtype=np.float32)
    return np.ascontiguousarray((arr / np.float32(255.0)).transpose(2, 0, 1)[None])

def doctype_input(image, size=224):
    return np.asarray(image.resize((size, size)), dtype=np.float32)[None]

class OpenVINOModels:
    def __init__(self, quality_path, doctype_path, labels, size=224):
        self.core = ov.Core()
        self.quality = self.core.compile_model(str(quality_path), "CPU", CPU_CONFIG)
        self.doctype = self.core.compile_model(str(doctype_path), "CPU", CPU_CONFIG)
        self.quality_request = self.quality.create_infer_request()
        self.doctype_request = self.doctype.create_infer_request()
        self.names = json.loads(Path(quality_path).with_suffix(".labels.json").read_text())
        self.good = self.names.index("good")
        self.labels = labels
        self.size = size
        # Warm both models before accepting requests.
        self.predict_quality(Image.new("RGB", (size, size)))
        self.predict_doctype(Image.new("RGB", (size, size)))

    def predict_quality(self, image):
        p = self.quality_request.infer({0: quality_input(image, self.size)})[self.quality.output(0)].reshape(-1)
        if p.size != len(self.names) or not np.isfinite(p).all():
            raise ValueError("Invalid quality output")
        return float(p[self.good]), float(p.max())

    def predict_doctype(self, image):
        p = self.doctype_request.infer({0: doctype_input(image, self.size)})[self.doctype.output(0)].reshape(-1)
        if p.size != len(self.labels) or not np.isfinite(p).all():
            raise ValueError("Invalid document output")
        index = int(p.argmax())
        return self.labels[index], float(p[index])
