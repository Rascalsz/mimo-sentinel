"""Whale Tracker Sentinel — monitors large wallet movements."""

from mimo_sentinel.agents.base import BaseAgent
from mimo_sentinel.core.threat import Threat, ThreatLevel


SYSTEM_PROMPT = """You are a blockchain forensics analyst specializing in whale movement analysis.

Analyze a large transfer and determine its market impact. Consider:
1. Transfer to CEX (potential dump)
2. Transfer from cold wallet to DeFi (potential positioning)
3. Known accumulation pattern
4. Timing relative to market events
5. Historical behavior of this wallet

Respond ONLY with valid JSON:
{
  "is_significant": boolean,
  "confidence": 0.0-1.0,
  "movement_type": "cex_deposit|cex_withdraw|defi_position|accumulation|distribution|none",
  "predicted_impact": "bullish|bearish|neutral",
  "reasoning": "brief explanation"
}"""


class WhaleTrackerAgent(BaseAgent):
    name = "whale_tracker"

    async def scan(self, target: dict) -> list[Threat]:
        amount_usd = target.get("amount_usd", 0)
        if amount_usd < self.config.thresholds.whale_min_movement_usd:
            return []

        prompt = f"""Transfer detected:
From: {target.get('from')}
To: {target.get('to')}
Amount: ${amount_usd:,.0f}
Token: {target.get('token', 'ETH')}
Chain: {target.get('chain')}
From label: {target.get('from_label', 'unknown')}
To label: {target.get('to_label', 'unknown')}
Wallet age: {target.get('wallet_age_days', 0)} days
Previous tx count: {target.get('tx_count', 0)}

Is this significant for market impact?"""

        result = await self.classify_with_mimo(SYSTEM_PROMPT, prompt)

        if not result.get("is_significant"):
            return []

        confidence = float(result.get("confidence", 0))
        if confidence < 0.5:
            return []

        if result.get("predicted_impact") == "bearish" and confidence >= 0.8:
            level = ThreatLevel.HIGH
        elif result.get("predicted_impact") == "bearish":
            level = ThreatLevel.MEDIUM
        else:
            level = ThreatLevel.LOW

        return [Threat(
            agent=self.name,
            level=level,
            description=f"Whale {result.get('movement_type', '')}: {result.get('reasoning', '')}",
            chain=target.get("chain", "unknown"),
            target_address=target.get("from"),
            impact_usd=amount_usd,
            confidence=confidence,
            raw_data=result,
        )]
