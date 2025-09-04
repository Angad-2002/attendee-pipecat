"""
Groq LLM service for text processing
"""
import logging
import httpx
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class GroqLLMService:
    """Groq LLM service for text processing"""
    
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        self.api_key = api_key
        self.model = model
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
    
    async def generate_response(self, messages: List[Dict[str, str]], 
                              max_tokens: int = 150, 
                              temperature: float = 0.7) -> Optional[str]:
        """Generate response using Groq LLM"""
        try:
            # Log context size for debugging
            total_context_length = sum(len(msg.get("content", "")) for msg in messages)
            logger.info(f"📊 LLM context size: {total_context_length} characters")
            
            # Call Groq API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "max_tokens": max_tokens,
                        "temperature": temperature
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    assistant_response = result["choices"][0]["message"]["content"].strip()
                    return assistant_response
                else:
                    logger.error(f"LLM API error: {response.status_code}")
                    return "I'm having trouble processing that request."
                    
        except Exception as e:
            logger.error(f"LLM error: {e}")
            import traceback
            logger.error(f"LLM processing traceback: {traceback.format_exc()}")
            return "I'm sorry, I couldn't process your request."
