"""
Voice Activity Detection for real-time audio processing
"""
import struct
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class VoiceActivityDetection:
    """Voice Activity Detection for real-time audio processing"""
    
    def __init__(self):
        self.sample_rate = 16000
        self.silence_threshold = 1.5  # seconds
        self.min_speech_duration = 0.5  # seconds
        self.speech_threshold = 50  # RMS energy threshold
        
        # Initialize WebRTC VAD if available
        try:
            import webrtcvad
            self.vad = webrtcvad.Vad(2)
            logger.info("✅ WebRTC VAD initialized")
        except ImportError:
            logger.warning("⚠️ Using energy-based detection")
            self.vad = None
    
    def detect_speech(self, audio_bytes: bytes) -> bool:
        """Detect if audio chunk contains speech"""
        if self.vad and len(audio_bytes) >= 960:  # 30ms at 16kHz
            return self._webRTC_vad_detection(audio_bytes)
        else:
            return self._energy_based_detection(audio_bytes)
    
    def _webRTC_vad_detection(self, audio_bytes: bytes) -> bool:
        """Use WebRTC VAD for robust speech detection"""
        try:
            samples = struct.unpack(f'<{len(audio_bytes)//2}h', audio_bytes)
            speech_frames = 0
            total_frames = 0
            
            frame_size = 480  # 30ms at 16kHz
            for i in range(0, len(samples) - frame_size, frame_size):
                frame = samples[i:i + frame_size]
                if len(frame) == frame_size:
                    frame_bytes = struct.pack(f'<{len(frame)}h', *frame)
                    
                    if self.vad.is_speech(frame_bytes, self.sample_rate):
                        speech_frames += 1
                    total_frames += 1
            
            # Consider it speech if more than 30% of frames contain speech
            if total_frames > 0:
                speech_ratio = speech_frames / total_frames
                is_speech = speech_ratio > 0.3
                logger.debug(f"🎯 VAD: {speech_frames}/{total_frames} frames = {speech_ratio:.2f} -> {'SPEECH' if is_speech else 'SILENCE'}")
                return is_speech
                
        except Exception as e:
            logger.error(f"Error in WebRTC VAD detection: {e}")
        
        # Fallback to energy-based detection
        return self._energy_based_detection(audio_bytes)
    
    def _energy_based_detection(self, audio_bytes: bytes) -> bool:
        """Energy-based speech detection as fallback"""
        try:
            # Convert bytes to 16-bit integers
            samples = struct.unpack(f'<{len(audio_bytes)//2}h', audio_bytes)
            
            # Calculate RMS (root mean square) energy
            rms = (sum(sample**2 for sample in samples) / len(samples)) ** 0.5
            
            has_energy = rms > self.speech_threshold
            logger.debug(f"📊 Audio RMS: {rms:.1f} (threshold: {self.speech_threshold}) -> {'✅ Speech' if has_energy else '❌ Silence'}")
            
            return has_energy
            
        except Exception as e:
            logger.error(f"Error in energy-based detection: {e}")
            return True  # Default to processing if we can't check
    
    def has_speech_energy(self, audio_bytes: bytes) -> bool:
        """Check if audio has enough energy to likely contain speech"""
        return self._energy_based_detection(audio_bytes)
