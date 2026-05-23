"""Flash Loan Sentinel — detects flash loan attacks."""

from mimo_sentinel.agents.base import BaseAgent
from mimo_sentinel.core.threat import Threat, ThreatLevel


SYSTEM_PROMPT = """You are a DeFi security analyst specializing in flash loan attack detection.

Given a transaction trace, analyze whether it represents a flash loan attack. A flash loan attack typically:
1. Borrows large amount in a single transaction
2. Manipulates price (swap, oracle, AMM imbalance)
3. Profits from price discrepancy
4. Repays loan in same transaction

Respond ONLY with valid JSON:
{
  "is_attack": boolean,
  "confidence": 0.0-1.0,
  "attack_type": "price_manipulation|reentrancy|arbitrage|none",
  "estimated_profit_usd": number,
  "reasoning": "brief explanation"
}"""


class FlashLoanAgent(BaseAgent):
    name = "flash_loan"

    async def scan(self, target: dict) -> list[Threat]:
        """Analyze a transaction for flash loan attack signatures."""
        borrow_usd = target.get("borrow_usd", 0)
        if borrow_usd < self.config.thresholds.flash_loan_min_borrow_usd:
            return []

        prompt = f"""Transaction: {target.get('tx_hash')}
Chain: {target.get('chain')}
Borrowed: ${borrow_usd:,.0f}
Tokens: {', '.join(target.get('tokens', []))}
Pool interactions: {target.get('pool_count', 0)}
Net profit: ${target.get('profit_usd', 0):,.0f}
Calls: {target.get('call_count', 0)}

Is this a flash loan attack?"""

        result = await self.classify_with_mimo(SYSTEM_PROMPT, prompt)

        if not result.get("is_attack"):
            return []

        confidence = float(result.get("confidence", 0))
        if confidence < 0.6:
            return []

        # Map confidence to threat level
        if confidence >= 0.9:
            level = ThreatLevel.CRITICAL
        elif confidence >= 0.75:
            level = ThreatLevel.HIGH
        else:
            level = ThreatLevel.MEDIUM

        return [Threat(
            agent=self.name,
            level=level,
            description=f"Flash loan attack ({result.get('attack_type', 'unknown')}): {result.get('reasoning', '')}",
            chain=target.get("chain", "unknown"),
            tx_hash=target.get("tx_hash"),
            impact_usd=float(result.get("estimated_profit_usd", 0)),
            confidence=confidence,
            raw_data=result,
        )]
