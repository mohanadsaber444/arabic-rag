#!/usr/bin/env bash
# Usage: ./scripts/restore.sh 20261204-153111   (replaces current data with that backup)
set -euo pipefail
cd "$(dirname "$0")/.."

STAMP="${1:?Usage: restore.sh <stamp>  e.g. 20261204-153111}"
for vol in app_data qdrant_data; do
  [ -f "backups/${vol}-${STAMP}.tar.gz" ] || { echo "Missing backups/${vol}-${STAMP}.tar.gz"; exit 1; }
done

docker compose --profile app stop
for vol in app_data qdrant_data; do
  docker run --rm --user root \
    -v "arabic-rag_${vol}:/data" -v "$PWD/backups:/backup:ro" \
    arabic-rag-api \
    sh -c "find /data -mindepth 1 -delete && tar xzf /backup/${vol}-${STAMP}.tar.gz -C /data"
done
docker compose --profile app start
echo "Restored from ${STAMP}"
