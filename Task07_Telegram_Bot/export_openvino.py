"""Build-time export and numerical parity checks; no retraining."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
import openvino as ov
from runtime_openvino import CPU_CONFIG, quality_input, doctype_input

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
OUT = ROOT / "optimized"
OUT.mkdir(exist_ok=True)

def samples():
    rng = np.random.default_rng(2473986)
    yield Image.new("RGB", (224, 224), "white")
    yield Image.new("RGB", (224, 224), "black")
    for h, w in [(224,224), (181,320), (321,180), (197,199), (400,600)]:
        yield Image.fromarray(rng.integers(0, 256, (h,w,3), dtype=np.uint8))

def validate(model_path, inputs, references, gate_index=None):
    compiled = ov.Core().compile_model(str(model_path), "CPU", CPU_CONFIG)
    for x, expected in zip(inputs, references):
        actual = np.asarray(compiled([x])[compiled.output(0)]).reshape(-1)
        np.testing.assert_allclose(actual, expected, rtol=2e-4, atol=2e-5)
        assert actual.argmax() == expected.argmax()
        if gate_index is not None:
            assert (actual[gate_index] >= 0.5) == (expected[gate_index] >= 0.5)
    print(f"EXPORT_PARITY_OK {model_path.name} n={len(inputs)} synthetic inputs", flush=True)

def transform_spec(transforms):
    from torchvision import transforms as T
    def dims(size):
        return [int(size)] if isinstance(size, int) else [int(v) for v in size]
    spec = []
    for t in transforms.transforms:
        if isinstance(t, T.Resize):
            interp = t.interpolation.name
            if interp == "NEAREST_EXACT":
                interp = "NEAREST"
            spec.append({"kind":"Resize", "size":dims(t.size),
                         "interpolation":interp, "max_size":t.max_size})
        elif isinstance(t, T.CenterCrop):
            size = dims(t.size)
            spec.append({"kind":"CenterCrop", "size":size*2 if len(size)==1 else size})
        elif isinstance(t, T.ToTensor):
            spec.append({"kind":"ToTensor"})
        elif isinstance(t, T.Normalize):
            spec.append({"kind":"Normalize", "mean":[float(v) for v in t.mean],
                         "std":[float(v) for v in t.std]})
        else:
            raise ValueError(f"Unsupported checkpoint transform: {t!r}")
    return spec

def quality():
    from ultralytics import YOLO
    model = YOLO(str(MODELS / "quality_best.pt"))
    inputs, refs = [], []
    names = [str(model.names[i]).lower() for i in range(len(model.names))]
    assert set(names) == {"good", "bad"}
    model.predict(Image.new("RGB", (224,224)), verbose=False, device="cpu")[0]
    spec = transform_spec(model.predictor.transforms)
    print("CHECKPOINT_PREPROCESS", json.dumps(spec), flush=True)
    (OUT / "quality.preprocess.json").write_text(json.dumps(spec))
    for im in samples():
        result = model.predict(im, verbose=False, device="cpu")[0]
        x = quality_input(im, spec)
        reference_x = model.predictor.preprocess([np.ascontiguousarray(np.asarray(im)[:,:,::-1])]).cpu().numpy()
        np.testing.assert_allclose(x, reference_x, atol=1e-6, rtol=0)
        inputs.append(x)
        refs.append(result.probs.data.cpu().numpy().copy())
    exported = Path(model.export(format="openvino", imgsz=224, batch=1, dynamic=False,
                                 half=False, device="cpu"))
    xml = next(exported.glob("*.xml"))
    shutil.copyfile(xml, OUT / "quality.xml")
    shutil.copyfile(xml.with_suffix(".bin"), OUT / "quality.bin")
    (OUT / "quality.labels.json").write_text(json.dumps(names))
    validate(OUT / "quality.xml", inputs, refs, names.index("good"))

def doctype():
    import tensorflow as tf
    model = tf.keras.models.load_model(MODELS / "document_type.keras", compile=False)
    inputs = [doctype_input(im) for im in samples()]
    refs = [np.asarray(model(x, training=False)).reshape(-1) for x in inputs]
    @tf.function(input_signature=[tf.TensorSpec([1,224,224,3], tf.float32)])
    def serving(x):
        return {"probabilities": model(x, training=False)}
    # Freeze resource variables into Const nodes before OpenVINO conversion.
    from tensorflow.python.framework.convert_to_constants import convert_variables_to_constants_v2
    frozen = convert_variables_to_constants_v2(serving.get_concrete_function())
    with tempfile.TemporaryDirectory() as tmp:
        graph_path = Path(tmp) / "doctype.pb"
        graph_path.write_bytes(frozen.graph.as_graph_def(add_shapes=True).SerializeToString())
        converted = ov.convert_model(str(graph_path),
                                     input=[frozen.inputs[0].name],
                                     output=[frozen.outputs[0].name])
        ov.save_model(converted, OUT / "doctype.xml", compress_to_fp16=False)
    validate(OUT / "doctype.xml", inputs, refs)

if __name__ == "__main__":
    {"quality": quality, "doctype": doctype}[sys.argv[1]]()
