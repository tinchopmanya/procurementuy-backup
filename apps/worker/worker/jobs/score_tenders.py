from __future__ import annotations

import argparse

from procurement_db.session import db_session_manager
from worker.tender_scoring import ScoreTendersService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Score tenders with deterministic and explainable rules")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit of tenders to inspect")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = ScoreTendersService(db_session_manager).run(limit=args.limit)
    print(f"tenders_seen={result.tenders_seen} scores_written={result.scores_written}")


if __name__ == "__main__":
    main()
