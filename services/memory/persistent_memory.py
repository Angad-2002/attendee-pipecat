"""
Enhanced memory service with persistent storage and conversation flow tracking
"""
import json
import time
import logging
from typing import Optional, Dict, List, Any
from models.conversation import ConversationState
from services.memory.database import ConversationDatabase

logger = logging.getLogger(__name__)

class PersistentMemoryService:
    """Enhanced memory service with persistent storage and dynamic conversation tracking"""
    
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url
        self.db = ConversationDatabase()
        self.conversation_states: Dict[str, ConversationState] = {}
        
        # Dynamic conversation tracking - no hardcoded templates
        self.dynamic_topics: Dict[str, List[str]] = {}  # Store detected topics per session
        
        # Load existing states from database
        self.load_conversation_states()
    
    def load_conversation_states(self):
        """Load conversation states from database"""
        results = self.db.load_conversation_states()
        
        for row in results:
            session_id, meeting_url, questions_asked, responses_received, current_topic, conversation_summary, last_activity, created_at = row
            
            self.conversation_states[session_id] = ConversationState(
                session_id=session_id,
                meeting_url=meeting_url,
                questions_asked=json.loads(questions_asked) if questions_asked else [],
                responses_received=json.loads(responses_received) if responses_received else {},
                current_topic=current_topic,
                conversation_summary=conversation_summary,
                last_activity=last_activity,
                created_at=created_at
            )
    
    def save_conversation_state(self, state: ConversationState):
        """Save conversation state to database"""
        self.db.save_conversation_state(
            state.session_id,
            state.meeting_url,
            state.questions_asked,
            state.responses_received,
            state.current_topic,
            state.conversation_summary,
            state.last_activity,
            state.created_at
        )
    
    def get_or_create_conversation_state(self, session_id: str, meeting_url: str = "") -> ConversationState:
        """Get existing conversation state or create new one"""
        # Check if we have a recent state for this meeting URL
        if meeting_url:
            for state in self.conversation_states.values():
                if (state.meeting_url == meeting_url and 
                    time.time() - state.last_activity < 3600):  # Within last hour
                    # Update session_id but keep the conversation state
                    old_session = state.session_id
                    state.session_id = session_id
                    state.last_activity = time.time()
                    
                    # Transfer state to new session
                    if old_session != session_id:
                        self.conversation_states[session_id] = state
                        if old_session in self.conversation_states:
                            del self.conversation_states[old_session]
                    
                    self.save_conversation_state(state)
                    logger.info(f"🔄 Restored conversation state for meeting: {meeting_url}")
                    logger.info(f"📚 Restored {len(state.responses_received)} previous topics")
                    return state
        
        # Check database for existing conversations with this meeting URL
        if meeting_url:
            old_session_id = self.db.find_conversation_by_meeting_url(meeting_url)
            
            if old_session_id:
                # Load the conversation state from database
                self.load_conversation_states()
                if old_session_id in self.conversation_states:
                    state = self.conversation_states[old_session_id]
                    # Transfer to new session ID
                    state.session_id = session_id
                    state.last_activity = time.time()
                    self.conversation_states[session_id] = state
                    if old_session_id != session_id and old_session_id in self.conversation_states:
                        del self.conversation_states[old_session_id]
                    
                    self.save_conversation_state(state)
                    logger.info(f"🔄 Restored conversation state from database for meeting: {meeting_url}")
                    logger.info(f"📚 Restored {len(state.responses_received)} previous topics")
                    return state
        
        # Create new state if none found
        if session_id not in self.conversation_states:
            self.conversation_states[session_id] = ConversationState(
                session_id=session_id,
                meeting_url=meeting_url
            )
            self.save_conversation_state(self.conversation_states[session_id])
            logger.info(f"🆕 Created new conversation state for session: {session_id}")
        
        return self.conversation_states[session_id]
    
    async def store_interaction(self, session_id: str, user_message: str, bot_response: str):
        """Store interaction with dynamic topic detection"""
        state = self.conversation_states.get(session_id)
        if not state:
            state = self.get_or_create_conversation_state(session_id)
        
        # Use dynamic topic detection instead of hardcoded keywords
        detected_topic = await self._detect_topic_dynamically(user_message, bot_response, state)
        
        if detected_topic:
            state.current_topic = detected_topic
            # Store the complete conversation context for this topic
            existing_response = state.responses_received.get(detected_topic, "")
            if existing_response:
                state.responses_received[detected_topic] = f"{existing_response} | {user_message}"
            else:
                state.responses_received[detected_topic] = user_message
            
            # Track dynamic topics for this session
            if session_id not in self.dynamic_topics:
                self.dynamic_topics[session_id] = []
            if detected_topic not in self.dynamic_topics[session_id]:
                self.dynamic_topics[session_id].append(detected_topic)
        
        # Always store the full interaction for complete history
        if not detected_topic or detected_topic not in state.responses_received:
            # If no specific topic detected, store under generic key with timestamp
            generic_key = f"interaction_{int(time.time())}"
            state.responses_received[generic_key] = user_message
        
        # Update last activity
        state.last_activity = time.time()
        
        # Save to database
        self.db.store_interaction(session_id, user_message, bot_response, detected_topic or "")
        
        # Save conversation state
        self.save_conversation_state(state)
        
        # Update conversation summary
        await self.update_conversation_summary(session_id)
    
    async def _detect_topic_dynamically(self, user_message: str, bot_response: str, state: ConversationState) -> Optional[str]:
        """Use AI to dynamically detect conversation topics"""
        try:
            # Get recent conversation context to help with topic detection
            context = self._get_recent_context(state, 3)
            
            # Create a prompt for topic detection
            prompt = f"""
            Based on this conversation context, identify the main topic being discussed.
            
            Recent conversation:
            {context}
            
            Current user message: "{user_message}"
            Bot response: "{bot_response}"
            
            Identify the main topic in 2-3 words (e.g., "sales_pipeline", "project_milestones", "team_updates", "budget_discussion").
            If no clear topic, return "general_discussion".
            
            Topic:"""
            
            # Call LLM service to detect topic
            from services.llm.groq_service import GroqLLMService
            import os
            llm_service = GroqLLMService(api_key=os.getenv("GROQ_API_KEY"))
            
            messages = [{"role": "user", "content": prompt}]
            topic = await llm_service.generate_response(messages, max_tokens=10)
            
            # Clean up the response
            topic = topic.strip().lower().replace(" ", "_").replace("-", "_")
            return topic if topic and topic != "general_discussion" else None
            
        except Exception as e:
            logger.error(f"Error in dynamic topic detection: {e}")
            # Fallback to simple keyword detection
            return self._simple_topic_detection(user_message + " " + bot_response)
    
    def _simple_topic_detection(self, message: str) -> Optional[str]:
        """Simple fallback topic detection using common keywords"""
        message_lower = message.lower()
        
        # Common meeting topics and their keywords
        topic_patterns = {
            "sales_pipeline": ["sales", "pipeline", "leads", "opportunities", "deals"],
            "revenue_discussion": ["revenue", "money", "income", "earnings", "profit"],
            "project_status": ["project", "progress", "status", "milestone", "deadline"],
            "team_updates": ["team", "member", "update", "work", "tasks"],
            "budget_discussion": ["budget", "cost", "expense", "financial", "money"],
            "risks_issues": ["risk", "issue", "problem", "challenge", "concern"],
            "planning": ["plan", "strategy", "goal", "objective", "target"],
            "recruitment": ["hire", "recruit", "position", "candidate", "interview"]
        }
        
        for topic, keywords in topic_patterns.items():
            if any(keyword in message_lower for keyword in keywords):
                return topic
        
        return None
    
    def _get_recent_context(self, state: ConversationState, num_interactions: int = 3) -> str:
        """Get recent conversation context for topic detection"""
        interactions = self.db.get_recent_interactions(state.session_id, num_interactions)
        
        context_parts = []
        for user_msg, bot_msg, topic, timestamp in interactions:
            context_parts.append(f"User: {user_msg}")
            context_parts.append(f"Bot: {bot_msg}")
            if topic:
                context_parts.append(f"Topic: {topic}")
        
        return "\n".join(context_parts)
    
    def get_next_question_topic(self, session_id: str) -> Optional[str]:
        """Determine next question to ask based on dynamic conversation flow"""
        state = self.conversation_states.get(session_id)
        if not state:
            return None  # Let the conversation flow naturally
        
        # Get dynamic topics for this session
        session_topics = self.dynamic_topics.get(session_id, [])
        
        # Find topics that haven't been fully explored
        for topic in session_topics:
            if topic in state.responses_received:
                # Topic exists but might need follow-up
                response = state.responses_received[topic]
                if len(response.split()) < 20:  # Short response, might need more detail
                    return topic
        
        return None  # Let conversation flow naturally
    
    def has_topic_been_covered(self, session_id: str, topic: str) -> bool:
        """Check if a topic has already been covered"""
        state = self.conversation_states.get(session_id)
        if not state:
            return False
        return topic in state.responses_received
    
    async def update_conversation_summary(self, session_id: str):
        """Update conversation summary for the session"""
        state = self.conversation_states.get(session_id)
        if not state:
            return
        
        # Get recent interactions
        interactions = self.db.get_recent_interactions(session_id, 5)
        
        if interactions:
            summary_parts = []
            for user_msg, bot_msg, topic in reversed(interactions):
                if topic:
                    summary_parts.append(f"{topic}: {user_msg[:100]}")
            
            state.conversation_summary = " | ".join(summary_parts)
            self.save_conversation_state(state)
    
    def get_context_for_llm(self, session_id: str) -> str:
        """Get conversation context optimized for LLM with dynamic topic analysis"""
        state = self.conversation_states.get(session_id)
        if not state:
            return ""
        
        context_parts = []
        
        # Get ALL conversation history for this meeting URL (across all sessions)
        all_interactions = self.db.get_interactions_for_meeting(state.meeting_url, 50)
        
        # If no meeting URL or no interactions found, fall back to current session only
        if not all_interactions and state.meeting_url:
            all_interactions = self.db.get_interactions_for_session(session_id, 50)
        elif not all_interactions:
            # No meeting URL at all - use current session
            all_interactions = self.db.get_interactions_for_session(session_id, 50)
        
        if all_interactions:
            context_parts.append("COMPLETE CONVERSATION HISTORY:")
            for i, (user_msg, bot_msg, topic, timestamp) in enumerate(all_interactions, 1):
                context_parts.append(f"{i}. User: {user_msg}")
                context_parts.append(f"   Bot: {bot_msg}")
                if topic:
                    context_parts.append(f"   Topic: {topic}")
                context_parts.append("")
        
        # Collect all responses by dynamically detected topics
        all_topics_covered = {}
        for user_msg, bot_msg, topic, timestamp in all_interactions:
            if topic and topic != "":
                if topic not in all_topics_covered:
                    all_topics_covered[topic] = user_msg
                else:
                    all_topics_covered[topic] += f" | {user_msg}"
        
        # Add conversation progress summary
        if all_topics_covered:
            context_parts.append("TOPICS DISCUSSED:")
            for topic, response in all_topics_covered.items():
                if not topic.startswith("interaction_"):  # Skip generic interactions
                    context_parts.append(f"- {topic}: {response}")
        
        # Add intelligent conversation guidance
        context_parts.append("\nCONVERSATION GUIDANCE:")
        context_parts.append("- You have the complete conversation history above")
        context_parts.append("- Remember all details mentioned in previous interactions")
        context_parts.append("- Continue naturally from where the conversation left off")
        context_parts.append("- If asked for a summary, reference the complete history above")
        context_parts.append("- Adapt to the conversation flow naturally without forcing specific topics")
        context_parts.append("- Focus on the current discussion and build upon previous points")
        
        return "\n".join(context_parts)
    
    def get_context(self, session_id: str) -> str:
        """Legacy method for backward compatibility"""
        return self.get_context_for_llm(session_id)
    
    def get_dynamic_topics(self, session_id: str) -> List[str]:
        """Get dynamically detected topics for a session"""
        return self.dynamic_topics.get(session_id, [])
    
    def get_conversation_insights(self, session_id: str) -> Dict[str, Any]:
        """Get insights about the conversation"""
        state = self.conversation_states.get(session_id)
        if not state:
            return {}
        
        topics = self.get_dynamic_topics(session_id)
        total_interactions = len(state.responses_received)
        
        return {
            "session_id": session_id,
            "meeting_url": state.meeting_url,
            "topics_discussed": topics,
            "total_interactions": total_interactions,
            "conversation_duration": time.time() - state.created_at if state.created_at else 0,
            "last_activity": state.last_activity,
            "conversation_summary": state.conversation_summary
        }
