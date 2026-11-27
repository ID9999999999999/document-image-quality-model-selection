# Integration retrospective

The first integration risk was that the two trained models use different
runtimes and preprocessing paths: the quality gate is an Ultralytics PyTorch
classifier, while the document classifier is a TensorFlow Keras model. The
pipeline now loads each once at startup, validates image inputs, and converts
expected failures into structured JSON responses.

The source folder did not include a ready three-class checkpoint. I built a
reproducible source-separated split and fine-tuned a MobileNetV2 classifier
from the saved Lab06 checkpoint. The small held-out split scored perfectly,
but that is not enough evidence for real-world accuracy; a larger test set
with distinct people, cameras, layouts, and capture conditions is the next
evaluation step.

The Telegram integration is implemented with one polling process and reads
its token only from `TELEGRAM_BOT_TOKEN`. The live deployment still needs a
BotFather-created token and a host secret. Once available, verify `/start`,
one accepted photo, one rejected photo, and one invalid upload, then record a
30-second demo and add the public bot username to the README.

If I repeated the work, I would measure CPU latency on the intended host
earlier, keep a larger untouched test set, and export or quantize both models
only after checking that the exported model preserves the same JSON decisions.
