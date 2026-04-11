from __future__ import annotations

import argparse

from procurement_db.session import db_session_manager
from worker.workflow_tasks import RefreshWorkflowTasksService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Refresh deterministic workflow tasks from alerts and score")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of tenders to inspect")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = RefreshWorkflowTasksService(db_session_manager).run(limit=args.limit)
    print(f"tenders_seen={result.tenders_seen} tasks_written={result.tasks_written}")


if __name__ == "__main__":
    main()
