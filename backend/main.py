from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import gmail_routes, calendar_routes, ai_routes

app = FastAPI(title="Omni Copilot Backend", description="Backend service for Omni Copilot App")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(gmail_routes.router, prefix="/api/gmail", tags=["Gmail"])
app.include_router(calendar_routes.router, prefix="/api/calendar", tags=["Calendar"])
app.include_router(ai_routes.router, prefix="/api/ai", tags=["AI"])

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Omni Copilot Backend is running."}
