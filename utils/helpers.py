def sanitize_text(raw_text: str) -> str:
    """
    Collapse extra whitespace for clean rendering and prompts.
    """
    return " ".join((raw_text or "").split())


def truncate_text(text: str, max_len: int) -> str:
    """
    Truncate long content to avoid prompt token overflow.
    """
    cleaned = sanitize_text(text)
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 3]}..."
from typing import Dict, List


def detect_data_source(user_text: str) -> str:
    """
    Classify which source should be used for this user query.
    """
    normalized = user_text.lower()
    email_keywords = (
        "email",
        "emails",
        "inbox",
        "mail",
        "summarize my emails",
        "important emails",
    )
    calendar_keywords = (
        "meeting",
        "meetings",
        "calendar",
        "schedule",
        "event",
        "today",
    )

    if any(keyword in normalized for keyword in email_keywords):
        return "Emails"
    if any(keyword in normalized for keyword in calendar_keywords):
        return "Calendar"
    return "General"


def build_data_context(data_source: str, context_data: Dict[str, List[Dict[str, str]]]) -> str:
    """
    Build context text injected into the model prompt.
    """
    if data_source == "Emails":
        emails = context_data.get("emails", [])
        if not emails:
            return ""

        email_lines = "\n".join(
            (
                f"- From: {email.get('sender', 'Unknown')}\n"
                f"  Subject: {email.get('subject', 'No Subject')}\n"
                f"  Date: {email.get('date', 'Unknown')}\n"
                f"  Snippet: {email.get('snippet', '')}"
            )
            for email in emails
        )
        return f"Latest Gmail emails:\n{email_lines}"

    if data_source == "Calendar":
        events = context_data.get("calendar_events", [])
        if not events:
            return ""
        event_lines = "\n".join(
            f"- {event['date']} at {event['time']}: {event['title']}"
            for event in events
        )
        return f"Relevant calendar events:\n{event_lines}"

    return ""


def format_assistant_response(data_source: str, assistant_text: str) -> str:
    """
    Add a simple label/tag for better UI visibility.
    """
    return f"**Tags:** `{data_source}`\n\n{assistant_text}"
