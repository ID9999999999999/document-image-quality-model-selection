# DocuCheck — Final Task submission

Public website: https://docucheck-dbev.onrender.com/

## Required deliverables (task sheet §4, page 11)

| No. | Required | File / evidence | Status |
|---|---|---|---|
| 1 | Pipeline + config | [pipeline.py](pipeline.py), [config.yaml](config.yaml), [config.openvino.yaml](config.openvino.yaml) | Ready |
| 2 | Tests + pytest output | [tests/test_pipeline.py](tests/test_pipeline.py), [build evidence](results/final_mixed_verification/pytest_build_evidence.txt) | 26 passed, 1 warning |
| 3 | Chosen interface | [webapp.py](webapp.py), templates/ and static/ | Ready |
| 4 | Public URL + 30-second recording | Website above; [demo_final.mp4](demo_final.mp4) | Ready |
| 5 | Batch predictions | [predictions.json](predictions.json) | 23 final API responses |
| 6 | README + model card + retrospective | [README.md](README.md), [MODEL_CARD.md](MODEL_CARD.md), [RETROSPECTIVE.md](RETROSPECTIVE.md) | Ready |
| 7 | Repository tag final | [Published tag `final`](https://github.com/ID9999999999999/document-image-quality-model-selection/releases/tag/final) | Published |

## Reproduction and verification

- Original weights: models/; runtime export: export_openvino.py; Docker deployment: Dockerfile and requirements-runtime.txt.
- [Final evaluation](results/final_mixed_verification/evaluation.json): 20 synthetic regression images and three invalid inputs (actual Lab06 split: 14 train, 2 validation, 4 test). Mean pipeline latency 80.80605 ms; budget 500 ms. Raw labelled rows and provenance are in the same folder.
- [Security scan](results/security_audit.json): scoped scan of delivery-related text files, not a full historical or dependency audit.
- [Delivery audit](DELIVERY_STATUS.md): status and scientific limitations.
- The website is the sole selected interface. No training images need to be uploaded to the deployment.
- Classroom demonstration and official submission remain pending.

The 30-second screen recording `demo_final.mp4` is included in this repository. It is an excerpt of the student's actual live demonstration recording; the original recording remains separate.
