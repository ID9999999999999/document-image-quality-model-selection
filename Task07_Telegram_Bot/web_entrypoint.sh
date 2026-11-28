#!/bin/sh
set -eu
# Multiple threads keep /health responsive while the first inference request loads the models.
exec gunicorn --workers 1 --threads 4 --timeout 120 \
  --bind "0.0.0.0:${PORT:-10000}" webapp:app
