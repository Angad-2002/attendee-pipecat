"""
Speech-to-Text service using Groq STT API
"""
import tempfile
import wave
import os
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

class SpeechToTextService:
    """Speech-to-Text service using Groq STT API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.api_url = "https://api.groq.com/openai/v1/audio/transcriptions"
    
    async def transcribe(self, audio_bytes: bytes) -> Optional[str]:
        """Convert speech to text using Groq STT"""
        try:
            logger.info(f"🎯 Processing {len(audio_bytes)} bytes for STT ({len(audio_bytes)/32000:.1f}s of audio)")
                
            # Create a temporary audio file for STT processing
            temp_file_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    temp_file_path = temp_file.name
                    
                    # Create WAV file with proper format for Attendee audio
                    with wave.open(temp_file_path, 'wb') as wav_file:
                        wav_file.setnchannels(1)      # Mono
                        wav_file.setsampwidth(2)      # 16-bit
                        wav_file.setframerate(16000)  # 16kHz (matching Attendee)
                        wav_file.writeframes(audio_bytes)
                
                # Use Groq STT API
                async with httpx.AsyncClient() as client:
                    with open(temp_file_path, 'rb') as audio_file:
                        files = {
                            'file': ('audio.wav', audio_file, 'audio/wav'),
                            'model': (None, 'whisper-large-v3-turbo'),
                            'response_format': (None, 'json'),
                            'language': (None, 'en'),  # Specify English for better accuracy
                            'temperature': (None, '0')  # More deterministic
                        }
                        
                        logger.info("📡 Sending buffered audio to Groq STT...")
                        
                        response = await client.post(
                            self.api_url,
                            headers={
                                "Authorization": f"Bearer {self.api_key}"
                            },
                            files=files,
                            timeout=30.0
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            text = result.get("text", "").strip()
                            
                            logger.info(f"✅ STT Response: '{text}'")
                            return text
                        else:
                            logger.error(f"❌ STT API error: {response.status_code} - {response.text}")
                            return ""
                            
            finally:
                # Clean up temp file
                if temp_file_path and os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                
        except Exception as e:
            logger.error(f"STT processing error: {e}")
            import traceback
            logger.error(f"STT traceback: {traceback.format_exc()}")
            return ""
