import json
from typing import Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from config.settings import (
    GOOGLE_CLIENT_SECRET_FILE,
    GOOGLE_OAUTH_PORT,
    GOOGLE_SCOPES,
    TOKEN_FILE_PATH,
)


def _save_token(credentials: Credentials) -> None:
    TOKEN_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE_PATH.write_text(credentials.to_json(), encoding="utf-8")


def clear_google_token() -> None:
    if TOKEN_FILE_PATH.exists():
        TOKEN_FILE_PATH.unlink()


def _has_required_scopes(token_data: dict) -> bool:
    stored_scopes = set(token_data.get("scopes") or [])
    return set(GOOGLE_SCOPES).issubset(stored_scopes)


def load_google_credentials(interactive: bool = False) -> Tuple[Optional[Credentials], Optional[str]]:
    credentials: Optional[Credentials] = None
    missing_scope_access = False

    if TOKEN_FILE_PATH.exists():
        try:
            token_data = json.loads(TOKEN_FILE_PATH.read_text(encoding="utf-8"))
            if token_data and token_data.get("client_id") and _has_required_scopes(token_data):
                credentials = Credentials.from_authorized_user_file(
                    str(TOKEN_FILE_PATH), GOOGLE_SCOPES
                )
            elif token_data and token_data.get("client_id"):
                missing_scope_access = True
            else:
                clear_google_token()
        except (json.JSONDecodeError, ValueError):
            clear_google_token()

    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            _save_token(credentials)
        except Exception as error:
            if interactive:
                clear_google_token()
                credentials = None
            else:
                return None, f"Could not refresh Google session: {error}"

    if credentials and credentials.valid:
        return credentials, None

    if not interactive:
        if missing_scope_access:
            return (
                None,
                "Google Workspace needs reconnecting to grant Gmail, Docs, and Calendar permissions. Click 'Connect Google' to continue.",
            )
        return None, "Google Workspace is not authenticated. Click 'Connect Google' to continue."

    try:
        if missing_scope_access:
            clear_google_token()
        flow = InstalledAppFlow.from_client_secrets_file(
            GOOGLE_CLIENT_SECRET_FILE, GOOGLE_SCOPES
        )
        credentials = flow.run_local_server(port=GOOGLE_OAUTH_PORT)
        _save_token(credentials)
        return credentials, None
    except FileNotFoundError:
        return (
            None,
            "Missing OAuth client file. Add credentials.json or set GOOGLE_CLIENT_SECRET_FILE.",
        )
    except Exception as error:
        return None, f"Google OAuth failed: {error}"


def authenticate_google() -> Tuple[bool, str]:
    credentials, error = load_google_credentials(interactive=True)
    if error:
        return False, error
    return bool(credentials), "Google Workspace connected successfully."


def is_google_connected() -> bool:
    credentials, _ = load_google_credentials(interactive=False)
    return bool(credentials and credentials.valid)
