"""MiMo Sentinel CLI."""

import argparse
import asyncio
import json
import sys

from mimo_sentinel.core.config import Config
from mimo_sentinel.core.sentinel import Sentinel


def main():
    parser = argparse.ArgumentParser(prog="mimo-sentinel", description="MiMo Sentinel CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # monitor
    mon = sub.add_parser("monitor", help="Start monitoring a chain")
    mon.add_argument("--chain", default="ethereum", choices=["ethereum", "polygon", "bsc", "base", "arbitrum"])
    mon.add_argument("--config", default="config/config.yaml")

    # scan
    scan = sub.add_parser("scan", help="Scan a token for threats")
    scan.add_argument("address", help="Token address")
    scan.add_argument("--chain", default="ethereum")
    scan.add_argument("--config", default="config/config.yaml")

    # agent
    agent = sub.add_parser("agent", help="Run a specific agent")
    agent.add_argument("name", choices=["flash_loan", "rug_pull", "oracle_guard", "whale_tracker"])
    agent.add_argument("--chain", default="ethereum")

    args = parser.parse_args()

    config = Config.from_yaml(args.config)
    sentinel = Sentinel(config)

    if args.command == "monitor":
        asyncio.run(sentinel.start_monitor(args.chain))

    elif args.command == "scan":
        # Demo scan with placeholder data
        targets = [{"chain": args.chain, "token_address": args.address, "symbol": "???"}]
        result = asyncio.run(sentinel.assess(targets))
        print(json.dumps(result, indent=2))

    elif args.command == "agent":
        agent_inst = sentinel.agents.get(args.name)
        if not agent_inst:
            print(f"Unknown agent: {args.name}", file=sys.stderr)
            sys.exit(1)
        print(f"Agent '{args.name}' ready. Feed it scan data via Python SDK.")


if __name__ == "__main__":
    main()
