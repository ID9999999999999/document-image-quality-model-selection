# DocuCheck — Final Task

Public website: https://docucheck-dbev.onrender.com/

## Architecture

```mermaid
flowchart TD
    A[Image upload] --> B[Validation and RGB preprocessing]
    B --> C[YOLOv8n quality classifier]
    C --> D{Quality gate}
    D -->|Rejected| E[JSON: rejected]
    D -->|Accepted| F[MobileNetV2 document classifier]
    F --> G[JSON: accepted with document type]
    B -->|Invalid image| H[JSON: error]
```

The two original checkpoints are converted to FP32 OpenVINO IR at Docker build time. The runtime has neither PyTorch nor TensorFlow. Both CPU models are compiled and warmed once at process startup; the public website sends one synchronous analysis request. The original weights and training code are retained for reproducibility.

## Run locally (same optimized runtime)

From `Task07_Telegram_Bot`:

```bash
docker build -t docucheck .
docker run --rm -p 10000:10000 -e PORT=10000 docucheck
```

Open http://localhost:10000. To run the original checkpoints for comparison, install requirements.txt and run python webapp.py (this legacy development path loads models on first request).

## Redeploy

In Render choose a Docker web service, repository branch `task07-telegram-inference`, root directory `Task07_Telegram_Bot`, free plan and health check `/health`. The Dockerfile runs conversion parity, pytest and an actual runtime smoke test before publishing. The container copies config.openvino.yaml to config.yaml to support the existing Render environment override. No secrets are required by the website.

## Verification

- Original CPU benchmark: 20 samples, 54.7504 ms mean (different environment and runtime).
- Deployed OpenVINO release cbea469: 15 pytest tests passed; seven deterministic parity inputs per model; runtime smoke passed.
- Two observed live accepted requests: 262.655 and 38.796 ms of pipeline processing, not network time. A 20-image live benchmark is still required for the optimized host.
- `verify_release.py` runs the real optimized model pipeline on 20 generated synthetic fixtures plus two invalid-file cases, writes structured batch predictions and reports timing. For a meaningful held-out test, supply 20+ source-independent document photos using --samples. See MODEL_CARD.md and DELIVERY_STATUS.md.

The website is the selected public interface. Telegram is optional and is not required for submission. Results are model predictions, not authentication. Use synthetic or authorized non-sensitive samples. Free Render may sleep when idle.

## Configuration

The original reference threshold remains 0.50 on P(good). Bonus 5B's exploratory threshold 0.10 was measured on P(bad), equivalent to a P(good) threshold of approximately 0.90 with the appropriate boundary convention. It has not been adopted in deployment; confirm the instructor's requirement before changing the quality policy.

## Optional bot

The legacy polling interface reads TELEGRAM_BOT_TOKEN only from an environment variable. Do not commit credentials.

Batch evidence: `results/openvino_verification/predictions.json` contains 22 real pipeline outputs from the Render build (20 rejected, two error). Mean 8.80605 ms applies only to rejected fixtures. To verify the public service on independent representative samples, run `python verify_public.py --samples /path/to/samples`. The script sends these files to the public endpoint; use only authorized non-sensitive images.
