import json
import re
from datetime import datetime, timedelta
from typing import Dict, List

from groq import Groq
from openai import APIConnectionError, OpenAI

from config.settings import (
    GROQ_API_KEY,
    GROQ_MODEL,
    LOCAL_TIMEZONE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from services.calendar_service import create_event, get_events
from services.docs_service import append_to_document, create_document, read_document
from services.gmail_service import send_email


WORKSPACE_KEYWORDS = (
    "send",
    "draft",
    "compose",
    "google doc",
    "google docs",
    "document",
    "docs",
    "calendar",
    "schedule",
    "meeting",
    "meet",
)


def _parse_json_payload(content: str) -> Dict[str, object] | None:
    raw = (content or "").strip()
    if not raw:
        return None

    candidates = [raw]
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidates.append(raw[start : end + 1])

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue

    return None


def _generate_text(prompt: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You generate polished workspace content. "
                "For documents, use clean markdown-style structure with headings (#, ##), "
                "bullet points (-), and **bold** for key items."
            ),
        },
        {"role": "user", "content": prompt},
    ]
    try:
        if OPENAI_API_KEY:
            client = OpenAI(api_key=OPENAI_API_KEY, timeout=20.0)
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                temperature=0.3,
            )
            return response.choices[0].message.content or ""
        if GROQ_API_KEY:
            client = Groq(api_key=GROQ_API_KEY)
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                temperature=0.3,
                max_tokens=800,
            )
            return response.choices[0].message.content or ""
    except Exception:
        return ""
    return ""


def _extract_email_recipient(user_text: str) -> str:
    match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", user_text)
    return match.group(0) if match else ""


def looks_like_workspace_request(user_text: str) -> bool:
    normalized = user_text.lower()
    if any(keyword in normalized for keyword in ("summarize my emails", "important emails", "reply to last email", "reply to that email")):
        return False
    return any(keyword in normalized for keyword in WORKSPACE_KEYWORDS)


def _fallback_plan(user_text: str) -> Dict[str, object]:
    normalized = user_text.lower()

    if "read" in normalized and ("document" in normalized or "doc" in normalized or "docs" in normalized):
        query = user_text.replace("read", "").replace("google docs", "").replace("google doc", "").strip()
        return {
            "summary": "Read a Google Doc.",
            "actions": [
                {
                    "type": "docs_read",
                    "reason": "The request explicitly asks to read a document.",
                    "parameters": {"query": query},
                }
            ],
        }

    if any(keyword in normalized for keyword in ("update", "append", "write", "add")) and (
        "document" in normalized or "docs" in normalized or "google doc" in normalized
    ):
        content = _generate_text(
            "Write polished Google Doc content for this update request.\n"
            "Use this structure when helpful:\n"
            "# Section Title\n"
            "## Key Points\n"
            "- Bullet items\n"
            "- **Important details** in bold\n\n"
            f"Request:\n{user_text}"
        ) or user_text
        query = (
            user_text.replace("update", "")
            .replace("append", "")
            .replace("write", "")
            .replace("add", "")
            .replace("google docs", "")
            .replace("google doc", "")
            .replace("document", "")
            .replace("docs", "")
            .strip()
        )
        return {
            "summary": "Update a Google Doc.",
            "actions": [
                {
                    "type": "docs_write",
                    "reason": "The request asks to update an existing Google Doc.",
                    "parameters": {
                        "title": query or "AI Notes",
                        "query": query or "AI Notes",
                        "content": content,
                    },
                }
            ],
        }

    if "document" in normalized or "docs" in normalized or "google doc" in normalized:
        content = _generate_text(
            "Write a well-formatted Google Doc for this request.\n"
            "Make it substantial and properly structured.\n"
            "Use markdown-style formatting with:\n"
            "- a clear top heading\n"
            "- section headings using ##\n"
            "- bullet points where useful\n"
            "- **bold** for important terms, decisions, dates, or action items\n\n"
            f"Request:\n{user_text}"
        ) or user_text
        return {
            "summary": "Create a Google Doc.",
            "actions": [
                {
                    "type": "docs_create",
                    "reason": "The request mentions Google Docs.",
                    "parameters": {
                        "title": "AI Generated Notes",
                        "content": content,
                    },
                }
            ],
        }

    if "email" in normalized or "mail" in normalized or "draft" in normalized or "compose" in normalized:
        recipient = _extract_email_recipient(user_text)
        body = _generate_text(
            f"Draft a short professional email for this request:\n\n{user_text}"
        ) or user_text
        subject = _generate_text(
            f"Write a concise email subject line for this request:\n\n{user_text}\n\nReturn only the subject."
        ) or "AI Draft"
        return {
            "summary": "Prepare an email.",
            "actions": [
                {
                    "type": "gmail_send" if recipient else "gmail_draft",
                    "reason": "The request mentions email.",
                    "parameters": {
                        "to": recipient,
                        "subject": subject.strip(),
                        "body": body.strip(),
                        "send_now": False,
                    },
                }
            ],
        }

    if "calendar" in normalized or "schedule" in normalized or "meeting" in normalized or "meet" in normalized:
        start = datetime.now().replace(microsecond=0) + timedelta(hours=1)
        end = start + timedelta(hours=1)
        return {
            "summary": "Schedule a calendar event.",
            "actions": [
                {
                    "type": "calendar_create",
                    "reason": "The request is asking for a meeting or schedule action.",
                    "parameters": {
                        "summary": user_text[:80],
                        "description": user_text,
                        "start_time": start.isoformat(),
                        "end_time": end.isoformat(),
                        "need_meet_link": "meet" in normalized or "meeting" in normalized,
                    },
                }
            ],
        }

    return {"summary": "", "actions": []}


