"""
Coder Agent - Backend Developer
Role: Generate backend code (FastAPI endpoints, DB models)
Backstory: Backend developer skilled in Python & FastAPI
Tools: Filesystem MCP
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json

from groq import Groq
import google.generativeai as genai

from config.config_loader import config
from utils.mcp_client import FilesystemMCP
from utils.production_enhancer import production_enhancer


class CoderAgent:
    """
    Backend developer responsible for implementing code based on architecture plans.
    Uses Groq for fast code generation and Gemini for complex logic.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.gemini_config = config.load_gemini_config()
        self.groq_config = config.load_groq_config()
        self.filesystem = FilesystemMCP()
        
        # Configure LLM clients
        self._setup_llm_clients()
        
        # Load production checklist
        self.production_checklist = self._load_production_checklist()
    
    def _setup_llm_clients(self):
        """Setup Gemini and Groq clients."""
        # Gemini for complex reasoning
        genai.configure(api_key=self.gemini_config['api_key'])
        self.gemini_model = genai.GenerativeModel(
            model_name=self.gemini_config['model_name'],
            generation_config={
                'temperature': self.gemini_config['temperature'],
                'max_output_tokens': self.gemini_config['max_tokens'],
                'top_p': self.gemini_config['top_p'],
                'top_k': self.gemini_config['top_k']
            }
        )
        
        # Groq for fast code generation
        if self.groq_config.get('api_key'):
            self.groq_client = Groq(api_key=self.groq_config['api_key'])
            self.coding_model = None
            self.logger.info(f"Using Groq {self.groq_config['model_name']} for coding tasks")
        else:
            self.groq_client = None
            self.coding_model = None
            self.logger.warning("Groq API key not available, using only Gemini")
        
        # Import rate limiter
        from utils.rate_limiter import get_rate_limiter
        self.gemini_rate_limiter = get_rate_limiter("gemini")
        self.groq_rate_limiter = get_rate_limiter("groq")
    
    def _load_production_checklist(self) -> str:
        """Load production checklist for reference."""
        try:
            checklist_path = Path("production_checklist.md")
            if checklist_path.exists():
                with open(checklist_path, 'r', encoding='utf-8') as f:
                    return f.read()
            return ""
        except Exception as e:
            self.logger.warning(f"Could not load production checklist: {e}")
            return ""
    
    async def implement_architecture(self, architecture_plan: Dict[str, Any], 
                                   project_name: str) -> Dict[str, Any]:
        """
        Implement the complete backend based on architecture plan.
        
        Args:
            architecture_plan: Architecture plan from ArchitectAgent
            project_name: Name of the project to create
            
        Returns:
            Implementation results with file paths and status
        """
        try:
            implementation_results = {
                "project_name": project_name,
                "files_created": [],
                "status": "in_progress",
                "errors": []
            }
            
            # Create project directory
            project_path = f"{project_name}"
            await self.filesystem.create_directory(project_path)
            
            # Implement project structure
            if "project_structure" in architecture_plan:
                await self._create_project_structure(
                    architecture_plan["project_structure"], 
                    project_path,
                    implementation_results
                )
            
            # Generate core files (main.py, __init__.py, etc.)
            await self._generate_core_files(architecture_plan, project_path, implementation_results)
            
            # Generate API endpoints and routers
            await self._generate_api_endpoints(architecture_plan, project_path, implementation_results)
            
            # Generate database models if specified
            if architecture_plan.get('database_schema'):
                await self._generate_database_models(
                    architecture_plan['database_schema'], project_path, implementation_results
                )
            
            # Generate configuration files
            await self._generate_config_files(architecture_plan, project_path, implementation_results)
            
            # Generate production-ready files automatically
            await self._generate_production_files(project_name, project_path, implementation_results)
            
            # Generate requirements.txt
            if "dependencies" in architecture_plan:
                await self._generate_requirements(
                    architecture_plan["dependencies"], 
                    project_path,
                    implementation_results
                )
            
            implementation_results["status"] = "completed"
            self.logger.info(f"Implementation completed for project: {project_name}")
            
            return implementation_results
            
        except Exception as e:
            self.logger.error(f"Implementation failed: {e}")
            implementation_results["status"] = "failed"
            implementation_results["errors"].append(str(e))
            return implementation_results
    
    async def _create_project_structure(self, structure: Dict[str, Any], 
                                      project_path: str, results: Dict[str, Any]):
        """Create the directory structure for the project."""
        try:
            if isinstance(structure, dict):
                for item_name, item_content in structure.items():
                    item_path = f"{project_path}/{item_name}"
                    
                    if isinstance(item_content, dict):
                        # It's a directory
                        await self.filesystem.create_directory(item_path)
                        await self._create_project_structure(item_content, item_path, results)
                    else:
                        # It's a file - create parent directory
                        parent_path = "/".join(item_path.split("/")[:-1])
                        if parent_path:
                            await self.filesystem.create_directory(parent_path)
            
            elif isinstance(structure, list):
                for item in structure:
                    if isinstance(item, str):
                        if item.endswith('/'):
                            # Directory
                            await self.filesystem.create_directory(f"{project_path}/{item}")
                        else:
                            # File - will be created later with content
                            pass
                            
        except Exception as e:
            self.logger.error(f"Failed to create project structure: {e}")
            results["errors"].append(f"Structure creation failed: {e}")
    
    async def _generate_core_files(self, architecture_plan: Dict[str, Any], 
                                 project_path: str, results: Dict[str, Any]):
        """Generate core application files like main.py, __init__.py, etc."""
        try:
            # Generate main FastAPI application
            main_py_content = await self._generate_main_app(architecture_plan)
            await self.filesystem.write_file(f"{project_path}/main.py", main_py_content)
            results["files_created"].append(f"{project_path}/main.py")
            
            # Generate __init__.py files
            init_content = "# Package initialization"
            await self.filesystem.write_file(f"{project_path}/__init__.py", init_content)
            results["files_created"].append(f"{project_path}/__init__.py")
            
            # Generate app package
            await self.filesystem.create_directory(f"{project_path}/app")
            await self.filesystem.write_file(f"{project_path}/app/__init__.py", init_content)
            results["files_created"].append(f"{project_path}/app/__init__.py")
            
        except Exception as e:
            self.logger.error(f"Failed to generate core files: {e}")
            results["errors"].append(f"Core files generation failed: {e}")
    
    async def _generate_main_app(self, architecture_plan: Dict[str, Any]) -> str:
        """Generate the main FastAPI application file."""
        # Extract key info from architecture plan
        dependencies = architecture_plan.get('dependencies', ['fastapi', 'uvicorn'])
        api_endpoints = architecture_plan.get('api_design', {}).get('endpoints', [])
        
        prompt = f"""
Generate a production-ready main.py for FastAPI. Return ONLY Python code, no markdown blocks or explanations.

DEPENDENCIES: {', '.join(dependencies[:10])}
ENDPOINTS: {', '.join(api_endpoints[:8]) if api_endpoints else 'Standard CRUD endpoints'}

REQUIREMENTS:
- FastAPI with error handling & logging
- CORS middleware & security headers  
- Health check endpoint (/health)
- Environment variables support
- Startup/shutdown events
- Production-ready structure
- Complete working code with all imports

Return only the Python code, starting with imports and ending with the if __name__ == "__main__" block.
"""
        
        try:
            if self.groq_client:
                # Use Groq for fast code generation with rate limiting
                async def groq_call():
                    return self.groq_client.chat.completions.create(
                        model=self.groq_config['model_name'],
                        messages=[{"role": "user", "content": prompt}],
                        temperature=self.groq_config['temperature'],
                        max_tokens=self.groq_config['max_tokens']
                    )
                
                response = await self.groq_rate_limiter.execute_with_retry(groq_call)
                return response.choices[0].message.content
            else:
                # Fallback to Gemini with rate limiting
                async def gemini_call():
                    return self.gemini_model.generate_content(prompt)
                
                response = await self.gemini_rate_limiter.execute_with_retry(gemini_call)
                return response.text
                
        except Exception as e:
            self.logger.error(f"Failed to generate main app: {e}")
            # Fallback basic FastAPI app
            return self._get_basic_fastapi_template()
    
    def _clean_generated_code(self, raw_code: str) -> str:
        """Clean generated code by removing markdown blocks and extra formatting."""
        import re
        
        # Remove markdown code blocks
        cleaned = re.sub(r'```python\s*\n?', '', raw_code)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = re.sub(r'^```.*\n', '', cleaned, flags=re.MULTILINE)
        
        # Remove extra whitespace and normalize line endings
        cleaned = cleaned.strip()
        
        # Ensure proper Python file structure
        if not cleaned.startswith(('import', 'from', '#', '"""', "'''")):
            # If it doesn't start properly, try to extract Python code
            python_match = re.search(r'((?:import|from|#|"""|\'\'\').*)', cleaned, re.DOTALL)
            if python_match:
                cleaned = python_match.group(1)
        
        return cleaned
    
    async def _generate_production_files(self, project_name: str, project_path: str, results: Dict[str, Any]):
        """Generate production-ready files automatically."""
        try:
            # Generate production requirements.txt
            requirements_content = production_enhancer.generate_production_requirements()
            await self.filesystem.write_file(f"{project_path}/requirements.txt", requirements_content)
            results["files_created"].append(f"{project_path}/requirements.txt")
            
            # Generate .env file
            env_content = production_enhancer.generate_production_env(project_name)
            await self.filesystem.write_file(f"{project_path}/.env", env_content)
            results["files_created"].append(f"{project_path}/.env")
            
            # Generate Dockerfile
            dockerfile_content = production_enhancer.generate_dockerfile()
            await self.filesystem.write_file(f"{project_path}/Dockerfile", dockerfile_content)
            results["files_created"].append(f"{project_path}/Dockerfile")
            
            # Generate docker-compose.yml
            compose_content = production_enhancer.generate_docker_compose(project_name)
            await self.filesystem.write_file(f"{project_path}/docker-compose.yml", compose_content)
            results["files_created"].append(f"{project_path}/docker-compose.yml")
            
            # Generate basic tests
            test_content = production_enhancer.generate_basic_tests(project_name)
            await self.filesystem.write_file(f"{project_path}/test_app.py", test_content)
            results["files_created"].append(f"{project_path}/test_app.py")
            
            self.logger.info("Production files generated successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to generate production files: {e}")
            results["errors"].append(f"Production files generation failed: {e}")
    
    def _get_basic_fastapi_template(self) -> str:
        """Fallback basic FastAPI template."""
        return '''"""
FastAPI Backend Application
Generated by Multi-Agent Backend Builder
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Application starting up...")
    yield
    logger.info("Application shutting down...")


# Create FastAPI app
app = FastAPI(
    title="AI Backend Application",
    description="Production-ready backend built by Multi-Agent System",
    version="1.0.0",
    lifespan=lifespan
)

# Add security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=["localhost", "127.0.0.1", "*.example.com"]
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Configure as needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "service": "ai-backend"}


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {"message": "AI Backend API is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
'''
    
    async def _generate_api_endpoints(self, api_design: Dict[str, Any], 
                                    project_path: str, results: Dict[str, Any]):
        """Generate API endpoint files based on design."""
        try:
            # Create routers directory
            await self.filesystem.create_directory(f"{project_path}/app/routers")
            await self.filesystem.write_file(
                f"{project_path}/app/routers/__init__.py", 
                "# API routers package"
            )
            
            # Generate router files for each endpoint group
            if isinstance(api_design, dict) and "endpoints" in api_design:
                for endpoint_group, endpoints in api_design["endpoints"].items():
                    router_content = await self._generate_router_file(endpoint_group, endpoints)
                    router_file = f"{project_path}/app/routers/{endpoint_group}.py"
                    await self.filesystem.write_file(router_file, router_content)
                    results["files_created"].append(router_file)
            
        except Exception as e:
            self.logger.error(f"Failed to generate API endpoints: {e}")
            results["errors"].append(f"API generation failed: {e}")
    
    async def _generate_router_file(self, group_name: str, endpoints: List[Dict[str, Any]]) -> str:
        """Generate a FastAPI router file for a group of endpoints."""
        # Simplify endpoint info
        endpoint_summary = []
        for ep in endpoints[:5]:  # Limit to 5 endpoints
            method = ep.get('method', 'GET')
            path = ep.get('path', f'/{group_name}')
            endpoint_summary.append(f"{method} {path}")
        
        prompt = f"""
Generate FastAPI router for '{group_name}':

ENDPOINTS: {', '.join(endpoint_summary)}

REQUIREMENTS:
- APIRouter with Pydantic models
- Input validation & error handling
- HTTP status codes & logging
- REST best practices & type hints

Generate clean Python code.
"""
        
        try:
            if self.groq_client:
                # Use Groq for fast code generation with rate limiting
                async def groq_call():
                    return self.groq_client.chat.completions.create(
                        model=self.groq_config['model_name'],
                        messages=[{"role": "user", "content": prompt}],
                        temperature=self.groq_config['temperature'],
                        max_tokens=self.groq_config['max_tokens']
                    )
                
                response = await self.groq_rate_limiter.execute_with_retry(groq_call)
                return response.choices[0].message.content
            else:
                # Fallback to Gemini with rate limiting
                async def gemini_call():
                    return self.gemini_model.generate_content(prompt)
                
                response = await self.gemini_rate_limiter.execute_with_retry(gemini_call)
                return response.text
                
        except Exception as e:
            self.logger.error(f"Failed to generate router: {e}")
            return f'# Router for {group_name} - Generation failed: {e}'
    
    async def _generate_database_models(self, database_schema: Dict[str, Any], 
                                      project_path: str, results: Dict[str, Any]):
        """Generate database models based on schema."""
        try:
            models_content = await self._generate_models_file(database_schema)
            models_file = f"{project_path}/app/models.py"
            await self.filesystem.write_file(models_file, models_content)
            results["files_created"].append(models_file)
            
        except Exception as e:
            self.logger.error(f"Failed to generate database models: {e}")
            results["errors"].append(f"Database models generation failed: {e}")
    
    async def _generate_models_file(self, database_schema: Dict[str, Any]) -> str:
        """Generate SQLAlchemy models file."""
        # Extract table names only
        tables = database_schema.get('tables', ['User', 'Content'])
        
        prompt = f"""
Generate SQLAlchemy models for: {', '.join(tables[:5])}

REQUIREMENTS:
- SQLAlchemy ORM with Base class
- Proper relationships & foreign keys
- Indexes, validation, __repr__ methods
- created_at/updated_at timestamps

Generate clean Python code.
"""
        
        try:
            response = self.gemini_model.generate_content(prompt)
            return response.text
        except Exception as e:
            self.logger.error(f"Failed to generate models: {e}")
            return f'# Database models - Generation failed: {e}'
    
    async def _generate_config_files(self, architecture_plan: Dict[str, Any], 
                                   project_path: str, results: Dict[str, Any]):
        """Generate configuration files."""
        try:
            # Generate .env template
            env_content = self._generate_env_template(architecture_plan)
            await self.filesystem.write_file(f"{project_path}/.env.example", env_content)
            results["files_created"].append(f"{project_path}/.env.example")
            
            # Generate config.py
            config_content = self._generate_config_py()
            await self.filesystem.write_file(f"{project_path}/app/config.py", config_content)
            results["files_created"].append(f"{project_path}/app/config.py")
            
        except Exception as e:
            self.logger.error(f"Failed to generate config files: {e}")
            results["errors"].append(f"Config generation failed: {e}")
    
    def _generate_env_template(self, architecture_plan: Dict[str, Any]) -> str:
        """Generate .env template file."""
        return """# Environment Configuration
# Copy this file to .env and fill in your actual values

# Database
DATABASE_URL=sqlite:///./app.db
# DATABASE_URL=postgresql://user:password@localhost/dbname

# API Keys (if needed)
# OPENAI_API_KEY=your_openai_key_here
# GEMINI_API_KEY=your_gemini_key_here

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application
DEBUG=False
LOG_LEVEL=INFO
ALLOWED_HOSTS=localhost,127.0.0.1

# External Services
# Add any external service configurations here
"""
    
    def _generate_config_py(self) -> str:
        """Generate config.py file."""
        return '''"""
Application configuration management.
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator


class Settings(BaseSettings):
    """Application settings."""
    
    # Database
    database_url: str = "sqlite:///./app.db"
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Application
    debug: bool = False
    log_level: str = "INFO"
    allowed_hosts: List[str] = ["localhost", "127.0.0.1"]
    
    # API Configuration
    api_v1_prefix: str = "/api/v1"
    
    @validator("allowed_hosts", pre=True)
    def parse_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
'''
    
    async def _generate_requirements(self, dependencies: Dict[str, Any], 
                                   project_path: str, results: Dict[str, Any]):
        """Generate requirements.txt file."""
        try:
            requirements_content = self._format_requirements(dependencies)
            await self.filesystem.write_file(f"{project_path}/requirements.txt", requirements_content)
            results["files_created"].append(f"{project_path}/requirements.txt")
            
        except Exception as e:
            self.logger.error(f"Failed to generate requirements: {e}")
            results["errors"].append(f"Requirements generation failed: {e}")
    
    def _format_requirements(self, dependencies: Dict[str, Any]) -> str:
        """Format dependencies into requirements.txt format."""
        if isinstance(dependencies, dict):
            lines = []
            for package, version in dependencies.items():
                if version:
                    lines.append(f"{package}=={version}")
                else:
                    lines.append(package)
            return "\n".join(lines)
        elif isinstance(dependencies, list):
            return "\n".join(dependencies)
        else:
            # Fallback to basic FastAPI requirements
            return """fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0
python-dotenv>=1.0.0
sqlalchemy>=2.0.0
alembic>=1.12.0
python-multipart>=0.0.6
"""
