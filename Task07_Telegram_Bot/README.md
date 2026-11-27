# Task 7 — Telegram document classifier

This folder contains the inference pipeline, Telegram polling interface, tests, evaluation summaries, and deployment instructions for Task 7. The full submission ZIP, including the trained `.pt` and `.keras` checkpoints, is stored in the user's Drive folder `Lab07_Telegram_Bot_Submission`.

## Pipeline

Telegram image → YOLOv8n quality gate → MobileNetV2 type classifier (INN / PASSPORT / SNILS) → JSON result. Low-quality images stop at the gate. Models load once at process startup.

## Run

Install CPU PyTorch first:

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu \
  torch==2.6.0+cpu torchvision==0.21.0+cpu
pip install -r requirements.txt
pytest -q
python benchmark_cpu.py
```

Download the model files from the submission ZIP into `models/`, then set `TELEGRAM_BOT_TOKEN` as a secret environment variable and run `python bot.py`. Run one polling process only.

## Verification

Eleven unit tests pass. On the available CPU environment, mean end-to-end latency was 54.75 ms across 20 images (500 ms limit). The document-type model scored 100% on 45 held-out images (15 per class); this small synthetic test does not establish real-world performance.

## Live status

The code and reproducible artifacts are prepared. A public Telegram username and live demo still require creating a BotFather bot and setting its token in the hosting provider. The token is not stored in this repository.
