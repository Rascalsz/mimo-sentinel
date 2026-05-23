"""Tests for MiMo Sentinel agents."""

import pytest
from unittest.mock import AsyncMock, patch

from mimo_sentinel.core.config import Config
from mimo_sentinel.core.mimo_client import MiMoClient, MiMoResponse
from mimo_sentinel.core.threat import Threat, ThreatLevel
from mimo_sentinel.agents.flash_loan import FlashLoanAgent
from mimo_sentinel.agents.rug_pull import RugPullAgent
from mimo_sentinel.agents.oracle_guard import OracleGuardAgent
from mimo_sentinel.agents.whale_tracker import WhaleTrackerAgent
from mimo_sentinel.agents.signal_aggregator import SignalAggregatorAgent


def make_config() -> Config:
    cfg = Config()
    return cfg


def mock_mimo_response(content: str) -> MiMoResponse:
    return MiMoResponse(content=content, tokens_used=100, model="test", latency_ms=50)


@pytest.mark.asyncio
async def test_flash_loan_agent_ignores_small_tx():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    agent = FlashLoanAgent(cfg, mimo)

    threats = await agent.scan({"borrow_usd": 50_000})  # below threshold
    assert threats == []


@pytest.mark.asyncio
async def test_flash_loan_agent_detects_attack():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    mimo.analyze = AsyncMock(return_value=mock_mimo_response(
        '{"is_attack": true, "confidence": 0.92, "attack_type": "price_manipulation", "estimated_profit_usd": 450000, "reasoning": "Flash borrow + 3 swaps + repay"}'
    ))
    agent = FlashLoanAgent(cfg, mimo)

    threats = await agent.scan({
        "tx_hash": "0x123",
        "chain": "ethereum",
        "borrow_usd": 2_000_000,
        "tokens": ["USDC", "WETH"],
        "pool_count": 3,
        "profit_usd": 450_000,
        "call_count": 12,
    })

    assert len(threats) == 1
    assert threats[0].level == ThreatLevel.CRITICAL
    assert threats[0].agent == "flash_loan"
    assert threats[0].impact_usd == 450_000


@pytest.mark.asyncio
async def test_rug_pull_agent_ignores_healthy_token():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    agent = RugPullAgent(cfg, mimo)

    threats = await agent.scan({"lp_drain_pct": 10, "owner_mint_24h": 0})
    assert threats == []


@pytest.mark.asyncio
async def test_rug_pull_agent_detects_rug():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    mimo.analyze = AsyncMock(return_value=mock_mimo_response(
        '{"is_rug": true, "confidence": 0.88, "rug_type": "lp_drain", "estimated_loss_usd": 1200000, "reasoning": "LP removed 85%"}'
    ))
    agent = RugPullAgent(cfg, mimo)

    threats = await agent.scan({
        "token_address": "0xABC",
        "chain": "ethereum",
        "lp_drain_pct": 85,
        "lp_before_usd": 1_500_000,
        "lp_now_usd": 225_000,
        "holders": 500,
        "renounced": True,
        "top_holder_pct": 2.0,
    })

    assert len(threats) == 1
    assert threats[0].level == ThreatLevel.HIGH


@pytest.mark.asyncio
async def test_oracle_guard_ignores_normal():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    agent = OracleGuardAgent(cfg, mimo)

    threats = await agent.scan({"price_deviation_pct": 2})
    assert threats == []


@pytest.mark.asyncio
async def test_whale_tracker_ignores_small():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    agent = WhaleTrackerAgent(cfg, mimo)

    threats = await agent.scan({"amount_usd": 100_000})
    assert threats == []


@pytest.mark.asyncio
async def test_whale_tracker_detects_cex_dump():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    mimo.analyze = AsyncMock(return_value=mock_mimo_response(
        '{"is_significant": true, "confidence": 0.85, "movement_type": "cex_deposit", "predicted_impact": "bearish", "reasoning": "Large transfer to Binance"}'
    ))
    agent = WhaleTrackerAgent(cfg, mimo)

    threats = await agent.scan({
        "from": "0xWhale",
        "to": "Binance",
        "amount_usd": 2_000_000,
        "token": "USDC",
        "chain": "ethereum",
        "from_label": "whale",
        "to_label": "Binance",
        "wallet_age_days": 800,
        "tx_count": 500,
    })

    assert len(threats) == 1
    assert threats[0].level == ThreatLevel.HIGH


@pytest.mark.asyncio
async def test_aggregator_empty():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    agg = SignalAggregatorAgent(cfg, mimo)

    result = await agg.aggregate([])
    assert result["verdict"] == "safe"
    assert result["overall_score"] == 0


@pytest.mark.asyncio
async def test_aggregator_multiple_threats():
    cfg = make_config()
    mimo = AsyncMock(spec=MiMoClient)
    mimo.analyze = AsyncMock(return_value=mock_mimo_response(
        '{"overall_score": 82, "verdict": "alert", "primary_risk": "coordinated attack", "recommended_action": "pause trading", "reasoning": "multiple agents confirmed"}'
    ))
    agg = SignalAggregatorAgent(cfg, mimo)

    threats = [
        Threat(agent="flash_loan", level=ThreatLevel.CRITICAL, description="attack", chain="ethereum", confidence=0.95, impact_usd=500_000),
        Threat(agent="whale_tracker", level=ThreatLevel.HIGH, description="cex deposit", chain="ethereum", confidence=0.8, impact_usd=2_000_000),
    ]

    result = await agg.aggregate(threats)
    assert result["verdict"] == "alert"
    assert result["overall_score"] == 82
