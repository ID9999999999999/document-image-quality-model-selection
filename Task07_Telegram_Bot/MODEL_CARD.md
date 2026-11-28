# Model card: quality gate and document type

## Intended use

The pipeline accepts a document image, predicts whether its quality is
acceptable, and predicts INN, PASSPORT, or SNILS only after the quality gate
passes. It is a course demonstration, not a verified identity or document
authentication system.

## Models

| Stage | Model | Input | Decision |
|---|---|---|---|
| Quality | Lab06 YOLOv8n-cls | RGB image, resized by Ultralytics | `good` when P(good) > 0.90 under the final Bonus 5B policy |
| Document type | MobileNetV2 transfer-learning classifier | RGB, 224 × 224 | Highest softmax score among INN, PASSPORT, and SNILS |

The public Docker deployment exports both original checkpoints to FP32 OpenVINO IR and compiles/warm-ups both once at process startup. The document classifier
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
hardware may differ. This is a historical benchmark, not a measurement of the optimized Render service.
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

## Optimized public deployment — observed 28 November 2026 UTC

URL: https://docucheck-dbev.onrender.com/
Release: cbea469768be8df462fc609ce300400d27a5d3fe

| Measurement | Observed value |
|---|---:|
| Export parity, quality | 7/7 deterministic synthetic inputs |
| Export parity, document type | 7/7 deterministic synthetic inputs |
| Build pytest | 15 passed |
| Runtime smoke, build host | 7.515 ms |
| Live request A (accepted) | 262.655 ms |
| Live request B (accepted) | 38.796 ms |
| Live request B, process RSS | 168372 KiB |

Live timings are server pipeline time, not network or cold-start time. Two observations cannot establish the required 20-sample mean or a population latency distribution. The parity inputs are not a held-out accuracy dataset. No INT8 quantization was applied. Original checkpoint metrics are unchanged, and post-export held-out accuracy has not been independently measured.

The original release used 0.50 on P(good). The final release implements Bonus 5B's 0.10 on P(bad); see final R1.3 policy below.

## Batch smoke verification (release 87aec02)

Render build host: 20 generated fixtures, all rejected; mean 8.80605 ms, median 8.573 ms, max 10.658 ms. Two invalid files correctly returned error. See results/openvino_verification/. This measures the rejection path, not two-model accepted latency or accuracy. The separate forced two-stage diagnostic is explicitly not an end-to-end accepted prediction test.

## Public verification — 28 November 2026 UTC

On live release 6bce8ac, a user ran 20 INN images (10 labeled good, 10 labeled blurred/bad) and three invalid inputs. Mean pipeline latency 50.71515 ms, median 45.8535 ms, maximum 124.485 ms; mean HTTP time 939.0189 ms. Accepted path mean 80.1681 ms; rejected path mean 21.2622 ms. All 20 quality decisions and three invalid-file responses matched expected filename categories. Seven of ten accepted INN images were classified INN; three were predicted PASSPORT (003_v3, 006_v3, 008_v2). Thus apparent document-type accuracy is 70% on this small single-class batch, not 100%. Source independence and actual labels have not been independently verified. A local TensorFlow 2.21.0 comparison reproduced all 10 top labels and top confidences to 0.01 percentage point, including all three apparent errors. See results/public_verification/keras_parity.json. This establishes top-output parity on this batch, not full numerical equivalence or general accuracy. The 500 ms latency criterion passes; do not generalize accuracy to other classes. Raw outputs and metrics: `results/public_verification/`. Latest build: 16 pytest passed; forced two-stage diagnostic mean 17.7746 ms on build host (not live end-to-end timing).

## Experimental orientation retry

Three uploaded synthetic INN examples were visibly sideways. Original Keras reported PASSPORT at 61.69%, 85.21%, and 61.24%; after manual right-angle rotation it reported INN at 98.72%, 98.61%, and 98.64%, respectively. The new OpenVINO runtime retains the first document-type prediction if confidence >= 0.90. Otherwise it evaluates 90°, 270°, and 180° rotations using the same model, and replaces the first prediction only if the best confidence is >= 0.90 and improves by >= 0.05. These heuristic thresholds are not calibrated and may introduce errors; high-confidence wrong predictions will not be retried. No actual orientation angle is inferred. The quality gate, weights, JSON contract and original model are unchanged. Extra inference occurs only after acceptance and low confidence. Disable doctype_orientation_retry in config.openvino.yaml to revert. Policy regression tests use reported scores, not image inference. A fresh public benchmark and independent evaluation across all three document types are required before claiming improved accuracy; previous public results refer to the original single-view release.

