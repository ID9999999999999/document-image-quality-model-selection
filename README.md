# DocuCheck Website — Source Package

This branch contains only the runnable website source and the trained model files it needs.

- `webapp.py`: Flask website and API.
- `templates/` and `static/`: website page, style, and browser behavior.
- `pipeline.py`: image-quality and document-type inference.
- `models/`: the two model checkpoints required for analysis.
- `config.yaml`, `requirements.txt`, `Dockerfile`, `web_entrypoint.sh`: settings and runtime files.

To run locally, install Python 3.12, run `pip install -r requirements.txt`, then `python webapp.py` and open `http://127.0.0.1:10000`.

The deployed demo is separate: https://docucheck-dbev.onrender.com/
