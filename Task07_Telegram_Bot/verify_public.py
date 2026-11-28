"""Run a representative public benchmark from an internet-connected machine."""
import argparse, json, statistics, time, urllib.request, urllib.error, uuid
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

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--samples",type=Path,required=True)
    p.add_argument("--url",default="https://docucheck-dbev.onrender.com/api/analyze")
    p.add_argument("--output",type=Path,default=Path("results/public_verification"))
    a=p.parse_args()
    paths=sorted(x for x in a.samples.rglob("*") if x.is_file() and x.suffix.lower() in {".jpg",".jpeg",".png",".webp",".bmp",".tif",".tiff"})
    if len(paths)!=20: raise SystemExit("Supply exactly 20 representative images (mix known good/bad).")
    post(a.url,paths[0].name,paths[0].read_bytes()) # wake and warm; excluded
    rows=[post(a.url,x.name,x.read_bytes()) for x in paths]
    assert all(r["response"]["status"]!="error" for r in rows), "valid image returned error"
    errors=[post(a.url,"corrupt.png",b"not an image"),post(a.url,"renamed.jpg",b"plain text"),post(a.url,"notes.txt",b"plain text")]
    assert all(r["response"]["status"]=="error" for r in errors)
    lat=[r["response"]["latency_ms"] for r in rows]
    counts={s:sum(r["response"]["status"]==s for r in rows+errors) for s in ("accepted","rejected","error")}
    report={"n_valid":20,"n_invalid":3,"mean_latency_ms":statistics.mean(lat),"median_latency_ms":statistics.median(lat),"max_latency_ms":max(lat),"mean_http_ms":statistics.mean(r["http_elapsed_ms"] for r in rows),"statuses":counts,"passed_latency":statistics.mean(lat)<500,"both_paths_observed":counts["accepted"]>0 and counts["rejected"]>0}
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"predictions.json").write_text(json.dumps([r["response"] for r in rows+errors],indent=2))
    (a.output/"cpu_latency.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if not report["passed_latency"] or not report["both_paths_observed"]: raise SystemExit(1)

if __name__=="__main__": main()
