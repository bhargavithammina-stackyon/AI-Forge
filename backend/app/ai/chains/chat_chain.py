from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.ai.llm import get_chat_llm

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "chat_system.txt"


def _load_system_prompt() -> str:
    if not PROMPT_PATH.exists():
        return "You are a helpful assistant."
    return PROMPT_PATH.read_text(encoding="utf-8").strip() or "You are a helpful assistant."


def run_chat_turn(message: str, history_messages: list[tuple[str, str]] | None = None) -> tuple[str, str]:
    llm, active_model = get_chat_llm()

    system_prompt = _load_system_prompt()
    messages = [SystemMessage(content=system_prompt)]
    for role, content in history_messages or []:
        if role == "assistant":
            messages.append(AIMessage(content=content))
        else:
            messages.append(HumanMessage(content=content))
    messages.append(HumanMessage(content=message))

    result = llm.invoke(messages)
    answer = result.content if isinstance(result.content, str) else str(result.content)

    return answer, active_model
