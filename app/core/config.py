from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Configurações da aplicação carregadas a partir de variáveis de ambiente (.env).
    """

    APP_NAME: str = "Quest To-Do RPG API"
    APP_ENV: str = "development"
    APP_PORT: int = 8000

    # URL de conexão com o PostgreSQL
    DATABASE_URL: str = "postgresql+psycopg://quest_user:troque_esta_senha_segura@db:5432/quest_todo_db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
