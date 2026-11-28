"""Batch verification using the real pipeline. Generated fixtures are smoke data, not accuracy data."""
import argparse
import json
import statistics
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from pipeline import DocumentPipeline, ALLOWED_EXTENSIONS

ROOT = Path(__file__).resolve().parent
REQUIRED = {"file", "status", "quality", "quality_confidence", "document_type",
            "document_type_confidence", "reason", "model_versions", "latency_ms", "timestamp"}

def fixtures(root):
    root.mkdir(exist_ok=True, parents=True)
    for i in range(20):
        w, h = 480 + 17 * i, 320 + 11 * (i % 5)
        image = Image.new("RGB", (w, h), (240, 240, 235))
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 20, w-20, h-20), outline=(25, 30, 40), width=3)
        draw.text((40, 35), "SYNTHETIC TEST DOCUMENT - NOT VALID", fill=(30, 30, 30))
        for j in range(7):
            draw.line((40, 75+24*j, w-50-(i+j)*4, 75+24*j), fill=(40+j*10, 40, 40), width=3)
        if i >= 10:
            image = image.filter(ImageFilter.GaussianBlur(radius=3+(i-10)*2))
        if i >= 15:
            image = Image.blend(image, Image.new("RGB", image.size, "white"), 0.65)
        image.save(root / f"synthetic_{i:02}.png")
    return sorted(root.glob("synthetic_*.png"))

def validate(result):
    assert REQUIRED <= result.keys(), result
    assert result["status"] in {"accepted","rejected","error"}
    if result["status"] == "accepted":
        assert result["quality"] == "good"
        assert result["document_type"] in {"INN","PASSPORT","SNILS"}
        assert 0 <= result["document_type_confidence"] <= 1
    elif result["status"] == "rejected":
        assert result["quality"] == "bad"
        assert result["document_type"] is None
        assert result["document_type_confidence"] is None
    assert result["latency_ms"] >= 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=ROOT/"config.openvino.yaml")
    parser.add_argument("--samples", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"results"/"openvino_verification")
    args = parser.parse_args()
    pipe = DocumentPipeline(args.config)
    if pipe.model_load_error:
        raise RuntimeError(pipe.model_load_error)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        if args.samples:
            images = sorted(p for p in args.samples.rglob("*") if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS)[:20]
        else:
            images = fixtures(scratch/"samples")
        if len(images) != 20:
            raise ValueError(f"Expected 20 images, got {len(images)}")
        for path in images[:3]:
            pipe.run(path)
        results = [pipe.run(path) for path in images]
        # Diagnostic only: force both stages on every fixture, independently of the gate.
        both = []
        for path in images:
            started = time.perf_counter()
            image = pipe._open_image(path)
            pipe._predict_quality(image)
            pipe._predict_doctype(image)
            both.append((time.perf_counter()-started)*1000)
        print('BOTH_MODELS_DIAGNOSTIC', json.dumps({'n':len(both),'mean_ms':statistics.mean(both),'median_ms':statistics.median(both),'max_ms':max(both),'scope':'forced two-stage compute, not actual gate decisions'}),flush=True)
        for r in results:
            validate(r)
            assert r["status"] != "error", r
        for name in ("corrupt.png", "renamed_text.jpg"):
            path = scratch/name
            path.write_bytes(b"not an image")
            result = pipe.run(path)
            validate(result)
            assert result["status"] == "error", result
            results.append(result)
    latencies = [r["latency_ms"] for r in results[:20]]
    report = {"sample_kind": "user-supplied" if args.samples else "generated synthetic smoke fixtures",
              "n_valid": 20, "n_invalid": 2, "mean_latency_ms": statistics.mean(latencies),
              "median_latency_ms": statistics.median(latencies), "max_latency_ms": max(latencies),
              "budget_ms": 500, "passed_latency": statistics.mean(latencies)<500,
              "statuses": {s:sum(r["status"]==s for r in results) for s in ("accepted","rejected","error")}}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/"predictions.json").write_text(json.dumps(results,indent=2))
    (args.output/"cpu_latency.json").write_text(json.dumps(report,indent=2))
    for row in results:
        print("BATCH_PREDICTION", json.dumps(row,separators=(",",":")), flush=True)
    print("BATCH_REPORT",json.dumps(report,separators=(",",":")),flush=True)
    if not report["passed_latency"]:
        raise SystemExit("Mean exceeds CPU latency budget")

if __name__ == "__main__":
    main()
