"""Threat data structures."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class ThreatLevel(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Threat:
    """A detected threat."""

    agent: str
    level: ThreatLevel
    description: str
    chain: str
    tx_hash: str | None = None
    target_address: str | None = None
    impact_usd: float = 0.0
    confidence: float = 0.0
    raw_data: dict = field(default_factory=dict)
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        return {
            "agent": self.agent,
            "level": self.level.value,
            "description": self.description,
            "chain": self.chain,
            "tx_hash": self.tx_hash,
            "target_address": self.target_address,
            "impact_usd": self.impact_usd,
            "confidence": self.confidence,
            "detected_at": self.detected_at.isoformat(),
        }
