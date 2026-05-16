from typing import Any

from app.db.session import get_connection


async def create_sql_connection(
    *,
    user_id: str,
    name: str,
    host: str,
    port: int,
    username: str,
    password: str,
    database_name: str,
    ssl_mode: str,
    crypto_key: str,
) -> dict[str, Any]:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            insert into sql_connections (
                user_id, name, host, port, username, password_encrypted, database_name, ssl_mode
            )
            values (
                $1::uuid, $2, $3, $4, $5,
                pgp_sym_encrypt($6::text, $9::text, 'cipher-algo=aes256'),
                $7, $8
            )
            returning id::text, name, host, port, username, database_name, ssl_mode,
                      created_at::text, updated_at::text
            """,
            user_id,
            name,
            host,
            port,
            username,
            password,
            database_name,
            ssl_mode,
            crypto_key,
        )
        return dict(row)
    finally:
        await conn.close()


async def list_sql_connections(user_id: str) -> list[dict[str, Any]]:
    conn = await get_connection()
    try:
        rows = await conn.fetch(
            """
            select id::text, name, host, port, username, database_name, ssl_mode,
                   created_at::text, updated_at::text
            from sql_connections
            where user_id = $1::uuid
            order by updated_at desc
            """,
            user_id,
        )
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def delete_sql_connection(user_id: str, connection_id: str) -> bool:
    conn = await get_connection()
    try:
        result = await conn.execute(
            """
            delete from sql_connections
            where id = $1::uuid and user_id = $2::uuid
            """,
            connection_id,
            user_id,
        )
        return result != "DELETE 0"
    finally:
        await conn.close()


async def get_sql_connection_credentials(
    *,
    user_id: str,
    connection_id: str,
    crypto_key: str,
) -> dict[str, Any] | None:
    conn = await get_connection()
    try:
        row = await conn.fetchrow(
            """
            select id::text, name, host, port, username,
                   pgp_sym_decrypt(password_encrypted, $3::text)::text as password,
                   database_name, ssl_mode,
                   created_at::text, updated_at::text
            from sql_connections
            where id = $1::uuid and user_id = $2::uuid
            """,
            connection_id,
            user_id,
            crypto_key,
        )
        return dict(row) if row else None
    finally:
        await conn.close()
