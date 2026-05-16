import json
import re
from pathlib import Path
from typing import Any

from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.ai.llm import get_chat_llm

SQL_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "sql_system.txt"


def _load_sql_system_prompt() -> str:
    if SQL_PROMPT_PATH.exists():
        content = SQL_PROMPT_PATH.read_text(encoding="utf-8").strip()
        if content:
            return content
    return (
        "You generate one read-only PostgreSQL SQL query from user questions. "
        "Output SQL only."
    )


def _strip_markdown_fences(sql_text: str) -> str:
    cleaned = sql_text.strip()
    cleaned = re.sub(r"^```(?:sql)?\\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\\s*```$", "", cleaned)
    return cleaned.strip()


def _compact_rows(rows: list[dict], max_chars: int = 6000) -> str:
    rendered = json.dumps(rows, ensure_ascii=True, default=str)
    if len(rendered) <= max_chars:
        return rendered
    return rendered[:max_chars] + "..."


def generate_sql_query(
    *,
    question: str,
    db: SQLDatabase,
) -> tuple[str, str]:
    llm, active_model = get_chat_llm()

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", _load_sql_system_prompt()),
            (
                "human",
                "Database dialect: {dialect}\\n"
                "Schema info:\\n{table_info}\\n\\n"
                "Question: {question}\\n"
                "Return only SQL.",
            ),
        ]
    )

    chain = prompt | llm | StrOutputParser()
    sql_text = chain.invoke(
        {
            "dialect": db.dialect,
            "table_info": db.get_table_info(),
            "question": question,
        }
    )
    return _strip_markdown_fences(sql_text), active_model


async def stream_result_explanation(
    *,
    question: str,
    generated_sql: str,
    rows: list[dict],
) -> tuple[Any, list[Any], str]:
    llm, active_model = get_chat_llm()

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a data analyst assistant. Explain SQL results briefly and clearly. "
                "If there are no rows, say so directly.",
            ),
            (
                "human",
                "Question: {question}\\n"
                "Generated SQL: {generated_sql}\\n"
                "Rows JSON: {rows_json}\\n"
                "Provide a concise answer in plain text.",
            ),
        ]
    )

    messages = prompt.format_messages(
        question=question,
        generated_sql=generated_sql,
        rows_json=_compact_rows(rows),
    )
    return llm, messages, active_model
