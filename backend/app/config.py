from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[2]


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CARTEIRA_", env_file=RAIZ / ".env", extra="ignore")

    host: str = "127.0.0.1"
    porta: int = 8000
    hosts_permitidos: str = "localhost,127.0.0.1"
    database_url: str = f"sqlite:///{RAIZ / 'dados' / 'carteira.db'}"
    registro_diario: bool = True
    pasta_front: Path = RAIZ / "frontend" / "dist"

    @property
    def lista_hosts(self) -> list[str]:
        return [h.strip() for h in self.hosts_permitidos.split(",") if h.strip()]


@lru_cache
def obter_config() -> Config:
    return Config()
