from typing import Any

from app.db.session import get_connection


async def upsert_profile(user_id: str, email: str) -> None:
    conn = await get_connection()
    try:
        await conn.execute(
            """
            insert into profiles (id, email)
            values ($1::uuid, $2)
            on conflict (id) do update
            set email = excluded.email,
                updated_at = now()
            """,
            user_id,
            email,
        )
    finally:
        await conn.close()


async def list_threads_by_user(user_id: str) -> list[dict[str, Any]]:
    conn = await get_connection()
    try:
        rows = await conn.fetch(
            """
            select id::text, title, created_at, updated_at
            from chat_threads
            where user_id = $1
            order by updated_at desc
            """,
            user_id,
        )
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def get_thread_by_id(user_id: str, thread_id: str) -> dict[str, Any] | None:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            select id::text, title, created_at, updated_at
            from chat_threads
            where id = $1::uuid and user_id = $2
            """,
            thread_id,
            user_id,
        )
        return dict(row) if row else None
    finally:
        await conn.close()


async def create_thread(user_id: str, title: str | None = None) -> dict[str, Any]:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            insert into chat_threads (user_id, title)
            values ($1, coalesce($2, 'New Chat'))
            returning id::text, title, created_at, updated_at
            """,
            user_id,
            title,
        )
        return dict(row)
    finally:
        await conn.close()


async def list_messages(user_id: str, thread_id: str) -> list[dict[str, Any]]:
    conn = await get_connection()
    try:
        rows = await conn.fetch(
            """
            select m.id::text, m.thread_id::text, m.role, m.content, m.created_at
            from chat_messages m
            join chat_threads t on t.id = m.thread_id
            where m.thread_id = $1::uuid and t.user_id = $2
            order by m.created_at asc
            """,
            thread_id,
            user_id,
        )
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def insert_message(thread_id: str, role: str, content: str) -> dict[str, Any]:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            insert into chat_messages (thread_id, role, content)
            values ($1::uuid, $2, $3)
            returning id::text, thread_id::text, role, content, created_at
            """,
            thread_id,
            role,
            content,
        )
        await conn.execute(
            """
            update chat_threads
            set updated_at = now()
            where id = $1::uuid
            """,
            thread_id,
        )
        return dict(row)
    finally:
        await conn.close()


async def update_thread(user_id: str, thread_id: str, title: str) -> dict[str, Any] | None:
    """Update thread title. Returns updated thread or None if not found or not owned by user."""
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            update chat_threads
            set title = $1, updated_at = now()
            where id = $2::uuid and user_id = $3
            returning id::text, title, created_at, updated_at
            """,
            title,
            thread_id,
            user_id,
        )
        return dict(row) if row else None
    finally:
        await conn.close()


async def delete_thread(user_id: str, thread_id: str) -> bool:
    """Delete thread and cascade delete messages. Returns True if deleted, False if not found."""
    conn = await get_connection()
    try:
        # Delete messages first (or rely on CASCADE in schema)
        await conn.execute(
            """
            delete from chat_messages
            where thread_id = $1::uuid and thread_id in (
                select id from chat_threads where id = $1::uuid and user_id = $2
            )
            """,
            thread_id,
            user_id,
        )
        # Delete thread
        result = await conn.execute(
            """
            delete from chat_threads
            where id = $1::uuid and user_id = $2
            """,
            thread_id,
            user_id,
        )
        # executemany/execute returns a string like "DELETE 1" or "DELETE 0"
        deleted = result != "DELETE 0"
        return deleted
    finally:
        await conn.close()
