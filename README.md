# DocuCheck

Document image quality and type classification.

[Live website](https://docucheck-dbev.onrender.com/) · [Final release](https://github.com/ID9999999999999/document-image-quality-model-selection/releases/tag/final) · [30-second demo](Task07_Telegram_Bot/demo_final.mp4)

| Part | Contents |
|---|---|
| [Application](Task07_Telegram_Bot/) | Final pipeline, models, tests and deployment |
| [Research](research/) | Dataset protocol, model comparison and experiments |

**Final evidence:** 26 tests passed; 20/20 synthetic regression decisions correct; 3/3 invalid-file errors; mean server pipeline latency 80.81 ms (limit 500 ms). These deployment samples are not all held out from training. See the [original quality-model evaluation](research/results/Final_Report.md) and [final API records](Task07_Telegram_Bot/results/final_mixed_verification/evaluation.json).

This branch is the compact submission view. The complete original snapshot remains at [tag `final`](https://github.com/ID9999999999999/document-image-quality-model-selection/tree/final), and the Render deployment branch is unchanged.
