"""
Error handling and resilience utilities for the Multi-Agent System.
Provides retry logic, fallbacks, and recovery strategies.
"""

import asyncio
import logging
import time
import json
from typing import Dict, Any, Optional, Callable, List
from functools import wraps
from pathlib import Path

from config.config_loader import config


class SystemError(Exception):
    """Base exception for system errors."""
    pass


class AgentError(SystemError):
    """Agent-specific errors."""
    pass


class MCPError(SystemError):
    """MCP server-related errors."""
    pass


class ContextOverflowError(SystemError):
    """Context window overflow errors."""
    pass


class ErrorHandler:
    """Centralized error handling and recovery system."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_log = []
        self.retry_counts = {}
        
    def log_error(self, error_type: str, error_msg: str, context: Dict[str, Any] = None):
        """Log an error with context."""
        error_entry = {
            "timestamp": time.time(),
            "type": error_type,
            "message": error_msg,
            "context": context or {}
        }
        self.error_log.append(error_entry)
        self.logger.error(f"{error_type}: {error_msg}")
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of all errors."""
        return {
            "total_errors": len(self.error_log),
            "error_types": list(set(e["type"] for e in self.error_log)),
            "recent_errors": self.error_log[-5:] if self.error_log else []
        }


def retry_on_failure(max_retries: int = 3, delay: float = 1.0, 
                    exponential_backoff: bool = True):
    """Decorator for retrying failed operations."""
    
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            error_handler = ErrorHandler()
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                    
                except Exception as e:
                    if attempt == max_retries:
                        error_handler.log_error(
                            "retry_exhausted",
                            f"Function {func.__name__} failed after {max_retries} retries: {e}",
                            {"function": func.__name__, "attempts": attempt + 1}
                        )
                        raise
                    
                    # Calculate delay with exponential backoff
                    current_delay = delay * (2 ** attempt) if exponential_backoff else delay
                    
                    error_handler.log_error(
                        "retry_attempt",
                        f"Function {func.__name__} failed (attempt {attempt + 1}): {e}",
                        {"function": func.__name__, "attempt": attempt + 1, "delay": current_delay}
                    )
                    
                    await asyncio.sleep(current_delay)
            
        return wrapper
    return decorator


