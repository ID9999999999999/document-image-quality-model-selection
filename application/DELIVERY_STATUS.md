# Final Task — delivery audit

Reference: instructor FINAL PRACTICE TASK.docx, R1–R5 and seven deliverables.
Public URL: https://docucheck-dbev.onrender.com/
Verified deployed code: cb840f4ba33fca183598f777990bf80bc464d2f5 (Render dep-dc5i9449v7es73amb57g).

| Item | Status |
|---|---|
| R1: two-model chain, startup loading, config | Implemented and live |
| R1: Bonus 5B | Implemented: chosen_threshold 0.10 P(bad), acceptance P(good) > 0.90 |
| R1: structured errors | Three invalid live inputs returned error; regression tests passed |
| R2: pytest | 26 passed, 1 warning, Render build evidence |
| R2: CPU latency | 80.80605 ms mean, 20 distinct synthetic regression sources; PASS |
| R2: batch | predictions.json: 10 accepted, 10 rejected, 3 error; raw rows in results/final_mixed_verification/ |
| R3: interface | Public website, webapp.py |
| R4: deployment | Live; classroom demonstration pending |
| R4: secrets | 52 delivery-related text files scanned, zero pattern matches; full repository/history/dependencies not audited |
| R5: documentation | README, MODEL_CARD, concise retrospective prepared |
| 30-second screen recording | Included: demo_final.mp4 (30-second excerpt of actual public website recording) |
| Git tag final | Published: `c33bea1f40cf5a6aa926ae95283128125ebf1f71` |
| Official submission / acceptance | Not confirmed |

## Limits and history

Final mixed-quality sample: 20/20 quality and end-to-end decisions correct, 10/10 accepted types correct, 3/3 invalid-file errors; maximum pipeline latency 399.147 ms. Post-threshold multiclass console rerun reported 30/30 and 143.6229 ms mean; new raw JSON not supplied. These synthetic samples overlap in sources and document-type training membership is unverified. No real-world generalization claim.

The actual Lab06 split audit identifies 14 train, 2 validation and 4 test images in the final 20-image mixed batch, and 23 train, 2 validation and 5 test images in the 30-image multiclass batch. The earlier 20 valid INN regression images all belong to the Lab06 training split; original Keras matched OpenVINO top labels, and rotation retry corrected three observed errors. Historical experiments remain in results/public_verification/, results/rotation_verification/, results/multiclass_verification/ and the model card. See results/security_audit.json for scan scope. Previously disclosed credentials must be revoked. The free host may sleep when idle.

See SUBMISSION.md for the hand-in index.
