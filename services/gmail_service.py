import base64
import json
import re
import socket
from email.message import EmailMessage
from email.utils import parseaddr
from typing import Dict, List, Optional, Tuple

import streamlit as st
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config.settings import GMAIL_SCOPES
from models.email_model import Email
from services.google_auth_service import authenticate_google, load_google_credentials
from utils.helpers import sanitize_text, truncate_text


def _validate_email_address(email: str) -> bool:
    """
    Validate email address format using regex.
    """
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def _extract_header(headers: List[Dict[str, str]], header_name: str) -> str:
    for header in headers:
        if header.get("name", "").lower() == header_name.lower():
            return header.get("value", "").strip()
    return "Unknown"


def _load_credentials(interactive: bool = False) -> Tuple[Optional[Credentials], Optional[str]]:
    return load_google_credentials(interactive=interactive)


def authenticate_gmail() -> Tuple[bool, str]:
    """
    Perform OAuth login and persist token.
    """
    return authenticate_google()


def is_gmail_connected() -> bool:
    """
    Check if Gmail OAuth credentials are already valid.
    """
    credentials, _ = _load_credentials(interactive=False)
    return bool(credentials and credentials.valid)


@st.cache_data(ttl=60, show_spinner=False)
def _fetch_emails_cached(credentials_payload: str, max_results: int) -> Dict[str, object]:
    """
    Cached Gmail fetch helper to reduce repeated API calls.
    """
    credentials = Credentials.from_authorized_user_info(
        json.loads(credentials_payload), GMAIL_SCOPES
    )
    try:
        service = build("gmail", "v1", credentials=credentials)
        response = (
            service.users().messages().list(userId="me", maxResults=max_results).execute()
        )
        messages = response.get("messages", [])
        if not messages:
            return {"emails": [], "connected": True, "error": "No emails found."}

        emails: List[Email] = []
        for message in messages:
            message_id = message.get("id", "")
            if not message_id:
                continue

            raw_message = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=message_id,
                    format="metadata",
                    metadataHeaders=["From", "Subject", "Date"],
                )
                .execute()
            )
            headers = raw_message.get("payload", {}).get("headers", [])
            emails.append(
                Email(
                    id=message_id,
                    thread_id=raw_message.get("threadId", ""),
                    sender=truncate_text(_extract_header(headers, "From"), 120),
                    subject=truncate_text(_extract_header(headers, "Subject"), 180),
                    snippet=truncate_text(
                        sanitize_text(raw_message.get("snippet", "")), 300
                    ),
                    date=truncate_text(_extract_header(headers, "Date"), 120),
                )
            )

        return {"emails": emails, "connected": True, "error": None}
    except HttpError as error:
        return {"emails": [], "connected": True, "error": f"Gmail API error: {error}"}
    except (socket.gaierror, OSError):
        return {
            "emails": [],
            "connected": True,
            "error": "Network error while contacting Gmail. Please check your internet connection.",
        }
    except Exception as error:
        return {"emails": [], "connected": True, "error": f"Unexpected Gmail error: {error}"}


def get_emails(max_results: int = 10) -> Dict[str, object]:
    """
    Fetch latest Gmail messages and normalize into Email objects.
    """
    credentials, error = _load_credentials(interactive=False)
    if error or not credentials:
        return {"emails": [], "connected": False, "error": error}
    return _fetch_emails_cached(credentials.to_json(), max_results)


def clear_email_cache() -> None:
    """
    Clear cached Gmail email fetch results.
    """
    _fetch_emails_cached.clear()


def send_email(to: str, subject: str, body: str, thread_id: str = "") -> Tuple[bool, str]:
    """
    Send email reply using Gmail API. Requires explicit caller confirmation.
    """
    if not body.strip():
        return False, "Reply body cannot be empty."

    credentials, error = _load_credentials(interactive=False)
    if error or not credentials:
        return False, "Google Workspace is not authenticated. Click 'Connect Google' to continue."

    recipient = parseaddr(to)[1] or to
    if not recipient or not _validate_email_address(recipient):
        return False, f"Invalid recipient email address: {recipient}"

    subject_line = subject.strip() or "No Subject"
    if not subject_line.lower().startswith("re:"):
        subject_line = f"Re: {subject_line}"

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject_line
    message.set_content(body.strip())

    payload: Dict[str, str] = {
        "raw": base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    }
    if thread_id:
        payload["threadId"] = thread_id

    try:
        service = build("gmail", "v1", credentials=credentials)
        service.users().messages().send(userId="me", body=payload).execute()
        clear_email_cache()
        return True, "Reply sent successfully."
    except HttpError as error:
        return False, f"Gmail API error while sending: {error}"
    except (socket.gaierror, OSError):
        return False, "Network error while sending email. Please check your internet connection."
    except Exception as error:
        return False, f"Unexpected send error: {error}"
