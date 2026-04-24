# Omni Copilot

**Omni Copilot** is a powerful AI-driven assistant designed to seamlessly manage your emails, calendar, and general communications. Built with a decoupled FastAPI backend and a lightweight Streamlit interface, it serves as an extensible and intelligent workflow router.

## Features
- **Gmail Integration**: Fetch inbox messages and easily interact with your email layer.
- **Calendar & Meet Scheduling**: Query upcoming events and autonomously schedule new events with Google Meet links attached.
- **AI Chat & Workflows**: An interactive assistant that understands context and routes queries to your daily tools.
- **Automated Email Replies**: Leverage AI to instantly generate contextual replies based on email snippets.
- **Voice Input**: Send conversational commands effortlessly using integrated speech recognition tools.
- *(Coming Soon)* **WhatsApp & SMS Integration**: Mock services are staged for direct Twilio and Meta API integration.

## Setup Instructions

### 1. Requirements Installation
Ensure you have Python configured on your machine, then execute:
```bash
pip install -r requirements.txt
```

### 2. Setup Google Cloud APIs
To interact with Gmail and Google Calendar:
1. Create a project in the Google Cloud Console.
2. Enable the **Gmail API** and **Google Calendar API**.
3. Download your OAuth 2.0 `credentials.json` and place it in the root directory.
4. Keep OAuth files and generated `data/token.json` local only. Do not commit them to Git.

### 3. Run the Application Modules
This project operates with separate frontend and backend tasks.

**Run the Backend:**
Start the headless FastAPI server connecting your AI core and Google Services:
```bash
uvicorn backend.main:app --reload
```
*(The backend defaults to `http://localhost:8000`)*

**Run the Frontend:**
Open a new terminal window to serve the Streamlit UI presentation layer:
```bash
streamlit run frontend/app.py
```
*(The UI defaults to `http://localhost:8501`)*

### 4. Environment Variables
Create a local `.env` from `.env.example` and fill in your keys. Keep `.env` untracked.

## Folder Structure

```text
Omni Copilot/
├── backend/
│   ├── main.py                # FastAPI Application Entrypoint
│   ├── routes/                # REST HTTP Network Controllers
│   └── services/              # Core Logic (AI, Gmail, Calendar, WhatsApp mock)
├── frontend/
│   ├── app.py                 # Streamlit UI Entrypoint
│   └── components/            # UI components (sidebar, chat, emails)
├── .env                       # Environment configurations
├── credentials.json           # Your Google OAuth Secrets (not tracked)
└── requirements.txt           # Consolidated project dependency list
```

## Future Roadmap
1. **Twilio Integration**: Swap the SMS placeholder service with live Twilio SDK logic.
2. **Meta WhatsApp API**: Enable real bi-directional messaging on WhatsApp.
3. **Advanced AI Agenting**: Incorporate multi-step reasoning capabilities for the AI to chain workflows across multiple tools (e.g. Schedule a meeting based on an email thread).
4. **Expanded Voice Protocols**: Continuous background listening with hotword detection.
