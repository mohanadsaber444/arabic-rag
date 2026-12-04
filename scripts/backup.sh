#!/usr/bin/env bash
# Backs up the two Docker volumes (app data + Qdrant) into ./backups
set -euo pipefail
cd "$(dirname "$0")/.."

STAMP=$(date +%Y%m%d-%H%M%S)
mkdir -p backups

docker compose --profile app stop
for vol in app_data qdrant_data; do
  docker run --rm --user root \
    -v "arabic-rag_${vol}:/data:ro" -v "$PWD/backups:/backup" \
    arabic-rag-api \
    sh -c "tar czf /backup/${vol}-${STAMP}.tar.gz -C /data . && chown $(id -u):$(id -g) /backup/${vol}-${STAMP}.tar.gz"
done
docker compose --profile app start

echo "Backup done:"
ls -lh backups/*-"${STAMP}".tar.gz
