"""
Main FastAPI application
"""
import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes import main_routes, websocket_routes
from config.settings import settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(title="Pipecat Voice Agent", version="1.0.0")

# Serve static files
app.mount("/static", StaticFiles(directory="public"), name="static")

# Include routers
app.include_router(main_routes.router)
app.include_router(websocket_routes.router)

@app.on_event("startup")
async def startup_event():
    """Application startup"""
    logger.info("🚀 Pipecat Voice Agent starting up...")
    logger.info(f"🎯 Groq STT/LLM configured")
    logger.info(f"🎵 Sarvam TTS configured")
    logger.info(f"🤝 Attendee integration enabled")

@app.on_event("shutdown") 
async def shutdown_event():
    """Application shutdown"""
    logger.info("👋 Pipecat Voice Agent shutting down...")
    # Clean up active pipelines
    from routes.websocket_routes import active_pipelines
    for session_id in list(active_pipelines.keys()):
        del active_pipelines[session_id]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        log_level="info",
        reload=True
    )
