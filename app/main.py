import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.middleware import register_request_logging
from app.api.routes import documents, health, query
from app.config import get_settings
from app.container import recover_stuck_documents
from app.logging_config import setup_logging

settings = get_settings()
setup_logging(settings.log_level, settings.log_json)

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        recover_stuck_documents()
    except Exception:  # startup must not fail because of recovery
        log.exception("startup recovery failed")
    yield


app = FastAPI(title="Arabic RAG", version="0.1.0", lifespan=lifespan)
register_error_handlers(app)
register_request_logging(app)
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(query.router)
