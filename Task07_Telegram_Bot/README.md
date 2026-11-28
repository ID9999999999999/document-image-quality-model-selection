# DocuCheck — Task 7 document classifier

DocuCheck provides a responsive website and a Telegram bot for the same image-analysis pipeline. Each image goes through the quality gate first; the document-type classifier runs only when the image passes the configured quality threshold.

## Website

The website lets a user choose or drop one image, preview it, and receive a quality decision, estimated document type, confidence scores, and processing time. It supports INN, Passport, and SNILS images.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python webapp.py
```

Open `http://127.0.0.1:10000`. Uploaded bytes are analyzed in memory and are not written to a permanent upload directory. The result is an estimate; it does not verify document authenticity or identity.

## Pipeline and models

- `pipeline.py`: model loading, image validation, quality gate, and structured JSON results.
- `webapp.py`: Flask website routes and image-analysis API.
- `templates/index.html` and `static/`: responsive upload, preview, loading, error, and result states.
- `bot.py`: optional Telegram `/start`, upload, and response handlers.
- `models/quality_best.pt`: Lab06 YOLOv8n-cls quality checkpoint.
- `models/document_type.keras`: three-class MobileNetV2 document classifier.
- `config.yaml`: model paths, labels, threshold, upload size, and model versions.

The quality gate runs first. It prevents document-type prediction when the photo is below the threshold. Both models load once on the first analysis request.

The document-type classifier was initialized from the saved Lab06 MobileNetV2 checkpoint and fine-tuned for INN, Passport, and SNILS. Its class order is `INN`, `PASSPORT`, `SNILS`.

## Optional Telegram bot

Set `TELEGRAM_BOT_TOKEN` as an environment secret, then run `python bot.py`. The default `BOT_MODE=polling` starts one polling process. `BOT_MODE=webhook` requires `TELEGRAM_WEBHOOK_SECRET` and a public HTTPS host. Never commit or paste these secrets into GitHub or chat.

## Verification and limits

Run `pytest -q` to execute the unit tests and `python benchmark_cpu.py` to run the CPU timing check. The document-type model scored 100% on 45 held-out images (15 per class); this small synthetic test does not establish real-world performance. The quality checkpoint was also trained on synthetic document photos. See `MODEL_CARD.md` for details.

## Deployment

The Docker image starts the DocuCheck website, with `/health` for host checks and `/api/analyze` for image uploads. The Render Free Web Service configuration has 512 MB RAM and may sleep when idle. Because the pipeline loads TensorFlow and PyTorch models, the free instance may run out of memory; successful deployment and a real image test are required to confirm it works. Include both model checkpoints and exclude training images.

## Optimized Render deployment

The Docker build converts the original two checkpoints to OpenVINO FP32 IR, checks preprocessing and output parity on deterministic synthetic inputs, and runs the existing tests. The final image contains only the OpenVINO runtime and the two exported models. A single CPU thread and stream, startup warm-up and synchronous website responses remove framework imports and polling from the request path. Synthetic parity is not held-out accuracy validation; INT8 requires independent representative calibration and validation data. No target-host speedup is claimed until measured.
