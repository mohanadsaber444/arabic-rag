# Operations runbook

## Start and stop

Prerequisites: Docker Desktop, and Ollama running on the Windows host with the chosen
models pulled and `OLLAMA_HOST=0.0.0.0` so containers can reach it.

    cp .env.example .env            # first time only; fill in RAG_API_KEY
    docker compose --profile app up -d --build
    docker compose --profile app ps
    docker compose --profile app down        # NEVER add -v: it deletes the data volumes

- UI: http://localhost:8501, API docs: http://localhost:8000/docs
- Local development without the app containers: `scripts/dev.sh`.

## Health checks

| Endpoint | Meaning |
|---|---|
| `GET /health` | The process is alive (no dependency checks, no API key). |
| `GET /ready` | Qdrant and Ollama are reachable; returns 503 if either is not. |

## Logs

    docker compose --profile app logs api --tail 50

- Every response carries an `X-Request-ID` header; the same id appears in every log line of that request.
- One summary line per request: method, path, status, milliseconds. `/health` is logged at DEBUG only.
- Document text and question text are never logged.
- `RAG_LOG_JSON=true` switches to JSON lines for log tools.

## State and where it lives

| State | Location |
|---|---|
| Vectors | Docker volume `arabic-rag_qdrant_data` |
| Metadata (SQLite) and uploaded originals | Docker volume `arabic-rag_app_data` |

The API keeps a small in-memory answer cache (200 answers, 1 hour). It is invalidated
when the documents of a collection change and is cleared on restart.

## Backup and restore

    ./scripts/backup.sh                       # stops the stack briefly, writes ./backups/*.tar.gz
    ./scripts/restore.sh 20261204-153111      # replaces CURRENT data with that backup

- Backups are ignored by Git. They contain your documents: store them like the documents themselves.
- Restore was tested once: a document was deleted, the backup restored, and the document came back.
- Backups and old snapshots keep deleted documents until they are rotated.

## Failure behavior

| Failure | Behavior |
|---|---|
| Ollama down during a query | HTTP 503 with a clear message. |
| Ollama down during an upload | Document marked `failed`, partial vectors removed, user can retry. |
| Qdrant down | `/ready` returns 503. Known limitation: a query may return 500. |
| API restarted during an upload | Documents left in `processing` are marked `failed` at startup; upload again. |
| Same file uploaded twice | 409 `DuplicateDocumentError`; the UI shows "already processed". |
| Embedding model changed | 409 `EmbeddingModelMismatchError`; use a new collection and re-upload. |
| Scanned PDF (no text layer) | 422 `NeedsOcrError`; OCR is not implemented yet. |

Not implemented yet: a re-embedding script, OCR, and document-level backup from the UI.

## Configuration

All settings use the `RAG_` prefix and are read only in `app/config.py`:
`QDRANT_URL`, `OLLAMA_URL`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION`, `LLM_MODEL`,
`API_KEY`, `DATA_DIR`, `MAX_UPLOAD_MB`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`,
`LOG_LEVEL`, `LOG_JSON`.

## Resources (CPU-only machine)

A new question takes about a minute with a local 7B model on CPU. Repeated questions are
served from the answer cache instantly.
