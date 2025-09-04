"""
Text processing utilities
"""
import asyncio
import logging
from typing import List

logger = logging.getLogger(__name__)

class TextProcessor:
    """Text processing utilities"""
    
    def __init__(self):
        self.last_bot_response_time = None
        self.echo_prevention_window = 2.0  # Seconds after bot speaks to be cautious about echo
    
    def is_likely_echo(self, text: str) -> bool:
        """Check if the transcribed text is likely an echo of the bot's own speech"""
        text_lower = text.lower().strip()
        
        # Check for very short responses that are likely noise
        if len(text_lower) < 3:
            return True
        
        # Timing-based echo detection: if this speech started very close to when bot finished speaking
        current_time = asyncio.get_event_loop().time()
        if (self.last_bot_response_time and 
            current_time - self.last_bot_response_time < self.echo_prevention_window):
            
            # Only filter out EXACT bot phrases during the echo prevention window
            exact_bot_phrases = [
                "hello i'm your executive assistant",
                "let's get started with the sales review", 
                "four active leads sounds good",
                "abc and xyz are looking promising",
                "competition from other vendors on pricing"
            ]
            
            # Check for EXACT matches of bot-specific phrases only during echo window
            for phrase in exact_bot_phrases:
                if phrase in text_lower and len(text_lower) - len(phrase) < 10:  # Allow minor variations
                    logger.info(f"🔁 Timing-based echo detected within {current_time - self.last_bot_response_time:.1f}s of bot response")
                    return True
        
        # IMPORTANT: Most user speech should NOT be filtered as echo
        # Only filter if we're very confident it's actually bot echo
        return False
    
    def update_bot_response_time(self):
        """Update the timestamp when bot finished speaking"""
        self.last_bot_response_time = asyncio.get_event_loop().time()
    
    def smart_text_chunking(self, text: str, max_chars: int) -> List[str]:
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
