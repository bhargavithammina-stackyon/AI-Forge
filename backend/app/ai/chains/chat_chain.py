import base64
import mimetypes
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.ai.llm import get_chat_llm
from app.core.config import settings

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "chat_system.txt"


def _load_system_prompt() -> str:
    if not PROMPT_PATH.exists():
        return "You are a helpful assistant."
    return PROMPT_PATH.read_text(encoding="utf-8").strip() or "You are a helpful assistant."


def _read_attachment_file(file_id: str) -> tuple[bytes, str] | None:
    """Locate a file by its UUID prefix in the upload dir and return (bytes, mime_type)."""
    upload_dir = Path(settings.upload_dir)
    matches = list(upload_dir.glob(f"{file_id}.*"))
    if not matches:
        return None
    file_path = matches[0]
    mime_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    return file_path.read_bytes(), mime_type


MEMORY_WINDOW = 5  # number of past Q&A pairs sent to the LLM


def prepare_chat_messages(
    message: str,
    history_messages: list[tuple[str, str]] | None = None,
    attachments: list[dict] | None = None,
) -> tuple[Any, str, list[Any]]:
    llm, active_model = get_chat_llm()

    system_prompt = _load_system_prompt()
    messages = [SystemMessage(content=system_prompt)]
    # Defensive trim: never send more than MEMORY_WINDOW pairs regardless of caller
    trimmed = (history_messages or [])[-(MEMORY_WINDOW * 2):]
    for role, content in trimmed:
        if role == "assistant":
            messages.append(AIMessage(content=content))
        else:
            messages.append(HumanMessage(content=content))

    # Build final human message — multimodal if attachments present
    if attachments:
        content_parts: list[dict] = [{"type": "text", "text": message}]
        text_extras: list[str] = []

        for att in attachments:
            file_type = att.get("file_type", "")
            file_id = att.get("file_id", "")
            file_name = att.get("file_name", "file")
            ext = Path(file_name).suffix.lstrip(".")

            file_data = _read_attachment_file(file_id)

            if file_type == "image" and file_data:
                file_bytes, mime_type = file_data
                b64 = base64.b64encode(file_bytes).decode("utf-8")
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                })
            elif file_type in ("code", "table", "formula") and file_data:
                file_bytes, _ = file_data
                try:
                    text_content = file_bytes.decode("utf-8", errors="replace")
                    text_extras.append(
                        f"\n\n[Attached {file_type} file: {file_name}]\n```{ext}\n{text_content}\n```"
                    )
                except Exception:
                    text_extras.append(f"\n\n[Attached file: {file_name} — could not read content]")
            elif file_type == "video":
                # Video binary is too large for inline base64; describe it for the LLM
                text_extras.append(f"\n\n[Attached video file: {file_name}]")
            elif not file_data:
                text_extras.append(f"\n\n[Attached file: {file_name} — file not found on server]")

        if text_extras:
            content_parts[0]["text"] += "".join(text_extras)

        messages.append(HumanMessage(content=content_parts))
    else:
        messages.append(HumanMessage(content=message))

    return llm, active_model, messages


def run_chat_turn(
    message: str,
    history_messages: list[tuple[str, str]] | None = None,
    attachments: list[dict] | None = None,
) -> tuple[str, str]:
    llm, active_model, messages = prepare_chat_messages(
        message=message,
        history_messages=history_messages,
        attachments=attachments,
    )

    result = llm.invoke(messages)
    answer = result.content if isinstance(result.content, str) else str(result.content)

    return answer, active_model
