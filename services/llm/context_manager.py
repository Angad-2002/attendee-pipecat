"""
Conversation context management for LLM interactions
"""
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class ConversationContextManager:
    """Manages conversation context for LLM interactions"""
    
    def __init__(self, system_prompt: str = ""):
        self.system_prompt = system_prompt
        self.conversation_history: List[Dict[str, str]] = []
        self.max_history_length = 20
    
    def add_message(self, role: str, content: str):
        """Add a message to conversation history"""
        self.conversation_history.append({
            "role": role,
            "content": content
        })
        
        # Keep conversation history manageable
        if len(self.conversation_history) > self.max_history_length:
            # Keep system message and recent messages
            if self.conversation_history[0]["role"] == "system":
                self.conversation_history = (
                    [self.conversation_history[0]] + 
                    self.conversation_history[-15:]
                )
            else:
                self.conversation_history = self.conversation_history[-15:]
    
    def build_conversation(self, user_message: str, context: str = "") -> List[Dict[str, str]]:
        """Build conversation for LLM with enhanced context"""
        # Create enhanced system prompt with current context
        enhanced_system_prompt = self.system_prompt
        
        if context:
            # Truncate context if too long to fit in LLM context window
            MAX_CONTEXT_LENGTH = 8000  # Leave room for user message and response
            if len(context) > MAX_CONTEXT_LENGTH:
                logger.warning(f"⚠️ Context too long ({len(context)} chars), truncating to {MAX_CONTEXT_LENGTH}")
                # Keep the most important parts - instructions and recent history
                lines = context.split('\n')
                critical_lines = []
                regular_lines = []
                
                for line in lines:
                    if any(keyword in line.upper() for keyword in ['CRITICAL', 'IMPORTANT', 'NEVER', 'REMEMBER']):
                        critical_lines.append(line)
                    else:
                        regular_lines.append(line)
                
                # Start with critical instructions
                truncated_context = '\n'.join(critical_lines)
                
                # Add as much regular content as possible
                for line in regular_lines:
                    if len(truncated_context + '\n' + line) < MAX_CONTEXT_LENGTH:
                        truncated_context += '\n' + line
                    else:
                        break
                
                context = truncated_context
            
            enhanced_system_prompt += f"\n\n{context}"
            enhanced_system_prompt += "\n\nIMPORTANT: Do not repeat questions about topics that have already been covered. Focus on the next topic or follow up naturally on the current discussion."
        
        # Build conversation with enhanced context
        conversation = [
            {
                "role": "system",
                "content": enhanced_system_prompt
            },
            {"role": "user", "content": user_message}
        ]
        
        # Add recent conversation history for continuity (limit to avoid context overflow)
        if len(self.conversation_history) > 1:
            recent_history = self.conversation_history[-4:]  # Last 4 messages
            conversation.extend(recent_history)
            conversation.append({"role": "user", "content": user_message})
        
        return conversation
    
    def update_history(self, user_message: str, assistant_response: str):
        """Update conversation history with new interaction"""
        self.add_message("user", user_message)
        self.add_message("assistant", assistant_response)
    
    def get_context_size(self) -> int:
        """Get current context size in characters"""
        return sum(len(msg.get("content", "")) for msg in self.conversation_history)
    
    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
