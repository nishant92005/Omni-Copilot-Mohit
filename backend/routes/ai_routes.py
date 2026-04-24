from fastapi import APIRouter
from pydantic import BaseModel
from backend.services import ai_service

router = APIRouter()

class QueryRequest(BaseModel):
    prompt: str

class EmailReplyRequest(BaseModel):
    email_content: str

@router.post("/query")
def query_ai(request: QueryRequest):
    """
    Query the AI with a prompt.
    """
    return ai_service.get_ai_response(request.prompt)

@router.post("/generate_reply")
def generate_reply(request: EmailReplyRequest):
    """
    Generate an AI reply from email content.
    """
    return ai_service.generate_email_reply(request.email_content)
