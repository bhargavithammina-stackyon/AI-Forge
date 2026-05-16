import json
from typing import Any

from app.db.session import get_connection


async def insert_research_digest(
    user_id: str,
    topic: str,
    source: str,
    conversation_id: str | None,
    digest: dict[str, Any],
) -> dict[str, Any]:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            insert into research_digests (user_id, topic, source, conversation_id, digest_json)
            values ($1::uuid, $2, $3, $4, $5::jsonb)
            returning id::text, user_id::text, topic, source, conversation_id, digest_json, created_at
            """,
            user_id,
            topic,
            source,
            conversation_id,
            json.dumps(digest),
        )
        data = dict(row)
        if isinstance(data.get("digest_json"), str):
            data["digest_json"] = json.loads(data["digest_json"])
        return data
    finally:
        await conn.close()


async def list_research_digests(user_id: str, source: str, limit: int = 20) -> list[dict[str, Any]]:
    conn = await get_connection()
    try:
        rows = await conn.fetch(
            """
            select id::text, user_id::text, topic, source, conversation_id, digest_json, created_at
            from research_digests
            where user_id = $1::uuid and source = $2
            order by created_at desc
            limit $3
            """,
            user_id,
            source,
            limit,
        )
        data = [dict(r) for r in rows]
        for item in data:
            if isinstance(item.get("digest_json"), str):
                item["digest_json"] = json.loads(item["digest_json"])
        return data
    finally:
        await conn.close()
