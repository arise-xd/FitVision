import os
from pathlib import Path

from pydantic import AnyHttpUrl, SecretStr

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "ml_service"
DB_PATH = DATA_DIR / os.getenv("ML_DB_NAME", "jobs.sqlite3")


def get_token() -> SecretStr:
    token = os.getenv("ML_API_TOKEN", "").strip()
    if not token or not token.isascii() or any(char.isspace() for char in token):
        raise RuntimeError("Set ML_API_TOKEN to the shared Backend token")
    return SecretStr(token)


def get_backend_url() -> str:
    value = os.getenv("ML_BACKEND_URL", "").strip()
    if not value:
        raise RuntimeError("Set ML_BACKEND_URL to the Java Backend base URL")
    url = AnyHttpUrl(value)
    if url.username or url.password or url.query or url.fragment:
        raise RuntimeError("ML_BACKEND_URL must be a base URL without credentials or query")
    return str(url).rstrip("/")
