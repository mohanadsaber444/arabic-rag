import httpx
import pytest

from app.infrastructure.openai_compat_llm import OpenAICompatLLM


def make(handler, **kwargs):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenAICompatLLM("https://x.test/v1", "key", "m", client=client, **kwargs)


def ok(content="hi"):
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def test_returns_content_and_sends_auth_header():
    seen = {}

    def handler(request):
        seen["auth"] = request.headers["authorization"]
        seen["url"] = str(request.url)
        return ok("answer [1]")

    assert make(handler).generate("sys", "q") == "answer [1]"
    assert seen["auth"] == "Bearer key"
    assert seen["url"] == "https://x.test/v1/chat/completions"


def test_retries_on_429_then_succeeds(monkeypatch):
    monkeypatch.setattr("app.infrastructure.openai_compat_llm.time.sleep", lambda s: None)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429) if len(calls) < 3 else ok()

    assert make(handler).generate("s", "q") == "hi"
    assert len(calls) == 3


def test_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setattr("app.infrastructure.openai_compat_llm.time.sleep", lambda s: None)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429)

    with pytest.raises(httpx.HTTPStatusError):
        make(handler, max_retries=2).generate("s", "q")
    assert len(calls) == 3
