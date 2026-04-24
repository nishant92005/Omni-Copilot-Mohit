from typing import List

from models.email_model import Email


def format_emails_for_prompt(emails: List[Email]) -> str:
    """
    Convert email list into a concise AI-friendly context block.
    """
    if not emails:
        return ""

    rows = []
    for email in emails:
        rows.append(
            (
                f"- From: {email.sender}\n"
                f"  Subject: {email.subject}\n"
                f"  Date: {email.date}\n"
                f"  Snippet: {email.snippet}"
            )
        )

    return "Latest Gmail emails:\n" + "\n".join(rows)


def format_tagged_response(tag: str, content: str) -> str:
    """
    Add a compact tag label above assistant output.
    """
    return f"**Tags:** `{tag}`\n\n{content}"
