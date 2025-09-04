"""
Agent-specific configuration
"""
from dataclasses import dataclass

@dataclass
class AgentConfig:
    """Configuration for voice agent behavior"""
    prompt: str = "You are a super duper helpful assistant"
    greeting: str = "Hello! I'm your voice assistant. How can I help you today?"
    model: str = "anushka"  # Sarvam voice model
    llm_model: str = "llama-3.3-70b-versatile"  # Groq LLM model

# Global agent configuration instance
agent_config = AgentConfig()
