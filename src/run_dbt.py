"""
Run dbt with the warehouse credentials from .env (works on Windows, Mac, Linux).

    python src/run_dbt.py build          # seeds + snapshots + models + tests
    python src/run_dbt.py test
    python src/run_dbt.py docs generate
    python src/run_dbt.py docs serve

Any arguments are passed straight to dbt.
"""
import os
import sys

import config  # noqa: F401  (importing config loads .env into the environment)
from config import PROJECT_ROOT

DBT_DIR = PROJECT_ROOT / "dbt_project"


def main() -> int:
    from dbt.cli.main import dbtRunner

    args = sys.argv[1:] or ["build"]
    os.chdir(DBT_DIR)
    result = dbtRunner().invoke(args + ["--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)])
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
