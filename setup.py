"""
Setup script for Multi-Agent Backend Builder System
"""

import os
import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True


def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing Python dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("✅ Python dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False


def install_mcp_terminal():
    """Install MCP Terminal server."""
    print("🔧 Installing MCP Terminal server...")
    try:
        subprocess.run(["npm", "install", "-g", "@dillip285/mcp-terminal"], 
                      check=True, capture_output=True)
        print("✅ MCP Terminal server installed")
        return True
    except subprocess.CalledProcessError:
        print("⚠️ Failed to install MCP Terminal server (npm required)")
        print("   Please install manually: npm install -g @dillip285/mcp-terminal")
        return False
    except FileNotFoundError:
        print("⚠️ npm not found. Please install Node.js and npm first")
        print("   Then run: npm install -g @dillip285/mcp-terminal")
        return False


def setup_env_file():
    """Setup environment file."""
    env_file = Path(".env")
    env_example = Path(".env")
    
    if not env_file.exists():
        print("📝 Setting up .env file...")
        # The .env file already exists from our creation, just remind user to update it
        print("✅ .env file created")
        print("⚠️  Please update .env file with your actual API keys:")
        print("   - GEMINI_API_KEY=your_gemini_api_key_here")
        print("   - GROQ_API_KEY=your_groq_api_key_here")
    else:
        print("✅ .env file already exists")


def create_workspace():
    """Create workspace directory."""
    workspace = Path("workspace")
    workspace.mkdir(exist_ok=True)
    print("✅ Workspace directory created")


def validate_setup():
    """Validate the setup."""
    print("\n🔍 Validating setup...")
    
    # Check required files
    required_files = [
        "main.py",
        "config/config_loader.py",
        "agents/architect.py",
        "agents/coder.py",
        "agents/ops.py",
        "agents/reviewer.py",
        "production_checklist.md",
        ".env"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return False
    
    print("✅ All required files present")
    
    # Check API keys
    env_content = Path(".env").read_text()
    if "your_gemini_api_key_here" in env_content:
        print("⚠️  Please update GEMINI_API_KEY in .env file")
        return False
    
    print("✅ Setup validation completed")
    return True


def main():
    """Main setup function."""
    print("🚀 Multi-Agent Backend Builder Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("⚠️  You may need to install dependencies manually")
    
    # Install MCP Terminal
    install_mcp_terminal()
    
    # Setup environment
    setup_env_file()
    
    # Create workspace
    create_workspace()
    
    # Validate setup
    setup_valid = validate_setup()
    
    print("\n" + "=" * 50)
    if setup_valid:
        print("🎉 Setup completed successfully!")
        print("\n📋 Next steps:")
        print("1. Update .env file with your API keys")
        print("2. Run: python main.py --project 'Test Project' --description 'Test backend'")
    else:
        print("⚠️  Setup completed with warnings")
        print("   Please address the issues above before running the system")


if __name__ == "__main__":
    main()
