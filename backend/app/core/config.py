from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env leży w głównym katalogu projektu (obok docker-compose.yml)
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    # Adresy, z których przeglądarka może wywoływać API (frontend dev: Vite na porcie 5173).
    # Można nadpisać w .env jako listę JSON, np. CORS_ORIGINS=["https://moja-domena.pl"]
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
