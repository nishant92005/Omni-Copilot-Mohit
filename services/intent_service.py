def detect_intent(user_input: str) -> str:
    """
    Detect high-level user intent for routing.
    """
    text = user_input.lower()
    reply_keywords = (
        "reply to last email",
        "reply to that email",
        "respond to it",
        "draft a reply",
        "reply to this",
    )
    email_keywords = (
        "email",
        "emails",
        "inbox",
        "message",
        "messages",
        "summarize my emails",
        "important emails",
        "first email",
        "second email",
        "first one",
        "second one",
    )
    if any(keyword in text for keyword in reply_keywords):
        return "email_reply"
    if any(keyword in text for keyword in email_keywords):
        return "email_summary"
    return "general_chat"


def detect_workflow(user_input: str) -> list[str]:
    """
    Detect multi-step workflow tasks from a single user input.
    """
    text = user_input.lower()
    has_chain = " and " in text or " then " in text

    tasks: list[str] = []
    if any(keyword in text for keyword in ("summarize", "summary", "important emails")):
        tasks.append("summarize_emails")
    if any(keyword in text for keyword in ("reply", "respond", "draft")):
        tasks.append("reply_email")

    if has_chain and tasks:
        return tasks

    if tasks:
        return [tasks[0]]

    # Fallback to single-task routing from existing intent detector.
    intent = detect_intent(user_input)
    if intent == "email_summary":
        return ["summarize_emails"]
    if intent == "email_reply":
        return ["reply_email"]
    return ["general_chat"]
