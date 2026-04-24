from fastapi import APIRouter
from pydantic import BaseModel
from backend.services import gmail_service

router = APIRouter()

class EmailSendRequest(BaseModel):
    to: str
    subject: str
    body: str

@router.get("/emails")
def fetch_emails(limit: int = 5):
    """
    Fetch recent emails.
    """
    return gmail_service.get_emails(limit=limit)

@router.post("/send")
def send_email(request: EmailSendRequest):
    """
    Send an email.
    """
    return gmail_service.send_email(request.to, request.subject, request.body)
