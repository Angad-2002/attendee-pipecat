"""
Refactored Voice Agent with Pipecat Integration
- Sarvam TTS for text-to-speech
- Groq STT for speech-to-text  
- Groq LLM for processing
- Attendee integration for meeting management

This is the refactored version with modular architecture for better maintenance and debugging.
"""

import uvicorn
from app.main import app
from config.settings import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        log_level="info",
        reload=True
    )
