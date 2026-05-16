import asyncio
import logging
import re
from typing import Any, AsyncIterator
from urllib.parse import quote_plus

from langchain_community.utilities import SQLDatabase
from sqlalchemy import create_engine, text

from app.ai.chains.sql_chain import generate_sql_query, stream_result_explanation
from app.core.config import settings
from app.db.sql_connection_repository import (
    create_sql_connection,
    delete_sql_connection,
    get_sql_connection_credentials,
    list_sql_connections,
)
from app.schemas.sql_assistant import SQLAskResponse, SQLConnectionCreateRequest, SQLConnectionResponse, SQLQueryResult


logger = logging.getLogger(__name__)


class SQLAssistantService:
    _blocked_pattern = re.compile(
        r"\b(insert|update|delete|drop|truncate|alter|create|grant|revoke|execute|exec|call)\b",
        re.IGNORECASE,
    )

    def _crypto_key(self) -> str:
        return settings.sql_connection_crypto_key or settings.jwt_secret_key

    def _build_connection_uri(self, credentials: dict[str, Any]) -> str:
        username = quote_plus(str(credentials["username"]))
        password = quote_plus(str(credentials["password"]))
        host = str(credentials["host"])
        port = int(credentials["port"])
        database_name = str(credentials["database_name"])
        ssl_mode = str(credentials.get("ssl_mode") or "prefer")
        return f"postgresql+psycopg2://{username}:{password}@{host}:{port}/{database_name}?sslmode={ssl_mode}"

    def _sanitize_sql(self, generated_sql: str) -> str:
        sql_text = generated_sql.strip().rstrip(";")
        if not sql_text:
            raise ValueError("Failed to generate SQL query")

        if self._blocked_pattern.search(sql_text):
            raise ValueError("Generated SQL contains blocked keywords")

        normalized = re.sub(r"\s+", " ", sql_text).strip().lower()
        if not (normalized.startswith("select ") or normalized.startswith("with ")):
            raise ValueError("Only SELECT queries are allowed")

        statements = [segment.strip() for segment in sql_text.split(";") if segment.strip()]
        if len(statements) != 1:
            raise ValueError("Only a single SQL statement is allowed")

        return sql_text

    def _ensure_limit(self, sql_text: str, max_rows: int) -> str:
        if re.search(r"\blimit\b", sql_text, flags=re.IGNORECASE):
            return sql_text
        return f"{sql_text} LIMIT {max_rows}"

    def _execution_sql(self, sql_text: str, max_rows: int) -> str:
        # Apply a hard upper bound regardless of model-provided LIMIT.
        return f"SELECT * FROM ({sql_text}) AS _safe_query LIMIT {max_rows}"

    def _run_query_sync(self, connection_uri: str, sql_text: str) -> tuple[list[str], list[dict[str, Any]]]:
        engine = create_engine(connection_uri, pool_pre_ping=True)
        try:
            with engine.connect() as conn:
                result = conn.execute(text(sql_text))
                columns = list(result.keys())
                rows = [dict(row._mapping) for row in result.fetchall()]
                return columns, rows
        finally:
            engine.dispose()

    async def create_connection(self, user_id: str, payload: SQLConnectionCreateRequest) -> SQLConnectionResponse:
        row = await create_sql_connection(
            user_id=user_id,
            name=payload.name,
            host=payload.host,
            port=payload.port,
            username=payload.username,
            password=payload.password,
            database_name=payload.database_name,
            ssl_mode=payload.ssl_mode,
            crypto_key=self._crypto_key(),
        )
        return SQLConnectionResponse(**row)

    async def get_connections(self, user_id: str) -> list[SQLConnectionResponse]:
        rows = await list_sql_connections(user_id)
        return [SQLConnectionResponse(**row) for row in rows]

    async def remove_connection(self, user_id: str, connection_id: str) -> bool:
        return await delete_sql_connection(user_id, connection_id)

    async def ask_question(self, user_id: str, connection_id: str, question: str, max_rows: int) -> SQLAskResponse:
        credentials = await get_sql_connection_credentials(
            user_id=user_id,
            connection_id=connection_id,
            crypto_key=self._crypto_key(),
        )
        if not credentials:
            raise ValueError("Database connection not found")

        connection_uri = self._build_connection_uri(credentials)

        try:
            db = SQLDatabase.from_uri(connection_uri)
            generated_sql, active_model = generate_sql_query(question=question, db=db)
            safe_sql = self._sanitize_sql(generated_sql)
            safe_sql = self._ensure_limit(safe_sql, max_rows=max_rows)
            execution_sql = self._execution_sql(safe_sql, max_rows=max_rows)
            columns, rows = await asyncio.to_thread(self._run_query_sync, connection_uri, execution_sql)
        except ValueError:
            raise
        except Exception as exc:
            logger.error("Failed to generate/execute read-only SQL")
            raise ValueError("Failed to execute read-only SQL query") from exc

        llm, messages, _ = await stream_result_explanation(
            question=question,
            generated_sql=safe_sql,
            rows=rows,
        )
        summary = llm.invoke(messages)
        answer = summary.content if isinstance(summary.content, str) else str(summary.content)

        return SQLAskResponse(
            model=active_model,
            question=question,
            generated_sql=safe_sql,
            answer=answer,
            result=SQLQueryResult(columns=columns, rows=rows, row_count=len(rows)),
            intermediate_steps=[
                {"step": "return_intermediate_steps", "value": True},
                {"step": "generated_sql", "value": safe_sql},
                {"step": "executed", "row_count": len(rows)},
            ],
        )

    async def stream_question_events(
        self,
        user_id: str,
        connection_id: str,
        question: str,
        max_rows: int,
    ) -> AsyncIterator[dict[str, Any]]:
        credentials = await get_sql_connection_credentials(
            user_id=user_id,
            connection_id=connection_id,
            crypto_key=self._crypto_key(),
        )
        if not credentials:
            raise ValueError("Database connection not found")

        connection_uri = self._build_connection_uri(credentials)

        try:
            db = SQLDatabase.from_uri(connection_uri)
            generated_sql, active_model = generate_sql_query(question=question, db=db)
            safe_sql = self._sanitize_sql(generated_sql)
            safe_sql = self._ensure_limit(safe_sql, max_rows=max_rows)
            execution_sql = self._execution_sql(safe_sql, max_rows=max_rows)
            columns, rows = await asyncio.to_thread(self._run_query_sync, connection_uri, execution_sql)
        except ValueError:
            raise
        except Exception as exc:
            logger.error("Failed to generate/execute streaming read-only SQL")
            raise ValueError("Failed to execute read-only SQL query") from exc

        llm, messages, _ = await stream_result_explanation(
            question=question,
            generated_sql=safe_sql,
            rows=rows,
        )

        answer_parts: list[str] = []
        if hasattr(llm, "astream"):
            async for chunk in llm.astream(messages):
                delta = getattr(chunk, "content", "")
                if isinstance(delta, list):
                    delta = "".join(str(part) for part in delta)
                if not isinstance(delta, str):
                    delta = str(delta)
                if not delta:
                    continue
                answer_parts.append(delta)
                yield {"event": "chunk", "data": {"delta": delta}}
        else:
            result = llm.invoke(messages)
            delta = result.content if isinstance(result.content, str) else str(result.content)
            answer_parts.append(delta)
            yield {"event": "chunk", "data": {"delta": delta}}

        response = SQLAskResponse(
            model=active_model,
            question=question,
            generated_sql=safe_sql,
            answer="".join(answer_parts).strip(),
            result=SQLQueryResult(columns=columns, rows=rows, row_count=len(rows)),
            intermediate_steps=[
                {"step": "return_intermediate_steps", "value": True},
                {"step": "generated_sql", "value": safe_sql},
                {"step": "executed", "row_count": len(rows)},
            ],
        )
        yield {"event": "done", "data": response.model_dump(mode="json")}


sql_assistant_service = SQLAssistantService()
