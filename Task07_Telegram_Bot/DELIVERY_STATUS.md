# Task 7 delivery status

Completed in this package: the inference pipeline, config, real Telegram polling
interface, quality and document-type checkpoints, eleven passing unit tests,
20-image CPU benchmark, batch test predictions, model card, retrospective, and
Dockerfile.

The CPU benchmark passed: 54.75 ms mean over 20 images versus the 500 ms limit.
The document-type test score is 100% on 45 source-separated images (15 per
class); it is a small synthetic test set and does not establish real-world
accuracy.

Two live-submission items still require account-side setup: a Telegram bot
created with BotFather and its token stored as `TELEGRAM_BOT_TOKEN` in the host
secret settings, plus the public username and a real live-request recording.
The repository URL previously supplied was not available to the connected
GitHub account, so no final repository tag was created from this workspace.
