# Arabic RAG

[![CI](https://github.com/mohanadsaber444/arabic-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/mohanadsaber444/arabic-rag/actions/workflows/ci.yml)

A question-answering system over your own documents, built for **Arabic and English**. Upload a PDF, DOCX, TXT or Markdown file, ask a question, and get an answer that **cites the exact source passage**, or an honest "the documents do not say" when they don't.

It runs fully locally by default (Ollama + Qdrant, no API keys needed), and the design keeps every external piece behind an interface so the LLM, the embedding model, or the vector store can be swapped by touching one adapter file.

<!-- Add a screenshot or short GIF of the UI here: docs/images/ui.png -->
<!-- ![UI](docs/images/ui.png) -->

<details>
<summary><b>ملخص بالعربية</b></summary>

نظام أسئلة وأجوبة على مستنداتك (PDF وDOCX وTXT وMarkdown) يدعم العربية والإنجليزية. تُجيب الإجابة **مع استشهاد بالمقطع المصدر**، وعندما لا يحتوي المستند على الجواب يقول ذلك بصراحة بدل أن يخمّن. يعمل محلياً بالكامل (Ollama وQdrant) ويمكن تبديل النموذج أو قاعدة المتجهات بتعديل ملف واحد. هذا مشروع تدريبي بتقييم مقاس، وليس نظاماً مستعملاً في الإنتاج.
</details>

## Features

- **Ingestion:** text PDF, DOCX, TXT, Markdown. Upload validation (extension *and* file signature), size limit, duplicate detection by SHA-256, versioning by filename.
- **Arabic handling:** Unicode normalization (NFKC), diacritics, tatweel, alef and ya variants, Arabic-Indic digits; the original text is kept for display and citation, the normalized form is used only for embedding.
- **Chunking:** recursive, overlap-aware, never crosses a page boundary, deterministic chunk ids (re-ingesting overwrites instead of duplicating).
- **Retrieval:** dense vector search in Qdrant with a metadata filter and a configurable top-k.
- **Grounded generation:** numbered sources, citation validation, a refusal path, and a check that flags numbers in the answer that appear in no source. The LLM is never called when retrieval finds nothing.
- **Answer view:** only the sources the answer actually cites are shown, each as a short excerpt with the full text one click away. Messages with several questions are split and retrieved separately.
- **API:** FastAPI with typed schemas, named domain errors mapped to HTTP status codes, API key authentication, per-IP rate limiting, `/health` and `/ready`.
- **UI:** Streamlit chat with multi-file upload, a document manager, RTL/LTR-aware rendering, and a stop button for running searches.
- **Operations:** one-command Docker stack, structured JSON logs with a request id, recovery of documents stuck in `processing`, backup and restore scripts, answer cache.
- **Replaceable LLM:** local Ollama by default, or any OpenAI-compatible endpoint (for example OpenRouter) through one adapter, selected with environment variables.

## Architecture

```mermaid
flowchart TB
    UI[Streamlit UI] -->|HTTP only| API[FastAPI routes]
    API --> APP[Application use cases]
    APP --> WF[Workflows: ingestion, retrieval, generation]
    APP --> DOM[Domain: models and ports]
    WF --> DOM
    INF[Infrastructure adapters] -.implements.-> DOM
    CON[container.py] -.creates.-> INF
    CON -.injects.-> APP
```

A modular monolith with strict boundaries: `domain/` imports nothing of ours, workflow packages never import `infrastructure/`, and only `container.py` knows every concrete class. Qdrant, Ollama, SQLite and the file system are adapters behind ports (`VectorStore`, `Embedder`, `LLM`, `DocumentRepo`).

```
app/
  api/            routes, schemas, error mapping, security, rate limiting
  application/    use cases: IngestDocument, AnswerQuestion, ManageDocuments
  domain/         models, ports (interfaces), errors
  ingestion/      validation, parsers, Arabic normalization, chunking
  retrieval/      retriever, context assembly
  generation/     prompts, citation validation, generator
  infrastructure/ Qdrant, Ollama, OpenAI-compatible LLM, SQLite, file storage
  container.py    composition root
ui/               Streamlit client (talks to the API only)
eval/             golden set, scoring script, experiment log
tests/            unit, integration (real Qdrant)
```

## Quick start

Prerequisites: Docker Desktop, [Ollama](https://ollama.com), Python 3.12+.

```bash
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:7b

git clone https://github.com/mohanadsaber444/arabic-rag.git
cd arabic-rag
cp .env.example .env
# generate an API key and put it in .env as RAG_API_KEY=...
python -c "import secrets; print(secrets.token_urlsafe(32))"

docker compose --profile app up -d --build
```

Then open the UI at <http://localhost:8501> and the API docs at <http://localhost:8000/docs>. `GET /ready` reports whether Qdrant and Ollama are reachable.

Without Docker for the app itself (development): `scripts/dev.sh` starts Qdrant, the API and the UI. If the containers cannot reach Ollama on your host, set `RAG_OLLAMA_URL` accordingly (inside Docker the stack uses `host.docker.internal`).

## Configuration

All settings are environment variables with the `RAG_` prefix, read in one place (`app/config.py`).

| Variable | Purpose | Default / example |
|---|---|---|
| `RAG_API_KEY` | API key required in the `X-API-Key` header (empty means every request is rejected) | none |
| `RAG_QDRANT_URL` | Qdrant address | `http://localhost:6333` |
| `RAG_OLLAMA_URL` | Ollama address | `http://localhost:11434` |
| `RAG_EMBEDDING_MODEL` | Embedding model | `qwen3-embedding:0.6b` (see `.env.example`) |
| `RAG_LLM_MODEL` | Local answer model | `qwen2.5:7b` (see `.env.example`) |
| `RAG_LLM_PROVIDER` | `ollama` or `openai_compat` | `ollama` |
| `RAG_REMOTE_BASE_URL`, `RAG_REMOTE_API_KEY`, `RAG_REMOTE_MODEL` | OpenAI-compatible endpoint, used when the provider is `openai_compat` | empty |
| `RAG_TOP_K` | Chunks retrieved per question | `5` |
| `RAG_CHUNK_SIZE`, `RAG_CHUNK_OVERLAP` | Chunking, in characters | `800`, `120` |
| `RAG_MAX_UPLOAD_MB` | Upload size limit | `25` |
| `RAG_LOG_LEVEL`, `RAG_LOG_JSON` | Logging level; JSON lines instead of plain text | `INFO`; see `.env.example` |

## Tests and evaluation

```bash
pytest -q -m "not integration"     # unit tests, no Docker, no network
pytest tests/integration -q        # needs Qdrant (docker compose up -d)
python -m eval.run_eval            # scored evaluation on the golden set
```

More than 140 unit tests cover the parsers, normalization, chunking, citation validation, use cases, the SQLite repository, the API layer and the rate limiter. Integration tests run against a real Qdrant.

**Evaluation.** A hand-written golden set of 30 questions over 6 fictional documents (Arabic, English, tables, conflicting versions): 24 questions have an answer and 6 do not. Measured on 2026-12, local models `qwen2.5:7b` (answers) and `qwen3-embedding:0.6b` (embeddings), temperature 0 and a fixed seed:

| Metric | Result |
|---|---|
| Retrieval hit rate (right source in the top 5) | 100% |
| Mean reciprocal rank | 0.81 |
| Answer accuracy | 96% (23 of 24) |
| Correct refusals on unanswerable questions | 100% (6 of 6) |

The experiment log is in `eval/ofoq/experiments.md`. Two ideas were measured and rejected: a prompt rule to prefer the newest version (accuracy fell from 92% to 88%), and a relative score cutoff on retrieval (hit rate fell from 100% to 88%). One change was kept: ignoring numbers that appear only in a calculation line when checking for unsupported numbers (92% to 96%).

These numbers describe a small, hand-built set. They show relative changes between experiments; they are not a claim about accuracy on your documents.

## Security

- Uploads are validated by extension, file signature and size; files are stored under a generated id, never the client's filename.
- Collection names are restricted by a regex, so they cannot become file paths or Qdrant names with surprises.
- API key authentication with a constant-time comparison; per-IP rate limits on upload and query.
- Secrets live only in `.env` (git-ignored). Document text and questions are never written to logs.
- The container runs as a non-root user. The LLM has no tools, so the worst case of a prompt injection is a wrong answer, not an action.
- **Prompt injection test:** four documents containing injected instructions were ingested next to a normal one. The model resisted three; in one case it followed the injected instruction. Such an answer carries no valid citation, so it is withheld instead of shown. The prompt rule and the citation check are mitigations, not a guarantee. See `docs/security.md` for the threat table with the status of each item.

## Known limitations

- **Conflicting versions of the same fact** (an old and an updated price) are not resolved reliably. The retrieval finds the updated passage, but the small model can still answer from the old one. The planned fix is structural: extract a version or effective date per document at ingestion and drop or rank superseded documents.
- No OCR: scanned PDFs are rejected with a clear error.
- Retrieval is dense only, so exact codes and names can rank lower than they should.
- The answer cache and the rate limiter live in the memory of one process; they reset on restart and are not shared between workers.
- Prompt injection is mitigated, not solved (see above).
- Evaluation uses a small fictional set; answers are checked automatically against expected key phrases, not reviewed by a human one by one.
- Designed for one user or a small team; see the roadmap for what scaling would need.

## Roadmap

Planned in this order, each one only after the evaluation shows the failure it would fix:

1. Hybrid search (dense plus BM25) with fusion, then a reranker.
2. Version-aware retrieval to fix conflicting versions.
3. Semantic answer cache (similar questions hit the cache), with the threshold tuned on the golden set and a guard on numbers and names.
4. Persistent cache and shared rate limiting (Redis), background ingestion jobs, PostgreSQL for metadata, and several API workers for many concurrent users.
5. Clarifying vague questions by extracting key terms before retrieval.
6. Voice input.
7. OCR for scanned documents and table-aware chunking.

## Design decisions

| Decision | Choice | Why |
|---|---|---|
| Architecture | Modular monolith | One process to run and debug; clear internal boundaries keep splitting possible later |
| Vector store | Qdrant behind a `VectorStore` port | Strong filtering and a simple Docker setup |
| LLM | Ollama by default, OpenAI-compatible adapter optional | No payment barrier or data leaving the machine by default; swapping is one file |
| Metadata | SQLite behind a `DocumentRepo` port | Zero setup; Postgres later changes one file |
| Chunking | Recursive with overlap, page-aware | Keeps sentences intact and citations accurate |
| Embedding guard | Collection stores model name and dimension | Vectors from different models are never mixed |

## License

MIT. See `LICENSE`.