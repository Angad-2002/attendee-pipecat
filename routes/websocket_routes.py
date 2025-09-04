"""
WebSocket routes for voice agent connections
"""
import json
import asyncio
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from agents.attendee_voice_agent import AttendeeVoiceAgent
from config.settings import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Global pipeline manager
active_pipelines = {}

@router.websocket("/")
async def websocket_attendee_endpoint(websocket: WebSocket):
    """Root WebSocket endpoint for Attendee bot connections"""
    await websocket.accept()
    
    session_id = f"attendee_session_{id(websocket)}"
    logger.info(f"🤖 Attendee bot connected with session: {session_id}")
    
    voice_agent = None
    try:
        # Create and initialize voice agent for Attendee
        # Extract meeting URL from the last join request (stored globally)
        meeting_url = getattr(websocket.app.state, 'last_meeting_url', '')
        voice_agent = AttendeeVoiceAgent(session_id, meeting_url)
        await voice_agent.initialize_services()
        
        # Store active pipeline
        active_pipelines[session_id] = {
            "agent": voice_agent
        }
        
        logger.info(f"🎤 Voice agent initialized for Attendee bot")
        
        # Wait a moment for the bot to fully join the meeting
        await asyncio.sleep(5)
        
        # Send initial greeting only if this is a new conversation
        if voice_agent.should_send_greeting:
            logger.info("🗣️ Sending initial greeting for new conversation")
            await voice_agent.send_greeting(websocket)
        else:
            logger.info("🔄 Skipping greeting - continuing existing conversation")
        
        # Handle Attendee WebSocket messages
        async for message in websocket.iter_text():
            try:
                data = json.loads(message)
                #logger.info(f"📨 Received message: {data.get('trigger', 'unknown')}")
                await voice_agent.handle_attendee_message(data, websocket)
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON received: {message[:100]}...")
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                import traceback
                logger.error(f"Message processing traceback: {traceback.format_exc()}")
                
    except WebSocketDisconnect:
        logger.info(f"🤖 Attendee bot disconnected: {session_id}")
    except Exception as e:
        logger.error(f"🔥 Attendee WebSocket error: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
    finally:
        # Clean up
        if voice_agent:
            await voice_agent.cleanup()
        if session_id in active_pipelines:
            del active_pipelines[session_id]

@router.websocket("/chat")
async def websocket_chat_endpoint(websocket: WebSocket):
    """WebSocket endpoint for direct browser connections"""
    await websocket.accept()
    
    session_id = f"browser_session_{id(websocket)}"
    logger.info(f"🌐 Browser connected with session: {session_id}")
    
    voice_agent = None
    try:
        # Create and initialize voice agent
        voice_agent = AttendeeVoiceAgent(session_id)
        await voice_agent.initialize_services()
        
        # Store active pipeline
        active_pipelines[session_id] = {
            "agent": voice_agent
        }
        
        # Handle browser WebSocket messages
        async for message in websocket.iter_text():
            try:
                data = json.loads(message)
                # Process browser messages here if needed
                logger.info(f"📨 Received browser message: {data}")
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON received: {message[:100]}...")
            except Exception as e:
                logger.error(f"Error processing browser message: {e}")
                import traceback
                logger.error(f"Browser message processing traceback: {traceback.format_exc()}")
        
    except WebSocketDisconnect:
        logger.info(f"🌐 Browser disconnected: {session_id}")
    except Exception as e:
        logger.error(f"🔥 Browser WebSocket error: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
    finally:
        # Clean up
        if voice_agent:
            await voice_agent.cleanup()
        if session_id in active_pipelines:
            del active_pipelines[session_id]