def plan_workspace_actions(user_text: str) -> Dict[str, object]:
    if not OPENAI_API_KEY and not GROQ_API_KEY:
        return _fallback_plan(user_text)
    prompt = (
        "Convert the user's request into executable Google Workspace actions.\n"
        "Return strict JSON with this shape:\n"
        "{"
        "\"summary\": string, "
        "\"actions\": ["
        "{"
        "\"type\": \"gmail_draft\"|\"gmail_send\"|\"docs_create\"|\"docs_write\"|\"docs_read\"|\"calendar_create\"|\"calendar_list\"|\"general_chat\", "
        "\"reason\": string, "
        "\"parameters\": object"
        "}"
        "]"
        "}\n"
        "Rules:\n"
        "- Only create actions that are explicitly requested by the user. Do not add calendar events, docs, or emails unless the user clearly asked for them.\n"
        "- If the user asks to send an email, generate polished `subject` and `body` and use `gmail_send` only if a recipient email address is present.\n"
        "- If the user asks to draft an email without an address, use `gmail_draft`.\n"
        "- For Google Docs creation or writing, generate substantial, well-formatted content in `content` using markdown-style headings, bullets, and **bold** markers.\n"
        "- For reading a doc, use `docs_read` with `query` or `document_id`.\n"
        "- For meetings, create `calendar_create` with ISO 8601 `start_time` and `end_time`, and set `need_meet_link` true when a meet link is needed.\n"
        "- Use timezone "
        f"{LOCAL_TIMEZONE} and today's date {datetime.now().date().isoformat()}.\n"
        "- If the request is only asking a question, use `general_chat`.\n"
        "- Respond with JSON only. No prose. No markdown fences.\n\n"
        f"User request: {user_text}"
    )

    try:
        messages = [
            {
                "role": "system",
                "content": "You are a structured task planner for Gmail, Google Docs, Google Calendar, and Google Meet.",
            },
            {"role": "user", "content": prompt},
        ]
        if OPENAI_API_KEY:
            client = OpenAI(api_key=OPENAI_API_KEY, timeout=20.0)
            response = client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                temperature=0.2,
                response_format={"type": "json_object"},
            )
        else:
            client = Groq(api_key=GROQ_API_KEY)
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                temperature=0.2,
                max_tokens=1024,
            )
        content = response.choices[0].message.content or "{}"
        parsed = _parse_json_payload(content)
        if isinstance(parsed, dict) and isinstance(parsed.get("actions"), list):
            return parsed
    except (APIConnectionError, ValueError, TypeError):
        pass
    except Exception:
        pass

    return _fallback_plan(user_text)


def _format_action_preview(action_type: str, params: Dict[str, object]) -> str:
    if action_type in {"gmail_draft", "gmail_send"}:
        subject = str(params.get("subject") or "").strip()
        body = str(params.get("body") or "").strip()
        recipient = str(params.get("to") or "").strip() or "(recipient missing)"
        return f"To: {recipient}\nSubject: {subject}\n\n{body}".strip()

    if action_type in {"docs_create", "docs_write"}:
        title = str(params.get("title") or "Untitled Document")
        content = str(params.get("content") or "").strip()
        return f"Title: {title}\n\n{content}".strip()

    if action_type == "calendar_create":
        return (
            f"Title: {params.get('summary', '')}\n"
            f"Start: {params.get('start_time', '')}\n"
            f"End: {params.get('end_time', '')}\n"
            f"Meet link: {params.get('need_meet_link', False)}\n\n"
            f"{params.get('description', '')}"
        ).strip()

    if action_type == "docs_read":
        return f"Document query: {params.get('query') or params.get('document_id') or ''}".strip()

    return ""


def is_reviewable_action(action_type: str) -> bool:
    return action_type in {"gmail_draft", "gmail_send", "docs_create", "docs_write"}


