# Arabic RAG

![CI](https://github.com/mohanadsaber444/arabic-rag/actions/workflows/ci.yml/badge.svg)

A document question-answering system for **Arabic and English** that runs fully locally.
Upload PDF, DOCX, TXT or Markdown files, ask a question, and get a **cited answer** that
points to the file and page, or an honest refusal when the documents do not contain it.

## Features

- Arabic-aware PDF extraction (right-to-left ordering) and text normalization
- Structure-aware chunking with overlap and stable chunk ids
- Dense retrieval with Qdrant, local models through Ollama
- Grounded prompt, citation validation, refusal path, numeric grounding check
- Duplicate detection and versioning; API key, per-client rate limit and upload validation

## Not yet

OCR for scanned PDFs, CSV/Excel, hybrid search, reranking, a re-embedding script,
multi-user isolation beyond an API key.

## Architecture

Modular monolith with ports and adapters: `domain` defines the interfaces, `infrastructure`
implements them, and only `container.py` wires the concrete classes.

````mermaid
flowchart TB
    UI[Streamlit UI] --> API[FastAPI routes]
    API --> APP[Use cases]
    APP --> WF[ingestion / retrieval / generation]
    APP --> DOM[Domain: models and ports]
    INF[Qdrant, Ollama, SQLite adapters] -.implements.-> DOM
````

## Quick start

Requires Docker Desktop and Ollama with the two models pulled.

    ollama pull qwen3-embedding:0.6b
    ollama pull qwen2.5:7b
    cp .env.example .env        # set RAG_API_KEY
    docker compose --profile app up -d --build

UI: http://localhost:8501 · API docs: http://localhost:8000/docs

## Tests

    pytest -m "not integration"     # 123 unit tests, no Docker needed
    pytest -m integration           # needs Qdrant (docker compose up -d)
    python -m eval.run_eval         # scored evaluation, see below

## Evaluation

30 questions over 6 PDF documents (Arabic, English and bilingual; 24 answerable,
6 unanswerable), local models `qwen3-embedding:0.6b` and `qwen2.5:7b`, chunk 800/120, top-k 5.

The documents were generated with AI assistance; the questions were written by the author.

| Metric | Result |
|---|---|
| Retrieval hit rate | 100% |
| Mean reciprocal rank | 0.81 |
| Answer accuracy | 96% |
| Correct refusals | 100% |

## Experiments

Each change was run on the same 30 questions and kept only if it improved the result.

| Change | Accuracy | Decision |
|---|---|---|
| Baseline (temperature 0.1) | 92% | - |
| Prompt rule: prefer the newest version | 88% | Rejected (one question regressed) |
| Deterministic generation (temperature 0, seed 42) | 92% | New baseline |
| Numbers check ignores computed lines (with "=") | 96% | Kept |

Two more attempts on the conflict question (q09), ordering the context by score and adding
a reminder line to prefer the newest version, did not help and were reverted.

Known limitation (q09): two outdated sources agree and the 7B model ignores the newer
update that cancelled the offer. A structural fix is needed: extract each document's version
or date at ingestion and drop superseded documents.

## Security

Documents and questions are treated as untrusted input. Details and status of every
threat are in [docs/security.md](docs/security.md).

- Upload extension allow-list, signature check and size limit; files stored by id
- API key on every data route; an unset key rejects everything
- In-memory rate limit per client address (single process)
- No document or question text in logs
- Prompt-injection checks: four questions on a small local model. They show the system
  behaved, not that it is immune.

Not covered yet: parser sandboxing, tenant isolation (single-user by design).

## Known limitations

- Scanned PDFs are rejected with a clear error (no OCR yet).
- Local 7B generation on CPU: about a minute for a new question; repeated questions are
  served from an in-memory answer cache.
- Conflicting document versions: see q09 above.
- No re-embedding script: changing the embedding model means a new collection and re-upload.
- Each question is answered independently (no conversation memory).

## Roadmap

OCR, version-aware retrieval, hybrid search and reranking (each only if the evaluation
shows a failure it would fix), document-level export and import from the UI.

## License

MIT, see [LICENSE](LICENSE).
