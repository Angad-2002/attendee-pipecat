"""
Voice agent specifically for handling Attendee WebSocket connections
"""
import json
import asyncio
import logging
import base64
import aiohttp
from typing import Optional

from agents.base_agent import BaseVoiceAgent
from services.memory.persistent_memory import PersistentMemoryService
from services.audio.voice_detection import VoiceActivityDetection
from services.audio.speech_to_text import SpeechToTextService
from services.audio.text_to_speech import TextToSpeechService
from services.llm.groq_service import GroqLLMService
from services.llm.context_manager import ConversationContextManager
from utils.text_processing import TextProcessor
from config.settings import settings
from config.agent_config import agent_config

logger = logging.getLogger(__name__)

class AttendeeVoiceAgent(BaseVoiceAgent):
    """Voice agent specifically for handling Attendee WebSocket connections"""
    
    def __init__(self, session_id: str, meeting_url: str = ""):
        super().__init__(session_id)
        self.meeting_url = meeting_url
        self.memory_service = PersistentMemoryService(settings.ATTENDEE_API_KEY, settings.ATTENDEE_API_BASE_URL)
        self.aiohttp_session = None
        
        # Voice Activity Detection with silence-based segmentation
        self.audio_buffer = b""
        self.speech_started = False
        self.last_speech_time = None
        self.silence_duration_threshold = 1.5  # 1.5 seconds of silence to end speech
        self.min_speech_duration = 0.5  # Minimum 0.5 seconds of speech required
        self.speech_start_time = None
        
        # WebRTC VAD
        self.vad = None
        self.vad_frames = []  # Store frames for VAD processing
        self.sample_rate = 16000
        self.frame_duration = 30  # ms per frame for VAD
        self.frame_size = int(self.sample_rate * self.frame_duration / 1000)  # 480 samples per frame
        
        # Text processing
        self.text_processor = TextProcessor()
        
        # Services
        self.voice_detection = None
        self.stt_service = None
        self.tts_service = None
        self.llm_service = None
        self.context_manager = None
        
        # Conversation state
        self.conversation_state = None
        self.should_send_greeting = True
        
    async def initialize_services(self):
        """Initialize Pipecat services for Attendee integration"""
        self.aiohttp_session = aiohttp.ClientSession()
        
        # Initialize Voice Activity Detection
        self.voice_detection = VoiceActivityDetection()
        
        # Initialize services
        self.stt_service = SpeechToTextService(settings.GROQ_API_KEY)
        
        self.llm_service = GroqLLMService(
            api_key=settings.GROQ_API_KEY,
            model=agent_config.llm_model
        )
        
        self.tts_service = TextToSpeechService(
            api_key=settings.SARVAM_API_KEY,
            voice_id=agent_config.model
        )
        
        # Initialize conversation context manager
        system_prompt = f"{agent_config.prompt}\n\nYou are in a live meeting. Keep responses brief and natural for voice conversation."
        self.context_manager = ConversationContextManager(system_prompt)
        
        # Initialize or restore conversation state
        self.conversation_state = self.memory_service.get_or_create_conversation_state(
            self.session_id, self.meeting_url
        )
        
        # Initialize conversation with greeting and context
        context = self.memory_service.get_context_for_llm(self.session_id)
        
        if context:
            system_prompt += f"\n\n{context}"
        
        # Check if we have any interactions stored for this meeting
        has_previous_interactions = bool(self.conversation_state.responses_received)
        
        # Also check database for any interactions with this meeting URL
        if not has_previous_interactions and self.meeting_url:
            interaction_count = self.memory_service.db.count_interactions_for_meeting(self.meeting_url)
            has_previous_interactions = interaction_count > 0
        
        self.should_send_greeting = not has_previous_interactions
        
        if has_previous_interactions:
            logger.info(f"🔄 Continuing existing conversation - skipping greeting")
    
    async def cleanup(self):
        """Clean up resources"""
        if self.aiohttp_session:
            await self.aiohttp_session.close()
    
    async def handle_attendee_message(self, data: dict, websocket):
        """Handle incoming Attendee WebSocket messages"""
        try:
            trigger = data.get("trigger")
            
            if trigger == "realtime_audio.mixed":
                # Handle incoming audio from meeting
                await self.process_incoming_audio(data, websocket)
            else:
                logger.info(f"Received trigger: {trigger}")
                
        except Exception as e:
            logger.error(f"Error handling Attendee message: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
    
    async def send_greeting(self, websocket, bot_id: str = None):
        """Send initial greeting to the meeting"""
        try:
            logger.info(f"🗣️ Sending greeting: {agent_config.greeting}")
            
            # Convert greeting text to speech
            audio_data = await self.tts_service.synthesize(agent_config.greeting)
            
            if audio_data:
                # Send audio in Attendee format
                await self.send_audio_to_meeting(websocket, audio_data)
                
        except Exception as e:
            logger.error(f"Error sending greeting: {e}")
    
    async def process_incoming_audio(self, data: dict, websocket):
        """Process incoming audio with proper Voice Activity Detection and silence-based segmentation"""
        try:
            if self.is_speaking:
                # Don't process audio while we're speaking to avoid feedback
                return
                
            audio_chunk = data.get("data", {}).get("chunk", "")
            timestamp = data.get("data", {}).get("timestamp_ms")
            
            if not audio_chunk:
                return
                
            # Decode base64 audio
            try:
                audio_bytes = base64.b64decode(audio_chunk)
            except Exception as e:
                logger.error(f"Failed to decode base64 audio: {e}")
                return
            
            current_time = asyncio.get_event_loop().time()
            
            # Perform Voice Activity Detection on this chunk
            is_speech = self.voice_detection.detect_speech(audio_bytes)
            
            if is_speech:
                # Speech detected
                if not self.speech_started:
                    # Start of new speech segment
                    self.speech_started = True
                    self.speech_start_time = current_time
                    self.audio_buffer = b""  # Clear any old buffer
                    logger.info("🎤 Speech started - collecting utterance...")
                
                # Add audio to buffer
                self.audio_buffer += audio_bytes
                self.last_speech_time = current_time
                
                logger.debug(f"🔊 Speech detected, buffer: {len(self.audio_buffer)} bytes, duration: {current_time - self.speech_start_time:.1f}s")
                
            else:
                # No speech detected (silence)
                if self.speech_started:
                    # Check if we've had enough silence to end the speech segment
                    silence_duration = current_time - self.last_speech_time
                    speech_duration = self.last_speech_time - self.speech_start_time if self.speech_start_time else 0
                    
                    logger.debug(f"🔇 Silence detected: {silence_duration:.1f}s, speech duration: {speech_duration:.1f}s")
                    
                    if (silence_duration >= self.silence_duration_threshold and 
                        speech_duration >= self.min_speech_duration and 
                        len(self.audio_buffer) > 0):
                        
                        # End of speech segment - process the complete utterance
                        logger.info(f"🎯 Complete utterance detected! Processing {len(self.audio_buffer)} bytes ({speech_duration:.1f}s of speech)")
                        
                        # Process the complete speech segment
                        await self.process_complete_utterance(websocket)
                        
                        # Reset speech detection state
                        self.speech_started = False
                        self.audio_buffer = b""
                        self.speech_start_time = None
                        self.last_speech_time = None
                        
        except Exception as e:
            logger.error(f"Error processing incoming audio: {e}")
            import traceback
            logger.error(f"Audio processing traceback: {traceback.format_exc()}")
    
    async def process_complete_utterance(self, websocket):
        """Process a complete user utterance"""
        try:
            if not self.audio_buffer:
                return
                
            # Check overall energy of the complete utterance
            if not self.voice_detection.has_speech_energy(self.audio_buffer):
                logger.debug("🔇 Complete utterance has insufficient energy (background noise)")
                return
            
            # Convert speech to text
            text = await self.stt_service.transcribe(self.audio_buffer)
            
            if text and text.strip() and len(text) > 3:
                # Filter out echo patterns
                if not self.text_processor.is_likely_echo(text):
                    logger.info(f"🎙️ Complete STT Result: '{text}'")
                    
                    # Process with LLM
                    response = await self.process_with_llm(text)
                    
                    if response:
                        logger.info(f"🧠 LLM Response: '{response}'")
                        
                        # Convert response to speech
                        audio_response = await self.tts_service.synthesize(response)
                        
                        if audio_response:
                            # Send response back to meeting
                            await self.send_audio_to_meeting(websocket, audio_response)
                            
                            # Store conversation
                            await self.memory_service.store_interaction(
                                self.session_id, text, response
                            )
                else:
                    logger.info(f"🔁 Filtered out likely echo: '{text}'")
            else:
                logger.debug(f"🤫 No meaningful speech in complete utterance")
                
        except Exception as e:
            logger.error(f"Error processing complete utterance: {e}")
            import traceback
            logger.error(f"Complete utterance processing traceback: {traceback.format_exc()}")
    
    async def process_with_llm(self, text: str) -> str:
        """Process text with Groq LLM using enhanced context and flow management"""
        try:
            # Update conversation state and get enhanced context
            updated_context = self.memory_service.get_context_for_llm(self.session_id)
            
            # Build conversation with enhanced context
            conversation = self.context_manager.build_conversation(text, updated_context)
            
            # Generate response
            response = await self.llm_service.generate_response(conversation)
            
            if response:
                # Update conversation history
                self.context_manager.update_history(text, response)
            
            return response
                    
        except Exception as e:
            logger.error(f"LLM error: {e}")
            import traceback
            logger.error(f"LLM processing traceback: {traceback.format_exc()}")
            return "I'm sorry, I couldn't process your request."
    
    async def send_audio_to_meeting(self, websocket, audio_data: bytes):
        """Send audio data to the meeting in Attendee format"""
        try:
            # Clear any accumulated audio buffer before speaking
            self.audio_buffer = b""
            self.buffer_start_time = None
            
            self.is_speaking = True
            logger.info("🔇 Bot started speaking - audio input blocked")
            
            audio_b64 = base64.b64encode(audio_data).decode()
            
            # Send in Attendee format
            message = {
                "trigger": "realtime_audio.bot_output",
                "data": {
                    "chunk": audio_b64,
                    "sample_rate": 16000
                }
            }
            
            await websocket.send_text(json.dumps(message))
            logger.info(f"🔊 Sent audio response to meeting")
            
            # Calculate estimated speaking duration (rough estimate)
            audio_duration = len(audio_data) / (16000 * 2)  # 16kHz, 16-bit
            speaking_time = max(audio_duration + 2, 3)  # At least 3 seconds
            
            logger.info(f"⏱️ Bot will speak for ~{speaking_time:.1f}s, blocking input...")
            await asyncio.sleep(speaking_time)
            
            # Clear buffer again after speaking to avoid processing our own voice
            self.audio_buffer = b""
            self.buffer_start_time = None
            
            self.is_speaking = False
            self.text_processor.update_bot_response_time()  # Track when bot finished speaking
            logger.info("🎤 Bot finished speaking - ready to listen")
            
        except Exception as e:
            logger.error(f"Error sending audio to meeting: {e}")
            self.is_speaking = False
    
    # Implement abstract methods from BaseVoiceAgent
    async def process_audio(self, audio_data: bytes) -> str:
        """Process audio input and return response"""
        text = await self.stt_service.transcribe(audio_data)
        if text:
            response = await self.process_with_llm(text)
            return response
        return ""
    
    async def send_audio_response(self, audio_data: bytes):
        """Send audio response - to be implemented by subclasses"""
        pass
