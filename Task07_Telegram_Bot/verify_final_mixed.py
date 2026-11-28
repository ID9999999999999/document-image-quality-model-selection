"""Fixed mixed-quality public verification for final Bonus 5B release."""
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
    "expected_quality": "good",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00032",
    "defect": "none",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_inn_043_v1.jpg",
    "expected_quality": "good",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00001",
    "defect": "none",
    "augmentation": "rotate_270",
    "quality_split": "test"
  },
  {
    "file": "good_inn_046_v1.jpg",
    "expected_quality": "good",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00024",
    "defect": "none",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_inn_064_v1.jpg",
    "expected_quality": "good",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00050",
    "defect": "none",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_007_v1.jpg",
    "expected_quality": "good",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00059",
    "defect": "none",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "good_passport_022_v1.jpg",
    "expected_quality": "good",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00077",
    "defect": "none",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_passport_058_v1.jpg",
    "expected_quality": "good",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00076",
    "defect": "none",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_snils_007_v1.jpg",
    "expected_quality": "good",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00072",
    "defect": "none",
    "augmentation": "rotate_90",
    "quality_split": "test"
  },
  {
    "file": "good_snils_010_v1.jpg",
    "expected_quality": "good",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00068",
    "defect": "none",
    "augmentation": "upside_down",
    "quality_split": "test"
  },
  {
    "file": "good_snils_022_v1.jpg",
    "expected_quality": "good",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00091",
    "defect": "none",
    "augmentation": "rotate_270",
    "quality_split": "test"
  },
  {
    "file": "bad_inn_blur_166_v1.jpg",
    "expected_quality": "bad",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00069",
    "defect": "blur",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_passport_glare_162_v3.jpg",
    "expected_quality": "bad",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00010",
    "defect": "glare",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_snils_exposure_155_v2.jpg",
    "expected_quality": "bad",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00034",
    "defect": "exposure",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_inn_occlusion_144_v3.jpg",
    "expected_quality": "bad",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00048",
    "defect": "occlusion",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_passport_skew_198_v3.jpg",
    "expected_quality": "bad",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00029",
    "defect": "skew",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_snils_blur_166_v1.jpg",
    "expected_quality": "bad",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00085",
    "defect": "blur",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_inn_glare_197_v2.jpg",
    "expected_quality": "bad",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00070",
    "defect": "glare",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_passport_exposure_175_v1.jpg",
    "expected_quality": "bad",
    "expected_type": "PASSPORT",
    "source_id": "preprocessed_passport_passport_00100",
    "defect": "exposure",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_snils_occlusion_159_v3.jpg",
    "expected_quality": "bad",
    "expected_type": "SNILS",
    "source_id": "preprocessed_snils_snils_00025",
    "defect": "occlusion",
    "augmentation": "none",
    "quality_split": "test"
  },
  {
    "file": "bad_inn_skew_233_v2.jpg",
    "expected_quality": "bad",
    "expected_type": "INN",
    "source_id": "preprocessed_inn_inn_00068",
    "defect": "skew",
    "augmentation": "none",
    "quality_split": "test"
  }
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=Path("results/final_mixed_verification"))
    parser.add_argument("--url", default="https://docucheck-dbev.onrender.com/api/analyze")
    a = parser.parse_args()
    names = {r["file"] for r in SAMPLES}
    found = {}
    def store(name, data):
        if name in found and found[name] != data:
            raise SystemExit("Conflicting duplicate: "+name)
        found[name] = data
    if a.root.is_file() and zipfile.is_zipfile(a.root):
        with zipfile.ZipFile(a.root) as z:
            for n in z.namelist():
                if Path(n).name in names:
                    store(Path(n).name, z.read(n))
    elif a.root.is_dir():
        for p in a.root.rglob("*.jpg"):
            if p.name in names and p.is_file():
                store(p.name, p.read_bytes())
    missing = sorted(names - found.keys())
    if missing:
        print("Missing:", *missing, sep="\n")
        raise SystemExit("Missing dataset files; nothing uploaded.")
    # Warmup excluded from timed results; a disconnected warmup may be retried.
    for attempt in range(3):
        try:
            post(a.url, SAMPLES[0]["file"], found[SAMPLES[0]["file"]])
            break
        except (OSError, urllib.error.URLError):
            if attempt == 2:
                raise
            time.sleep(3)
    rows = []
    for r in SAMPLES:
        data = found[r["file"]]
        x = post(a.url, r["file"], data)
        s = x["response"]
        expected_status = "accepted" if r["expected_quality"] == "good" else "rejected"
        correct = s["status"] == expected_status and s["quality"] == r["expected_quality"]
        rows.append(dict(r, sha256=hashlib.sha256(data).hexdigest(),
                         response=s,http_elapsed_ms=x["http_elapsed_ms"],quality_correct=correct,
                         end_to_end_correct=correct and s["document_type"] == (r["expected_type"] if expected_status=="accepted" else None)))
        print(r["file"], expected_status, s["status"], s["document_type"], flush=True)
    invalid = [post(a.url,n,b"not an image") for n in ("corrupt.png","renamed.jpg","notes.txt")]
    lat = [r["response"]["latency_ms"] for r in rows]
    counts = {s:sum(r["response"]["status"]==s for r in rows+invalid) for s in ("accepted","rejected","error")}
    report = {"n_valid":20,"n_invalid":3,"distinct_source_ids":len({r["source_id"] for r in rows}),
              "quality_split":"test","quality_correct":sum(r["quality_correct"] for r in rows),
              "end_to_end_correct":sum(r["end_to_end_correct"] for r in rows),
              "false_accepts":sum(r["expected_quality"]=="bad" and r["response"]["status"]=="accepted" for r in rows),
              "false_rejects":sum(r["expected_quality"]=="good" and r["response"]["status"]=="rejected" for r in rows),
              "invalid_errors":sum(r["response"]["status"]=="error" for r in invalid),
              "mean_latency_ms":statistics.mean(lat),"median_latency_ms":statistics.median(lat),
              "max_latency_ms":max(lat),"mean_http_ms":statistics.mean(r["http_elapsed_ms"] for r in rows),
              "statuses":counts,"passed_latency":statistics.mean(lat)<500,
              "both_paths_observed":counts["accepted"]>0 and counts["rejected"]>0,
              "limitations":"Fixed synthetic quality test subset; document-type training membership not verified."}
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"predictions.json").write_text(json.dumps(rows,indent=2))
    (a.output/"invalid_predictions.json").write_text(json.dumps(invalid,indent=2))
    (a.output/"evaluation.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
