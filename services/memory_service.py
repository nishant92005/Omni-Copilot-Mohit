from typing import Optional, Tuple

import streamlit as st

from models.email_model import Email


REFERENCE_REPLY_PHRASES = (
    "reply to last email",
    "reply to that email",
    "respond to it",
)

ORDINAL_INDEX_MAP = {
    "first": 0,
    "second": 1,
    "third": 2,
    "fourth": 3,
    "fifth": 4,
}


def init_memory_state() -> None:
    """
    Initialize memory-related session state keys.
    """
    if "last_emails" not in st.session_state:
        st.session_state.last_emails = []
    if "selected_email" not in st.session_state:
        st.session_state.selected_email = None
    if "last_intent" not in st.session_state:
        st.session_state.last_intent = "general_chat"


def store_last_emails(emails: list[Email]) -> None:
    """
    Persist fetched emails as short-term memory context.
    """
    st.session_state.last_emails = emails


def store_selected_email(email: Optional[Email]) -> None:
    """
    Persist currently selected email for follow-up commands.
    """
    st.session_state.selected_email = email


def set_last_intent(intent: str) -> None:
    """
    Track last intent for conversational context.
    """
    st.session_state.last_intent = intent


def is_reply_reference_command(user_text: str) -> bool:
    normalized = user_text.lower()
    return any(phrase in normalized for phrase in REFERENCE_REPLY_PHRASES)


def resolve_email_from_memory(user_text: str) -> Tuple[Optional[Email], Optional[str]]:
    """
    Resolve contextual email references such as:
    - 'reply to that email' -> selected_email
    - 'second email' -> last_emails[1]
    """
    normalized = user_text.lower()
    last_emails = st.session_state.get("last_emails", [])
    selected_email = st.session_state.get("selected_email")

    if is_reply_reference_command(normalized):
        if selected_email:
            return selected_email, None
        return None, "Please fetch emails first"

    for ordinal, index in ORDINAL_INDEX_MAP.items():
        if ordinal in normalized and "email" in normalized:
            if not last_emails:
                return None, "Please fetch emails first"
            if index >= len(last_emails):
                return None, f"I only found {len(last_emails)} emails in memory."
            return last_emails[index], None

    if "second one" in normalized:
        if not last_emails:
            return None, "Please fetch emails first"
        if len(last_emails) < 2:
            return None, "I do not have a second email in memory yet."
        return last_emails[1], None

    if "first one" in normalized:
        if not last_emails:
            return None, "Please fetch emails first"
        return last_emails[0], None

    return None, None
