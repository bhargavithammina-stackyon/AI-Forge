from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    google_api_key: str | None = Field(default=None, alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    litellm_proxy_url: str | None = Field(default=None, alias="LITELLM_PROXY_URL")
    litellm_virtual_key: str | None = Field(default=None, alias="LITELLM_VIRTUAL_KEY")
    llm_model: str = Field(default="gemini/gemini-2.5-flash", alias="LLM_MODEL")
    litellm_model_legacy: str | None = Field(default=None, alias="LITELLM_MODEL")
    database_url: str = Field(..., alias="DATABASE_URL")
    supabase_url: str | None = Field(default=None, alias="SUPABASE_URL")
    supabase_anon_key: str | None = Field(default=None, alias="SUPABASE_ANON_KEY")
    # Kept for backward compatibility, will be removed after auth refactor
    employee_email_domain: str = Field(default="stackyon.com", alias="EMPLOYEE_EMAIL_DOMAIN")
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173", alias="CORS_ORIGINS")
    allowed_email_domains: str = Field(default="stackyon.com", alias="ALLOWED_EMAIL_DOMAINS")
    
    # JWT settings
    jwt_secret_key: str = Field(default="your-secret-key-change-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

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


settings = Settings()
