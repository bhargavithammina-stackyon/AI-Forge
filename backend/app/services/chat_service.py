from app.ai.chains.chat_chain import run_chat_turn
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


class ChatService:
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

    async def send_message(self, user_id: str, email: str, thread_id: str | None, message: str) -> SendMessageResponse:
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
        history = [(item["role"], item["content"]) for item in prior_messages]

        user_msg_row = await insert_message(thread_id=target_thread_id, role="user", content=message)
        answer, model = run_chat_turn(message=message, history_messages=history)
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

        return SendMessageResponse(
            thread_id=target_thread_id,
            model=model,
            user_message=MessageResponse(**user_msg_row),
            assistant_message=MessageResponse(**assistant_msg_row),
        )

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
        
        return {"success": True, "message": "Thread deleted successfully"}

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
