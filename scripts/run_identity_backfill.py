from __future__ import annotations

import sys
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

from app.cli.identity_backfill import main, run_identity_backfill  # noqa: E402,F401


if __name__ == "__main__":
    raise SystemExit(main())
