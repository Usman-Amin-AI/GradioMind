import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DOTENV_PATH = BASE_DIR / ".env"

if DOTENV_PATH.exists():
    load_dotenv(DOTENV_PATH)


def _get_bool(key: str, default: bool = False) -> bool:
    value = os.getenv(key)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, default))
    except ValueError:
        return default


LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").strip().lower()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo").strip()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama2").strip()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").strip()
DATABASE_PATH = os.getenv("GRADIOMIND_DB_PATH", str(BASE_DIR / "chat_history.db"))

GRADIO_SERVER_NAME = os.getenv("GRADIO_SERVER_NAME", "0.0.0.0").strip()
GRADIO_SERVER_PORT = _get_int("GRADIO_SERVER_PORT", 7860)
GRADIO_SHARE = _get_bool("GRADIO_SHARE", False)
GRADIO_DEBUG = _get_bool("GRADIO_DEBUG", False)

OPENAI_MODERATION_MODEL = os.getenv("OPENAI_MODERATION_MODEL", "omni-moderation-latest").strip()

GRADIO_AUTH_ENABLED = _get_bool("GRADIO_AUTH_ENABLED", False)
GRADIO_AUTH_USERNAME = os.getenv("GRADIO_AUTH_USERNAME")
GRADIO_AUTH_PASSWORD = os.getenv("GRADIO_AUTH_PASSWORD")
GRADIO_AUTH_USERS_RAW = os.getenv("GRADIO_AUTH_USERS", "")
GRADIO_AUTH_USERS = {}
GRADIO_AUTH = None

if GRADIO_AUTH_USERS_RAW:
    for pair in [item.strip() for item in GRADIO_AUTH_USERS_RAW.split(",") if item.strip()]:
        if ":" not in pair:
            raise ValueError(
                "GRADIO_AUTH_USERS must contain comma-separated username:password pairs."
            )
        name, pwd = pair.split(":", 1)
        GRADIO_AUTH_USERS[name.strip()] = pwd.strip()

if GRADIO_AUTH_ENABLED:
    if not GRADIO_AUTH_USERS and not (GRADIO_AUTH_USERNAME and GRADIO_AUTH_PASSWORD):
        raise ValueError(
            "GRADIO_AUTH_ENABLED is true, but no valid auth credentials are configured."
        )
    if GRADIO_AUTH_USERNAME and GRADIO_AUTH_PASSWORD:
        GRADIO_AUTH_USERS.setdefault(GRADIO_AUTH_USERNAME, GRADIO_AUTH_PASSWORD)

    if GRADIO_AUTH_USERS:
        if len(GRADIO_AUTH_USERS) == 1:
            GRADIO_AUTH = next(iter(GRADIO_AUTH_USERS.items()))
        else:
            GRADIO_AUTH = list(GRADIO_AUTH_USERS.items())

if GRADIO_SHARE and not GRADIO_AUTH_ENABLED:
    raise ValueError("GRADIO_SHARE is enabled, but GRADIO_AUTH_ENABLED is not enabled. Public sharing requires auth.")
