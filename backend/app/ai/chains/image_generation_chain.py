import base64
import mimetypes
from typing import Any

import httpx

from app.core.config import settings
from app.services.file_service import file_service


def _normalize_extension(mime_type: str) -> str:
    ext = mimetypes.guess_extension(mime_type) or ".png"
    if ext == ".jpe":
        return ".jpg"
    return ext


def _litellm_chat_url(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    if normalized.endswith("/v1"):
        return f"{normalized}/chat/completions"
    return f"{normalized}/v1/chat/completions"


def _litellm_images_url(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    if normalized.endswith("/v1"):
        return f"{normalized}/images/generations"
    return f"{normalized}/v1/images/generations"


def _parse_data_url_image(url: str) -> tuple[bytes, str] | None:
    if not url.startswith("data:") or ";base64," not in url:
        return None
    head, b64_data = url.split(";base64,", 1)
    mime_type = head.replace("data:", "", 1) or "image/png"
    return base64.b64decode(b64_data), mime_type


def _litellm_header_variants(api_key: str) -> list[dict[str, str]]:
    key = api_key.strip()
    return [
        {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        {
            "x-api-key": key,
            "Content-Type": "application/json",
        },
        {
            "api-key": key,
            "Content-Type": "application/json",
        },
        {
            "x-litellm-api-key": key,
            "Content-Type": "application/json",
        },
    ]


def _collect_litellm_output(data: dict[str, Any]) -> tuple[list[str], list[tuple[bytes, str]]]:
    text_parts: list[str] = []
    images: list[tuple[bytes, str]] = []

    choices = data.get("choices") or []
    for choice in choices:
        message = choice.get("message") or {}
        content = message.get("content")

        if isinstance(content, str) and content.strip():
            text_parts.append(content.strip())

        if isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text" and isinstance(item.get("text"), str):
                    if item["text"].strip():
                        text_parts.append(item["text"].strip())

                image_url = item.get("image_url")
                if isinstance(image_url, dict) and isinstance(image_url.get("url"), str):
                    parsed = _parse_data_url_image(image_url["url"])
                    if parsed:
                        images.append(parsed)

                if isinstance(item.get("b64_json"), str):
                    mime_type = item.get("mime_type") or "image/png"
                    images.append((base64.b64decode(item["b64_json"]), mime_type))

        image_fields = message.get("images") or []
        if isinstance(image_fields, list):
            for image_item in image_fields:
                if not isinstance(image_item, dict):
                    continue
                if isinstance(image_item.get("b64_json"), str):
                    mime_type = image_item.get("mime_type") or "image/png"
                    images.append((base64.b64decode(image_item["b64_json"]), mime_type))
                elif isinstance(image_item.get("url"), str):
                    parsed = _parse_data_url_image(image_item["url"])
                    if parsed:
                        images.append(parsed)

    return text_parts, images


def _collect_litellm_images_api_output(data: dict[str, Any]) -> tuple[list[str], list[tuple[bytes, str]]]:
    text_parts: list[str] = []
    images: list[tuple[bytes, str]] = []

    for item in data.get("data") or []:
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("revised_prompt"), str) and item["revised_prompt"].strip():
            text_parts.append(item["revised_prompt"].strip())
        if isinstance(item.get("b64_json"), str):
            mime_type = item.get("mime_type") or "image/png"
            images.append((base64.b64decode(item["b64_json"]), mime_type))

    return text_parts, images


async def _post_litellm_with_auth_variants(
    client: httpx.AsyncClient,
    url: str,
    payload: dict[str, Any],
    header_variants: list[dict[str, str]],
) -> dict[str, Any]:
    data: dict[str, Any] | None = None
    last_error: Exception | None = None

    for headers in header_variants:
        try:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            break
        except httpx.HTTPStatusError as exc:
            last_error = exc
            if exc.response.status_code != 401:
                raise
        except Exception as exc:
            last_error = exc

    if data is None:
        if isinstance(last_error, httpx.HTTPStatusError) and last_error.response.status_code == 401:
            try:
                detail = last_error.response.json()
            except Exception:
                detail = {"error": {"message": last_error.response.text}}
            msg = detail.get("error", {}).get("message") if isinstance(detail, dict) else None
            raise ValueError(
                msg
                or "LiteLLM returned 401 Unauthorized. Check LITELLM_VIRTUAL_KEY validity, key scope, and whether the key can access LITELLM_IMAGE_MODEL."
            ) from last_error
        if last_error:
            raise last_error
        raise ValueError("LiteLLM request failed before receiving a response")

    return data


async def _generate_with_litellm(prompt: str) -> tuple[str, list[dict[str, Any]], str]:
    if not settings.use_litellm:
        raise ValueError("LiteLLM proxy is not configured")

    model = settings.litellm_image_model
    api_key = settings.litellm_virtual_key or ""
    header_variants = _litellm_header_variants(api_key)
    use_images_endpoint = "imagen" in model.lower()

    async with httpx.AsyncClient(timeout=90.0) as client:
        if use_images_endpoint:
            url = _litellm_images_url(settings.litellm_proxy_url or "")
            payload = {
                "model": model,
                "prompt": prompt,
                "size": "1024x1024",
            }
            data = await _post_litellm_with_auth_variants(client, url, payload, header_variants)
            text_parts, images = _collect_litellm_images_api_output(data)
        else:
            url = _litellm_chat_url(settings.litellm_proxy_url or "")
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "modalities": ["text", "image"],
            }
            data = await _post_litellm_with_auth_variants(client, url, payload, header_variants)
            text_parts, images = _collect_litellm_output(data)

    generated_attachments: list[dict[str, Any]] = []

    for image_bytes, mime_type in images:
        ext = _normalize_extension(mime_type)
        filename = f"generated{ext}"
        attachment = await file_service.save_file(filename, image_bytes)
        if attachment:
            generated_attachments.append(attachment)

    if not generated_attachments:
        raise ValueError("LiteLLM image model returned no image data")

    assistant_text = "\n\n".join(text_parts).strip() or "Generated image based on your prompt."
    return assistant_text, generated_attachments, model


async def generate_image_with_gemini(prompt: str) -> tuple[str, list[dict[str, Any]], str]:
    if settings.use_litellm:
        return await _generate_with_litellm(prompt)

    api_key = settings.resolved_api_key
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY/GOOGLE_API_KEY for image generation")

    model = settings.gemini_image_model
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(url, params={"key": api_key}, json=payload)
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("Image model returned no candidates")

    text_parts: list[str] = []
    generated_attachments: list[dict[str, Any]] = []

    for candidate in candidates:
        content = candidate.get("content") or {}
        parts = content.get("parts") or []
        for part in parts:
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                text_parts.append(text.strip())

            inline_data = part.get("inlineData") or part.get("inline_data")
            if not inline_data:
                continue

            b64_data = inline_data.get("data")
            if not b64_data:
                continue

            mime_type = inline_data.get("mimeType") or inline_data.get("mime_type") or "image/png"
            image_bytes = base64.b64decode(b64_data)
            ext = _normalize_extension(mime_type)
            filename = f"generated{ext}"
            attachment = await file_service.save_file(filename, image_bytes)
            if attachment:
                generated_attachments.append(attachment)

    if not generated_attachments:
        raise ValueError("Image model returned no image data")

    assistant_text = "\n\n".join(text_parts).strip() or "Generated image based on your prompt."
    return assistant_text, generated_attachments, model
