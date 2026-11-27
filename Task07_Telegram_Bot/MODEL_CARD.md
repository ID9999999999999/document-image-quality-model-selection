# Model card: quality gate and document type

## Intended use

The pipeline accepts a document image, predicts whether its quality is
acceptable, and predicts INN, PASSPORT, or SNILS only after the quality gate
passes. It is a course demonstration, not a verified identity or document
authentication system.

## Models

| Stage | Model | Input | Decision |
|---|---|---|---|
| Quality | Lab06 YOLOv8n-cls | RGB image, resized by Ultralytics | `good` when its good-class probability is at least the configured threshold (0.50) |
| Document type | MobileNetV2 transfer-learning classifier | RGB, 224 × 224 | Highest softmax score among INN, PASSPORT, and SNILS |

Both checkpoints are loaded once at process startup. The document classifier
reuses the MobileNetV2 base and dense projection from the Lab06 quality
checkpoint, then replaces the binary output with a three-class softmax head.

## Evaluation

The Lab06 YOLOv8n quality model was evaluated on 270 images: accuracy 98.89%,
`bad` precision 100%, `bad` recall 97.78%, and macro-F1 98.89%. Its confusion
matrix (true rows, predicted columns; `good`, `bad`) was `[[135, 0], [3, 132]]`.

The document-type classifier was evaluated on 45 held-out images from a
source-separated split (15 per class). Accuracy and macro-F1 were 100%; all 45
were classified correctly. The test set is small, so these scores should not
be read as an estimate of deployment performance. Detailed class metrics and
predictions are in `results/doctype_test_metrics.json` and
`results/predictions.json`.

On the available CPU environment, warmed end-to-end pipeline latency averaged
54.75 ms over 20 test images (median 54.79 ms, maximum 63.73 ms). This includes
image opening, the YOLO quality prediction and MobileNetV2 prediction. The
test environment was Python 3.12 with CPU-only PyTorch 2.6.0; actual hosting
hardware may differ. Re-run `python benchmark_cpu.py` on the deployment host.
The assignment limit is 500 ms mean over 20 samples.

## Data and limitations

The quality model was trained on synthetic document photos. The document
classifier uses the three labeled source folders supplied for the exercise.
The assignment brief cites a 2.8–5.8% synthetic-to-real performance gap; this
project has no real-world evaluation set, so that gap has not been measured
for these checkpoints.

Blur, glare, rotation, occlusion, camera differences, unseen document layouts,
and class imbalance can change results. Confidence values are model scores,
not calibrated probabilities. A passing quality score does not verify that a
document is authentic, current, or belongs to the person who submitted it.

## Model files

- `models/quality_best.pt`: Lab06 YOLOv8n-cls quality checkpoint.
- `models/document_type.keras`: trained three-class model.
- `models/labels.json`: classifier output order.

The package contains no Telegram token and no personal document images.
