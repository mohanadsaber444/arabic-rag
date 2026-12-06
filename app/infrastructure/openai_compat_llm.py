import time

import httpx


class OpenAICompatLLM:
    """Chat-completions client for any OpenAI-compatible provider."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model_name: str,
        temperature: float = 0.0,
        max_tokens: int = 1000,
        timeout: float = 120,
        max_retries: int = 3,
        client: httpx.Client | None = None,
    ):
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._model = model_name
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._retries = max_retries
        self._client = client or httpx.Client(timeout=timeout)

    def generate(self, system: str, prompt: str) -> str:
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
        }
        for attempt in range(self._retries + 1):
            response = self._client.post(self._url, json=payload, headers=self._headers)
            if response.status_code in (429, 500, 502, 503) and attempt < self._retries:
                time.sleep(min(2**attempt * 2, 20))
                continue
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"] or ""
        raise RuntimeError("unreachable")
