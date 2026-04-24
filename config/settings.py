import os
from pathlib import Path

from dotenv import load_dotenv

# Load local environment variables for development/deployment.
load_dotenv()

# Streamlit app settings.
APP_TITLE = "Omni Copilot"
APP_ICON = "🤖"
APP_LAYOUT = "centered"

# OpenAI settings.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
OPENAI_TEMPERATURE = 0.4
SYSTEM_PROMPT = "You are an AI assistant that helps users manage and summarize emails."
LOCAL_TIMEZONE = os.getenv("LOCAL_TIMEZONE", "Asia/Kolkata")

# Gmail OAuth settings.
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive.metadata.readonly",
]
GOOGLE_OAUTH_PORT = int(os.getenv("GOOGLE_OAUTH_PORT", "8080"))
BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_google_client_secret_file() -> str:
    env_value = os.getenv("GOOGLE_CLIENT_SECRET_FILE", "").strip()
    if env_value:
        env_path = Path(env_value)
        if not env_path.is_absolute():
            env_path = BASE_DIR / env_path
        if env_path.exists():
            return str(env_path)

    candidate_paths = [
        BASE_DIR / "credentials.json",
        BASE_DIR / "backend" / "credentials.json",
    ]
    candidate_paths.extend(sorted((BASE_DIR / "backend").glob("client_secret*.json")))

    for path in candidate_paths:
        if path.exists():
            return str(path)

    return str(BASE_DIR / "credentials.json")


GOOGLE_CLIENT_SECRET_FILE = _resolve_google_client_secret_file()
GMAIL_SCOPES = GOOGLE_SCOPES
TOKEN_FILE_PATH = Path("data") / "token.json"
