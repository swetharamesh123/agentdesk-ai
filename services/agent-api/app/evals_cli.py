"""CLI: python -m app.evals_cli [--min-pass-rate 0.85]"""
import argparse
import json
import sys

from .db import SessionLocal, init_db
from .evals import run_evals
from .seed import seed_all


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-pass-rate", type=float, default=0.0)
    args = parser.parse_args()
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
        out = run_evals(db)
    finally:
        db.close()
    print(json.dumps(out["metrics"], indent=2))
    failed = [r for r in out["results"] if not r["passed"]]
    for r in failed:
        print(f"FAIL {r['id']} [{r['category']}] {r['query']} tools={r['tools_used']}")
    if out["metrics"]["pass_rate"] < args.min_pass_rate:
        print(f"Eval gate failed: pass_rate {out['metrics']['pass_rate']} < {args.min_pass_rate}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
