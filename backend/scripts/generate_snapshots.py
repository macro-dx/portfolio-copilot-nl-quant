from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.engine.portfolio_db import build_copilot_universe  # noqa: E402
from evals.run_evals import run_eval_suite  # noqa: E402


def main() -> None:
    snapshot = build_copilot_universe()
    evals = run_eval_suite()
    snapshot["evals"] = evals
    snapshot["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out_path = PROJECT_ROOT / "frontend" / "data" / "universe.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} | ${snapshot['aum_m']:.1f}M book | evals {evals['passed']}/{evals['total']}")


if __name__ == "__main__":
    main()
