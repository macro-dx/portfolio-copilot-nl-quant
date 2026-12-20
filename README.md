# Portfolio Co-Pilot (NL-to-Quant Engine)

Natural-language-to-SQL portfolio analytics workbench translating plain-English PM questions into validated read-only SQLite SQL queries against a `$250.0M` multi-asset ledger. Enforces strict read-only SQL guardrails blocking DDL/DML/stacked injection attacks and verifies numerical accuracy with a 10-case CI eval harness.

## Quick Start

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
python backend/scripts/generate_snapshots.py
python backend/evals/run_evals.py
pytest -q
uvicorn app.main:app --app-dir backend --reload --port 8000
```
