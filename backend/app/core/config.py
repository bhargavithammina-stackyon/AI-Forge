from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    google_api_key: str | None = Field(default=None, alias="GOOGLE_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    gemini_image_model: str = Field(
        default="gemini-2.0-flash-preview-image-generation",
        alias="GEMINI_IMAGE_MODEL",
    )
    litellm_proxy_url: str | None = Field(default=None, alias="LITELLM_PROXY_URL")
    litellm_virtual_key: str | None = Field(default=None, alias="LITELLM_VIRTUAL_KEY")
    llm_model: str = Field(default="gemini/gemini-2.5-flash", alias="LLM_MODEL")
    litellm_image_model: str = Field(
        default="gemini/imagen-4.0-fast-generate-001",
        alias="LITELLM_IMAGE_MODEL",
    )
    litellm_embedding_model: str = Field(
        default="text-embedding-3-large",
        alias="LITELLM_EMBEDDING_MODEL",
    )
    google_service_account_json: str | None = Field(default=None, alias="GOOGLE_SERVICE_ACCOUNT_JSON")
    litellm_model_legacy: str | None = Field(default=None, alias="LITELLM_MODEL")
    database_url: str = Field(..., alias="DATABASE_URL")
    supabase_url: str | None = Field(default=None, alias="SUPABASE_URL")
    supabase_anon_key: str | None = Field(default=None, alias="SUPABASE_ANON_KEY")
    # Kept for backward compatibility, will be removed after auth refactor
    employee_email_domain: str = Field(default="stackyon.com", alias="EMPLOYEE_EMAIL_DOMAIN")
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173", alias="CORS_ORIGINS")
    allowed_email_domains: str = Field(default="stackyon.com", alias="ALLOWED_EMAIL_DOMAINS")
    
    # Conversation memory window — number of past Q&A pairs to include
    chat_memory_window: int = Field(default=5, alias="CHAT_MEMORY_WINDOW")

    # JWT settings
    jwt_secret_key: str = Field(default="your-secret-key-change-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    sql_connection_crypto_key: str | None = Field(default=None, alias="SQL_CONNECTION_CRYPTO_KEY")

    # File upload settings
    max_upload_mb: int = Field(default=20, alias="MAX_UPLOAD_MB")
    upload_dir: str = Field(default="./uploads", alias="UPLOAD_DIR")
    enforce_file_signatures: bool = Field(default=True, alias="ENFORCE_FILE_SIGNATURES")
    enable_malware_scan: bool = Field(default=False, alias="ENABLE_MALWARE_SCAN")
    enforce_malware_scan: bool = Field(default=False, alias="ENFORCE_MALWARE_SCAN")
    clamav_host: str = Field(default="127.0.0.1", alias="CLAMAV_HOST")
    clamav_port: int = Field(default=3310, alias="CLAMAV_PORT")
    clamav_timeout_seconds: int = Field(default=5, alias="CLAMAV_TIMEOUT_SECONDS")
    allowed_image_types: str = Field(default="jpg,jpeg,png,gif,webp", alias="ALLOWED_IMAGE_TYPES")
    allowed_video_types: str = Field(default="mp4,webm,mov,avi", alias="ALLOWED_VIDEO_TYPES")
    allowed_code_types: str = Field(default="py,js,ts,java,cpp,c,php,rb,go,rust,sql,html,css", alias="ALLOWED_CODE_TYPES")
    allowed_table_types: str = Field(default="csv,xlsx,xls", alias="ALLOWED_TABLE_TYPES")
    allowed_pdf_types: str = Field(default="pdf", alias="ALLOWED_PDF_TYPES")

    # ChromaDB settings
    chroma_persist_dir: str = Field(default="./chroma_db", alias="CHROMA_PERSIST_DIR")
    embedding_batch_size: int = Field(default=64, alias="EMBEDDING_BATCH_SIZE")

    # OCR settings for scanned PDFs
    enable_pdf_ocr: bool = Field(default=True, alias="ENABLE_PDF_OCR")
    ocr_max_pages: int = Field(default=30, alias="OCR_MAX_PAGES")
    ocr_language: str = Field(default="eng", alias="OCR_LANGUAGE")

    # Always load backend/.env regardless of current working directory.
    _backend_env = Path(__file__).resolve().parents[2] / ".env"
    model_config = SettingsConfigDict(
        env_file=(str(_backend_env), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def resolved_api_key(self) -> str | None:
        return self.gemini_api_key or self.google_api_key

    @property
    def use_litellm(self) -> bool:
        return bool(self.litellm_proxy_url and self.litellm_virtual_key)

    @property
    def resolved_llm_model(self) -> str:
        return self.litellm_model_legacy or self.llm_model

    @property
    def LLM_MODEL(self) -> str:
        return self.resolved_llm_model

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_email_domains_list(self) -> list[str]:
        return [domain.strip().lower() for domain in self.allowed_email_domains.split(",") if domain.strip()]

    @property
    def allowed_image_types_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_image_types.split(",") if ext.strip()]

    @property
    def allowed_video_types_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_video_types.split(",") if ext.strip()]

    @property
    def allowed_code_types_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_code_types.split(",") if ext.strip()]

    @property
    def allowed_table_types_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_table_types.split(",") if ext.strip()]

    @property
    def allowed_pdf_types_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_pdf_types.split(",") if ext.strip()]


settings = Settings()