class CircuitBreaker:
    """Circuit breaker pattern for external service calls."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        
    def call(self, func: Callable):
        """Execute function with circuit breaker protection."""
        
        async def wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    self.state = "HALF_OPEN"
                else:
                    raise SystemError("Circuit breaker is OPEN - service unavailable")
            
            try:
                # Handle both async and sync functions
                import asyncio
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                # Success - reset circuit breaker
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failure_count = 0
                
                return result
                
            except Exception as e:
                self.failure_count += 1
                self.last_failure_time = time.time()
                
                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                
                raise e
        
        return wrapper


class AgentOutputValidator:
    """Validates agent outputs to prevent system breakage."""
    
    @staticmethod
    def validate_architecture_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
        """Validate architecture plan from Architect Agent."""
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check if plan has any meaningful content
        if not plan or not isinstance(plan, dict):
            validation_result["errors"].append("Architecture plan must be a non-empty dictionary")
            validation_result["is_valid"] = False
            return validation_result
        
        # Check for essential fields (more flexible)
        essential_fields = ["project_structure", "dependencies", "api_design", "database_schema"]
        found_fields = [field for field in essential_fields if field in plan]
        
        if len(found_fields) < 2:  # At least 2 essential fields required
            validation_result["warnings"].append(f"Only found {len(found_fields)} essential fields: {found_fields}")
            # Don't fail, just warn
        
        # If no essential fields found, check for any architecture content
        if not found_fields and not any(key in plan for key in ["architecture", "design", "structure", "components"]):
            validation_result["errors"].append("No recognizable architecture content found")
            validation_result["is_valid"] = False
        
        # Validate project structure
        if "project_structure" in plan:
            if not isinstance(plan["project_structure"], (dict, list)):
                validation_result["errors"].append("project_structure must be dict or list")
                validation_result["is_valid"] = False
        
        # Validate dependencies
        if "dependencies" in plan:
            if not isinstance(plan["dependencies"], (dict, list)):
                validation_result["errors"].append("dependencies must be dict or list")
                validation_result["is_valid"] = False
        
        return validation_result
    
    @staticmethod
    def validate_implementation_result(result: Dict[str, Any]) -> Dict[str, Any]:
        """Validate implementation result from Coder Agent."""
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check status
        if result.get("status") not in ["completed", "failed", "in_progress"]:
            validation_result["errors"].append("Invalid or missing status")
            validation_result["is_valid"] = False
        
        # Check files created
        if "files_created" not in result:
            validation_result["warnings"].append("No files_created list provided")
        elif not isinstance(result["files_created"], list):
            validation_result["errors"].append("files_created must be a list")
            validation_result["is_valid"] = False
        
        return validation_result


class ContextManager:
    """Manages context window limitations and chunking."""
    
    def __init__(self, max_tokens: int = 8000):
        self.max_tokens = max_tokens
        self.logger = logging.getLogger(__name__)
    
    def estimate_tokens(self, text: str) -> int:
        """Rough token estimation (1 token ≈ 4 characters)."""
        return len(text) // 4
    
    def chunk_large_content(self, content: str, max_chunk_tokens: int = 6000) -> List[str]:
        """Split large content into manageable chunks."""
        estimated_tokens = self.estimate_tokens(content)
        
        if estimated_tokens <= max_chunk_tokens:
            return [content]
        
        # Split by lines first
        lines = content.split('\n')
        chunks = []
        current_chunk = []
        current_tokens = 0
        
        for line in lines:
            line_tokens = self.estimate_tokens(line)
            
            if current_tokens + line_tokens > max_chunk_tokens and current_chunk:
                # Save current chunk and start new one
                chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_tokens = line_tokens
            else:
                current_chunk.append(line)
                current_tokens += line_tokens
        
        # Add final chunk
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        self.logger.info(f"Split content into {len(chunks)} chunks")
        return chunks
    
    def summarize_for_context(self, content: str, target_tokens: int = 1000) -> str:
        """Create a summary when content is too large."""
        if self.estimate_tokens(content) <= target_tokens:
            return content
        
        # Simple summarization - take first and last parts
        lines = content.split('\n')
        total_lines = len(lines)
        
        # Take first 40% and last 40% of lines
        first_part_lines = int(total_lines * 0.4)
        last_part_lines = int(total_lines * 0.4)
        
        summary_lines = (
            lines[:first_part_lines] + 
            [f"... [TRUNCATED {total_lines - first_part_lines - last_part_lines} lines] ..."] +
            lines[-last_part_lines:]
        )
        
        return '\n'.join(summary_lines)


class MCPFallbackHandler:
    """Handles MCP server failures with fallbacks."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.filesystem_fallback = FilesystemFallback()
        self.terminal_fallback = TerminalFallback()
    
    async def filesystem_with_fallback(self, operation: str, *args, **kwargs):
        """Execute filesystem operation with fallback."""
        try:
            # Try MCP server first
            from utils.mcp_client import FilesystemMCP
            fs_client = FilesystemMCP()
            
            if operation == "read_file":
                return await fs_client.read_file(*args, **kwargs)
            elif operation == "write_file":
                return await fs_client.write_file(*args, **kwargs)
            elif operation == "list_directory":
                return await fs_client.list_directory(*args, **kwargs)
            elif operation == "create_directory":
                return await fs_client.create_directory(*args, **kwargs)
            
        except Exception as e:
            self.logger.warning(f"MCP filesystem failed, using fallback: {e}")
            return await self.filesystem_fallback.execute(operation, *args, **kwargs)
    
    async def terminal_with_fallback(self, command: str, args: List[str] = None):
        """Execute terminal command with fallback."""
        try:
            # Try MCP server first
            from utils.mcp_client import TerminalMCP
            terminal_client = TerminalMCP()
            return await terminal_client.execute_command(command, args)
            
        except Exception as e:
            self.logger.warning(f"MCP terminal failed, using fallback: {e}")
            return await self.terminal_fallback.execute(command, args or [])


class FilesystemFallback:
    """Direct filesystem operations as fallback."""
    
    async def execute(self, operation: str, *args, **kwargs):
        """Execute filesystem operation directly."""
        workspace = config.get_workspace_path()
        
        if operation == "read_file":
            file_path = workspace / args[0]
            return file_path.read_text(encoding='utf-8')
        
        elif operation == "write_file":
            file_path = workspace / args[0]
            content = args[1]
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding='utf-8')
            return True
        
        elif operation == "list_directory":
            dir_path = workspace / (args[0] if args else "")
            if not dir_path.exists():
                return []
            
            items = []
            for item in dir_path.iterdir():
                items.append({
                    "name": item.name,
                    "type": "directory" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else None
                })
            return items
        
        elif operation == "create_directory":
            dir_path = workspace / args[0]
            dir_path.mkdir(parents=True, exist_ok=True)
            return True


class TerminalFallback:
    """Direct subprocess execution as fallback."""
    
    async def execute(self, command: str, args: List[str]):
        """Execute command directly via subprocess."""
        import subprocess
        
        try:
            full_command = [command] + args
            result = subprocess.run(
                full_command,
                cwd=config.get_workspace_path(),
                capture_output=True,
                text=True,
                timeout=300
            )
            
            return {
                "success": True,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "return_code": -1
            }


# Global instances
error_handler = ErrorHandler()
context_manager = ContextManager()
mcp_fallback = MCPFallbackHandler()
validator = AgentOutputValidator()
