# Final Task retrospective — 28 November 2026 UTC

**Objective.** Deploy the existing quality gate and document type classifier as one public service. The chosen interface is a website rather than Telegram.

**What failed.** The original PyTorch and TensorFlow deployment consumed nearly all of the 512 MiB free-tier memory and the CPU quota limited inference. Loading the two training frameworks during requests increased cold latency. The first OpenVINO build failed preprocessing parity. A second build failed to convert TensorFlow resource variables. After exporting a frozen graph, both models passed conversion, but the live worker could not locate its configuration because Render supplied the old config filename.

**What changed.** The exporter records the checkpoint's exact preprocessing, freezes TensorFlow variables, checks numerical parity on seven deterministic images per model, and builds a lean FP32 OpenVINO runtime. The container supports the existing config filename. Both models compile and warm up before serving; the site returns the result in one HTTP response. Original weights were preserved.

**Evidence.** Release cbea469 became live. Build logs show 15 passing pytest tests and a runtime smoke of 7.515 ms; two accepted live requests took 262.655 and 38.796 ms in the pipeline. One observed process RSS was 168372 KiB. These are individual observations, not the formal 20-sample deployment mean.

**What I would change.** Establish host memory and CPU limits before choosing runtimes; preserve and compare preprocessing from the beginning; run held-out parity and the 20-sample benchmark on the target host before claiming final performance; use a larger source-independent real-world evaluation set. Keep the two-model assignment architecture, and avoid unnecessary retraining or quantization while the speed meets the budget.

**Limitations.** The document test set is small and synthetic; actual authenticity is not assessed. The exploratory Bonus 5B threshold is not deployed. Remaining evidence is listed in DELIVERY_STATUS.md.

## Live multiclass test-split verification

User-run live rotation-release test on 28 November 2026 UTC: 30/30 accepted and correctly classified, 10 each INN/PASSPORT/SNILS; macro-F1 1.0; mean pipeline latency 145.44026666666667 ms, maximum 400.498 ms, mean HTTP 1431.5885 ms. All 30 distinct source IDs, split labels and augmentations were cross-checked against input_metadata/metadata.jsonl. The sample includes 10 right-angle/180-degree rotations, nine small rotations and 11 unrotated examples. Raw per-image results and summary are archived in results/multiclass_verification/. This is a fixed synthetic subset of the quality model's test split, all good-quality inputs. Independence from document-type training is not established; no real-world accuracy claim. Mixed-quality 20-image benchmark remains separate (135.77935 ms mean). No additional model changes are warranted on this sample.
