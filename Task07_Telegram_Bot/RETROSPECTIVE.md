# Final Task retrospective — 28 November 2026 UTC

**Objective.** Deploy the existing quality gate and document type classifier as one public service. The chosen interface is a website rather than Telegram.

**What failed.** The original PyTorch and TensorFlow deployment consumed nearly all of the 512 MiB free-tier memory and the CPU quota limited inference. Loading the two training frameworks during requests increased cold latency. The first OpenVINO build failed preprocessing parity. A second build failed to convert TensorFlow resource variables. After exporting a frozen graph, both models passed conversion, but the live worker could not locate its configuration because Render supplied the old config filename.

**What changed.** The exporter records the checkpoint's exact preprocessing, freezes TensorFlow variables, checks numerical parity on seven deterministic images per model, and builds a lean FP32 OpenVINO runtime. The container supports the existing config filename. Both models compile and warm up before serving; the site returns the result in one HTTP response. Original weights were preserved.

**Evidence.** Release cbea469 became live. Build logs show 15 passing pytest tests and a runtime smoke of 7.515 ms; two accepted live requests took 262.655 and 38.796 ms in the pipeline. One observed process RSS was 168372 KiB. These are individual observations, not the formal 20-sample deployment mean.

**What I would change.** Establish host memory and CPU limits before choosing runtimes; preserve and compare preprocessing from the beginning; run held-out parity and the 20-sample benchmark on the target host before claiming final performance; use a larger source-independent real-world evaluation set. Keep the two-model assignment architecture, and avoid unnecessary retraining or quantization while the speed meets the budget.

**Limitations.** The document test set is small and synthetic; actual authenticity is not assessed. The exploratory Bonus 5B threshold is not deployed. Remaining evidence is listed in DELIVERY_STATUS.md.