## Live rotation regression retest

Release 2545ddea passed 22 pytest tests and was live on 28 November 2026 UTC. On the same public INN sample set used to diagnose rotation, quality decisions remained 20/20, invalid files 3/3, and document type improved from 7/10 to 10/10. The three prior PASSPORT errors became INN. Mean pipeline latency 135.77935 ms (accepted mean 238.3555 ms; rejected mean 33.2032 ms), max 488.042 ms, mean HTTP 928.4242 ms. The 500 ms mean latency requirement passes. Raw regression evidence is in results/rotation_verification/. This is a targeted retest of development examples, not independent accuracy validation. Passport and SNILS were subsequently tested in the multiclass verification below. The two observed timing runs are not a controlled overhead comparison.

## Split provenance audit

The original public INN good-image batch was cross-checked against input_metadata/metadata.jsonl: nine files belong to the quality model's train split and one to its validation split; ten images represent only four source IDs. Therefore the 70% to 100% rotation result is strictly a regression check, not a held-out quality evaluation. Document-type train membership remains unverified. verify_multiclass.py selects 30 predeclared synthetic good-quality images from the quality test split (10 per class, 30 distinct source IDs), with known rotations. Run it against the original dataset directory or ZIP to test the live endpoint. This is a separate quality-test-split evaluation and does not establish independence from the document-type head's training unless its source manifest is recovered. The subsequent evaluation is recorded below.

## Live multiclass test-split verification

User-run live rotation-release test on 28 November 2026 UTC: 30/30 accepted and correctly classified, 10 each INN/PASSPORT/SNILS; macro-F1 1.0; mean pipeline latency 145.44026666666667 ms, maximum 400.498 ms, mean HTTP 1431.5885 ms. All 30 distinct source IDs, split labels and augmentations were cross-checked against input_metadata/metadata.jsonl. The sample includes 10 right-angle/180-degree rotations, nine small rotations and 11 unrotated examples. Raw per-image results and summary are archived in results/multiclass_verification/. This is a fixed synthetic subset of the quality model's test split, all good-quality inputs. Independence from document-type training is not established; no real-world accuracy claim. Mixed-quality 20-image benchmark remains separate (135.77935 ms mean). No additional model changes are warranted on this sample.

## Final R1.3 threshold policy

The instructor requires the Bonus 5B chosen threshold when completed. The validation-only selected threshold is 0.10 on P(bad), equivalent for a binary softmax to accepting only when P(good) > 0.90 (equality rejects; finite-precision probabilities may affect numerical boundaries). Both configs record chosen_threshold: 0.10, threshold_positive_class: bad and quality_threshold: 0.90. The pipeline checks consistency. Quality confidence now denotes the probability of the reported quality class rather than always the argmax score, because the cost-sensitive gate can reject images even when good is the argmax. No retraining or test-based tuning. The prior 0.50 results are historical; the subsequent live mixed-quality benchmark is documented below. The validation candidate is not a real-world calibrated threshold.

## Final live verification — Bonus 5B release

On 28 November 2026 UTC, deployed commit `cb840f4ba33fca183598f777990bf80bc464d2f5` passed 26 pytest tests (1 warning) and was verified live on Render. Final fixed mixed-quality test: 20/20 correct end-to-end decisions (10 accepted, 10 rejected), 10/10 accepted document types correct, 3/3 invalid-file structured errors, zero false accepts/rejects, 80.80605 ms mean pipeline latency, 54.6915 ms median, 399.147 ms maximum, 1124.0472 ms mean HTTP. All 20 source IDs and labels matched the original quality test manifest. Raw rows, invalid results, evaluation and provenance are in `results/final_mixed_verification/`. The post-threshold 30-image good-only rerun also reported 30/30 and 143.6229 ms mean in the user's console; its new raw JSON has not been supplied. Earlier 0.50-threshold data remain historical. Both tests are synthetic and overlap in sources; document-type training membership is unverified. No real-world generalization claim.
