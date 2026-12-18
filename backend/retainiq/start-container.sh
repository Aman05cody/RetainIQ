#!/bin/sh
set -eu
if [ -n "${RETAINIQ_PUBLICATION_SHA256:-}" ]; then
    /app/backend/.venv/bin/python -m analytics.bi.release
fi
unset RETAINIQ_PUBLICATION_DSN RETAINIQ_PUBLICATION_SHA256
exec "$@"
