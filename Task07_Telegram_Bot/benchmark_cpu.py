"""Measure end-to-end CPU latency for 20 real test images."""

from __future__ import annotations

import json
import os
import statistics
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

from pipeline import DocumentPipeline


def main() -> None:
    root = Path(__file__).resolve().parent
    config = root / "config.yaml"
    test_root = root / "data" / "document_types" / "test"
    images = sorted(
        path for path in test_root.rglob("*")
        if path.is_file() and path.suffix.lower() in {
            ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"
        }
    )[:20]
    if len(images) < 20:
        raise SystemExit(f"Need at least 20 test images; found {len(images)}")

    pipeline = DocumentPipeline(config)
    if pipeline.model_load_error:
        raise SystemExit(pipeline.model_load_error)
    # Warm up both model runtimes so the reported average excludes first-call setup.
    for path in images[:3]:
        pipeline.run(path)
    results = [pipeline.run(path) for path in images]
    latencies = [result["latency_ms"] for result in results]
    report = {
        "device": "CPU",
        "n": len(results),
        "mean_latency_ms": statistics.mean(latencies),
        "median_latency_ms": statistics.median(latencies),
        "max_latency_ms": max(latencies),
        "budget_ms": 500,
        "passed": statistics.mean(latencies) < 500,
        "statuses": {status: sum(r["status"] == status for r in results)
                     for status in ("accepted", "rejected", "error")},
    }
    output = root / "results" / "cpu_latency.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["passed"]:
        raise SystemExit("Mean CPU latency exceeds the 500 ms requirement")


if __name__ == "__main__":
    main()
