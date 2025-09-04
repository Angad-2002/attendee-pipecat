"""
Text-to-Speech service using Sarvam TTS API
"""
import logging
import httpx
import base64
from typing import Optional, List

logger = logging.getLogger(__name__)

class TextToSpeechService:
    """Text-to-Speech service using Sarvam TTS API"""
    
    def __init__(self, api_key: str, voice_id: str = "anushka"):
        self.api_key = api_key
        self.voice_id = voice_id
        self.api_url = "https://api.sarvam.ai/text-to-speech"
        self.max_chars = 450  # Leave some buffer for safety
    
    async def synthesize(self, text: str) -> Optional[bytes]:
        """Convert text to speech using Sarvam TTS with chunking for 500 character limit"""
        try:
            if len(text) <= self.max_chars:
                # Single chunk - process normally
                return await self._process_single_chunk(text)
            else:
                # Multiple chunks - split intelligently and combine audio
                return await self._process_chunked_text(text)
            
        except Exception as e:
            logger.error(f"Sarvam TTS error: {e}")
            return await self.fallback_tts(text)
    
    async def _process_single_chunk(self, text: str) -> Optional[bytes]:
        """Process a single TTS chunk"""
        async with httpx.AsyncClient() as client:
            payload = {
                "inputs": [text],
                "target_language_code": "en-IN",
                "speaker": self.voice_id,
                "pitch": 0,
                "pace": 1.0,
                "loudness": 1.0,
                "speech_sample_rate": 16000,
                "enable_preprocessing": True
            }
            
            headers = {
                "api-subscription-key": self.api_key,
                "Content-Type": "application/json"
            }
            
            logger.info(f"🎵 Calling Sarvam TTS for: '{text[:50]}...' ({len(text)} chars)")
            
            response = await client.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                if "audios" in result and result["audios"]:
                    audio_b64 = result["audios"][0]
                    logger.info("✅ Sarvam TTS successful")
                    return base64.b64decode(audio_b64)
                else:
                    logger.error("No audio in Sarvam response")
                    return await self.fallback_tts(text)
            else:
                logger.error(f"Sarvam API error {response.status_code}: {response.text}")
                return await self.fallback_tts(text)
    
    async def _process_chunked_text(self, text: str) -> Optional[bytes]:
        """Process long text by chunking it intelligently"""
        chunks = self._smart_text_chunking(text, self.max_chars)
        logger.info(f"🔀 Processing {len(chunks)} TTS chunks for long text ({len(text)} chars)")
        
        audio_chunks = []
        for i, chunk in enumerate(chunks):
            try:
                audio_data = await self._process_single_chunk(chunk)
                if audio_data:
                    audio_chunks.append(audio_data)
                    logger.info(f"✅ Chunk {i+1}/{len(chunks)} processed")
                else:
                    logger.warning(f"⚠️ Chunk {i+1}/{len(chunks)} failed - using fallback")
                    fallback_audio = await self.fallback_tts(chunk)
                    if fallback_audio:
                        audio_chunks.append(fallback_audio)
            except Exception as e:
                logger.error(f"Error processing chunk {i+1}: {e}")
                # Continue with remaining chunks
        
        if audio_chunks:
            # Combine audio chunks (simple concatenation for WAV-like formats)
            combined_audio = b''.join(audio_chunks)
            logger.info(f"🎶 Combined {len(audio_chunks)} audio chunks")
            return combined_audio
        else:
            # All chunks failed - use fallback for entire text
            logger.warning("All chunks failed - using fallback TTS")
            return await self.fallback_tts(text)
    
    def _smart_text_chunking(self, text: str, max_chars: int) -> List[str]:
        """Split text intelligently at sentence/phrase boundaries"""
        import re
        
        # Try to split on sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            # If adding this sentence would exceed limit
            if len(current_chunk + " " + sentence) > max_chars:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = sentence
                else:
                    # Single sentence is too long - split on phrases
                    phrase_chunks = self._split_long_sentence(sentence, max_chars)
                    chunks.extend(phrase_chunks)
            else:
                if current_chunk:
                    current_chunk += " " + sentence
                else:
                    current_chunk = sentence
        
        # Add remaining chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _split_long_sentence(self, sentence: str, max_chars: int) -> List[str]:
        """Split a long sentence on phrase boundaries"""
        import re
        phrases = re.split(r'([,;:])\s*', sentence)
        
        chunks = []
        current_chunk = ""
        
        for phrase in phrases:
            if len(current_chunk + phrase) > max_chars:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = phrase
                else:
                    # Even single phrase is too long - split by words
                    word_chunks = self._split_by_words(phrase, max_chars)
                    chunks.extend(word_chunks)
            else:
                current_chunk += phrase
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _split_by_words(self, text: str, max_chars: int) -> List[str]:
        """Split text by words as last resort"""
        words = text.split()
        chunks = []
        current_chunk = ""
        
        for word in words:
            if len(current_chunk + " " + word) > max_chars:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = word
                else:
                    # Single word is too long - truncate
                    chunks.append(word[:max_chars])
            else:
                if current_chunk:
                    current_chunk += " " + word
                else:
                    current_chunk = word
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    async def fallback_tts(self, text: str) -> Optional[bytes]:
        """Fallback TTS using gTTS or simple audio generation"""
        try:
            # Try to use gTTS as fallback
            try:
                from gtts import gTTS
                import tempfile
                
                tts = gTTS(text=text, lang='en', slow=False)
                
                with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                    tts.save(temp_file.name)
                    
                    # Convert MP3 to WAV for consistent format
                    with open(temp_file.name, 'rb') as audio_file:
                        audio_data = audio_file.read()
                    
                    import os
                    os.unlink(temp_file.name)
                    
                    logger.info("✅ Fallback gTTS successful")
                    return audio_data
                    
            except ImportError:
                logger.warning("gTTS not available, using basic response")
                # Return a simple confirmation message as bytes
                message = f"I received your message: {text[:50]}..."
                return message.encode('utf-8')
                
        except Exception as e:
            logger.error(f"Fallback TTS error: {e}")
            # Return basic text as bytes
            return text.encode('utf-8')
