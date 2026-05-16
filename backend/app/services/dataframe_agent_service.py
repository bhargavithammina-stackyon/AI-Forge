import asyncio
import json
import logging
import re
from io import BytesIO
from pathlib import Path
from typing import Any

from langchain_core.exceptions import OutputParserException

import pandas as pd
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_experimental.agents import create_pandas_dataframe_agent
from langchain_classic.agents.agent_types import AgentType
from langchain_openai import ChatOpenAI

from app.core.config import settings


logger = logging.getLogger(__name__)


class DataFrameAgentService:
    _sheets_url_pattern = re.compile(r"/spreadsheets/d/([a-zA-Z0-9-_]+)")

    def _require_litellm(self) -> tuple[ChatOpenAI, str]:
        if not settings.use_litellm:
            raise ValueError(
                "This feature requires Amzur LiteLLM proxy. Set LITELLM_PROXY_URL and LITELLM_VIRTUAL_KEY."
            )

        model_name = settings.LLM_MODEL
        llm = ChatOpenAI(
            model=model_name,
            api_key=settings.litellm_virtual_key,
            base_url=settings.litellm_proxy_url,
            temperature=0,
        )
        return llm, model_name

    def _extract_spreadsheet_id(self, sheet_url_or_id: str) -> str:
        text = sheet_url_or_id.strip()
        if not text:
            raise ValueError("Google Sheet URL is required")

        if re.fullmatch(r"[a-zA-Z0-9-_]{20,}", text):
            return text

        match = self._sheets_url_pattern.search(text)
        if not match:
            raise ValueError("Invalid Google Sheet URL or ID")

        return match.group(1)

    def _service_account_path(self) -> Path:
        raw = getattr(settings, "google_service_account_json", None)
        if not raw:
            raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON is not configured")

        path = Path(raw)
        if not path.exists():
            raise ValueError("Google service account file not found")
        return path

    def _validate_tabular_extension(self, filename: str) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix not in {".csv", ".xlsx"}:
            raise ValueError("Only .csv and .xlsx files are supported")
        return suffix

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            raise ValueError("The provided data source is empty")

        # Ensure consistent, safe string column names for the agent.
        df = df.copy()
        df.columns = [str(col).strip() or f"column_{idx+1}" for idx, col in enumerate(df.columns)]
        return df

    def _load_dataframe_from_file_bytes(self, filename: str, file_bytes: bytes) -> pd.DataFrame:
        suffix = self._validate_tabular_extension(filename)
        max_size = settings.max_upload_mb * 1024 * 1024
        if len(file_bytes) > max_size:
            raise ValueError(f"File size exceeds maximum {settings.max_upload_mb}MB")

        if suffix == ".csv":
            df = pd.read_csv(BytesIO(file_bytes))
        else:
            df = pd.read_excel(BytesIO(file_bytes), engine="openpyxl")

        return self._normalize_dataframe(df)

    def _build_sheets_service(self):
        creds = Credentials.from_service_account_file(
            str(self._service_account_path()),
            scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
        )
        return build("sheets", "v4", credentials=creds, cache_discovery=False)

    def _service_account_email(self) -> str | None:
        try:
            with self._service_account_path().open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            email = payload.get("client_email")
            if isinstance(email, str) and email.strip():
                return email.strip()
        except Exception:
            logger.warning("Unable to read service account email from JSON", exc_info=True)
        return None

    def _load_dataframe_from_google_sheet_sync(
        self,
        sheet_url_or_id: str,
        worksheet: str | None,
        cell_range: str | None,
    ) -> tuple[pd.DataFrame, str]:
        spreadsheet_id = self._extract_spreadsheet_id(sheet_url_or_id)
        service = self._build_sheets_service()

        def permission_help() -> str:
            acct = self._service_account_email()
            if acct:
                return (
                    "Google Sheets access denied (403). Share the sheet with the service account email "
                    f"'{acct}' and grant at least Viewer access, then retry."
                )
            return (
                "Google Sheets access denied (403). Share the sheet with the configured service account "
                "and grant at least Viewer access, then retry."
            )

        try:
            # Resolve worksheet name if omitted.
            if worksheet:
                sheet_name = worksheet
            else:
                metadata = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
                sheets = metadata.get("sheets", [])
                if not sheets:
                    raise ValueError("Google Sheet contains no worksheets")
                sheet_name = sheets[0]["properties"]["title"]

            range_expr = sheet_name
            if cell_range:
                range_expr = f"{sheet_name}!{cell_range}"

            values_resp = (
                service.spreadsheets()
                .values()
                .get(spreadsheetId=spreadsheet_id, range=range_expr)
                .execute()
            )
            values = values_resp.get("values", [])
            if not values:
                raise ValueError("No data found in the selected Google Sheet range")

            headers = [str(h).strip() or f"column_{idx+1}" for idx, h in enumerate(values[0])]
            rows = values[1:]
            if not rows:
                raise ValueError("Google Sheet has headers but no data rows")

            width = len(headers)
            normalized_rows = [(row + [None] * (width - len(row)))[:width] for row in rows]
            df = pd.DataFrame(normalized_rows, columns=headers)
            return self._normalize_dataframe(df), sheet_name
        except HttpError as exc:
            status_code = getattr(getattr(exc, "resp", None), "status", None)
            if status_code == 403:
                raise ValueError(permission_help()) from exc
            raise ValueError(f"Google Sheets API error: {exc}") from exc

    def _extract_generated_python_steps(self, intermediate_steps: list[Any]) -> list[str]:
        python_steps: list[str] = []
        for step in intermediate_steps:
            if isinstance(step, (list, tuple)) and step:
                action = step[0]
                tool_input = getattr(action, "tool_input", None)
                if isinstance(tool_input, str) and tool_input.strip():
                    python_steps.append(tool_input.strip())
        return python_steps

    def _serialize_intermediate_steps(self, intermediate_steps: list[Any]) -> list[dict]:
        serialized: list[dict] = []
        for step in intermediate_steps:
            if isinstance(step, (list, tuple)) and len(step) >= 2:
                action, observation = step[0], step[1]
                serialized.append(
                    {
                        "tool": getattr(action, "tool", None),
                        "tool_input": getattr(action, "tool_input", None),
                        "log": getattr(action, "log", None),
                        "observation": str(observation),
                    }
                )
            else:
                serialized.append({"value": str(step)})
        return serialized

    def _preview_rows(self, df: pd.DataFrame, max_preview_rows: int) -> list[dict]:
        preview_df = df.head(max_preview_rows).where(pd.notna(df.head(max_preview_rows)), None)
        return preview_df.to_dict(orient="records")

    # Pattern to extract the raw LLM text when ReAct output parsing fails.
    _parse_err_pattern = re.compile(
        r"Could not parse LLM output:\s*`(.+)`", re.DOTALL
    )

    def _run_dataframe_agent_sync(self, df: pd.DataFrame, question: str) -> tuple[str, list[Any]]:
        llm, _ = self._require_litellm()

        agent = create_pandas_dataframe_agent(
            llm=llm,
            df=df,
            agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            verbose=False,
            return_intermediate_steps=True,
            allow_dangerous_code=True,
            handle_parsing_errors=True,
            max_iterations=10,
            prefix=(
                "You are a read-only dataframe analyst. "
                "Use the python_repl_ast tool with pandas code to answer questions about the dataframe `df`. "
                "Always end with: Final Answer: <your answer>. "
                "Never access files, network, OS commands, or external resources."
            ),
        )
        try:
            result = agent.invoke({"input": question})
            answer = str(result.get("output", "")).strip()
            steps = result.get("intermediate_steps", [])
            return answer, steps
        except OutputParserException as exc:
            # The LLM answered correctly but skipped the ReAct tool format.
            # Extract the raw answer from the exception message.
            match = self._parse_err_pattern.search(str(exc))
            if match:
                return match.group(1).strip(), []
            # Fallback: strip the standard prefix and return the rest.
            raw = str(exc).replace("Could not parse LLM output: ", "").strip("`")
            return raw, []
        except Exception as exc:
            # Surface unexpected errors clearly.
            error_msg = str(exc)
            match = self._parse_err_pattern.search(error_msg)
            if match:
                return match.group(1).strip(), []
            raise

    async def ask_from_uploaded_file(
        self,
        *,
        filename: str,
        file_bytes: bytes,
        question: str,
        max_preview_rows: int,
    ) -> dict[str, Any]:
        df = await asyncio.to_thread(self._load_dataframe_from_file_bytes, filename, file_bytes)
        answer, intermediate_steps = await asyncio.to_thread(self._run_dataframe_agent_sync, df, question)
        _, model_name = self._require_litellm()

        return {
            "model": model_name,
            "source_type": "file",
            "source_name": filename,
            "question": question,
            "answer": answer,
            "dataframe_rows": int(df.shape[0]),
            "dataframe_columns": int(df.shape[1]),
            "columns": [str(c) for c in df.columns],
            "preview_rows": self._preview_rows(df, max_preview_rows),
            "intermediate_steps": self._serialize_intermediate_steps(intermediate_steps),
            "generated_python_steps": self._extract_generated_python_steps(intermediate_steps),
        }

    async def ask_from_google_sheet(
        self,
        *,
        sheet_url_or_id: str,
        question: str,
        worksheet: str | None,
        cell_range: str | None,
        max_preview_rows: int,
    ) -> dict[str, Any]:
        df, resolved_sheet_name = await asyncio.to_thread(
            self._load_dataframe_from_google_sheet_sync,
            sheet_url_or_id,
            worksheet,
            cell_range,
        )
        answer, intermediate_steps = await asyncio.to_thread(self._run_dataframe_agent_sync, df, question)
        _, model_name = self._require_litellm()

        return {
            "model": model_name,
            "source_type": "google_sheet",
            "source_name": resolved_sheet_name,
            "question": question,
            "answer": answer,
            "dataframe_rows": int(df.shape[0]),
            "dataframe_columns": int(df.shape[1]),
            "columns": [str(c) for c in df.columns],
            "preview_rows": self._preview_rows(df, max_preview_rows),
            "intermediate_steps": self._serialize_intermediate_steps(intermediate_steps),
            "generated_python_steps": self._extract_generated_python_steps(intermediate_steps),
        }


dataframe_agent_service = DataFrameAgentService()
