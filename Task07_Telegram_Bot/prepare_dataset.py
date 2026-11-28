"""Create a deterministic source-grouped 70/15/15 split from class folders."""

from __future__ import annotations

import argparse
import json
import random
import shutil
from pathlib import Path

CLASSES = ("inn", "passport", "snils")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True, help="Folder containing inn/passport/snils")
    parser.add_argument("--out", type=Path, default=Path("data/document_types"))
    parser.add_argument("--seed", type=int, default=2473986)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit(f"Output folder is not empty: {args.out}; choose a new --out path")

    rng = random.Random(args.seed)
    manifest = {"seed": args.seed, "splits": {}, "classes": {}}
    for class_name in CLASSES:
        paths = sorted(
            path for path in (args.raw / class_name).rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
        )
        if len(paths) < 10:
            raise SystemExit(f"Need at least 10 images for {class_name}; found {len(paths)}")

        # Use filename stems as source IDs so multiple encodings of one source
        # image cannot cross the split boundary.
        groups: dict[str, list[Path]] = {}
        for path in paths:
            groups.setdefault(path.stem, []).append(path)
        source_ids = sorted(groups)
        rng.shuffle(source_ids)
        n_train = int(len(source_ids) * 0.70)
        n_val = int(len(source_ids) * 0.15)
        assignments = {
            "train": source_ids[:n_train],
            "val": source_ids[n_train:n_train + n_val],
            "test": source_ids[n_train + n_val:],
        }
        manifest["classes"][class_name] = len(source_ids)
        for split_name, ids in assignments.items():
            destination = args.out / split_name / class_name
            destination.mkdir(parents=True, exist_ok=True)
            for source_id in ids:
                for source_file in groups[source_id]:
                    shutil.copy2(source_file, destination / source_file.name)
            manifest["splits"].setdefault(split_name, {})[class_name] = len(ids)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "split_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
