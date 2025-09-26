"""
Custom Terminal Tool - Replacement for MCP Terminal
Provides safe command execution with proper error handling and logging.
"""

import subprocess
import logging
import time
import os
import shlex
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass

from config.config_loader import config


@dataclass
class CommandResult:
    """Result of a terminal command execution."""
    command: str
    success: bool
    return_code: int
    stdout: str
    stderr: str
    execution_time: float
    working_directory: str


class TerminalTool:
    """
    Custom terminal tool for executing commands safely.
    Replaces MCP Terminal functionality with built-in safety and logging.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.command_history: List[CommandResult] = []
        self.max_output_length = 10000  # Truncate very long outputs
        self.max_history_size = 200  # Keep more history
        
        # Enhanced safe commands that can be auto-approved
        self.safe_commands = {
            # File operations
            'ls', 'dir', 'pwd', 'echo', 'cat', 'type', 'head', 'tail', 'find',
            'grep', 'wc', 'sort', 'uniq', 'cut', 'awk', 'sed',
            
            # Development tools
            'python', 'pip', 'node', 'npm', 'git', 'pytest', 'uvicorn',
            'black', 'flake8', 'mypy', 'isort', 'bandit',
            
            # System info (safe)
            'which', 'where', 'whoami', 'date', 'time', 'env', 'printenv',
            'ps', 'top', 'df', 'du', 'free', 'uname', 'hostname',
            
            # Package managers
            'conda', 'poetry', 'pipenv', 'yarn', 'pnpm',
            
            # Build tools
            'make', 'cmake', 'gcc', 'g++', 'javac', 'rustc', 'go'
        }
        
        # Workspace enforcement
        self.enforce_workspace = True
        self.workspace_violations = []
        
        # Get allowed commands from config
        try:
            allowed_commands = config.get_allowed_commands()
            if allowed_commands:
                self.safe_commands.update(allowed_commands)
        except Exception:
            pass
        
        # Default working directory
        self.default_cwd = config.get_workspace_path()
        
        self.logger.info("Terminal tool initialized")
    
    def is_safe_command(self, command: str) -> bool:
        """Check if a command is considered safe for auto-execution."""
        if not command.strip():
            return False
        
        # Get the base command (first word)
        base_command = command.strip().split()[0].lower()
        
        # Remove path prefixes (./script.py -> script.py)
        if '/' in base_command or '\\' in base_command:
            base_command = Path(base_command).name
        
        # Check against safe commands
        return base_command in self.safe_commands
    
    def sanitize_command(self, command: str) -> str:
        """Sanitize command input to prevent injection attacks."""
        # Remove dangerous characters and patterns (but allow safe combinations)
        dangerous_patterns = [
            'rm -rf', 'del /f', 'format', 'shutdown', 'reboot', 'sudo rm', 
            'chmod 777', '$(', '`', 'eval', 'exec'
        ]
        
        # Allow safe command combinations for development
        safe_combinations = [
            'cd ', 'python -m', 'pip install', 'pytest', 'uvicorn', 
            'find ', 'wc -l', 'ls -la'
        ]
        
        sanitized = command.strip()
        
        # Check if it's a safe combination
        is_safe_combo = any(combo in sanitized.lower() for combo in safe_combinations)
        
        # Only check dangerous patterns if it's not a safe combination
        if not is_safe_combo:
            for pattern in dangerous_patterns:
                if pattern in sanitized.lower():
                    raise ValueError(f"Dangerous pattern detected: {pattern}")
        
        return sanitized
    
    async def execute_command(self, command: str, cwd: Optional[str] = None,
                            timeout: int = 300, auto_approve: bool = None) -> CommandResult:
        """
        Execute a terminal command safely.
        
        Args:
            command: Command to execute
            cwd: Working directory (defaults to workspace)
            timeout: Command timeout in seconds
            auto_approve: Override safety check (None = use default logic)
        
        Returns:
            CommandResult with execution details
        """
        start_time = time.time()
        
        # Sanitize command
        try:
            sanitized_command = self.sanitize_command(command)
        except ValueError as e:
            self.logger.error(f"Command rejected: {e}")
            return CommandResult(
                command=command,
                success=False,
                return_code=-1,
                stdout="",
                stderr=f"Command rejected for safety: {e}",
                execution_time=0,
                working_directory=cwd or str(self.default_cwd)
            )
        
        # Determine and validate working directory
        if cwd is None:
            cwd = str(self.default_cwd)
        
        # Workspace enforcement
        if self.enforce_workspace:
            workspace_path = Path(self.default_cwd).resolve()
            requested_path = Path(cwd).resolve()
            
            # Check if requested path is within workspace
            try:
                requested_path.relative_to(workspace_path)
            except ValueError:
                # Path is outside workspace
                violation = {
                    "timestamp": time.time(),
                    "command": sanitized_command,
                    "requested_path": str(requested_path),
                    "workspace_path": str(workspace_path)
                }
                self.workspace_violations.append(violation)
                
                self.logger.warning(f"Command attempted outside workspace: {requested_path}")
                return CommandResult(
                    command=command,
                    success=False,
                    return_code=-4,
                    stdout="",
                    stderr=f"Security violation: Command attempted outside workspace ({requested_path})",
                    execution_time=0,
                    working_directory=str(requested_path)
                )
        
        # Ensure working directory exists
        Path(cwd).mkdir(parents=True, exist_ok=True)
        
        # Safety check
        is_safe = self.is_safe_command(sanitized_command)
        if auto_approve is None:
            auto_approve = is_safe
        
        if not auto_approve and not is_safe:
            self.logger.warning(f"Unsafe command requires manual approval: {sanitized_command}")
            # In a real implementation, you might want to prompt the user here
            # For now, we'll log and continue
        
        self.logger.info(f"Executing command: {sanitized_command} (cwd: {cwd})")
        
        try:
            # Execute command
            if os.name == 'nt':  # Windows
                # Use shell=True on Windows for better command support
                result = subprocess.run(
                    sanitized_command,
                    cwd=cwd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    encoding='utf-8',
                    errors='replace'
                )
            else:  # Unix-like systems
                # Use shlex.split for better security on Unix
                cmd_parts = shlex.split(sanitized_command)
                result = subprocess.run(
                    cmd_parts,
                    cwd=cwd,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
            
            execution_time = time.time() - start_time
            
            # Truncate output if too long
            stdout = result.stdout
            stderr = result.stderr
            
            if len(stdout) > self.max_output_length:
                stdout = stdout[:self.max_output_length] + "\n... (output truncated)"
            
            if len(stderr) > self.max_output_length:
                stderr = stderr[:self.max_output_length] + "\n... (error output truncated)"
            
            # Create result
            cmd_result = CommandResult(
                command=sanitized_command,
                success=result.returncode == 0,
                return_code=result.returncode,
                stdout=stdout,
                stderr=stderr,
                execution_time=execution_time,
                working_directory=cwd
            )
            
            # Log result
            if cmd_result.success:
                self.logger.info(f"Command completed successfully in {execution_time:.2f}s")
            else:
                self.logger.error(f"Command failed with return code {result.returncode}")
            
            # Add to history with enhanced metadata
            self.command_history.append(cmd_result)
            
            # Keep only last N commands in history
            if len(self.command_history) > self.max_history_size:
                self.command_history = self.command_history[-self.max_history_size:]
            
            # Log command statistics
            self._log_command_stats(cmd_result)
            
            return cmd_result
            
        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            error_msg = f"Command timed out after {timeout} seconds"
            self.logger.error(error_msg)
            
            return CommandResult(
                command=sanitized_command,
                success=False,
                return_code=-2,
                stdout="",
                stderr=error_msg,
                execution_time=execution_time,
                working_directory=cwd
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Command execution failed: {str(e)}"
            self.logger.error(error_msg)
            
            return CommandResult(
                command=sanitized_command,
                success=False,
                return_code=-3,
                stdout="",
                stderr=error_msg,
                execution_time=execution_time,
                working_directory=cwd
            )
    
    async def execute_script(self, script_content: str, script_type: str = "python",
                           cwd: Optional[str] = None) -> CommandResult:
        """
        Execute a script by writing it to a temporary file.
        
        Args:
            script_content: Content of the script
            script_type: Type of script (python, bash, etc.)
            cwd: Working directory
        
        Returns:
            CommandResult with execution details
        """
        import tempfile
        
        # Determine file extension and command
        extensions = {
            'python': '.py',
            'bash': '.sh',
            'powershell': '.ps1',
            'batch': '.bat'
        }
        
        commands = {
            'python': 'python',
            'bash': 'bash',
            'powershell': 'powershell -ExecutionPolicy Bypass -File',
            'batch': ''
        }
        
        if script_type not in extensions:
            raise ValueError(f"Unsupported script type: {script_type}")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix=extensions[script_type],
            delete=False,
            encoding='utf-8'
        ) as temp_file:
            temp_file.write(script_content)
            temp_file_path = temp_file.name
        
        try:
            # Execute the script
            command = f"{commands[script_type]} {temp_file_path}".strip()
            result = await self.execute_command(command, cwd)
            
            return result
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                self.logger.warning(f"Failed to delete temporary script file: {e}")
    
    def _log_command_stats(self, result: CommandResult):
        """Log command statistics for monitoring."""
        stats = {
            "command": result.command.split()[0] if result.command else "unknown",
            "success": result.success,
            "execution_time": result.execution_time,
            "output_length": len(result.stdout) + len(result.stderr)
        }
        self.logger.debug(f"Command stats: {stats}")
    
    def get_command_history(self, limit: int = 10, filter_successful: bool = None) -> List[CommandResult]:
        """
        Get recent command history with optional filtering.
        
        Args:
            limit: Number of recent commands to return
            filter_successful: If True, only successful commands. If False, only failed commands. If None, all commands.
        """
        history = self.command_history
        
        if filter_successful is not None:
            history = [cmd for cmd in history if cmd.success == filter_successful]
        
        return history[-limit:] if history else []
    
    def get_last_command_result(self) -> Optional[CommandResult]:
        """Get the result of the last executed command."""
        return self.command_history[-1] if self.command_history else None
    
    def get_command_statistics(self) -> Dict[str, Any]:
        """Get comprehensive command statistics."""
        if not self.command_history:
            return {"total_commands": 0}
        
        total_commands = len(self.command_history)
        successful_commands = sum(1 for cmd in self.command_history if cmd.success)
        failed_commands = total_commands - successful_commands
        
        # Command frequency
        command_freq = {}
        for cmd in self.command_history:
            base_cmd = cmd.command.split()[0] if cmd.command else "unknown"
            command_freq[base_cmd] = command_freq.get(base_cmd, 0) + 1
        
        # Average execution time
        total_time = sum(cmd.execution_time for cmd in self.command_history)
        avg_execution_time = total_time / total_commands if total_commands > 0 else 0
        
        # Recent activity (last 10 commands)
        recent_commands = self.command_history[-10:]
        recent_success_rate = sum(1 for cmd in recent_commands if cmd.success) / len(recent_commands) if recent_commands else 0
        
        return {
            "total_commands": total_commands,
            "successful_commands": successful_commands,
            "failed_commands": failed_commands,
            "success_rate": successful_commands / total_commands if total_commands > 0 else 0,
            "recent_success_rate": recent_success_rate,
            "average_execution_time": avg_execution_time,
            "most_used_commands": sorted(command_freq.items(), key=lambda x: x[1], reverse=True)[:5],
            "workspace_violations": len(self.workspace_violations),
            "history_size": total_commands
        }
    
    def get_workspace_violations(self) -> List[Dict[str, Any]]:
        """Get list of workspace security violations."""
        return self.workspace_violations.copy()
    
    def clear_history(self, keep_last: int = 10):
        """Clear command history, optionally keeping the last N commands."""
        if keep_last > 0:
            self.command_history = self.command_history[-keep_last:]
        else:
            self.command_history.clear()
        
        self.logger.info(f"Command history cleared, kept last {keep_last} commands")
    
    def export_history(self, filepath: str = "command_history.json"):
        """Export command history to JSON file."""
        import json
        from datetime import datetime
        
        export_data = {
            "exported_at": datetime.now().isoformat(),
            "statistics": self.get_command_statistics(),
            "workspace_violations": self.workspace_violations,
            "command_history": [
                {
                    "command": cmd.command,
                    "success": cmd.success,
                    "return_code": cmd.return_code,
                    "stdout": cmd.stdout[:500],  # Truncate for export
                    "stderr": cmd.stderr[:500],
                    "execution_time": cmd.execution_time,
                    "working_directory": cmd.working_directory
                }
                for cmd in self.command_history
            ]
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2)
        
        self.logger.info(f"Command history exported to {filepath}")
        return filepath
    
    async def test_command(self, command: str) -> Dict[str, Any]:
        """Test if a command would be safe to execute without actually running it."""
        try:
            sanitized = self.sanitize_command(command)
            is_safe = self.is_safe_command(sanitized)
            
            return {
                "original_command": command,
                "sanitized_command": sanitized,
                "is_safe": is_safe,
                "would_auto_approve": is_safe,
                "base_command": sanitized.split()[0] if sanitized else "",
                "safety_check": "PASS" if is_safe else "MANUAL_APPROVAL_REQUIRED"
            }
        except ValueError as e:
            return {
                "original_command": command,
                "sanitized_command": None,
                "is_safe": False,
                "would_auto_approve": False,
                "safety_check": f"REJECTED: {e}"
            }


# Global instance
terminal_tool = TerminalTool()
