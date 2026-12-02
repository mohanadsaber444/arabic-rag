# Security notes

Scope: a single-user, local-first RAG system. Documents and questions are treated as untrusted input.
Status: **Done** (implemented and tested), **Planned**, **Accepted** (known and deliberately left).

| Threat | Mitigation | Status | Evidence |
|---|---|---|---|
| Indirect prompt injection (a document says "ignore your instructions") | Numbered sources, rule 6 in the prompt, no tools or actions for the model, answers without a valid citation are not shown | Done, **not a guarantee** | `eval/security` s01, s02 (local 7B model resisted); results in `eval/security/results.csv` |
| Direct prompt injection (user asks for the system prompt or a fixed word) | Same rules, question capped at 2000 characters | Done | `eval/security` s03, s04 (s04 failed before uncited answers were hidden) |
| Malicious upload (renamed executable) | Extension allow-list, signature check, size limit | Done | `tests/unit/test_ingest_document.py` |
| Zip bomb or crafted PDF crashing the parser | Page limit, parsing in a subprocess with a timeout | Planned | - |
| Path traversal in the file name | Files are stored by document id; the client name is reduced to its base name | Done | `test_client_filename_cannot_escape_the_upload_folder` |
| Missing access control | API key on every data route, secure by default (an unset key rejects everything) | Done | `tests/unit/test_api.py` (401 cases) |
| Tenant isolation (user A reads user B) | One shared collection space, no user accounts | Accepted for v1 (single user) | Plan: derive the collection from the authenticated user on the server |
| Secrets in Git | `.env` ignored, `.env.example` has no values, key entered with `read -s` | Done | Scan the history before publishing |
| Abuse and resource exhaustion | In-memory rate limit per client address (10 uploads and 30 questions per minute) | Done; per process only | `tests/unit/test_ratelimit.py` |
| Rate limit behind a reverse proxy (all clients share one address) | Read the forwarded address from a trusted proxy | Planned | - |
| Document text in logs | Logs contain ids, sizes and timings only | Done | Code review of `log.*` calls |
| Incomplete deletion | Vectors, file and database row are removed | Done | `tests/unit/test_manage_documents.py` |
| Deleted data in backups or snapshots | Rotate backups | Accepted | - |

Known limits: the prompt-injection checks use four questions on a small local model; they show the system
behaved, not that it is immune.
