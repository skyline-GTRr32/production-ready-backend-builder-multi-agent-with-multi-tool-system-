"""
Memory and context management for the Multi-Agent System.
Handles conversation history, persistent storage, and context window management.
"""

import json
import sqlite3
import logging
import time
from typing import Dict, List, Any, Optional
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime

from config.config_loader import config


@dataclass
class ConversationTurn:
    """Represents a single conversation turn."""
    timestamp: float
    agent: str
    role: str  # "input", "output", "system"
    content: str
    metadata: Dict[str, Any]
    session_id: str


@dataclass
class ProjectMemory:
    """Persistent memory for a project."""
    project_name: str
    created_at: float
    last_updated: float
    architecture_plan: Dict[str, Any]
    implementation_status: Dict[str, Any]
    review_history: List[Dict[str, Any]]
    user_preferences: Dict[str, Any]


class MemoryManager:
    """Manages conversation history and persistent project memory."""
    
    def __init__(self, db_path: str = "memory.db"):
        self.db_path = Path(db_path)
        self.logger = logging.getLogger(__name__)
        self.current_session_id = None
        self.conversation_buffer = []
        self.max_buffer_size = 100
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database for persistent memory."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Conversation history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL,
                session_id TEXT,
                agent TEXT,
                role TEXT,
                content TEXT,
                metadata TEXT
            )
        ''')
        
        # Project memory table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                project_name TEXT PRIMARY KEY,
                created_at REAL,
                last_updated REAL,
                architecture_plan TEXT,
                implementation_status TEXT,
                review_history TEXT,
                user_preferences TEXT
            )
        ''')
        
        # Session metadata table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at REAL,
                project_name TEXT,
                status TEXT,
                metadata TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_session(self, project_name: str = None) -> str:
        """Start a new conversation session."""
        self.current_session_id = f"session_{int(time.time())}_{id(self)}"
        
        # Store session metadata
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO sessions (session_id, created_at, project_name, status, metadata)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            self.current_session_id,
            time.time(),
            project_name,
            "active",
            json.dumps({"started_at": datetime.now().isoformat()})
        ))
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Started session: {self.current_session_id}")
        return self.current_session_id
    
    def add_conversation_turn(self, agent: str, role: str, content: str, 
                            metadata: Dict[str, Any] = None):
        """Add a conversation turn to memory."""
        if not self.current_session_id:
            self.start_session()
        
        turn = ConversationTurn(
            timestamp=time.time(),
            agent=agent,
            role=role,
            content=content,
            metadata=metadata or {},
            session_id=self.current_session_id
        )
        
        # Add to buffer
        self.conversation_buffer.append(turn)
        
        # Persist to database if buffer is full
        if len(self.conversation_buffer) >= self.max_buffer_size:
            self._flush_conversation_buffer()
    
    def _flush_conversation_buffer(self):
        """Flush conversation buffer to database."""
        if not self.conversation_buffer:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for turn in self.conversation_buffer:
            cursor.execute('''
                INSERT INTO conversations (timestamp, session_id, agent, role, content, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                turn.timestamp,
                turn.session_id,
                turn.agent,
                turn.role,
                turn.content,
                json.dumps(turn.metadata)
            ))
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Flushed {len(self.conversation_buffer)} conversation turns to database")
        self.conversation_buffer.clear()
    
    def get_conversation_history(self, session_id: str = None, 
                               limit: int = 50) -> List[ConversationTurn]:
        """Get conversation history for a session."""
        session_id = session_id or self.current_session_id
        
        # First, flush current buffer
        self._flush_conversation_buffer()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, session_id, agent, role, content, metadata
            FROM conversations
            WHERE session_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (session_id, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        turns = []
        for row in rows:
            turns.append(ConversationTurn(
                timestamp=row[0],
                session_id=row[1],
                agent=row[2],
                role=row[3],
                content=row[4],
                metadata=json.loads(row[5]) if row[5] else {}
            ))
        
        return list(reversed(turns))  # Return in chronological order
    
    def save_project_memory(self, project_memory: ProjectMemory):
        """Save project memory to persistent storage."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO projects 
            (project_name, created_at, last_updated, architecture_plan, 
             implementation_status, review_history, user_preferences)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            project_memory.project_name,
            project_memory.created_at,
            project_memory.last_updated,
            json.dumps(project_memory.architecture_plan),
            json.dumps(project_memory.implementation_status),
            json.dumps(project_memory.review_history),
            json.dumps(project_memory.user_preferences)
        ))
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Saved project memory: {project_memory.project_name}")
    
    def load_project_memory(self, project_name: str) -> Optional[ProjectMemory]:
        """Load project memory from persistent storage."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM projects WHERE project_name = ?
        ''', (project_name,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return ProjectMemory(
            project_name=row[0],
            created_at=row[1],
            last_updated=row[2],
            architecture_plan=json.loads(row[3]) if row[3] else {},
            implementation_status=json.loads(row[4]) if row[4] else {},
            review_history=json.loads(row[5]) if row[5] else [],
            user_preferences=json.loads(row[6]) if row[6] else {}
        )
    
    def get_context_summary(self, max_tokens: int = 2000) -> str:
        """Get a summarized context for the current session."""
        history = self.get_conversation_history(limit=20)
        
        if not history:
            return "No conversation history available."
        
        # Build context summary
        summary_parts = []
        
        # Add recent important turns
        for turn in history[-10:]:  # Last 10 turns
            if turn.role in ["input", "output"]:
                content_preview = turn.content[:200] + "..." if len(turn.content) > 200 else turn.content
                summary_parts.append(f"{turn.agent} ({turn.role}): {content_preview}")
        
        summary = "\n".join(summary_parts)
        
        # Estimate tokens and truncate if needed
        from utils.error_handler import context_manager
        if context_manager.estimate_tokens(summary) > max_tokens:
            summary = context_manager.summarize_for_context(summary, max_tokens)
        
        return summary
    
    def cleanup_old_sessions(self, days_old: int = 30):
        """Clean up old conversation sessions."""
        cutoff_time = time.time() - (days_old * 24 * 60 * 60)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get old session IDs
        cursor.execute('''
            SELECT session_id FROM sessions WHERE created_at < ?
        ''', (cutoff_time,))
        
        old_sessions = [row[0] for row in cursor.fetchall()]
        
        # Delete old conversations
        cursor.execute('''
            DELETE FROM conversations WHERE timestamp < ?
        ''', (cutoff_time,))
        
        # Delete old sessions
        cursor.execute('''
            DELETE FROM sessions WHERE created_at < ?
        ''', (cutoff_time,))
        
        conn.commit()
        conn.close()
        
        self.logger.info(f"Cleaned up {len(old_sessions)} old sessions")
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory usage statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Count conversations
        cursor.execute('SELECT COUNT(*) FROM conversations')
        conversation_count = cursor.fetchone()[0]
        
        # Count projects
        cursor.execute('SELECT COUNT(*) FROM projects')
        project_count = cursor.fetchone()[0]
        
        # Count sessions
        cursor.execute('SELECT COUNT(*) FROM sessions')
        session_count = cursor.fetchone()[0]
        
        # Database size
        db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
        
        conn.close()
        
        return {
            "conversations": conversation_count,
            "projects": project_count,
            "sessions": session_count,
            "database_size_mb": db_size / (1024 * 1024),
            "buffer_size": len(self.conversation_buffer)
        }


class ContextWindowManager:
    """Manages context window limitations across agent conversations."""
    
    def __init__(self, max_context_tokens: int = 8000):
        self.max_context_tokens = max_context_tokens
        self.logger = logging.getLogger(__name__)
        self.memory_manager = MemoryManager()
    
    def prepare_agent_context(self, agent_name: str, current_input: str, 
                            include_history: bool = True) -> str:
        """Prepare context for an agent, managing token limits."""
        
        context_parts = []
        token_count = 0
        
        from utils.error_handler import context_manager
        
        # Add current input
        current_tokens = context_manager.estimate_tokens(current_input)
        context_parts.append(f"Current Input:\n{current_input}")
        token_count += current_tokens
        
        # Add conversation history if requested and space allows
        if include_history and token_count < self.max_context_tokens * 0.7:
            remaining_tokens = int(self.max_context_tokens * 0.3)  # Reserve 30% for history
            
            history_summary = self.memory_manager.get_context_summary(remaining_tokens)
            if history_summary and history_summary != "No conversation history available.":
                context_parts.insert(0, f"Conversation History:\n{history_summary}")
                token_count += context_manager.estimate_tokens(history_summary)
        
        # Add project memory if available
        if hasattr(self, 'current_project') and self.current_project:
            project_memory = self.memory_manager.load_project_memory(self.current_project)
            if project_memory and token_count < self.max_context_tokens * 0.9:
                remaining_tokens = int(self.max_context_tokens * 0.1)
                
                project_summary = json.dumps({
                    "architecture": project_memory.architecture_plan,
                    "status": project_memory.implementation_status
                }, indent=2)
                
                if context_manager.estimate_tokens(project_summary) <= remaining_tokens:
                    context_parts.insert(0, f"Project Memory:\n{project_summary}")
        
        final_context = "\n\n---\n\n".join(context_parts)
        
        # Final token check and truncation if needed
        if context_manager.estimate_tokens(final_context) > self.max_context_tokens:
            self.logger.warning("Context exceeds token limit, truncating...")
            final_context = context_manager.summarize_for_context(
                final_context, 
                self.max_context_tokens
            )
        
        return final_context
    
    def log_agent_interaction(self, agent_name: str, input_text: str, 
                            output_text: str, metadata: Dict[str, Any] = None):
        """Log an agent interaction for future context."""
        
        self.memory_manager.add_conversation_turn(
            agent=agent_name,
            role="input",
            content=input_text,
            metadata=metadata
        )
        
        self.memory_manager.add_conversation_turn(
            agent=agent_name,
            role="output", 
            content=output_text,
            metadata=metadata
        )


# Global instances
memory_manager = MemoryManager()
context_window_manager = ContextWindowManager()
