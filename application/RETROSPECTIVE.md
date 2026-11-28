# Final Task retrospective — DocuCheck

**Objective.** Deploy the existing YOLOv8n quality gate and MobileNetV2 document classifier as one public website, without retraining.

**What failed.** The original PyTorch/TensorFlow runtime put pressure on the 512 MiB hosting limit. OpenVINO conversion initially failed preprocessing parity and TensorFlow resource-variable conversion; the live worker also encountered a configuration filename mismatch. Three sideways INN samples were classified as PASSPORT. A public benchmark initially disconnected during a cold start.

**What changed.** We preserved the original weights and preprocessing, exported FP32 OpenVINO models, froze the TensorFlow graph, and compiled/warmed both models once at startup. The website uses a synchronous JSON endpoint. A confidence-gated rotation retry corrected the three observed INN errors on a regression retest. Both configs now implement the validation-selected Bonus 5B threshold (reject when P(bad) ≥ 0.10).

**Final evidence.** Render release cb840f4 passed 26 pytest tests (one warning). A fixed 20-source synthetic regression sample (14 train, 2 validation, 4 test in the actual Lab06 split) produced 10 accepted, 10 rejected, and 3 additional structured errors. All 20 image decisions were correct; accepted types were 10/10 correct. Mean server pipeline latency was 80.80605 ms against the 500 ms budget. Evidence: results/final_mixed_verification/.

**What I would change.** Establish hosting limits and preprocessing parity before integration; benchmark the actual target early; retain cold-start and HTTP timing separately; collect source-independent real phone photos and calibrate the gate and rotation policy. The document-type training membership of current evaluation images is unverified. Synthetic results do not establish real-world accuracy or document authenticity.

**Public service:** https://docucheck-dbev.onrender.com/
