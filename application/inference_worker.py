"""One-shot inference process; imports only the selected model framework."""

from __future__ import annotations

import json
import sys


def main() -> int:
    if len(sys.argv) != 6:
        print(json.dumps({"error": "invalid worker arguments"}))
        return 2

    task, model_path, image_path, size_text, labels_json = sys.argv[1:]
    try:
        if task == "quality":
            from ultralytics import YOLO

            prediction = YOLO(model_path).predict(image_path, verbose=False)[0]
            if prediction.probs is None:
                raise ValueError("quality model returned no class probabilities")
            probabilities = prediction.probs.data.tolist()
            names = {int(index): str(name).lower() for index, name in prediction.names.items()}
            good_index = next((index for index, name in names.items() if name == "good"), None)
            bad_index = next((index for index, name in names.items() if name == "bad"), None)
            if good_index is None or bad_index is None or max(good_index, bad_index) >= len(probabilities):
                raise ValueError("quality model classes must include 'good' and 'bad'")
            result = {"p_good": float(probabilities[good_index]),
                      "confidence": float(max(probabilities))}
        elif task == "doctype":
            import numpy as np
            from PIL import Image
            from tensorflow import keras

            labels = [str(label).upper() for label in json.loads(labels_json)]
            with Image.open(image_path) as image:
                batch = np.asarray(image.convert("RGB").resize((int(size_text), int(size_text))),
                                   dtype="float32")[None, ...]
            model = keras.models.load_model(model_path, compile=False)
            probabilities = model.predict(batch, verbose=0)[0].tolist()
            if len(probabilities) != len(labels):
                raise ValueError("document classifier output count does not match labels")
            index = max(range(len(probabilities)), key=probabilities.__getitem__)
            result = {"label": labels[index], "confidence": float(probabilities[index])}
        else:
            raise ValueError("unknown inference task")
        print(json.dumps(result, allow_nan=False))
        return 0
    except Exception as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
