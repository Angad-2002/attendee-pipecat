"""
Main HTTP routes
"""
import logging
from fastapi import APIRouter, Form
from fastapi.responses import HTMLResponse, PlainTextResponse, JSONResponse

from services.attendee.api_client import AttendeeAPIClient
from config.settings import settings
from config.agent_config import agent_config

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/", response_class=HTMLResponse)
async def get_index():
    """Serve the main HTML page"""
    try:
        with open("public/index.html", "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Error: index.html not found</h1>", status_code=500)

@router.post("/join-meeting")
async def join_meeting(
    meetingUrl: str = Form(...),
    wsUrl: str = Form(...),
    prompt: str = Form(...),
    greeting: str = Form(...),
    model: str = Form(...)
):
    """Handle meeting join request"""
    
    # Update agent configuration
    agent_config.prompt = prompt
    agent_config.greeting = greeting
    agent_config.model = model
    
    logger.info(f"Meeting URL: {meetingUrl}")
    logger.info(f"WebSocket Tunnel URL: {wsUrl}")
    logger.info(f"Agent Prompt: {agent_config.prompt}")
    logger.info(f"Agent Greeting: {agent_config.greeting}")
    logger.info(f"Agent Model: {agent_config.model}")
    
    # Create Attendee API client
    attendee_client = AttendeeAPIClient(settings.ATTENDEE_API_KEY, settings.ATTENDEE_API_BASE_URL)
    
    # Launch bot
    result = await attendee_client.launch_bot(
        meeting_url=meetingUrl,
        bot_name="Pipecat Voice Agent",
        websocket_url=wsUrl
    )
    
    if result["success"]:
        return PlainTextResponse(
            "Success! The bot will join the meeting in 30 seconds and start speaking 30 seconds after joining."
        )
    else:
        return PlainTextResponse(
            result["error"],
            status_code=500
        )

@router.get("/api/conversation-insights/{session_id}")
async def get_conversation_insights(session_id: str):
    """Get insights about a conversation session"""
    try:
        # Import here to avoid circular imports
        from services.memory.persistent_memory import PersistentMemoryService
        import os
        
        # Create memory service instance
        memory_service = PersistentMemoryService(
            api_key=os.getenv("GROQ_API_KEY", ""),
            base_url=""
        )
        
        # Get insights
        insights = memory_service.get_conversation_insights(session_id)
        
        if insights:
            return JSONResponse(content=insights)
        else:
            return JSONResponse(
                content={"error": "Session not found"},
                status_code=404
            )
            
    except Exception as e:
        logger.error(f"Error getting conversation insights: {e}")
        return JSONResponse(
            content={"error": "Failed to get conversation insights"},
            status_code=500
        )
