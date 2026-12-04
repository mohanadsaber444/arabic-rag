import logging
import time
import uuid

from fastapi import FastAPI, Request

from app.logging_config import request_id_var

log = logging.getLogger("app.request")


def register_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        token = request_id_var.set(request_id)
        start = time.perf_counter()
        method, path = request.method, request.url.path
        try:
            response = await call_next(request)
        except Exception:
            ms = (time.perf_counter() - start) * 1000
            log.exception("request failed method=%s path=%s ms=%d", method, path, ms)
            raise
        else:
            ms = (time.perf_counter() - start) * 1000
            level = logging.DEBUG if path == "/health" else logging.INFO  # avoid healthcheck spam
            log.log(
                level,
                "request method=%s path=%s status=%d ms=%d",
                method,
                path,
                response.status_code,
                ms,
            )
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            request_id_var.reset(token)
