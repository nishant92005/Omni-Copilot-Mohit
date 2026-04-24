# TODO: Integrate with Meta API or Twilio API later for real WhatsApp functionality

def send_whatsapp_message(to: str, message: str) -> dict:
    """
    Mock function to send a WhatsApp message.
    """
    return {"status": "success", "to": to, "message": message, "platform": "whatsapp"}

def get_messages(limit: int = 10) -> list:
    """
    Mock function to retrieve recent WhatsApp messages.
    """
    return [
        {"id": "wa_1", "from": "+1234567890", "body": "Mock WhatsApp message 1"},
        {"id": "wa_2", "from": "+0987654321", "body": "Mock WhatsApp message 2"}
    ]
