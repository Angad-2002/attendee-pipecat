"""
Conversation-related data models
"""
import time
from dataclasses import dataclass
from typing import List, Dict, Optional

@dataclass
class ConversationState:
    """Track conversation state and progress"""
    session_id: str
    meeting_url: str = ""
    questions_asked: List[str] = None
    responses_received: Dict[str, str] = None
    current_topic: str = ""
    conversation_summary: str = ""
    last_activity: float = 0
    created_at: float = 0
    
    def __post_init__(self):
        if self.questions_asked is None:
            self.questions_asked = []
        if self.responses_received is None:
            self.responses_received = {}
        if self.created_at == 0:
            self.created_at = time.time()
        if self.last_activity == 0:
            self.last_activity = time.time()
