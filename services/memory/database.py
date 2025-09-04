"""
Database operations for conversation memory
"""
import sqlite3
import json
import time
import logging
from typing import List, Tuple, Optional, Dict

logger = logging.getLogger(__name__)

class ConversationDatabase:
    """Database operations for conversation persistence"""
    
    def __init__(self, db_path: str = "conversation_memory.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for persistent storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                session_id TEXT PRIMARY KEY,
                meeting_url TEXT,
                questions_asked TEXT,
                responses_received TEXT,
                current_topic TEXT,
                conversation_summary TEXT,
                last_activity REAL,
                created_at REAL
            )
        ''')
        
        # Create interactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                user_message TEXT,
                bot_response TEXT,
                topic TEXT,
                timestamp REAL,
                FOREIGN KEY (session_id) REFERENCES conversations (session_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("✅ Database initialized")
    
    def save_conversation_state(self, session_id: str, meeting_url: str, 
                               questions_asked: List[str], responses_received: Dict[str, str],
                               current_topic: str, conversation_summary: str, 
                               last_activity: float, created_at: float):
        """Save conversation state to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO conversations 
            (session_id, meeting_url, questions_asked, responses_received, current_topic, conversation_summary, last_activity, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            session_id,
            meeting_url,
            json.dumps(questions_asked),
            json.dumps(responses_received),
            current_topic,
            conversation_summary,
            last_activity,
            created_at
        ))
        
        conn.commit()
        conn.close()
    
    def load_conversation_states(self, hours_back: int = 24) -> List[Tuple]:
        """Load conversation states from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM conversations WHERE last_activity > ?', 
                      (time.time() - hours_back * 3600,))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def find_conversation_by_meeting_url(self, meeting_url: str, hours_back: int = 1) -> Optional[str]:
        """Find session_id for a meeting URL within specified time"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT session_id FROM conversations 
            WHERE meeting_url = ? AND last_activity > ?
            ORDER BY last_activity DESC LIMIT 1
        ''', (meeting_url, time.time() - hours_back * 3600))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else None
    
    def store_interaction(self, session_id: str, user_message: str, 
                         bot_response: str, topic: str = ""):
        """Store interaction in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO interactions 
            (session_id, user_message, bot_response, topic, timestamp)
            VALUES (?, ?, ?, ?, ?)
        ''', (session_id, user_message, bot_response, topic, time.time()))
        
        conn.commit()
        conn.close()
    
    def get_interactions_for_meeting(self, meeting_url: str, limit: int = 50) -> List[Tuple]:
        """Get all interactions for a meeting URL"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT i.user_message, i.bot_response, i.topic, i.timestamp 
            FROM interactions i
            JOIN conversations c ON i.session_id = c.session_id
            WHERE c.meeting_url = ? AND c.meeting_url != ''
            ORDER BY i.timestamp ASC
            LIMIT ?
        ''', (meeting_url, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def get_interactions_for_session(self, session_id: str, limit: int = 50) -> List[Tuple]:
        """Get interactions for a specific session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_message, bot_response, topic, timestamp FROM interactions 
            WHERE session_id = ? 
            ORDER BY timestamp ASC
            LIMIT ?
        ''', (session_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def get_recent_interactions(self, session_id: str, limit: int = 5) -> List[Tuple]:
        """Get recent interactions for a session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_message, bot_response, topic FROM interactions 
            WHERE session_id = ? 
            ORDER BY timestamp DESC LIMIT ?
        ''', (session_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def count_interactions_for_meeting(self, meeting_url: str, hours_back: int = 1) -> int:
        """Count interactions for a meeting URL within specified time"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*) FROM interactions i
            JOIN conversations c ON i.session_id = c.session_id
            WHERE c.meeting_url = ? AND i.timestamp > ?
        ''', (meeting_url, time.time() - hours_back * 3600))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count
