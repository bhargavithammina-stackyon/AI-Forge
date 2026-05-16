"""RAG-aware chat chain that retrieves and augments context from PDFs."""
import base64
import mimetypes
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.ai.llm import get_chat_llm
from app.core.config import settings
from app.services.rag_service import get_rag_service

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "chat_system.txt"
RAG_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "rag_system.txt"


def _is_document_wide_request(message: str) -> bool:
    lower = message.lower().strip()
    phrases = (
        "extract the text",
        "extract text",
        "transcribe",
        "full text",
        "complete text",
        "read the document",
        "what does the document say",
        "what is in the file",
        "extract the text from the above file",
        "extract the text from the file",
    )
    return any(phrase in lower for phrase in phrases)


def _load_system_prompt(use_rag: bool = False) -> str:
    """Load appropriate system prompt (RAG-aware or regular)."""
    if use_rag:
        if RAG_PROMPT_PATH.exists():
            content = RAG_PROMPT_PATH.read_text(encoding="utf-8").strip()
            return content or _get_default_rag_prompt()
        return _get_default_rag_prompt()
    
    if PROMPT_PATH.exists():
        content = PROMPT_PATH.read_text(encoding="utf-8").strip()
        return content or "You are a helpful assistant."
    return "You are a helpful assistant."


def _get_default_rag_prompt() -> str:
    """Get default RAG system prompt."""
    return """You are a document-grounded assistant.

Answer only from the provided document context when document context is available.
Do not use outside knowledge, prior knowledge, or plausible guesses to fill gaps.
If the answer is not explicitly supported by the provided document context, say that the document does not provide enough information.
When relevant, quote or closely paraphrase the document context and rely on the supplied citations.
For requests to extract or transcribe text, return the document text from the provided context rather than a summary or general knowledge answer."""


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


async def run_rag_chat_turn(
    message: str,
    thread_id: str,
    history_messages: list[tuple[str, str]] | None = None,
    attachments: list[dict] | None = None,
    rag_filters: dict[str, str | int | float | bool] | None = None,
) -> tuple[str, str, list[dict]]:
    """
    Run chat turn with RAG support. Retrieves relevant PDF chunks and augments context.
    
    Returns: (answer, model_used, citations)
    """
    llm, active_model, messages, citations = await prepare_rag_messages(
        message=message,
        thread_id=thread_id,
        history_messages=history_messages,
        attachments=attachments,
        rag_filters=rag_filters,
    )

    result = llm.invoke(messages)
    answer = result.content if isinstance(result.content, str) else str(result.content)

    return answer, active_model, citations


async def prepare_rag_messages(
    message: str,
    thread_id: str,
    history_messages: list[tuple[str, str]] | None = None,
    attachments: list[dict] | None = None,
    rag_filters: dict[str, str | int | float | bool] | None = None,
) -> tuple[Any, str, list[Any], list[dict]]:
    """Prepare LLM, model name, prompt messages, and citations for a RAG turn."""
    llm, active_model = get_chat_llm()
    rag_service = get_rag_service()

    retrieved_chunks: list[dict] = []
    citations: list[dict] = []
    rag_context = ""
    use_document_wide_context = _is_document_wide_request(message)

    try:
        if use_document_wide_context:
            retrieved_chunks = rag_service.get_thread_documents(
                thread_id=thread_id,
                where_filter=rag_filters,
                limit=200,
            )
        else:
            retrieved_chunks = await rag_service.retrieve_relevant_chunks(
                thread_id=thread_id,
                query=message,
                n_results=8,
                where_filter=rag_filters,
            )
        if retrieved_chunks:
            context_lines: list[str] = []
            for i, chunk in enumerate(retrieved_chunks, start=1):
                metadata = chunk.get("metadata") or {}
                context_lines.append(f"[Source {i}] {chunk.get('text', '')}")
                citations.append(
                    {
                        "source_id": chunk.get("source_id", f"source_{i}"),
                        "file_id": metadata.get("file_id"),
                        "file_name": metadata.get("file_name"),
                        "chunk_index": metadata.get("chunk_index"),
                        "page_number": metadata.get("page_number"),
                        "score": chunk.get("score"),
                        "text": chunk.get("text", ""),
                    }
                )
            rag_context = "\n\n---\n\n".join(context_lines)
    except Exception:
        pass

    system_prompt = _load_system_prompt(use_rag=bool(rag_context))
    if rag_context:
        system_prompt += f"\n\n[Document Context]\n{rag_context}"
        if use_document_wide_context:
            system_prompt += "\n\n[Instruction]\nThe user asked for document text extraction or document-wide reading. Use the provided document context directly and do not answer from general knowledge."

    messages = [SystemMessage(content=system_prompt)]

    trimmed = (history_messages or [])[-(MEMORY_WINDOW * 2):]
    for role, content in trimmed:
        if role == "assistant":
            messages.append(AIMessage(content=content))
        else:
            messages.append(HumanMessage(content=content))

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
                content_parts.append(
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                    }
                )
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
                text_extras.append(f"\n\n[Attached video file: {file_name}]")
            elif file_type == "pdf":
                text_extras.append(f"\n\n[PDF file: {file_name} indexed and context retrieved above]")
            elif not file_data:
                text_extras.append(f"\n\n[Attached file: {file_name} — file not found on server]")

        if text_extras:
            content_parts[0]["text"] += "".join(text_extras)

        messages.append(HumanMessage(content=content_parts))
    else:
        messages.append(HumanMessage(content=message))

    return llm, active_model, messages, citations
