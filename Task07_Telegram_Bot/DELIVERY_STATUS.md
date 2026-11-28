# Final Task — delivery audit

Reference: instructor FINAL PRACTICE TASK.docx, R1–R5 and deliverables.
Public URL: https://docucheck-dbev.onrender.com/
Verified live release: 6bce8ac0eaae33c188954df6ceccab24dae416ff.

| Item | Status |
|---|---|
| R1: two-model quality gate, config, startup loading | Implemented; live accepted requests confirmed |
| R1: structured errors | Live invalid uploads returned structured error 3/3; regression test passed |
| R1: Bonus 5B threshold | Deployed 0.50 P(good); exploratory 0.10 P(bad) differs; decision pending |
| R2: at least eight pytest tests | 16 passed (latest Render build) |
| R2: 20-sample CPU budget | PASS: 50.71515 ms mean, 20 live images (10 accepted, 10 rejected) |
| R2: batch predictions | 23 public results saved in results/public_verification/predictions.json (10 accepted, 10 rejected, 3 error) |
| Document type correctness | 7/10 INN correct by filename; 3 PASSPORT errors; original Keras reproduced all three errors; top-output parity 10/10; multi-class evaluation pending |
| R3: public interface | Website live; Telegram not required |
| R4: deployment | Live; class demonstration not yet evidenced |
| R4: secrets | Nine deployment-facing text files checked for common credential patterns; no matches. Full repo/history scan pending |
| R5: README, model card, retrospective | Updated |
| Deliverable: 30-second screen recording | Pending |
| Deliverable: git tag final | Pending until submission evidence complete |

Latency criterion verified. Do not claim perfect document classification or official submission.

Orientation retry implemented as an experimental configurable inference policy. Three observed manual rotation corrections are recorded; policy tests replay their reported scores. New deployment and independent multi-class validation pending. Prior public benchmark remains evidence for single-view release only.

Rotation release 2545ddea verified live; 22 tests passed. Public regression: quality 20/20, INN type 10/10, invalid 3/3, mean 135.77935 ms (<500 ms). Prior benchmark preserved separately. Independent multi-class validation, full secrets audit, threshold policy decision, video and final tag remain open.

## Split provenance audit

The original public INN good-image batch was cross-checked against input_metadata/metadata.jsonl: nine files belong to the quality model's train split and one to its validation split; ten images represent only four source IDs. Therefore the 70% to 100% rotation result is strictly a regression check, not a held-out quality evaluation. Document-type train membership remains unverified. verify_multiclass.py selects 30 predeclared synthetic good-quality images from the quality test split (10 per class, 30 distinct source IDs), with known rotations. Run it against the original dataset directory or ZIP to test the live endpoint. This is a separate quality-test-split evaluation and does not establish independence from the document-type head's training unless its source manifest is recovered. No new evaluation results yet.

## Live multiclass test-split verification

User-run live rotation-release test on 28 November 2026 UTC: 30/30 accepted and correctly classified, 10 each INN/PASSPORT/SNILS; macro-F1 1.0; mean pipeline latency 145.44026666666667 ms, maximum 400.498 ms, mean HTTP 1431.5885 ms. All 30 distinct source IDs, split labels and augmentations were cross-checked against input_metadata/metadata.jsonl. The sample includes 10 right-angle/180-degree rotations, nine small rotations and 11 unrotated examples. Raw per-image results and summary are archived in results/multiclass_verification/. This is a fixed synthetic subset of the quality model's test split, all good-quality inputs. Independence from document-type training is not established; no real-world accuracy claim. Mixed-quality 20-image benchmark remains separate (135.77935 ms mean). No additional model changes are warranted on this sample.

Security audit: 52 current delivery-related text files scanned against seven credential patterns; zero matches. Added ignore rules for local secret files. See results/security_audit.json. Historical Git commits, other legacy project files, binary weights, runtime environment values and dependency vulnerabilities remain outside this check. Revoke any previously disclosed access tokens. This is not a full security certification.

## Final R1.3 threshold policy

The instructor requires the Bonus 5B chosen threshold when completed. The validation-only selected threshold is 0.10 on P(bad), equivalent for a binary softmax to accepting only when P(good) > 0.90 (equality rejects; finite-precision probabilities may affect numerical boundaries). Both configs record chosen_threshold: 0.10, threshold_positive_class: bad and quality_threshold: 0.90. The pipeline checks consistency. Quality confidence now denotes the probability of the reported quality class rather than always the argmax score, because the cost-sensitive gate can reject images even when good is the argmax. No retraining or test-based tuning. The prior 0.50 results are historical; a fresh live mixed-quality benchmark is required. The validation candidate is not a real-world calibrated threshold.
