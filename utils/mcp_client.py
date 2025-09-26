"""
MCP (Model Context Protocol) Client for interacting with external MCP servers.
Handles filesystem and terminal operations through MCP servers.
"""

import asyncio
import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import httpx
import websockets

from config.config_loader import config


class MCPClient:
    """Base MCP client for interacting with MCP servers."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.tools_config = config.load_tools_config()
        self.workspace_path = config.get_workspace_path()
        
    async def call_mcp_server(self, server_name: str, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generic method to call MCP server endpoints.
        
        Args:
            server_name: Name of the MCP server (filesystem/terminal)
            method: MCP method to call
            params: Parameters for the method
            
        Returns:
            Response from MCP server
        """
        try:
            server_config = self.tools_config['mcp_servers'][server_name]
            
            if server_name == 'filesystem':
                return await self._call_filesystem_mcp(method, params, server_config)
            elif server_name == 'terminal':
                return await self._call_terminal_mcp(method, params, server_config)
            else:
                raise ValueError(f"Unknown MCP server: {server_name}")
                
        except Exception as e:
            self.logger.error(f"MCP server call failed: {e}")
            raise
    
    async def _call_filesystem_mcp(self, method: str, params: Dict[str, Any], 
                                 server_config: Dict[str, Any]) -> Dict[str, Any]:
        """Call the filesystem MCP server."""
        # For now, implement basic filesystem operations directly
        # In production, this would connect to the actual MCP server
        
        workspace = self.workspace_path
        
        if method == "read_file":
            file_path = workspace / params.get('path', '')
            if not self._is_path_allowed(file_path):
                raise PermissionError(f"Access denied to path: {file_path}")
            
            try:
                content = file_path.read_text(encoding='utf-8')
                return {"success": True, "content": content}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        elif method == "write_file":
            file_path = workspace / params.get('path', '')
            content = params.get('content', '')
            
            if not self._is_path_allowed(file_path):
                raise PermissionError(f"Access denied to path: {file_path}")
            
            try:
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(content, encoding='utf-8')
                return {"success": True, "message": f"File written: {file_path}"}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        elif method == "list_directory":
            dir_path = workspace / params.get('path', '')
            if not self._is_path_allowed(dir_path):
                raise PermissionError(f"Access denied to path: {dir_path}")
            
            try:
                if not dir_path.exists():
                    return {"success": False, "error": "Directory does not exist"}
                
                items = []
                for item in dir_path.iterdir():
                    items.append({
                        "name": item.name,
                        "type": "directory" if item.is_dir() else "file",
                        "size": item.stat().st_size if item.is_file() else None
                    })
                
                return {"success": True, "items": items}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        elif method == "create_directory":
            dir_path = workspace / params.get('path', '')
            if not self._is_path_allowed(dir_path):
                raise PermissionError(f"Access denied to path: {dir_path}")
            
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                return {"success": True, "message": f"Directory created: {dir_path}"}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        else:
            return {"success": False, "error": f"Unknown filesystem method: {method}"}
    
    async def _call_terminal_mcp(self, method: str, params: Dict[str, Any], 
                               server_config: Dict[str, Any]) -> Dict[str, Any]:
        """Call the terminal MCP server."""
        if method == "execute_command":
            command = params.get('command', '')
            args = params.get('args', [])
            
            # Validate command is allowed
            allowed_commands = config.get_allowed_commands()
            base_command = command.split()[0] if ' ' in command else command
            
            if base_command not in allowed_commands:
                return {
                    "success": False, 
                    "error": f"Command not allowed: {base_command}. Allowed: {allowed_commands}"
                }
            
            try:
                # Execute command in workspace directory
                full_command = [command] + args if args else command.split()
                
                result = subprocess.run(
                    full_command,
                    cwd=self.workspace_path,
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout
                )
                
                return {
                    "success": True,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "return_code": result.returncode
                }
                
            except subprocess.TimeoutExpired:
                return {"success": False, "error": "Command timed out"}
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        else:
            return {"success": False, "error": f"Unknown terminal method: {method}"}
    
    def _is_path_allowed(self, path: Path) -> bool:
        """Check if the path is within allowed workspace."""
        try:
            # Resolve to absolute path and check if it's within workspace
            abs_path = path.resolve()
            workspace_abs = self.workspace_path.resolve()
            
            # Check if path is within workspace
            try:
                abs_path.relative_to(workspace_abs)
                return True
            except ValueError:
                return False
                
        except Exception:
            return False


class FilesystemMCP(MCPClient):
    """Specialized client for filesystem operations."""
    
    async def read_file(self, file_path: str) -> str:
        """Read content from a file."""
        result = await self.call_mcp_server('filesystem', 'read_file', {'path': file_path})
        if result['success']:
            return result['content']
        else:
            raise Exception(f"Failed to read file: {result['error']}")
    
    async def write_file(self, file_path: str, content: str) -> bool:
        """Write content to a file."""
        result = await self.call_mcp_server('filesystem', 'write_file', {
            'path': file_path, 
            'content': content
        })
        return result['success']
    
    async def list_directory(self, dir_path: str = '') -> List[Dict[str, Any]]:
        """List contents of a directory."""
        result = await self.call_mcp_server('filesystem', 'list_directory', {'path': dir_path})
        if result['success']:
            return result['items']
        else:
            raise Exception(f"Failed to list directory: {result['error']}")
    
    async def create_directory(self, dir_path: str) -> bool:
        """Create a directory."""
        result = await self.call_mcp_server('filesystem', 'create_directory', {'path': dir_path})
        return result['success']


class TerminalMCP(MCPClient):
    """Specialized client for terminal operations."""
    
    async def execute_command(self, command: str, args: List[str] = None) -> Dict[str, Any]:
        """Execute a terminal command."""
        params = {'command': command}
        if args:
            params['args'] = args
            
        result = await self.call_mcp_server('terminal', 'execute_command', params)
        return result
    
    async def run_tests(self, test_path: str = '') -> Dict[str, Any]:
        """Run pytest tests."""
        command = 'pytest'
        args = ['-v'] + ([test_path] if test_path else [])
        return await self.execute_command(command, args)
    
    async def start_server(self, app_module: str, host: str = '127.0.0.1', 
                          port: int = 8000) -> Dict[str, Any]:
        """Start uvicorn server."""
        command = 'uvicorn'
        args = [app_module, '--host', host, '--port', str(port), '--reload']
        return await self.execute_command(command, args)
    
    async def install_dependencies(self, requirements_file: str = 'requirements.txt') -> Dict[str, Any]:
        """Install Python dependencies."""
        command = 'pip'
        args = ['install', '-r', requirements_file]
        return await self.execute_command(command, args)
