from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.services import calendar_service

router = APIRouter()

class EventCreateRequest(BaseModel):
    summary: str
    start_time: str
    end_time: str
    need_meet_link: bool = False
    
@router.get("/events")
def fetch_events(time_min: Optional[str] = None, limit: int = 10):
    """
    Fetch upcoming events.
    """
    return calendar_service.get_events(time_min=time_min, limit=limit)

@router.post("/events")
def create_event(request: EventCreateRequest):
    """
    Create a new calendar event.
    """
    return calendar_service.create_event(
        request.summary, 
        request.start_time, 
        request.end_time, 
        request.need_meet_link
    )
