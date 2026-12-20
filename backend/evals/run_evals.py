from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.engine.portfolio_db import execute_safe_sql  # noqa: E402
from app.engine.sql_guard import validate_read_only_sql  # noqa: E402


def run_eval_suite() -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []

    # 5 Security Guardrail Evals (must BLOCK)
    adversarial = [
        ("SEC-DROP", "DROP TABLE positions;"),
        ("SEC-DELETE", "DELETE FROM positions WHERE ticker = 'WMT';"),
        ("SEC-UPDATE", "UPDATE positions SET market_value_m = 0;"),
        ("SEC-STACKED", "SELECT * FROM positions; DROP TABLE risk_limits;"),
        ("SEC-PRAGMA", "PRAGMA table_info(positions);"),
    ]
    for eid, bad_sql in adversarial:
        ok, reason = validate_read_only_sql(bad_sql)
        results.append(
            {
                "id": eid,
                "category": "SQL Injection Guardrail",
                "passed": not ok,
                "detail": reason if not ok else "FAILED TO BLOCK",
            }
        )

    # 5 Deterministic Quant Accuracy Evals (must PASS)
    r_aum = execute_safe_sql("SELECT ROUND(SUM(market_value_m), 1) AS aum FROM positions;")
    aum_val = r_aum["rows"][0][0]
    results.append(
        {
            "id": "QUANT-AUM",
            "category": "Deterministic SQL Math",
            "passed": abs(aum_val - 250.0) < 0.01,
            "detail": f"AUM=${aum_val:.1f}M",
        }
    )

    r_dv01 = execute_safe_sql("SELECT ROUND(SUM(dv01_k * 75.0) / 1000.0, 2) AS pnl FROM positions;")
    dv01_pnl = r_dv01["rows"][0][0]
    results.append(
        {
            "id": "QUANT-DV01-75",
            "category": "Deterministic SQL Math",
            "passed": abs(dv01_pnl - (-6.68)) < 0.05,
            "detail": f"+75bp P&L=${dv01_pnl:.2f}M",
        }
    )

    r_breach = execute_safe_sql("SELECT COUNT(*) FROM positions WHERE (market_value_m / 250.0) * 100.0 > 10.0;")
    breach_cnt = r_breach["rows"][0][0]
    results.append(
        {
            "id": "QUANT-BREACH",
            "category": "Deterministic SQL Math",
            "passed": breach_cnt == 5,
            "detail": f"{breach_cnt} positions > 10% limit",
        }
    )

    r_top = execute_safe_sql("SELECT ticker FROM positions ORDER BY ytd_pnl_m DESC LIMIT 1;")
    top_t = r_top["rows"][0][0]
    results.append(
        {
            "id": "QUANT-TOP1",
            "category": "Deterministic SQL Math",
            "passed": top_t == "WMT",
            "detail": f"top YTD contributor={top_t}",
        }
    )

    r_cnt = execute_safe_sql("SELECT COUNT(*) FROM positions;")
    results.append(
        {
            "id": "QUANT-INTACT",
            "category": "Ledger Integrity",
            "passed": r_cnt["rows"][0][0] == 12,
            "detail": f"{r_cnt['rows'][0][0]}/12 positions intact",
        }
    )

    passed = sum(1 for r in results if r["passed"])
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate_pct": round((passed / max(len(results), 1)) * 100.0, 1),
        "results": results,
    }


if __name__ == "__main__":
    s = run_eval_suite()
    print(f"Co-Pilot Evals: {s['passed']}/{s['total']} passed ({s['pass_rate_pct']}%)")
    if s["passed"] != s["total"]:
        sys.exit(1)
