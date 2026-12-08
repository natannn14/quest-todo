from typing import Optional

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


# Valores publicados no .env.example: qualquer pessoa os conhece
VALORES_DE_EXEMPLO = {
    "AUTH_PASSWORD": "troque_por_uma_senha_forte",
    "AUTH_SECRET_KEY": "gere_uma_chave_aleatoria_com_no_minimo_32_caracteres",
}


class Settings(BaseSettings):
    """
    Configurações da aplicação carregadas a partir de variáveis de ambiente (.env).
    Credenciais de autenticação são obrigatórias: sem elas a API não inicia (falha fechada).
    """

    APP_NAME: str = "Quest To-Do RPG API"
    APP_ENV: str = "development"
    APP_PORT: int = 8000

    # Banco de dados: aceita DATABASE_URL (padrão de plataformas cloud como Render/Railway/Koyeb)
    # ou as variáveis separadas usadas pelo docker-compose local.
    DATABASE_URL: Optional[str] = None
    POSTGRES_USER: str = "quest_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "quest_todo_db"
    POSTGRES_HOST: str = "db"
    POSTGRES_PORT: int = 5432

    # Autenticação de usuário único (valores vêm somente do ambiente)
    AUTH_EMAIL: str = Field(..., min_length=3)
    AUTH_PASSWORD: str = Field(..., min_length=8)
    AUTH_SECRET_KEY: str = Field(..., min_length=32)
    AUTH_SESSAO_HORAS: int = Field(default=168, ge=1, le=24 * 30)
    COOKIE_SECURE: bool = True

    # Blindagem para rede pública
    RATE_LIMIT_LOGIN_POR_MINUTO: int = Field(default=5, ge=1)
    RATE_LIMIT_ESCRITA_POR_MINUTO: int = Field(default=60, ge=1)
    # Quantos proxies reversos confiáveis existem na frente da API (0 = acesso direto).
    # Com 1, o IP do cliente é o último valor do cabeçalho X-Forwarded-For.
    TRUSTED_PROXY_HOPS: int = Field(default=0, ge=0, le=5)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _url_vazia_vira_none(cls, valor: Optional[str]) -> Optional[str]:
        """Trata DATABASE_URL vazia como ausente."""
        if isinstance(valor, str) and not valor.strip():
            return None
        return valor

    @field_validator("AUTH_PASSWORD", "AUTH_SECRET_KEY")
    @classmethod
    def _recusa_valor_de_exemplo(cls, valor: str, info: ValidationInfo) -> str:
        if valor == VALORES_DE_EXEMPLO[info.field_name]:
            raise ValueError(
                f"{info.field_name} ainda é o valor de exemplo do .env.example. "
                "Defina um valor seu antes de iniciar a API."
            )
        return valor

    @property
    def is_producao(self) -> bool:
        return self.APP_ENV.lower() in {"production", "producao", "prod"}

    @property
    def database_url(self) -> str | URL:
        """
        Retorna a URL de conexão para o SQLAlchemy.
        - Se DATABASE_URL existir, normaliza o esquema para o driver psycopg 3
          (plataformas cloud costumam entregar 'postgres://' ou 'postgresql://').
        - Caso contrário, monta a URL a partir das variáveis POSTGRES_* (escapando a senha).
        """
        if self.DATABASE_URL:
            url = self.DATABASE_URL.strip()
            for prefixo in ("postgres://", "postgresql://"):
                if url.startswith(prefixo):
                    return "postgresql+psycopg://" + url[len(prefixo):]
            return url

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()
