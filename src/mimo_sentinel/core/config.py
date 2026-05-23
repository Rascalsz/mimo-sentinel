"""Configuration loader for MiMo Sentinel."""

import os
from pathlib import Path
from dataclasses import dataclass, field

import yaml


@dataclass
class MiMoConfig:
    api_key: str = ""
    model: str = "xiaomi/mimo-v2.5-pro"
    base_url: str = "https://api.xiaomimimo.com"
    max_tokens: int = 4096
    temperature: float = 0.1


@dataclass
class ChainConfig:
    name: str = "ethereum"
    rpc_url: str = "https://eth.llamarpc.com"
    chain_id: int = 1
    block_time: float = 12.0


@dataclass
class ThresholdConfig:
    flash_loan_min_borrow_usd: float = 100_000
    rug_pull_lp_drain_pct: float = 60.0
    oracle_price_deviation_pct: float = 5.0
    whale_min_movement_usd: float = 500_000


@dataclass
class AlertConfig:
    telegram_enabled: bool = False
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_enabled: bool = False
    discord_webhook_url: str = ""


@dataclass
class Config:
    mimo: MiMoConfig = field(default_factory=MiMoConfig)
    chains: list[ChainConfig] = field(default_factory=lambda: [ChainConfig()])
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    alerts: AlertConfig = field(default_factory=AlertConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Config":
        """Load config from YAML file."""
        path = Path(path)
        if not path.exists():
            return cls()

        with open(path) as f:
            raw = yaml.safe_load(f) or {}

        config = cls()

        # MiMo config
        if mimo_raw := raw.get("mimo"):
            config.mimo = MiMoConfig(
                api_key=mimo_raw.get("api_key", os.getenv("MIMO_API_KEY", "")),
                model=mimo_raw.get("model", "xiaomi/mimo-v2.5-pro"),
                base_url=mimo_raw.get("base_url", "https://api.xiaomimimo.com"),
                max_tokens=mimo_raw.get("max_tokens", 4096),
                temperature=mimo_raw.get("temperature", 0.1),
            )

        # Chains
        if chains_raw := raw.get("chains"):
            config.chains = []
            for name, chain_data in chains_raw.items():
                config.chains.append(ChainConfig(
                    name=name,
                    rpc_url=chain_data.get("rpc_url", ""),
                    chain_id=chain_data.get("chain_id", 1),
                    block_time=chain_data.get("block_time", 12.0),
                ))

        # Thresholds
        if thresh_raw := raw.get("thresholds"):
            fl = thresh_raw.get("flash_loan", {})
            rp = thresh_raw.get("rug_pull", {})
            og = thresh_raw.get("oracle_guard", {})
            wt = thresh_raw.get("whale_tracker", {})
            config.thresholds = ThresholdConfig(
                flash_loan_min_borrow_usd=fl.get("min_borrow_usd", 100_000),
                rug_pull_lp_drain_pct=rp.get("lp_drain_pct", 60.0),
                oracle_price_deviation_pct=og.get("price_deviation_pct", 5.0),
                whale_min_movement_usd=wt.get("min_movement_usd", 500_000),
            )

        # Alerts
        if alerts_raw := raw.get("alerts"):
            tg = alerts_raw.get("telegram", {})
            dc = alerts_raw.get("discord", {})
            config.alerts = AlertConfig(
                telegram_enabled=tg.get("enabled", False),
                telegram_bot_token=tg.get("bot_token", os.getenv("TELEGRAM_BOT_TOKEN", "")),
                telegram_chat_id=tg.get("chat_id", os.getenv("TELEGRAM_CHAT_ID", "")),
                discord_enabled=dc.get("enabled", False),
                discord_webhook_url=dc.get("webhook_url", ""),
            )

        return config
