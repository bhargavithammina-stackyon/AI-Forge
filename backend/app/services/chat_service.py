import logging
from app.ai.chains.chat_chain import run_chat_turn
from app.ai.chains.image_generation_chain import generate_image_with_gemini
from app.ai.chains.chat_chain import prepare_chat_messages
from app.ai.chains.rag_chain import run_rag_chat_turn
from app.ai.chains.rag_chain import prepare_rag_messages
from app.ai.mcp_agent import get_mcp_agent
from app.core.config import settings
from app.db.chat_repository import (
    create_thread,
    delete_thread,
    get_thread_by_id,
    insert_message,
    list_messages,
    list_threads_by_user,
    update_thread,
    upsert_profile,
)
from app.schemas.thread import MessageResponse, SendMessageResponse, ThreadResponse
from app.services.rag_service import get_rag_service
from pathlib import Path
from typing import Any, AsyncIterator


logger = logging.getLogger(__name__)


class ChatService:
    async def _run_mcp_turn(self, message: str) -> tuple[str, str]:
        """Execute a standard chat turn via MCP-backed agent."""
        agent = await get_mcp_agent()
        result = await agent.run(message)

        if not result.get("success"):
            raise RuntimeError(result.get("error", "MCP agent failed"))

        response = str(result.get("response") or "").strip()
        if not response:
            raise RuntimeError("MCP agent returned empty response")

        model = str(result.get("model") or settings.LLM_MODEL)
        return response, model

    @staticmethod
    def _extract_image_prompt(message: str) -> str | None:
        text = message.strip()
        lower = text.lower()

        if lower.startswith("/image "):
            prompt = text[7:].strip()
            return prompt or None

        image_phrases = (
            "generate image",
            "generate an image",
            "create image",
            "create an image",
            "make an image",
            "draw ",
            "illustrate ",
        )
        if any(phrase in lower for phrase in image_phrases):
            return text

        return None

    @staticmethod
    def _is_document_scoped_request(message: str) -> bool:
        lower = message.lower().strip()
        phrases = (
            "this pdf",
            "that pdf",
            "the pdf",
            "uploaded pdf",
            "uploaded file",
            "the file",
            "this file",
            "above file",
            "the document",
            "this document",
            "in the document",
            "from the document",
            "extract the text",
            "extract text",
            "summarize the file",
            "summarize the pdf",
            "what is in this pdf",
            "what does the pdf say",
            "what does the document say",
            "page number",
            "chapter",
            "section",
            "bank statement",
            "invoice",
            "contract",
            "report",
            "tell me the account number",
        )
        return any(phrase in lower for phrase in phrases)

    @staticmethod
    def _missing_document_context_response() -> str:
        return (
            "No PDF is indexed in this chat thread. "
            "Upload the document here or switch to the thread where the PDF was uploaded, "
            "then ask the question again."
        )

    async def get_threads(self, user_id: str, email: str) -> list[ThreadResponse]:
        await upsert_profile(user_id=user_id, email=email)
        rows = await list_threads_by_user(user_id)
        return [ThreadResponse(**row) for row in rows]

    async def create_thread(self, user_id: str, email: str, title: str | None = None) -> ThreadResponse:
        await upsert_profile(user_id=user_id, email=email)
        row = await create_thread(user_id=user_id, title=title)
        return ThreadResponse(**row)

    async def get_messages(self, user_id: str, thread_id: str) -> list[MessageResponse]:
        thread = await get_thread_by_id(user_id=user_id, thread_id=thread_id)
        if not thread:
            raise ValueError("Thread not found")

        rows = await list_messages(user_id=user_id, thread_id=thread_id)
        return [MessageResponse(**row) for row in rows]

    async def send_message(
        self,
        user_id: str,
        email: str,
        thread_id: str | None,
        message: str,
        attachments: list[dict] | None = None,
        rag_filters: dict[str, str | int | float | bool] | None = None,
    ) -> SendMessageResponse:
        await upsert_profile(user_id=user_id, email=email)
        target_thread_id = thread_id
        if target_thread_id:
            thread = await get_thread_by_id(user_id=user_id, thread_id=target_thread_id)
            if not thread:
                raise ValueError("Thread not found")
        else:
            new_thread = await create_thread(user_id=user_id, title=message[:60])
            target_thread_id = str(new_thread["id"])

        prior_messages = await list_messages(user_id=user_id, thread_id=target_thread_id)
        # Keep only the last N conversation pairs (N*2 individual messages)
        memory_window = settings.chat_memory_window
        history = [
            (item["role"], item["content"])
            for item in prior_messages[-(memory_window * 2):]
        ]

        user_msg_row = await insert_message(thread_id=target_thread_id, role="user", content=message, attachments=attachments or [])

        # Check if any attachment is a PDF and index it
        attachments_list = attachments or []
        pdf_attachments = [att for att in attachments_list if att.get("file_type") == "pdf"]
        rag_service = get_rag_service()
        
        for pdf_att in pdf_attachments:
            try:
                file_id = pdf_att.get("file_id", "")
                file_name = pdf_att.get("file_name", "document.pdf")
                # Find the file in uploads dir
                upload_dir = Path(settings.upload_dir)
                matches = list(upload_dir.glob(f"{file_id}.*"))
                if matches:
                    file_path = str(matches[0])
                    await rag_service.index_pdf(
                        file_id=file_id,
                        file_name=file_name,
                        file_path=file_path,
                        thread_id=target_thread_id,
                    )
            except Exception as e:
                logger.exception("Failed to index PDF for thread_id=%s file_id=%s", target_thread_id, pdf_att.get("file_id", ""))

        # Check if ANY PDFs are indexed in shared global collection
        # All authenticated users can access all PDFs from any thread
        thread_has_indexed_pdfs = rag_service.chroma_client.get_collection_count(
            "shared_documents"
        ) > 0

        image_prompt = self._extract_image_prompt(message)
        if image_prompt:
            try:
                answer, assistant_attachments, model = await generate_image_with_gemini(image_prompt)
                assistant_msg_row = await insert_message(
                    thread_id=target_thread_id,
                    role="assistant",
                    content=answer,
                    attachments=assistant_attachments,
                )
            except Exception as exc:
                model = settings.gemini_image_model
                answer = f"Image generation failed: {exc}"
                assistant_msg_row = await insert_message(
                    thread_id=target_thread_id,
                    role="assistant",
                    content=answer,
                )
        else:
            # Use RAG chain if this thread has any indexed PDFs (current or prior messages)
            # This ensures thread isolation: Thread B won't have Thread A's PDFs
            citations: list[dict] = []
            if thread_has_indexed_pdfs:
                try:
                    answer, model, citations = await run_rag_chat_turn(
                        message=message,
                        thread_id=target_thread_id,
                        history_messages=history,
                        attachments=attachments_list,
                        rag_filters=rag_filters,
                    )
                except Exception as e:
                    logger.exception("RAG failed for thread_id=%s; falling back to regular chat", target_thread_id)
                    answer, model = run_chat_turn(message=message, history_messages=history, attachments=attachments_list)
            elif self._is_document_scoped_request(message):
                answer = self._missing_document_context_response()
                model = settings.LLM_MODEL
            else:
                try:
                    answer, model = await self._run_mcp_turn(message)
                except Exception:
                    logger.exception("MCP chat failed; falling back to local chat chain")
                    answer, model = run_chat_turn(
                        message=message,
                        history_messages=history,
                        attachments=attachments_list,
                    )
            
            assistant_msg_row = await insert_message(thread_id=target_thread_id, role="assistant", content=answer)

        # Auto-name thread if it still has default name and this is first message
        thread = await get_thread_by_id(user_id=user_id, thread_id=target_thread_id)
        if thread and thread["title"] == message[:60]:
            # Generate a better title from first message
            try:
                title = await self._generate_thread_title(message)
                await update_thread(user_id=user_id, thread_id=target_thread_id, title=title)
            except Exception:
                # Silently fail on title generation, don't interrupt chat
                pass

        assistant_payload = dict(assistant_msg_row)
        if not image_prompt:
            assistant_payload["citations"] = citations

        return SendMessageResponse(
            thread_id=target_thread_id,
            model=model,
            user_message=MessageResponse(**user_msg_row),
            assistant_message=MessageResponse(**assistant_payload),
        )

    async def stream_message_events(
        self,
        user_id: str,
        email: str,
        thread_id: str | None,
        message: str,
        attachments: list[dict] | None = None,
        rag_filters: dict[str, str | int | float | bool] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield live assistant deltas and a final done event with persisted payload."""
        await upsert_profile(user_id=user_id, email=email)
        target_thread_id = thread_id
        if target_thread_id:
            thread = await get_thread_by_id(user_id=user_id, thread_id=target_thread_id)
            if not thread:
                raise ValueError("Thread not found")
        else:
            new_thread = await create_thread(user_id=user_id, title=message[:60])
            target_thread_id = str(new_thread["id"])

        prior_messages = await list_messages(user_id=user_id, thread_id=target_thread_id)
        memory_window = settings.chat_memory_window
        history = [(item["role"], item["content"]) for item in prior_messages[-(memory_window * 2) :]]

        attachments_list = attachments or []
        user_msg_row = await insert_message(
            thread_id=target_thread_id,
            role="user",
            content=message,
            attachments=attachments_list,
        )

        pdf_attachments = [att for att in attachments_list if att.get("file_type") == "pdf"]
        rag_service = get_rag_service()
        for pdf_att in pdf_attachments:
            try:
                file_id = pdf_att.get("file_id", "")
                file_name = pdf_att.get("file_name", "document.pdf")
                upload_dir = Path(settings.upload_dir)
                matches = list(upload_dir.glob(f"{file_id}.*"))
                if matches:
                    await rag_service.index_pdf(
                        file_id=file_id,
                        file_name=file_name,
                        file_path=str(matches[0]),
                        thread_id=target_thread_id,
                    )
            except Exception as exc:
                logger.exception("Failed to index PDF during streaming for thread_id=%s file_id=%s", target_thread_id, pdf_att.get("file_id", ""))

        thread_has_indexed_pdfs = rag_service.chroma_client.get_collection_count(
            "shared_documents"
        ) > 0

        image_prompt = self._extract_image_prompt(message)
        if image_prompt:
            answer, assistant_attachments, model = await generate_image_with_gemini(image_prompt)
            assistant_msg_row = await insert_message(
                thread_id=target_thread_id,
                role="assistant",
                content=answer,
                attachments=assistant_attachments,
            )
            yield {"event": "chunk", "data": {"delta": answer}}
            payload = SendMessageResponse(
                thread_id=target_thread_id,
                model=model,
                user_message=MessageResponse(**user_msg_row),
                assistant_message=MessageResponse(**assistant_msg_row),
            )
            yield {"event": "done", "data": payload.model_dump(mode="json")}
            return

        citations: list[dict] = []
        if thread_has_indexed_pdfs:
            llm, model, messages, citations = await prepare_rag_messages(
                message=message,
                thread_id=target_thread_id,
                history_messages=history,
                attachments=attachments_list,
                rag_filters=rag_filters,
            )
        elif self._is_document_scoped_request(message):
            answer = self._missing_document_context_response()
            assistant_msg_row = await insert_message(thread_id=target_thread_id, role="assistant", content=answer)
            yield {"event": "chunk", "data": {"delta": answer}}
            payload = SendMessageResponse(
                thread_id=target_thread_id,
                model=settings.LLM_MODEL,
                user_message=MessageResponse(**user_msg_row),
                assistant_message=MessageResponse(**assistant_msg_row),
            )
            yield {"event": "done", "data": payload.model_dump(mode="json")}
            return
        else:
            try:
                answer, model = await self._run_mcp_turn(message)
            except Exception:
                logger.exception("MCP streaming chat failed; falling back to local chat chain")
                llm, model, messages = prepare_chat_messages(
                    message=message,
                    history_messages=history,
                    attachments=attachments_list,
                )

                full_answer_parts: list[str] = []
                if hasattr(llm, "astream"):
                    async for chunk in llm.astream(messages):
                        delta = getattr(chunk, "content", "")
                        if isinstance(delta, list):
                            delta = "".join(str(part) for part in delta)
                        if not isinstance(delta, str):
                            delta = str(delta)
                        if not delta:
                            continue
                        full_answer_parts.append(delta)
                        yield {"event": "chunk", "data": {"delta": delta}}
                else:
                    result = llm.invoke(messages)
                    delta = result.content if isinstance(result.content, str) else str(result.content)
                    full_answer_parts.append(delta)
                    yield {"event": "chunk", "data": {"delta": delta}}

                answer = "".join(full_answer_parts).strip()
            else:
                yield {"event": "chunk", "data": {"delta": answer}}

        assistant_msg_row = await insert_message(thread_id=target_thread_id, role="assistant", content=answer)
        assistant_payload = dict(assistant_msg_row)
        assistant_payload["citations"] = citations

        payload = SendMessageResponse(
            thread_id=target_thread_id,
            model=model,
            user_message=MessageResponse(**user_msg_row),
            assistant_message=MessageResponse(**assistant_payload),
        )
        yield {"event": "done", "data": payload.model_dump(mode="json")}

    async def update_thread_title(self, user_id: str, thread_id: str, title: str) -> ThreadResponse:
        """Update thread title."""
        if not title or len(title.strip()) == 0:
            raise ValueError("Title cannot be empty")
        
        updated = await update_thread(user_id=user_id, thread_id=thread_id, title=title.strip())
        if not updated:
            raise ValueError("Thread not found")
        
        return ThreadResponse(**updated)

    async def delete_thread(self, user_id: str, thread_id: str) -> dict:
        """Delete a thread and all its messages."""
        deleted = await delete_thread(user_id=user_id, thread_id=thread_id)
        if not deleted:
            raise ValueError("Thread not found")

        # Clean up thread-scoped vector store collection if present.
        try:
            rag_service = get_rag_service()
            rag_service.delete_thread_documents(thread_id)
        except Exception:
            # Deleting chat thread should not fail because vector cleanup failed.
            pass
        
        return {"success": True, "message": "Thread deleted successfully"}

    async def reindex_pdf(self, thread_id: str, attachment: dict) -> dict:
        """Reindex a single uploaded PDF by attachment metadata."""
        file_id = attachment.get("file_id", "")
        file_name = attachment.get("file_name", "document.pdf")
        if not file_id:
            raise ValueError("Missing file_id for reindex")

        upload_dir = Path(settings.upload_dir)
        matches = list(upload_dir.glob(f"{file_id}.*"))
        if not matches:
            raise ValueError("PDF file not found on server")

        rag_service = get_rag_service()
        return await rag_service.index_pdf(
            file_id=file_id,
            file_name=file_name,
            file_path=str(matches[0]),
            thread_id=thread_id,
        )

    async def remove_pdf_index(self, thread_id: str, file_id: str) -> dict:
        """Delete indexed vectors for one PDF inside a thread collection."""
        if not file_id:
            raise ValueError("file_id is required")
        rag_service = get_rag_service()
        rag_service.delete_file_documents(thread_id=thread_id, file_id=file_id)
        return {"success": True, "thread_id": thread_id, "file_id": file_id}

    async def _generate_thread_title(self, first_message: str) -> str:
        """Generate a concise title from the first message using LLM."""
        from langchain_core.prompts import ChatPromptTemplate
        from app.ai.llm import get_chat_llm

        llm, _ = get_chat_llm()
        prompt = ChatPromptTemplate.from_template(
            "Generate a short 3-5 word title for this chat message: {message}\nRespond with only the title, no other text."
        )
        chain = prompt | llm

        try:
            result = chain.invoke({"message": first_message[:200]})
            title = result.content.strip() if hasattr(result, 'content') else str(result).strip()
            # Limit to 100 chars, remove quotes if present
            title = title.replace('"', '').replace("'", '').strip()
            return title[:100] if title else first_message[:40]
        except Exception:
            # Fallback to first 40 chars of message
            return first_message[:40]


chat_service = ChatService()
