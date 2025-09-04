"""
Attendee API client for meeting management
"""
import logging
import httpx
from typing import Dict, Any

logger = logging.getLogger(__name__)

class AttendeeAPIClient:
    """Client for Attendee API operations"""
    
    def __init__(self, api_key: str, base_url: str = "app.attendee.dev"):
        self.api_key = api_key
        self.base_url = base_url
        self.api_url = f"https://{base_url}/api/v1"
    
    async def launch_bot(self, meeting_url: str, bot_name: str, websocket_url: str) -> Dict[str, Any]:
        """Launch a bot in a meeting"""
        try:
            attendee_data = {
                "meeting_url": meeting_url,
                "bot_name": bot_name,
                "websocket_settings": {
                    "audio": {
                        "url": websocket_url,
                        "sample_rate": 16000
                    }
                }
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/bots",
                    json=attendee_data,
                    headers={
                        "Authorization": f"Token {self.api_key}",
                        "Content-Type": "application/json"
                    }
                )
                
                if response.status_code >= 200 and response.status_code < 300:
                    logger.info(f"✅ Bot launch successful: {response.text}")
                    return {"success": True, "response": response.text}
                else:
                    logger.error(f"❌ Bot launch failed: {response.status_code} {response.text}")
                    return {
                        "success": False, 
                        "error": f"Error launching bot: {response.status_code} - {response.text}"
                    }
                    
        except Exception as error:
            logger.error(f"❌ API request error: {error}")
            return {
                "success": False,
                "error": f"Error making API request: {str(error)}"
            }
