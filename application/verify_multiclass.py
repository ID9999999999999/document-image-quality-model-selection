"""Run a fixed 30-image multiclass regression on the original synthetic quality Test Split."""
import argparse, json, statistics, time, urllib.request, urllib.error, uuid, zipfile, hashlib
from pathlib import Path

REQUIRED = {"file","status","quality","quality_confidence","document_type","document_type_confidence","reason","model_versions","latency_ms","timestamp"}

def post(url, name, data):
    boundary = uuid.uuid4().hex
    name = name.replace('"','_').replace('\r','_').replace('\n','_')
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + f'\r\n--{boundary}--\r\n'.encode())
    req = urllib.request.Request(url, data=body, headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})
    start=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=120) as r: result=json.load(r)
    except urllib.error.HTTPError as e: result=json.load(e)
    elapsed=(time.perf_counter()-start)*1000
    assert REQUIRED <= result.keys(), result
    assert result["status"] in {"accepted","rejected","error"}, result
    if result["status"]=="accepted":
        assert result["document_type"] in {"INN","PASSPORT","SNILS"}
    elif result["status"]=="rejected":
        assert result["document_type"] is None
    return {"response":result,"http_elapsed_ms":elapsed}


SAMPLES = [
  {
    "file": "good_inn_034_v1.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00032",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_inn_044_v2.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00001",
    "augmentation": "slight_rotation_-4.2",
    "quality_split": "test"
  },
  {
    "file": "good_inn_048_v3.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00024",
    "augmentation": "slight_rotation_7.4",
    "quality_split": "test"
  },
  {
    "file": "good_inn_064_v1.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00050",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_inn_077_v2.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00055",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_inn_087_v3.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00062",
    "augmentation": "slight_rotation_6.1",
    "quality_split": "test"
  },
  {
    "file": "good_inn_100_v1.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00099",
    "augmentation": "slight_rotation_6.0",
    "quality_split": "test"
  },
  {
    "file": "good_inn_122_v2.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00082",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_inn_126_v3.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00015",
    "augmentation": "rotate_270",
    "quality_split": "test"
  },
  {
    "file": "good_inn_133_v1.jpg",
    "expected": "INN",
    "source_id": "preprocessed_inn_inn_00005",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_passport_007_v1.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00059",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_023_v2.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00077",
    "augmentation": "slight_rotation_4.0",
    "quality_split": "test"
  },
  {
    "file": "good_passport_060_v3.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00076",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_passport_103_v1.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00020",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_passport_125_v2.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00061",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_129_v3.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00048",
    "augmentation": "slight_rotation_5.5",
    "quality_split": "test"
  },
  {
    "file": "good_passport_130_v1.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00070",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_134_v2.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00004",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_141_v3.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00035",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_passport_142_v1.jpg",
    "expected": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00054",
    "augmentation": "slight_rotation_7.6",
    "quality_split": "test"
  },
  {
    "file": "good_snils_007_v1.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00072",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_snils_011_v2.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00068",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_snils_024_v3.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00091",
    "augmentation": "slight_rotation_7.7",
    "quality_split": "test"
  },
  {
    "file": "good_snils_052_v1.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00045",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_snils_065_v2.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00097",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_snils_072_v3.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00009",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_snils_085_v1.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00089",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_snils_101_v2.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00002",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_snils_132_v3.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00022",
    "augmentation": "slight_rotation_-7.0",
    "quality_split": "test"
  },
  {
    "file": "good_snils_133_v1.jpg",
    "expected": "SNILS",
    "source_id": "preprocessed_snils_snils_00014",
    "augmentation": "none",
    "quality_split": "test"
  }
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.home()/"Desktop"/"Armarium"/"S05_2026-2027"/"5. Project Management"/"CLASSE-4")
    parser.add_argument("--output", type=Path, default=Path("results/multiclass_verification"))
    parser.add_argument("--url", default="https://docucheck-dbev.onrender.com/api/analyze")
    a = parser.parse_args()
    names = {r["file"] for r in SAMPLES}
    found = {}
    if a.root.is_file() and zipfile.is_zipfile(a.root):
        with zipfile.ZipFile(a.root) as z:
            for n in z.namelist():
                name = Path(n).name
                if name in names:
                    data = z.read(n)
                    if name in found and found[name] != data:
                        raise SystemExit(f"Conflicting duplicate: {name}")
                    found[name] = data
    elif a.root.is_dir():
        for p in a.root.rglob("good_*.jpg"):
            if p.name in names and p.is_file():
                data = p.read_bytes()
                if p.name in found and found[p.name] != data:
                    raise SystemExit(f"Conflicting duplicate: {p.name}")
                found[p.name] = data
    missing = sorted(names - found.keys())
    if missing:
        print("Dataset root:", a.root)
        print("Missing:", *missing, sep="\n")
        raise SystemExit("Supply original extracted dataset folder or demo_quality_dataset.zip using --root. Nothing uploaded.")
    post(a.url, SAMPLES[0]["file"], found[SAMPLES[0]["file"]])
    rows = []
    for r in SAMPLES:
        x = post(a.url, r["file"], found[r["file"]])
        response = x["response"]
        row = dict(r, sha256=hashlib.sha256(found[r["file"]]).hexdigest(), response=response,
                   http_elapsed_ms=x["http_elapsed_ms"],
                   correct=response["status"]=="accepted" and response["document_type"]==r["expected"])
        rows.append(row)
        print(r["file"], r["expected"], response["status"], response["document_type"], flush=True)
    by_class = {}
    for cls in ("INN", "PASSPORT", "SNILS"):
        rr = [r for r in rows if r["expected"]==cls]
        accepted = [r for r in rr if r["response"]["status"]=="accepted"]
        correct = sum(r["correct"] for r in rr)
        by_class[cls] = {"n":len(rr), "accepted":len(accepted), "correct":correct,
                         "end_to_end_accuracy":correct/len(rr),
                         "conditional_type_accuracy":correct/len(accepted) if accepted else None}
    report = {"n":len(rows), "per_class":by_class,
              "end_to_end_accuracy":sum(r["correct"] for r in rows)/len(rows),
              "mean_latency_ms":statistics.mean(r["response"]["latency_ms"] for r in rows),
              "mean_http_ms":statistics.mean(r["http_elapsed_ms"] for r in rows),
              "quality_split":"test", "distinct_source_ids":len({r["source_id"] for r in rows}),
              "limitations":"Synthetic quality test split; original document-type training membership not verified. All inputs labeled good; not a replacement for mixed-quality latency benchmark."}
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output/"predictions.json").write_text(json.dumps(rows,indent=2))
    (a.output/"evaluation.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
