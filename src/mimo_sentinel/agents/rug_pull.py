"""Rug Pull Sentinel — detects token rug pulls."""

from mimo_sentinel.agents.base import BaseAgent
from mimo_sentinel.core.threat import Threat, ThreatLevel


SYSTEM_PROMPT = """You are a DeFi security analyst specializing in rug pull detection.

Given a token's recent activity, classify rug pull risk. Look for:
1. LP token removal >60% of total
2. Owner mint of new supply
3. Renounce ownership reverted
4. Hidden mint function called
5. Honeypot trap (sells fail)
6. Tax wallet drain

Respond ONLY with valid JSON:
{
  "is_rug": boolean,
  "confidence": 0.0-1.0,
  "rug_type": "lp_drain|owner_mint|honeypot|tax_drain|none",
  "estimated_loss_usd": number,
  "reasoning": "brief explanation"
}"""


class RugPullAgent(BaseAgent):
    name = "rug_pull"

    async def scan(self, target: dict) -> list[Threat]:
        lp_drain_pct = target.get("lp_drain_pct", 0)
        owner_mint = target.get("owner_mint_24h", 0)
        if lp_drain_pct < self.config.thresholds.rug_pull_lp_drain_pct and owner_mint == 0:
            return []

        prompt = f"""Token: {target.get('token_address')}
Chain: {target.get('chain')}
Symbol: {target.get('symbol', 'UNKNOWN')}
LP drain (24h): {lp_drain_pct}%
LP value before: ${target.get('lp_before_usd', 0):,.0f}
LP value now: ${target.get('lp_now_usd', 0):,.0f}
Owner mint events 24h: {owner_mint}
Holders count: {target.get('holders', 0)}
Renounced: {target.get('renounced', False)}
Top holder share: {target.get('top_holder_pct', 0)}%

Is this a rug pull?"""

        result = await self.classify_with_mimo(SYSTEM_PROMPT, prompt)

        if not result.get("is_rug"):
            return []

        confidence = float(result.get("confidence", 0))
        if confidence < 0.6:
            return []

        level = ThreatLevel.CRITICAL if confidence >= 0.85 else ThreatLevel.HIGH

        return [Threat(
            agent=self.name,
            level=level,
            description=f"Rug pull ({result.get('rug_type', 'unknown')}): {result.get('reasoning', '')}",
            chain=target.get("chain", "unknown"),
            target_address=target.get("token_address"),
            impact_usd=float(result.get("estimated_loss_usd", 0)),
            confidence=confidence,
            raw_data=result,
        )]
