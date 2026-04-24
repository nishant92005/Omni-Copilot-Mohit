from typing import Dict, List

from models.email_model import Email
from services.ai_service import generate_email_reply, get_ai_response
from services.gmail_service import get_emails


IMPORTANT_HINTS = ("urgent", "important", "asap", "deadline", "action required")


def _select_important_emails(emails: List[Email], max_items: int = 2) -> List[Email]:
    """
    Pick top important emails using lightweight keyword scoring.
    """
    ranked: List[tuple[int, Email]] = []
    for email in emails:
        content = f"{email.subject} {email.snippet}".lower()
        score = sum(1 for hint in IMPORTANT_HINTS if hint in content)
        ranked.append((score, email))

    ranked.sort(key=lambda item: item[0], reverse=True)
    top_emails = [email for score, email in ranked if score > 0][:max_items]
    if top_emails:
        return top_emails
    return emails[:max_items]


def execute_workflow(tasks: List[str], cached_emails: List[Email] | None = None) -> Dict[str, object]:
    """
    Execute tasks in order and return structured workflow outputs.
    """
    steps: List[str] = []
    errors: List[str] = []
    summary_text = ""
    reply_drafts: List[Dict[str, object]] = []
    emails = list(cached_emails or [])

    for index, task in enumerate(tasks, start=1):
        if task == "summarize_emails":
            steps.append(f"Step {index}: Summarizing emails...")
            if not emails:
                fetch_result = get_emails(max_results=8)
                if fetch_result.get("error"):
                    errors.append(str(fetch_result["error"]))
                    continue
                emails = fetch_result.get("emails") or []
                if not emails:
                    errors.append("Please fetch emails first")
                    continue

            # Keep AI context small by limiting to first 5 emails.
            summary_messages = [
                {
                    "role": "user",
                    "content": (
                        "Summarize these emails. Keep it concise with two sections: "
                        "Key highlights and Important emails."
                    ),
                }
            ]
            summary_text = get_ai_response(summary_messages, emails[:5])

        elif task == "reply_email":
            steps.append(f"Step {index}: Generating replies...")
            if not emails:
                fetch_result = get_emails(max_results=8)
                if fetch_result.get("error"):
                    errors.append(str(fetch_result["error"]))
                    continue
                emails = fetch_result.get("emails") or []
                if not emails:
                    errors.append("Please fetch emails first")
                    continue

            for email in _select_important_emails(emails, max_items=2):
                draft = generate_email_reply(email)
                reply_drafts.append({"email": email, "draft": draft})

        else:
            steps.append(f"Step {index}: Skipped unsupported task '{task}'.")

    return {
        "steps": steps,
        "errors": errors,
        "summary_text": summary_text,
        "reply_drafts": reply_drafts,
        "emails": emails,
    }
