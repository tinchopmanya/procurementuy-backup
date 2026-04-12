from __future__ import annotations

import argparse
import logging

from procurement_db.session import db_session_manager
from procurement_utils.settings import get_settings
from worker.download_queue import DownloadQueueExecutionService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Execute governed download queue for procurement_uy")
    parser.add_argument("--limit", type=int, default=10, help="Maximo de decisiones a reclamar y ejecutar")
    parser.add_argument("--worker-name", default="execute_download_queue", help="Nombre logico del worker para claim")
    return parser


def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args()
    result = DownloadQueueExecutionService(
        session_manager=db_session_manager,
        worker_name=args.worker_name,
    ).run(limit=args.limit)
    print(
        f"claimed={result.claimed} executed={result.executed} completed={result.completed} "
        f"failed={result.failed} blocked={result.blocked} deferred={result.deferred} partial={result.partial}"
    )


if __name__ == "__main__":
    main()
