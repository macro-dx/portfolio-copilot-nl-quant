from __future__ import annotations

from pydantic import BaseModel, Field


class RawSQLRequest(BaseModel):
    sql: str = Field(..., min_length=3, max_length=1000)


class NLQueryRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=320)
    access_code: str = Field(..., min_length=1, max_length=64)
