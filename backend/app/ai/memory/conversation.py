import uuid
from collections import defaultdict

from langchain_core.chat_history import InMemoryChatMessageHistory


class ConversationMemory:
    def __init__(self) -> None:
        self._histories: dict[str, InMemoryChatMessageHistory] = defaultdict(InMemoryChatMessageHistory)

    def get_history(self, session_id: str | None = None) -> tuple[str, InMemoryChatMessageHistory]:
        sid = session_id or str(uuid.uuid4())
        return sid, self._histories[sid]


conversation_memory = ConversationMemory()
