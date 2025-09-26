"""
Configuration loader for the Multi-Agent Backend Builder System.
Handles loading of API keys, MCP server configs, and agent settings.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ConfigLoader:
    """Centralized configuration management for the SuperCoder AI system."""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.logger = logging.getLogger(__name__)
        
        # Load all configurations on initialization
        self.gemini = self._load_gemini_config()
        self.groq = self._load_groq_config()
        self.tools = self._load_tools_config()
        
    def _load_gemini_config(self) -> Dict[str, Any]:
        """Load Gemini API configuration."""
        config_path = self.config_dir / "gemini_config.json"
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Add API key from environment
        config['api_key'] = os.getenv('GEMINI_API_KEY')
        if not config['api_key']:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
            
        return config
    
    def _load_groq_config(self) -> Dict[str, Any]:
        """Load Groq API configuration."""
        config_path = self.config_dir / "groq_config.json"
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Add API key from environment
        config['api_key'] = os.getenv('GROQ_API_KEY')
        if not config['api_key']:
            self.logger.warning("GROQ_API_KEY not found - Groq will be unavailable")
            
        return config
    
    def _load_tools_config(self) -> Dict[str, Any]:
        """Load MCP tools configuration."""
        config_path = self.config_dir / "tools_config.json"
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Update paths from environment
        workspace_path = os.getenv('WORKSPACE_PATH', './workspace')
        config['mcp_servers']['filesystem']['workspace_path'] = workspace_path
        config['mcp_servers']['terminal']['working_directory'] = workspace_path
        
        return config
    
    # Keep public methods for backward compatibility
    def load_gemini_config(self) -> Dict[str, Any]:
        """Load Gemini API configuration."""
        return self.gemini
    
    def load_groq_config(self) -> Dict[str, Any]:
        """Load Groq API configuration."""
        return self.groq
    
    def load_tools_config(self) -> Dict[str, Any]:
        """Load MCP tools configuration."""
        return self.tools
    
    def get_workspace_path(self) -> Path:
        """Get the workspace directory path."""
        workspace_path = os.getenv('WORKSPACE_PATH', './workspace')
        path = Path(workspace_path)
        path.mkdir(exist_ok=True)
        return path
    
    def get_allowed_commands(self) -> list:
        """Get list of allowed terminal commands."""
        commands_str = os.getenv('ALLOWED_COMMANDS', 'pytest,uvicorn,ls,echo,pip,python')
        return [cmd.strip() for cmd in commands_str.split(',')]
    
    def get_log_level(self) -> str:
        """Get logging level from environment."""
        return os.getenv('LOG_LEVEL', 'INFO')
    
    def validate_config(self) -> bool:
        """Validate that all required configurations are present."""
        try:
            # Check required files exist
            required_files = [
                'gemini_config.json',
                'groq_config.json', 
                'tools_config.json'
            ]
            
            for file in required_files:
                if not (self.config_dir / file).exists():
                    self.logger.error(f"Required config file missing: {file}")
                    return False
            
            # Check API keys
            if not os.getenv('GEMINI_API_KEY'):
                self.logger.error("GEMINI_API_KEY not set in environment")
                return False
            
            # Ensure workspace exists
            self.get_workspace_path()
            
            self.logger.info("Configuration validation successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False

# Global config instance
config = ConfigLoader()
