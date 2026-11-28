#!/bin/sh
set -eu
# Keep health checks responsive while a model runs in its isolated process.
exec gunicorn --workers 1 --threads 2 --timeout 120 \
  --bind "0.0.0.0:${PORT:-10000}" webapp:app
