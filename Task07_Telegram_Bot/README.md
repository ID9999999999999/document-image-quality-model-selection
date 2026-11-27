# Task 7 — Telegram document classifier

This folder contains the complete inference pipeline, Telegram polling interface, both trained checkpoints, tests, evaluation summaries, and deployment files.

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

Set `TELEGRAM_BOT_TOKEN` as a secret environment variable, then run `python bot.py`. Run one polling process only. The token is intentionally not stored in this repository.

## Models

- `models/quality_best.pt`: Lab06 YOLOv8n-cls quality checkpoint.
- `models/document_type.keras`: trained three-class MobileNetV2 classifier.
- `models/labels.json`: output order: INN, PASSPORT, SNILS.

Training images are excluded from this repository.

## Verification

Eleven unit tests pass. On the available CPU environment, mean end-to-end latency was 54.75 ms across 20 images (500 ms limit). The document-type model scored 100% on 45 held-out images (15 per class); this small synthetic test does not establish real-world performance.

## Deployment

`render.yaml` describes one Docker background worker in Singapore on Render's Standard plan, sized for both CPU model runtimes. Render requires the secret `TELEGRAM_BOT_TOKEN` to be set privately before the bot can poll Telegram. Do not paste the token into GitHub or chat. The bot is `@DocQualityGate2473986Bot`.

## Limits

The quality model was trained on synthetic document photos. The small type-classifier test set does not establish real-world accuracy. The pipeline classifies image quality and likely document type; it does not verify authenticity or identity. See `MODEL_CARD.md`.
