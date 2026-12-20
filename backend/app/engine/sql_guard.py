from __future__ import annotations

import re
from typing import Tuple

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


def validate_read_only_sql(sql: str) -> Tuple[bool, str]:
    """
    Strict read-only SQLite validator:
      - Must be a single statement (no stacked semicolons)
      - Must begin with SELECT or WITH
      - Rejects all DDL/DML/PRAGMA/ATTACH keywords
    """
    cleaned = sql.strip()
    if not cleaned:
        return False, "Empty SQL statement."

    # Allow a single trailing semicolon, reject stacked statements
    body = cleaned[:-1].strip() if cleaned.endswith(";") else cleaned
    if ";" in body:
        return False, "Stacked SQL statements (';') are strictly prohibited."

    if "--" in body or "/*" in body:
        return False, "Inline SQL comments are blocked by security policy."

    m = FORBIDDEN_KEYWORDS.search(body)
    if m:
        return False, f"Destructive or write SQL keyword '{m.group(1).upper()}' blocked by read-only guardrail."

    first_word = body.split(None, 1)[0].upper()
    if first_word not in ("SELECT", "WITH"):
        return False, f"Only SELECT/WITH read-only queries are allowed (received '{first_word}')."

    return True, "PASS"
