# Final Task — delivery audit

Reference: instructor FINAL PRACTICE TASK.docx, R1–R5 and deliverables.
Public URL: https://docucheck-dbev.onrender.com/
Verified live release: 87aec02b06755d39c004a8ed76a178093af8553a.

| Item | Status |
|---|---|
| R1: two-model quality gate, config, startup loading | Implemented; live accepted requests confirmed |
| R1: structured errors | Pipeline invalid-file tests pass; full early HTTP error schema implemented with new regression test, deployment verification pending |
| R1: Bonus 5B threshold | Deployed 0.50 P(good); exploratory 0.10 P(bad) differs; decision pending |
| R2: at least eight pytest tests | 15 passed (Render build) |
| R2: 20-sample CPU budget | Historical 54.7504 ms mean; OpenVINO build smoke 8.80605 ms mean on 20 rejected fixtures; live accepted timings 262.655/38.796 ms; representative target-host benchmark pending |
| R2: batch predictions | 22 actual batch results saved in results/openvino_verification/predictions.json (0 accepted, 20 rejected, 2 error); representative accepted sample batch pending |
| R3: public interface | Website live; Telegram not required |
| R4: deployment | Live; class demonstration not yet evidenced |
| R4: secrets | Nine deployment-facing text files checked for common credential patterns; no matches. Full repo/history scan pending |
| R5: README, model card, retrospective | Updated |
| Deliverable: 30-second screen recording | Pending |
| Deliverable: git tag final | Pending until submission evidence complete |

Do not report a new 20-image live average or an official submission until verified.
