import logging
from functools import lru_cache

from app.application.answer_question import AnswerQuestion
from app.application.cached_answer import CachedAnswerQuestion
from app.application.ingest_document import IngestDocument
from app.application.manage_documents import ManageDocuments
from app.config import Settings, get_settings
from app.generation.generator import AnswerGenerator
from app.infrastructure.ollama_embedder import OllamaEmbedder
from app.infrastructure.ollama_llm import OllamaLLM
from app.infrastructure.openai_compat_llm import OpenAICompatLLM
from app.infrastructure.qdrant_store import QdrantVectorStore
from app.infrastructure.sqlite_repo import SqliteDocumentRepo
from app.retrieval.retriever import Retriever


class Container:
    def __init__(self, s: Settings):
        upload_dir = s.data_dir / "uploads"
        self.repo = SqliteDocumentRepo(s.data_dir / "rag.db")
        self.store = QdrantVectorStore(s.qdrant_url)
        self.embedder = OllamaEmbedder(s.ollama_url, s.embedding_model)
        if s.llm_provider == "openai_compat":
            if not (s.remote_base_url and s.remote_api_key and s.remote_model):
                raise ValueError("RAG_REMOTE_* settings are required for openai_compat")
            self.llm = OpenAICompatLLM(s.remote_base_url, s.remote_api_key, s.remote_model)
        else:
            self.llm = OllamaLLM(s.ollama_url, s.llm_model)
        self.retriever = Retriever(self.embedder, self.store, s.top_k, rel_cutoff=s.rel_cutoff)
        self.ingest = IngestDocument(
            self.repo,
            self.store,
            self.embedder,
            upload_dir,
            s.max_upload_mb,
            s.chunk_size,
            s.chunk_overlap,
        )
        self.manage = ManageDocuments(self.repo, self.store, upload_dir)
        self.answer = AnswerQuestion(self.retriever, AnswerGenerator(self.llm))
        self.cached_answer = CachedAnswerQuestion(self.answer, self.repo)


@lru_cache
def get_container() -> Container:
    return Container(get_settings())


def recover_stuck_documents() -> int:
    """At startup: documents left in 'processing' by a crash become 'failed'."""
    settings = get_settings()
    repo = SqliteDocumentRepo(settings.data_dir / "rag.db")
    count = repo.fail_stuck_processing("Interrupted by a restart; please upload again")
    if count:
        logging.getLogger(__name__).warning("recovered %d stuck documents", count)
    return count
