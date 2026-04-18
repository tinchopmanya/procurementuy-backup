from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
APPS_API_SRC = ROOT / "apps" / "api"
LIBS_DB_SRC = ROOT / "libs" / "db" / "src"
LIBS_UTILS_SRC = ROOT / "libs" / "utils" / "src"
for path in (APPS_API_SRC, LIBS_DB_SRC, LIBS_UTILS_SRC):
    resolved = str(path)
    if resolved not in sys.path:
        sys.path.insert(0, resolved)

from app.services.graph_projection import GraphProjectionService
from procurement_db.session import db_session_manager
from procurement_utils.neo4j import neo4j_client


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reproject procurement graph v3.1 onto Neo4j")
    parser.add_argument("--limit-tenders", type=int, default=None)
    parser.add_argument("--reset", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    result = GraphProjectionService(db_session_manager, neo4j_client).reload_projection(
        reset=args.reset,
        limit_tenders=args.limit_tenders,
    )
    print(f"graph_reprojection_summary={json.dumps(result.__dict__, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
