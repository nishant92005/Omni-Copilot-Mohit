from datetime import datetime
from typing import Dict
from uuid import uuid4
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config.settings import LOCAL_TIMEZONE
from services.google_auth_service import load_google_credentials


def _to_rfc3339(value: str) -> str:
    normalized = value.strip()
    if normalized.endswith("Z"):
        return normalized

    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(LOCAL_TIMEZONE))
    return parsed.isoformat()


def get_events(limit: int = 10) -> Dict[str, object]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials:
        return {"ok": False, "error": error, "events": []}

    try:
        service = build("calendar", "v3", credentials=credentials)
        response = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=datetime.now(ZoneInfo(LOCAL_TIMEZONE)).isoformat(),
                maxResults=limit,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        events = []
        for event in response.get("items", []):
            start = event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")
            end = event.get("end", {}).get("dateTime") or event.get("end", {}).get("date")
            meet_link = event.get("hangoutLink", "")
            events.append(
                {
                    "id": event.get("id", ""),
                    "summary": event.get("summary", "Untitled Event"),
                    "start": start,
                    "end": end,
                    "description": event.get("description", ""),
                    "meet_link": meet_link,
                    "url": event.get("htmlLink", ""),
                }
            )

        return {"ok": True, "events": events}
    except HttpError as error:
        return {"ok": False, "error": f"Calendar API error: {error}", "events": []}
    except OSError:
        return {"ok": False, "error": "Network error while contacting Google Calendar.", "events": []}
    except Exception as error:
        return {"ok": False, "error": f"Unexpected Calendar error: {error}", "events": []}


def create_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    need_meet_link: bool = False,
) -> Dict[str, object]:
    credentials, error = load_google_credentials(interactive=False)
    if error or not credentials:
        return {"ok": False, "error": error}

    try:
        service = build("calendar", "v3", credentials=credentials)
        event_body = {
            "summary": summary.strip() or "Untitled Meeting",
            "description": description.strip(),
            "start": {"dateTime": _to_rfc3339(start_time), "timeZone": LOCAL_TIMEZONE},
            "end": {"dateTime": _to_rfc3339(end_time), "timeZone": LOCAL_TIMEZONE},
        }

        if need_meet_link:
            event_body["conferenceData"] = {
                "createRequest": {
                    "requestId": str(uuid4()),
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                }
            }

        event = (
            service.events()
            .insert(
                calendarId="primary",
                body=event_body,
                conferenceDataVersion=1 if need_meet_link else 0,
            )
            .execute()
        )

        return {
            "ok": True,
            "id": event.get("id", ""),
            "summary": event.get("summary", summary),
            "start": event.get("start", {}).get("dateTime", start_time),
            "end": event.get("end", {}).get("dateTime", end_time),
            "meet_link": event.get("hangoutLink", ""),
            "url": event.get("htmlLink", ""),
        }
    except HttpError as error:
        return {"ok": False, "error": f"Calendar API error: {error}"}
    except OSError:
        return {"ok": False, "error": "Network error while contacting Google Calendar."}
    except Exception as error:
        return {"ok": False, "error": f"Unexpected Calendar error: {error}"}
