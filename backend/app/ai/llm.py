from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from app.core.config import settings


def get_chat_llm() -> tuple[Any, str]:
    if settings.use_litellm:
        return (
            ChatOpenAI(
                model=settings.LLM_MODEL,
                api_key=settings.litellm_virtual_key,
                base_url=settings.litellm_proxy_url,
                temperature=0.3,
            ),
            settings.LLM_MODEL,
        )

    api_key = settings.resolved_api_key
    if not api_key:
        raise ValueError(
            "Missing model credentials. Set either LITELLM_PROXY_URL + LITELLM_VIRTUAL_KEY or GEMINI_API_KEY/GOOGLE_API_KEY in backend/.env"
        )

    return (
        ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=api_key,
            temperature=0.3,
        ),
        settings.gemini_model,
    )
