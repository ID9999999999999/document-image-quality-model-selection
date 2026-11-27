#!/bin/sh
set -eu
exec gunicorn --workers 1 --threads 1 --timeout 120 \
  --bind "0.0.0.0:${PORT:-10000}" webapp:app
