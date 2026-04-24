from typing import Dict, List

from groq import Groq
from openai import APIConnectionError, OpenAI

from config.settings import (
    GROQ_API_KEY,
    GROQ_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_TEMPERATURE,
    SYSTEM_PROMPT,
)
from models.email_model import Email
from utils.formatters import format_emails_for_prompt


def _chat_completion(
    messages: List[Dict[str, str]],
    temperature: float,
    max_tokens: int = 1024,
) -> str:
    if OPENAI_API_KEY:
        client = OpenAI(api_key=OPENAI_API_KEY, timeout=15.0)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content or "No response generated."

    if GROQ_API_KEY:
        client = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or "No response generated."

    return "Error: No AI provider configured. Set OPENAI_API_KEY or GROQ_API_KEY."


def get_ai_response(
    messages: List[Dict[str, str]],
    email_context: List[Email] | None = None,
) -> str:
    """
    Call chat completion API using history and optional email context.
    """
    payload = [{"role": "system", "content": SYSTEM_PROMPT}]
    payload.extend(messages)

    formatted_context = format_emails_for_prompt(email_context or [])
    if formatted_context:
        payload.append(
            {
                "role": "system",
                "content": (
                    "Use this inbox context to answer concisely. Include two sections:\n"
                    "1) Key highlights\n2) Important emails\n\n"
                    f"{formatted_context}"
                ),
            }
        )

    try:
        return _chat_completion(payload, OPENAI_TEMPERATURE)
    except APIConnectionError:
        return "Error: Network error contacting the AI provider. Check your internet and try again."
    except Exception as error:
        return f"Error: API error: {str(error)[:100]}"


def generate_email_reply(email_content: Email) -> str:
    """
    Generate a concise professional reply draft for a selected email.
    """
    prompt = (
        "Generate a professional and concise reply to this email.\n\n"
        f"From: {email_content.sender}\n"
        f"Subject: {email_content.subject}\n"
        f"Date: {email_content.date}\n"
        f"Snippet: {email_content.snippet}\n\n"
        "Reply guidelines:\n"
        "- Keep it short and polite.\n"
        "- Be context-aware.\n"
        "- Do not include placeholders like [Your Name]."
    )

    payload = [
        {"role": "system", "content": "You write polished, professional email replies."},
        {"role": "user", "content": prompt},
    ]

    try:
        return _chat_completion(payload, 0.3, max_tokens=512)
    except APIConnectionError:
        return "Error: Network error generating draft. Check your internet and try again."
    except Exception as error:
        return f"Error: API error generating draft: {str(error)[:100]}"
