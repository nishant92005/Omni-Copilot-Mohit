import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# Groq retired `llama3-8b-8192`; keep the model configurable for future swaps.
groq_api_key = os.environ.get("GROQ_API_KEY")
groq_model = os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant")


def _get_client():
    if not groq_api_key:
        return None
    return Groq(api_key=groq_api_key)

def get_ai_response(prompt: str):
    """
    Generate a response using the Groq API.
    """
    try:
        client = _get_client()
        if client is None:
            return {"response": "Error generating response: GROQ_API_KEY is not configured."}
        completion = client.chat.completions.create(
            model=groq_model,
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant for Omni Copilot. Answer concisely."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=1024,
        )
        return {"response": completion.choices[0].message.content}
    except Exception as e:
        return {"response": f"Error generating response: {str(e)}"}

def generate_email_reply(email_content: str):
    """
    Generate an AI reply based on given email content using Groq.
    """
    try:
        client = _get_client()
        if client is None:
            return {"reply": "Error generating reply: GROQ_API_KEY is not configured."}
        completion = client.chat.completions.create(
            model=groq_model,
            messages=[
                {"role": "system", "content": "You are an assistant. Generate a polite, professional, and concise email reply to the following email snippet."},
                {"role": "user", "content": f"Email Snippet:\\n{email_content}"}
            ],
            temperature=0.5,
            max_tokens=512,
        )
        return {"reply": completion.choices[0].message.content}
    except Exception as e:
        return {"reply": f"Error generating reply: {str(e)}"}
