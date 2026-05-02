import asyncpg
from urllib.parse import unquote

from app.core.config import settings

_pool: asyncpg.Pool | None = None


class _PooledConnection:
    """Proxy that releases pool-acquired connections on close()."""

    def __init__(self, pool: asyncpg.Pool, connection: asyncpg.Connection):
        self._pool = pool
        self._connection = connection

    def __getattr__(self, name: str):
        return getattr(self._connection, name)

    async def close(self) -> None:
        await self._pool.release(self._connection)


def _normalize_asyncpg_dsn(raw_dsn: str) -> str:
    return raw_dsn.replace("postgresql+asyncpg://", "postgresql://", 1)


def _parse_postgres_dsn(dsn: str) -> tuple[str, str, str, int, str]:
    """Parse postgresql://user:pass@host:port/db with support for @ in password."""
    if "://" not in dsn:
        raise ValueError("Invalid DATABASE_URL format")

    _, rest = dsn.split("://", 1)
    credentials, host_and_db = rest.rsplit("@", 1)
    username, password = credentials.split(":", 1)
    host_port, database = host_and_db.split("/", 1)

    if ":" in host_port:
        host, port_str = host_port.rsplit(":", 1)
        port = int(port_str)
    else:
        host = host_port
        port = 5432

    return unquote(username), unquote(password), host, port, database


async def _get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is not None:
        return _pool

    dsn = _normalize_asyncpg_dsn(settings.database_url)
    username, password, host, port, database = _parse_postgres_dsn(dsn)
    ssl = "require" if "supabase" in host else None

    _pool = await asyncpg.create_pool(
        user=username,
        password=password,
        database=database,
        host=host,
        port=port,
        ssl=ssl,
        min_size=1,
        max_size=10,
    )
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def get_connection() -> asyncpg.Connection:
    pool = await _get_pool()
    connection = await pool.acquire()
    return _PooledConnection(pool, connection)
