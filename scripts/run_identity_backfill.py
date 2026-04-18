from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path


def _bootstrap_repo_pythonpath() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    python_paths = [
        repo_root / "apps" / "api",
        repo_root / "apps" / "worker",
        repo_root / "libs" / "contracts" / "src",
        repo_root / "libs" / "db" / "src",
        repo_root / "libs" / "utils" / "src",
    ]
    for path in reversed(python_paths):
        path_str = str(path)
        if path_str not in sys.path:
            sys.path.insert(0, path_str)


_bootstrap_repo_pythonpath()

from app.services.identity_backfill import IdentityBackfillResult, IdentityBackfillService  # noqa: E402
from procurement_db.session import db_session_manager  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the v3.1 supplier identity backfill safely.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Write the backfill changes to the database.")
    mode.add_argument("--dry-run", action="store_true", help="Preview the backfill without writing changes.")
    parser.add_argument("--limit", type=int, default=None, help="Process at most N suppliers.")
    parser.add_argument("--supplier-id", type=str, default=None, help="Process a single supplier UUID.")
    parser.add_argument("--verbose", action="store_true", help="Print the execution plan before running.")
    return parser


def parse_supplier_id(raw_value: str | None) -> uuid.UUID | None:
    if raw_value is None:
        return None
    try:
        return uuid.UUID(raw_value)
    except ValueError as exc:
        raise SystemExit(f"Invalid --supplier-id value: {raw_value}") from exc


def summarize_result(result: IdentityBackfillResult) -> dict[str, int | bool]:
    return {
        "applied": result.applied,
        "suppliers_seen": result.suppliers_seen,
        "entities_created": result.entities_created,
        "entities_existing": result.entities_existing,
        "supplier_views_created": result.supplier_views_created,
        "supplier_views_existing": result.supplier_views_existing,
        "identifiers_created": result.identifiers_created,
        "identifiers_existing": result.identifiers_existing,
        "ambiguous_identifiers_skipped": result.ambiguous_identifiers_skipped,
        "conflicts_created": result.conflicts_created,
        "conflicts_existing": result.conflicts_existing,
        "invalid_identifiers_skipped": result.invalid_identifiers_skipped,
        "errors": result.errors,
    }


def run_identity_backfill(
    *,
    apply: bool,
    limit: int | None = None,
    supplier_id: uuid.UUID | None = None,
    verbose: bool = False,
    session_manager=None,
) -> IdentityBackfillResult:
    session_manager = session_manager or db_session_manager
    if verbose:
        plan = {
            "mode": "apply" if apply else "dry-run",
            "limit": limit,
            "supplier_id": str(supplier_id) if supplier_id is not None else None,
        }
        print("identity_backfill_plan=" + json.dumps(plan, sort_keys=True))
    service = IdentityBackfillService(session_manager)
    result = service.backfill_from_suppliers(apply=apply, limit=limit, supplier_id=supplier_id)
    print("identity_backfill_summary=" + json.dumps(summarize_result(result), sort_keys=True))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    apply = bool(args.apply)
    supplier_id = parse_supplier_id(args.supplier_id)
    run_identity_backfill(
        apply=apply,
        limit=args.limit,
        supplier_id=supplier_id,
        verbose=args.verbose,
    )
    if not apply:
        print("identity_backfill_notice=dry-run completed without database writes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
