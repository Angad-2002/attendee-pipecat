"""
Application settings and configuration
"""
import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Settings:
    """Application settings loaded from environment variables"""
    
    # API Keys
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
    ATTENDEE_API_KEY = os.getenv("ATTENDEE_API_KEY")
    
    # API URLs
    ATTENDEE_API_BASE_URL = os.getenv("ATTENDEE_API_BASE_URL", "app.attendee.dev")
    
    # Server Configuration
    PORT = int(os.getenv("PORT", 8000))
    
    @classmethod
    def validate(cls):
        """Validate required environment variables"""
        if not cls.GROQ_API_KEY:
            logger.error("❌ Set GROQ_API_KEY in your environment")
            raise ValueError("GROQ_API_KEY is required")
            
        if not cls.SARVAM_API_KEY:
            logger.error("❌ Set SARVAM_API_KEY in your environment")
            raise ValueError("SARVAM_API_KEY is required")
            
        if not cls.ATTENDEE_API_KEY:
            logger.error("❌ Set ATTENDEE_API_KEY in your environment")
            raise ValueError("ATTENDEE_API_KEY is required")
        
        logger.info("✅ All required environment variables are set")

# Create settings instance
settings = Settings()

# Validate on import
try:
    settings.validate()
except ValueError as e:
    logger.error(f"Configuration error: {e}")
    exit(1)
