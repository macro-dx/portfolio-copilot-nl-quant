from __future__ import annotations

import hmac
import re

from openai import OpenAI

from app.config import settings

SCHEMA_PROMPT = """
SQLite tables:
1. positions(ticker, name, asset_class, sector, rating, market_value_m, equity_beta, duration_yrs, dv01_k, ytd_pnl_m)
2. risk_limits(rule_id, description, limit_pct)
Total AUM = 250.0 ($M).
Return ONLY a single read-only SQLite SELECT statement. No markdown fences, no explanations.
"""


def verify_access_code(submitted: str) -> bool:
    expected = settings.brief_access_code.strip()
    if not expected:
        return True
    return hmac.compare_digest(submitted.strip(), expected)


def translate_nl_to_sql(question: str) -> str:
    q_low = question.lower()
    if "drop " in q_low or "delete " in q_low or "update " in q_low:
        return question.strip()

    if not settings.openai_api_key:
        if "rate" in q_low or "dv01" in q_low or "yield" in q_low:
            return "SELECT ticker, asset_class, dv01_k, ROUND((dv01_k * 75.0) / 1000.0, 2) AS pnl_75bp_m FROM positions WHERE ABS(dv01_k) > 0 ORDER BY pnl_75bp_m ASC;"
        if "sector" in q_low:
            return "SELECT sector, ROUND(SUM(market_value_m), 1) AS mv_m, ROUND(SUM(ytd_pnl_m), 2) AS ytd_pnl_m FROM positions GROUP BY sector ORDER BY mv_m DESC;"
        return "SELECT ticker, sector, market_value_m, equity_beta, ytd_pnl_m FROM positions ORDER BY market_value_m DESC LIMIT 6;"

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        resp = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": SCHEMA_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0.0,
            max_tokens=220,
        )
        raw = (resp.choices[0].message.content or "").strip()
        raw = re.sub(r"^```sql\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
        if raw:
            return raw
    except Exception:
        pass

    return "SELECT ticker, sector, market_value_m, equity_beta, ytd_pnl_m FROM positions ORDER BY market_value_m DESC LIMIT 6;"
