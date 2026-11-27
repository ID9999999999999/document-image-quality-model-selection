# Task 7 — Telegram document classifier

This folder contains the inference pipeline, Telegram interface, both trained checkpoints, tests, evaluation summaries, and deployment files.

## Pipeline

Telegram image → YOLOv8n quality gate → MobileNetV2 type classifier (INN / PASSPORT / SNILS) → JSON result. Low-quality images stop at the gate. Models load once at process startup.

## Run locally

Install CPU PyTorch first:

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu \
  torch==2.6.0+cpu torchvision==0.21.0+cpu
pip install -r requirements.txt
pytest -q
python benchmark_cpu.py
```

By default, `python bot.py` uses long polling. Set `BOT_MODE=webhook` to run behind an HTTPS web service. Webhook mode requires `TELEGRAM_WEBHOOK_SECRET`; Render supplies `RENDER_EXTERNAL_URL` and `PORT`. Keep `TELEGRAM_BOT_TOKEN` and the webhook secret in private environment settings. Never commit them or paste them in chat.

## Models

- `models/quality_best.pt`: Lab06 YOLOv8n-cls quality checkpoint.
- `models/document_type.keras`: trained three-class MobileNetV2 classifier.
- `models/labels.json`: output order: INN, PASSPORT, SNILS.

Training images are excluded from this repository.

## Verification

Eleven unit tests pass. On the available CPU environment, mean end-to-end latency was 54.75 ms across 20 images (500 ms limit). The document-type model scored 100% on 45 held-out images (15 per class); this small synthetic test does not establish real-world performance.

## Deployment

`render.yaml` describes a Free Web Service using Telegram webhooks. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_WEBHOOK_SECRET` as private environment variables before expecting the bot to respond. Render's Free Web Service has a 512 MB memory limit and can sleep when idle. This project loads both TensorFlow and PyTorch, so the free instance may run out of memory; successful startup and a real Telegram image test are required to confirm it works.

The bot is `@DocQualityGate2473986Bot`.

## Limits

The quality model was trained on synthetic document photos. The small type-classifier test set does not establish real-world accuracy. The pipeline classifies image quality and likely document type; it does not verify authenticity or identity. See `MODEL_CARD.md`.
