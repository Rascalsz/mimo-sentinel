"""Sentinel orchestrator — runs all agents in parallel."""

import asyncio
import logging
from pathlib import Path

from mimo_sentinel.core.config import Config
from mimo_sentinel.core.mimo_client import MiMoClient
from mimo_sentinel.core.threat import Threat
from mimo_sentinel.agents.flash_loan import FlashLoanAgent
from mimo_sentinel.agents.rug_pull import RugPullAgent
from mimo_sentinel.agents.oracle_guard import OracleGuardAgent
from mimo_sentinel.agents.whale_tracker import WhaleTrackerAgent
from mimo_sentinel.agents.signal_aggregator import SignalAggregatorAgent

logger = logging.getLogger("mimo_sentinel")


class Sentinel:
    """MiMo Sentinel — multi-agent crypto threat detection."""

    def __init__(self, config: Config | None = None, config_path: str | Path = "config/config.yaml"):
        self.config = config or Config.from_yaml(config_path)
        self.mimo = MiMoClient(self.config.mimo)
        self.agents = {
            "flash_loan": FlashLoanAgent(self.config, self.mimo),
            "rug_pull": RugPullAgent(self.config, self.mimo),
            "oracle_guard": OracleGuardAgent(self.config, self.mimo),
            "whale_tracker": WhaleTrackerAgent(self.config, self.mimo),
        }
        self.aggregator = SignalAggregatorAgent(self.config, self.mimo)
        self._threats: list[Threat] = []

    async def scan(self, targets: list[dict]) -> list[Threat]:
        """Run all agents on targets in parallel."""
        tasks = []
        for target in targets:
            for agent in self.agents.values():
                tasks.append(agent.scan(target))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        threats = []
        for r in results:
            if isinstance(r, Exception):
                logger.error(f"Agent error: {r}")
            else:
                threats.extend(r)

        self._threats.extend(threats)
        return threats

    async def assess(self, targets: list[dict]) -> dict:
        """Scan targets and produce aggregated threat assessment."""
        threats = await self.scan(targets)
        assessment = await self.aggregator.aggregate(threats)
        assessment["threats"] = [t.to_dict() for t in threats]
        return assessment

    @property
    def threat_history(self) -> list[Threat]:
        return self._threats.copy()

    async def start_monitor(self, chain: str = "ethereum"):
        """Start continuous monitoring loop."""
        logger.info(f"Starting MiMo Sentinel on {chain}...")
        # Monitoring loop — scans each new block
        while True:
            try:
                targets = await self._fetch_pending_txs(chain)
                if targets:
                    threats = await self.scan(targets)
                    for t in threats:
                        logger.warning(f"[{t.level.value.upper()}] {t.agent}: {t.description}")
                        await self._send_alert(t)
            except Exception as e:
                logger.error(f"Monitor error: {e}")
            await asyncio.sleep(12)  # ~block time

    async def _fetch_pending_txs(self, chain: str) -> list[dict]:
        """Fetch pending transactions for analysis. Stub — integrate with chain indexer."""
        # In production: WebSocket subscription to mempool or block data
        return []

    async def _send_alert(self, threat: Threat):
        """Send alert to configured channels."""
        if self.config.alerts.telegram_enabled:
            await self._send_telegram_alert(threat)
        if self.config.alerts.discord_enabled:
            await self._send_discord_alert(threat)

    async def _send_telegram_alert(self, threat: Threat):
        """Send Telegram alert."""
        import httpx
        url = f"https://api.telegram.org/bot{self.config.alerts.telegram_bot_token}/sendMessage"
        text = (
            f"**MiMo Sentinel Alert**
"
            f"Level: {threat.level.value.upper()}
"
            f"Agent: {threat.agent}
"
            f"Chain: {threat.chain}
"
            f"Impact: ${threat.impact_usd:,.0f}
"
            f"Confidence: {threat.confidence:.0%}
"
            f"{threat.description}"
        )
        try:
            async with httpx.AsyncClient() as client:
                await client.post(url, json={
                    "chat_id": self.config.alerts.telegram_chat_id,
                    "text": text,
                    "parse_mode": "Markdown",
                })
        except Exception as e:
            logger.error(f"Telegram alert failed: {e}")

    async def _send_discord_alert(self, threat: Threat):
        """Send Discord webhook alert."""
        import httpx
        embed = {
            "title": f"MiMo Sentinel — {threat.level.value.upper()}",
            "description": threat.description,
            "color": {"critical": 0xFF0000, "high": 0xFF6600, "medium": 0xFFAA00}.get(
                threat.level.value, 0x3498DB
            ),
            "fields": [
                {"name": "Agent", "value": threat.agent, "inline": True},
                {"name": "Chain", "value": threat.chain, "inline": True},
                {"name": "Impact", "value": f"${threat.impact_usd:,.0f}", "inline": True},
                {"name": "Confidence", "value": f"{threat.confidence:.0%}", "inline": True},
            ],
        }
        try:
            async with httpx.AsyncClient() as client:
                await client.post(self.config.alerts.discord_webhook_url, json={"embeds": [embed]})
        except Exception as e:
            logger.error(f"Discord alert failed: {e}")
