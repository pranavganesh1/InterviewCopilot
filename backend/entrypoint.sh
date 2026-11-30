#!/bin/sh
set -e
# The one-shot migrate service owns schema changes. API containers skip this
# when RUN_MIGRATIONS=false so two processes cannot race alembic.
if [ "${RUN_MIGRATIONS:-true}" != "false" ]; then
  alembic upgrade head
fi
exec "$@"
