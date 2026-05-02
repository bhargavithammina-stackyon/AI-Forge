"""Database bootstrap helpers."""

from app.db.session import get_connection


async def ensure_auth_tables() -> None:
    """Ensure required auth and chat tables exist."""
    connection = await get_connection()
    try:
        await connection.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id VARCHAR(36) PRIMARY KEY,
                full_name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await connection.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")

        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id uuid PRIMARY KEY,
                email text NOT NULL UNIQUE,
                full_name text,
                created_at timestamptz NOT NULL DEFAULT now(),
                updated_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )

        await connection.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = 'profiles_id_fkey'
                ) THEN
                    ALTER TABLE profiles DROP CONSTRAINT profiles_id_fkey;
                END IF;
            END
            $$;
            """
        )

        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_threads (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                title text NOT NULL DEFAULT 'New Chat',
                created_at timestamptz NOT NULL DEFAULT now(),
                updated_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )

        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_messages (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                thread_id uuid NOT NULL REFERENCES chat_threads(id) ON DELETE CASCADE,
                role text NOT NULL CHECK (role IN ('user', 'assistant')),
                content text NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now()
            )
            """
        )

        await connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_chat_threads_user_id_updated_at ON chat_threads(user_id, updated_at DESC)"
        )
        await connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_chat_messages_thread_id_created_at ON chat_messages(thread_id, created_at ASC)"
        )

        await connection.execute("ALTER TABLE profiles DISABLE ROW LEVEL SECURITY")
        await connection.execute("ALTER TABLE chat_threads DISABLE ROW LEVEL SECURITY")
        await connection.execute("ALTER TABLE chat_messages DISABLE ROW LEVEL SECURITY")
    finally:
        await connection.close()
