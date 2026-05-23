"""Base agent class — all 5 sentinel agents inherit from this."""

from abc import ABC, abstractmethod

from mimo_sentinel.core.config import Config
from mimo_sentinel.core.mimo_client import MiMoClient
from mimo_sentinel.core.threat import Threat


class BaseAgent(ABC):
    """Abstract base for all sentinel agents."""

    name: str = "base"

    def __init__(self, config: Config, mimo_client: MiMoClient):
        self.config = config
        self.mimo = mimo_client

    @abstractmethod
    async def scan(self, target: dict) -> list[Threat]:
        """Run analysis on target. Return list of threats found."""
        ...

    async def classify_with_mimo(self, system: str, user: str) -> dict:
        """Helper: call MiMo and parse JSON response."""
        import json
        resp = await self.mimo.analyze(system, user)

        # Strip markdown code fences if present
        content = resp.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"verdict": "unknown", "confidence": 0.0, "raw": content}
