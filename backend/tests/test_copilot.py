from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from evals.run_evals import run_eval_suite


def test_ten_case_security_and_math_evals():
    summary = run_eval_suite()
    assert summary["total"] == 10
    assert summary["passed"] == 10
    assert summary["pass_rate_pct"] == 100.0


def test_sql_endpoint_blocks_injection_and_allows_select():
    client = TestClient(app)
    r_bad = client.post("/api/sql", json={"sql": "DROP TABLE positions;"})
    assert r_bad.status_code == 400
    assert r_bad.headers.get("X-SQL-Sandbox") == "read-only"

    r_ok = client.post("/api/sql", json={"sql": "SELECT COUNT(*) AS cnt FROM positions;"})
    assert r_ok.status_code == 200
    assert r_ok.json()["rows"][0][0] == 12


def test_nl_query_requires_valid_code():
    client = TestClient(app)
    r = client.post("/api/query", json={"question": "Show top 5 positions by weight", "access_code": "WRONG"})
    assert r.status_code == 403
