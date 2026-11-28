# DocuCheck — Final Task

Public website: https://docucheck-dbev.onrender.com/

## Submission

Start with [SUBMISSION.md](SUBMISSION.md) for the exact final-task deliverables. [predictions.json](predictions.json) contains the final 23 unwrapped API results. The latest release passed 26 tests; the live 20-image mean was 80.80605 ms. Earlier experiments below are historical.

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
- Two observed live accepted requests: 262.655 and 38.796 ms of pipeline processing, not network time. A subsequent 20-image live benchmark is documented in Final live verification below.
- `verify_release.py` runs the real optimized model pipeline on 20 generated synthetic fixtures plus two invalid-file cases, writes structured batch predictions and reports timing. For a meaningful held-out test, supply 20+ source-independent document photos using --samples. See MODEL_CARD.md and DELIVERY_STATUS.md.

The website is the selected public interface. Telegram is optional and is not required for submission. Results are model predictions, not authentication. Use synthetic or authorized non-sensitive samples. Free Render may sleep when idle.

## Configuration

The historical reference threshold was 0.50 on P(good). The final configuration implements Bonus 5B's validation-selected 0.10 on P(bad); see final R1.3 policy below.

## Optional bot

The legacy polling interface reads TELEGRAM_BOT_TOKEN only from an environment variable. Do not commit credentials.

Batch evidence: `results/openvino_verification/predictions.json` contains 22 real pipeline outputs from the Render build (20 rejected, two error). Mean 8.80605 ms applies only to rejected fixtures. To verify the public service on independent representative samples, run `python verify_public.py --samples /path/to/samples`. The script sends these files to the public endpoint; use only authorized non-sensitive images.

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
