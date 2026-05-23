"""Signal Aggregator — combines all agent outputs into a final threat score."""

from mimo_sentinel.agents.base import BaseAgent
from mimo_sentinel.core.threat import Threat, ThreatLevel


SYSTEM_PROMPT = """You are a crypto threat signal aggregator. Given threats from multiple agents, produce a unified threat assessment.

Consider:
1. Corroborating evidence from multiple agents increases confidence
2. Conflicting signals reduce confidence
3. Time decay — older signals matter less
4. Dollar impact as severity multiplier

Respond ONLY with valid JSON:
{
  "overall_score": 0-100,
  "verdict": "safe|monitor|alert|critical|evacuate",
  "primary_risk": "description",
  "recommended_action": "action to take",
  "reasoning": "brief explanation"
}"""


class SignalAggregatorAgent(BaseAgent):
    name = "signal_aggregator"

    async def aggregate(self, threats: list[Threat]) -> dict:
        """Combine all threats into a final assessment."""
        if not threats:
            return {
                "overall_score": 0,
                "verdict": "safe",
                "primary_risk": "none",
                "recommended_action": "no action needed",
            }

        # Weight by level
        level_weights = {
            ThreatLevel.INFO: 1,
            ThreatLevel.LOW: 5,
            ThreatLevel.MEDIUM: 15,
            ThreatLevel.HIGH: 30,
            ThreatLevel.CRITICAL: 50,
        }

        summary_lines = []
        total_score = 0
        for t in threats:
            w = level_weights.get(t.level, 0)
            total_score += w * t.confidence
            summary_lines.append(
                f"[{t.level.value.upper()}] {t.agent} ({t.confidence:.0%}): "
                f"{t.description} | impact: ${t.impact_usd:,.0f}"
            )

        prompt = f"""Active threats ({len(threats)}):
{chr(10).join(summary_lines)}

Combined raw score: {total_score:.1f}

Produce unified threat assessment."""

        result = await self.classify_with_mimo(SYSTEM_PROMPT, prompt)

        # Merge computed score with MiMo assessment
        result.setdefault("overall_score", min(int(total_score), 100))
        return result

    async def scan(self, target: dict) -> list[Threat]:
        """Not used — aggregation is via aggregate()."""
        return []
