# DocuCheck — Website

Public service: https://docucheck-dbev.onrender.com/

A two-stage document image classifier: YOLOv8n checks image quality, then MobileNetV2 classifies acceptable images as INN, PASSPORT or SNILS.

- [Submission checklist](SUBMISSION.md)
- [Model card](MODEL_CARD.md)
- [Retrospective](RETROSPECTIVE.md)
- [Delivery audit](DELIVERY_STATUS.md)

## Architecture

```mermaid
flowchart TD
    A[Image upload] --> B[Validation and RGB preprocessing]
    B --> C[YOLOv8n quality classifier]
    C --> D{P good greater than 0.90}
    D -->|No| E[Rejected JSON]
    D -->|Yes| F[MobileNetV2 document classifier]
    F --> G[Accepted JSON]
    B -->|Invalid image| H[Error JSON]
```

The two checkpoints are converted to FP32 OpenVINO IR during the Docker build. The runtime compiles and warms both models at startup. The website uses a synchronous JSON endpoint. Original weights and training code are retained.

## Run locally

From the repository root:

```bash
cd application
docker build -t docucheck .
docker run --rm -p 10000:10000 -e PORT=10000 docucheck
```

Open http://localhost:10000. No secrets are required by the website. The existing public deployment uses the original pinned source layout; see the [published release](https://github.com/ID9999999999999/document-image-quality-model-selection/releases/tag/final). This presentation branch has not been redeployed.

## Final evidence

| Measurement | Observed |
|---|---:|
| Build tests | 26 passed, 1 warning |
| Mixed synthetic regression decisions | 20/20 |
| Accepted document types | 10/10 |
| Invalid-file structured errors | 3/3 |
| Mean server pipeline latency | 80.81 ms |
| Required latency limit | 500 ms |

[Raw evaluation](results/final_mixed_verification/evaluation.json) · [Batch JSON](predictions.json) · [30-second website recording](demo_final.mp4)

The deployment sample is a regression check, not an independent accuracy test: cross-checking the actual Lab06 split gives 14 training, 2 validation and 4 test images. The 30-image multiclass sample likewise contains 23 training, 2 validation and 5 test images. Document-type training membership is unverified. Historical results remain in results/ and the original release. See [research](../research/) for the independent source-disjoint synthetic quality benchmark. Predictions do not authenticate documents. Use authorized non-sensitive samples; the free host may sleep when idle.
