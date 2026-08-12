from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "我的法律助手"
    db_path: str = "data/my_legal_assistant.db"
    database_url: str = ""
    jwt_secret: str = ""
    jwt_expire_minutes: int = 60 * 24 * 7
    otp_expire_seconds: int = 300
    otp_cooldown_seconds: int = 60
    otp_debug: bool = False
    sms_provider: str = "console"
    guest_expire_minutes: int = 60 * 24
    llm_enabled: bool = False
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_prefix="MY_LEGAL_",
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
