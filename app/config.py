import os
import secrets
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_password: str = os.environ.get("APP_PASSWORD", "")
    secret_key: str = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    database_url: str = os.environ.get("DATABASE_URL") or f"sqlite:///{(ROOT / 'fooder.db').as_posix()}"
    anthropic_api_key: str = os.environ.get("ANTHROPIC_API_KEY", "")
    claude_model: str = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
    default_store_id: str = os.environ.get("DEFAULT_STORE_ID", "269")  # Lidl Zagreb, Ulica Julija Knifera 10 (Središće)
    timezone: str = "Europe/Zagreb"
    secure_cookies: bool = os.environ.get("SECURE_COOKIES", "1" if os.environ.get("RENDER") else "0") == "1"


settings = Settings()
