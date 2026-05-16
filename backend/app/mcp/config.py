"""
MCP Configuration
Environment variables for MCP setup
"""
import os
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class MCPSettings(BaseSettings):
    """MCP Server configuration"""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    # MCP Server settings
    MCP_SERVER_URL: str = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:3001")
    MCP_SERVER_PORT: int = int(os.getenv("MCP_SERVER_PORT", "3001"))
    MCP_SERVER_HOST: str = os.getenv("MCP_SERVER_HOST", "127.0.0.1")

    # Tool settings
    ENABLE_WEB_SEARCH: bool = os.getenv("ENABLE_WEB_SEARCH", "true").lower() == "true"
    ENABLE_CODE_EXECUTOR: bool = (
        os.getenv("ENABLE_CODE_EXECUTOR", "true").lower() == "true"
    )
    ENABLE_DATABASE_QUERY: bool = (
        os.getenv("ENABLE_DATABASE_QUERY", "false").lower() == "true"
    )
    ENABLE_FILE_READER: bool = os.getenv("ENABLE_FILE_READER", "false").lower() == "true"

    # Tool execution settings
    TOOL_TIMEOUT_SECONDS: int = int(os.getenv("TOOL_TIMEOUT_SECONDS", "30"))
    MAX_TOOL_CALLS_PER_REQUEST: int = int(os.getenv("MAX_TOOL_CALLS_PER_REQUEST", "10"))

    # Security settings
    FILE_READ_DIR: str = os.getenv("FILE_READ_DIR", "/tmp")
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", ":memory:")

    # Cache settings
    TOOL_CACHE_TTL_SECONDS: int = int(os.getenv("TOOL_CACHE_TTL_SECONDS", "300"))

    # Project 12 research MCP settings
    MCP_ARXIV_MAX_RESULTS: int = int(os.getenv("MCP_ARXIV_MAX_RESULTS", "8"))
    MCP_ARXIV_TIMEOUT: int = int(os.getenv("MCP_ARXIV_TIMEOUT", "20"))
    MCP_ARXIV_RETRIES: int = int(os.getenv("MCP_ARXIV_RETRIES", "3"))

mcp_settings = MCPSettings()
