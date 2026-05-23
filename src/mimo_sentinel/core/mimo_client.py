"""MiMo API client for threat analysis."""

import httpx
from dataclasses import dataclass

from mimo_sentinel.core.config import MiMoConfig


@dataclass
class MiMoResponse:
    content: str
    tokens_used: int
    model: str
    latency_ms: float


class MiMoClient:
    """Async client for Xiaomi MiMo inference API."""

    def __init__(self, config: MiMoConfig):
        self.config = config
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.config.base_url,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    async def analyze(self, system_prompt: str, user_prompt: str) -> MiMoResponse:
        """Send analysis request to MiMo."""
        client = await self._get_client()

        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
        }

        import time
        start = time.monotonic()
        resp = await client.post("/v1/chat/completions", json=payload)
        latency = (time.monotonic() - start) * 1000

        resp.raise_for_status()
        data = resp.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})

        return MiMoResponse(
            content=choice["message"]["content"],
            tokens_used=usage.get("total_tokens", 0),
            model=data.get("model", self.config.model),
            latency_ms=latency,
        )

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
