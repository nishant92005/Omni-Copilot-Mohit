# TODO: Integrate with Twilio API later for real SMS functionality

def send_sms(to: str, text: str) -> dict:
    """
    Mock function to send an SMS.
    """
    return {"status": "success", "to": to, "text": text, "platform": "sms"}

def get_sms(limit: int = 10) -> list:
    """
    Mock function to retrieve recent SMS messages.
    """
    return [
        {"id": "sms_1", "from": "+1122334455", "body": "Mock SMS message 1"},
        {"id": "sms_2", "from": "+5544332211", "body": "Mock SMS message 2"}
    ]
