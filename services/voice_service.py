from typing import Dict

import speech_recognition as sr


def transcribe_audio(timeout: int = 5, phrase_time_limit: int = 10) -> Dict[str, str]:
    """
    Capture microphone input and convert it to text.
    Returns a dict with transcript/error for better UI feedback.
    """
    recognizer = sr.Recognizer()

    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )
    except sr.WaitTimeoutError:
        return {"transcript": "", "error": "Listening timed out before any speech was detected."}
    except OSError as error:
        return {"transcript": "", "error": f"Microphone unavailable: {error}"}
    except Exception as error:
        return {"transcript": "", "error": f"Audio capture failed: {error}"}

    try:
        transcript = recognizer.recognize_google(audio).strip()
        if not transcript:
            return {"transcript": "", "error": "Speech was detected, but no text was recognized."}
        return {"transcript": transcript, "error": ""}
    except sr.UnknownValueError:
        return {"transcript": "", "error": "Could not understand the recorded speech."}
    except sr.RequestError as error:
        return {"transcript": "", "error": f"Speech recognition service error: {error}"}
    except Exception as error:
        return {"transcript": "", "error": f"Transcription failed: {error}"}
