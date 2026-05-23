"""Oracle Guard Sentinel — detects oracle manipulation."""

from mimo_sentinel.agents.base import BaseAgent
from mimo_sentinel.core.threat import Threat, ThreatLevel


SYSTEM_PROMPT = """You are a DeFi security analyst specializing in oracle manipulation detection.

Analyze price feed data for signs of oracle manipulation. Look for:
1. Price deviation >5% between DEX spot and oracle price
2. Sudden price spike followed by crash
3. Low-liquidity pool used as price source
4. TWAP manipulation via large swaps
5. Stale oracle data during volatility

Respond ONLY with valid JSON:
{
  "is_manipulation": boolean,
  "confidence": 0.0-1.0,
  "manipulation_type": "price_deviation|twap_drain|stale_oracle|none",
  "estimated_impact_usd": number,
  "reasoning": "brief explanation"
}"""


class OracleGuardAgent(BaseAgent):
    name = "oracle_guard"

    async def scan(self, target: dict) -> list[Threat]:
        deviation = abs(target.get("price_deviation_pct", 0))
        if deviation < self.config.thresholds.oracle_price_deviation_pct:
            return []

        prompt = f"""Token: {target.get('token_address')}
Chain: {target.get('chain')}
Oracle price: ${target.get('oracle_price', 0):,.4f}
Spot price: ${target.get('spot_price', 0):,.4f}
Deviation: {deviation}%
Oracle source: {target.get('oracle_source', 'unknown')}
Spot pool liquidity: ${target.get('spot_liquidity', 0):,.0f}
24h volume: ${target.get('volume_24h', 0):,.0f}

Is this oracle manipulation?"""

        result = await self.classify_with_mimo(SYSTEM_PROMPT, prompt)

        if not result.get("is_manipulation"):
            return []

        confidence = float(result.get("confidence", 0))
        if confidence < 0.6:
            return []

        level = ThreatLevel.CRITICAL if confidence >= 0.85 else ThreatLevel.HIGH

        return [Threat(
            agent=self.name,
            level=level,
            description=f"Oracle manipulation ({result.get('manipulation_type', '')}): {result.get('reasoning', '')}",
            chain=target.get("chain", "unknown"),
            target_address=target.get("token_address"),
            impact_usd=float(result.get("estimated_impact_usd", 0)),
            confidence=confidence,
            raw_data=result,
        )]
