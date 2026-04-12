from __future__ import annotations

import argparse
import logging

from app.services.discovery import DiscoveryGovernanceService
from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Probe discovery catalog resources and persist lightweight metadata")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of resources to probe")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = DiscoveryGovernanceService(db_session_manager).probe_resources(limit=args.limit)
    print(
        f"status={result.status} "
        f"datasets_seen={result.datasets_seen} "
        f"resources_seen={result.resources_seen} "
        f"resources_changed={result.resources_changed}"
    )


if __name__ == "__main__":
    main()