def build_workspace_preview(plan: Dict[str, object]) -> Dict[str, object]:
    actions = plan.get("actions", [])
    previews: List[str] = []
    results: List[str] = []
    review_actions: List[Dict[str, object]] = []

    for index, action in enumerate(actions, start=1):
        action_type = str(action.get("type") or "")
        params = action.get("parameters") or {}
        if not isinstance(params, dict):
            params = {}

        preview = _format_action_preview(action_type, params)
        if preview:
            previews.append(f"Action {index} `{action_type}`\n{preview}")

        if is_reviewable_action(action_type):
            review_actions.append(
                {
                    "index": index,
                    "type": action_type,
                    "parameters": params,
                }
            )
            results.append(f"Action {index} is ready to review and edit before applying.")
            continue

        try:
            if action_type == "docs_read":
                result = read_document(
                    document_id=str(params.get("document_id") or ""),
                    query=str(params.get("query") or ""),
                )
                if result.get("ok"):
                    results.append(
                        f"Document `{result['title']}`\n\n{str(result.get('content') or '').strip()}"
                    )
                else:
                    results.append(f"Doc read failed: {result.get('error', 'Unknown error')}")
            elif action_type == "calendar_list":
                result = get_events(limit=int(params.get("limit") or 5))
                if result.get("ok"):
                    events = result.get("events") or []
                    if events:
                        event_lines = [
                            f"- {event['summary']} | {event['start']} | {event.get('meet_link', '')}"
                            for event in events
                        ]
                        results.append("Upcoming calendar events:\n" + "\n".join(event_lines))
                    else:
                        results.append("No upcoming calendar events found.")
                else:
                    results.append(f"Calendar fetch failed: {result.get('error', 'Unknown error')}")
            elif action_type == "calendar_create":
                result = create_event(
                    summary=str(params.get("summary") or "Untitled Meeting"),
                    start_time=str(params.get("start_time") or ""),
                    end_time=str(params.get("end_time") or ""),
                    description=str(params.get("description") or ""),
                    need_meet_link=bool(params.get("need_meet_link")),
                )
                if result.get("ok"):
                    summary = str(result.get("summary") or "Created")
                    event_url = str(result.get("url") or "").strip()
                    meet_url = str(result.get("meet_link") or "").strip()
                    link_lines = []
                    if event_url:
                        link_lines.append(f"Calendar: [Open Event]({event_url})")
                    if meet_url:
                        link_lines.append(f"Meet: [Join Meeting]({meet_url})")
                    results.append(
                        "Calendar event created: "
                        f"{summary}"
                        + (f"\n" + "\n".join(link_lines) if link_lines else "")
                    )
                else:
                    results.append(f"Calendar event failed: {result.get('error', 'Unknown error')}")
            elif action_type == "general_chat":
                results.append(str(plan.get("summary") or "No workspace action needed."))
            else:
                results.append(f"Unsupported action `{action_type}` was skipped.")
        except Exception as error:
            results.append(f"Action `{action_type}` failed unexpectedly: {error}")

    return {
        "summary": str(plan.get("summary") or "").strip(),
        "actions": actions,
        "generated_previews": previews,
        "results": results,
        "review_actions": review_actions,
    }


def apply_workspace_action(action_type: str, params: Dict[str, object]) -> str:
    try:
        if action_type == "gmail_draft":
            return "Draft updated. Review it and use Send when you're ready."
        if action_type == "gmail_send":
            recipient = str(params.get("to") or "").strip()
            subject = str(params.get("subject") or "").strip()
            body = str(params.get("body") or "").strip()
            if not recipient:
                return "Email send skipped because the recipient address is missing."
            ok, message = send_email(recipient, subject, body)
            return message if ok else f"Email send failed: {message}"
        if action_type == "docs_create":
            result = create_document(
                str(params.get("title") or "AI Generated Notes"),
                str(params.get("content") or ""),
            )
            if result.get("ok"):
                title = str(result.get("title") or "Document")
                url = str(result.get("url") or "").strip()
                return (
                    f"Google Doc created: {title}\nDoc: [Open Document]({url})"
                    if url
                    else f"Google Doc created: {title}"
                )
            return f"Doc creation failed: {result.get('error', 'Unknown error')}"
        if action_type == "docs_write":
            result = append_to_document(
                str(params.get("content") or ""),
                document_id=str(params.get("document_id") or ""),
                query=str(params.get("query") or params.get("title") or ""),
            )
            if result.get("ok"):
                title = str(result.get("title") or "Document")
                url = str(result.get("url") or "").strip()
                return (
                    f"Google Doc updated: {title}\nDoc: [Open Document]({url})"
                    if url
                    else f"Google Doc updated: {title}"
                )
            return f"Doc update failed: {result.get('error', 'Unknown error')}"
        return f"Unsupported action `{action_type}` was skipped."
    except Exception as error:
        return f"Action `{action_type}` failed unexpectedly: {error}"


def execute_workspace_actions(user_text: str) -> Dict[str, object]:
    plan = plan_workspace_actions(user_text)
    return build_workspace_preview(plan)
