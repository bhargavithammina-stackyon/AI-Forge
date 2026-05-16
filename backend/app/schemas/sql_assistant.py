from pydantic import BaseModel, Field


class SQLConnectionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    host: str = Field(..., min_length=1, max_length=255)
    port: int = Field(default=5432, ge=1, le=65535)
    username: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=255)
    database_name: str = Field(..., min_length=1, max_length=255)
    ssl_mode: str = Field(default="require", pattern="^(disable|allow|prefer|require|verify-ca|verify-full)$")


class SQLConnectionResponse(BaseModel):
    id: str
    name: str
    host: str
    port: int
    username: str
    database_name: str
    ssl_mode: str
    created_at: str
    updated_at: str


class SQLAskRequest(BaseModel):
    connection_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1, max_length=4000)
    max_rows: int = Field(default=100, ge=1, le=500)


class SQLQueryResult(BaseModel):
    columns: list[str]
    rows: list[dict]
    row_count: int


class SQLAskResponse(BaseModel):
    model: str
    question: str
    generated_sql: str
    answer: str
    result: SQLQueryResult
    intermediate_steps: list[dict]
