"""
Base voice agent class
"""
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)

class BaseVoiceAgent(ABC):
    """Base class for voice agents"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.is_speaking = False
    
    @abstractmethod
    async def initialize_services(self):
        """Initialize agent services"""
        pass
    
    @abstractmethod
    async def cleanup(self):
        """Clean up agent resources"""
        pass
    
    @abstractmethod
    async def process_audio(self, audio_data: bytes) -> str:
        """Process audio input and return response"""
        pass
    
    @abstractmethod
    async def send_audio_response(self, audio_data: bytes):
        """Send audio response"""
        pass
