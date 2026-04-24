from dataclasses import dataclass


@dataclass
class Email:
    """
    Structured email entity used across services and UI.
    """

    sender: str
    subject: str
    snippet: str
    date: str
    id: str = ""
    thread_id: str = ""
