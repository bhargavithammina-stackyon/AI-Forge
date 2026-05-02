"""User repository for database operations."""

import uuid
from typing import Any
from app.models.user import User
from app.db.session import get_connection


async def create_user(full_name: str, email: str, password_hash: str | None, user_id: str | None = None) -> dict[str, Any]:
    """Create a new user. password_hash can be None for OAuth users."""
    user_id = user_id or str(uuid.uuid4())
    connection = await get_connection()

    try:
        # Insert user
        query = """
            INSERT INTO users (id, full_name, email, password_hash, created_at, updated_at)
            VALUES ($1, $2, $3, $4, NOW(), NOW())
            RETURNING id, full_name, email, created_at, updated_at
        """
        result = await connection.fetchrow(query, user_id, full_name, email, password_hash)
        if result:
            return dict(result)
        raise ValueError("Failed to create user")
    finally:
        await connection.close()


async def get_user_by_email(email: str) -> dict[str, Any] | None:
    """Get user by email. Returns dict with all user fields."""
    connection = await get_connection()

    try:
        query = "SELECT id, full_name, email, password_hash FROM users WHERE email = $1"
        result = await connection.fetchrow(query, email)
        if result:
            return dict(result)
        return None
    finally:
        await connection.close()


async def get_user_by_id(user_id: str) -> dict[str, Any] | None:
    """Get user by ID. Returns dict with all user fields."""
    connection = await get_connection()

    try:
        query = "SELECT id, full_name, email, password_hash FROM users WHERE id = $1"
        result = await connection.fetchrow(query, user_id)
        if result:
            return dict(result)
        return None
    finally:
        await connection.close()


async def get_password_hash(email: str) -> str | None:
    """Get password hash for user by email."""
    connection = await get_connection()

    try:
        query = "SELECT password_hash FROM users WHERE email = $1"
        result = await connection.fetchval(query, email)
        return result
    finally:
        await connection.close()
