"""
Code Generation Modules for SuperCoderAgent
Handles intelligent code generation with context awareness
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
import json

from groq import Groq
import google.generativeai as genai


class FastAPIGenerator:
    """Generates FastAPI application code"""
    
    def __init__(self, groq_client: Groq, groq_limiter):
        self.groq_client = groq_client
        self.groq_limiter = groq_limiter
        self.logger = logging.getLogger(__name__)
    
    async def generate_main_app(self, architecture: Dict[str, Any], requirements: Dict[str, Any]) -> str:
        """Generate main FastAPI application file"""
        
        # Extract key features from requirements
        features = requirements.get("features", [])
        auth_needed = any("auth" in f.lower() or "login" in f.lower() for f in features)
        database_needed = any("database" in f.lower() or "db" in f.lower() for f in features)
        
        prompt = f"""
Generate a production-ready FastAPI main.py file. Return ONLY Python code, no markdown.

REQUIREMENTS:
- Project: {requirements.get('name', 'FastAPI App')}
- Features: {', '.join(features[:5])}
- Authentication: {'Required' if auth_needed else 'Optional'}
- Database: {'Required' if database_needed else 'Optional'}

MUST INCLUDE:
- FastAPI app with proper configuration
- Health check endpoint
- CORS middleware
- Security headers
- Environment variable configuration
- Proper logging setup
- Database connection (if needed)
- Authentication setup (if needed)
- Error handling
- Startup/shutdown events

Generate clean, working Python code starting with imports.
"""
        
        try:
            async def groq_call():
                return self.groq_client.chat.completions.create(
                    model="mixtral-8x7b-32768",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=4000
                )
            
            response = await self.groq_limiter.execute_with_retry(groq_call)
            code = response.choices[0].message.content
            
            # Clean the code
            return self._clean_generated_code(code)
            
        except Exception as e:
            self.logger.error(f"Failed to generate main app: {e}")
            return self._get_fallback_main_app()
    
    async def generate_models(self, database_schema: Dict[str, Any]) -> str:
        """Generate SQLAlchemy models"""
        
        tables = database_schema.get("tables", ["User", "Item"])
        
        prompt = f"""
Generate SQLAlchemy models for these tables: {', '.join(tables[:5])}

REQUIREMENTS:
- Use SQLAlchemy ORM with declarative base
- Include proper relationships and foreign keys
- Add created_at and updated_at timestamps
- Include __repr__ methods
- Add proper indexes
- Use appropriate column types
- Include validation where needed

Return ONLY Python code, no markdown blocks.
"""
        
        try:
            async def groq_call():
                return self.groq_client.chat.completions.create(
                    model="mixtral-8x7b-32768",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=3000
                )
            
            response = await self.groq_limiter.execute_with_retry(groq_call)
            code = response.choices[0].message.content
            
            return self._clean_generated_code(code)
            
        except Exception as e:
            self.logger.error(f"Failed to generate models: {e}")
            return self._get_fallback_models()
    
    async def generate_routers(self, endpoints: List[Dict[str, str]], model_name: str = "Item") -> str:
        """Generate FastAPI routers"""
        
        endpoint_summary = []
        for ep in endpoints[:8]:  # Limit endpoints
            method = ep.get("method", "GET")
            path = ep.get("path", f"/{model_name.lower()}s")
            endpoint_summary.append(f"{method} {path}")
        
        prompt = f"""
Generate FastAPI router for {model_name} with these endpoints:
{', '.join(endpoint_summary)}

REQUIREMENTS:
- Use APIRouter from FastAPI
- Include Pydantic models for request/response
- Add proper HTTP status codes
- Include error handling
- Add input validation
- Use dependency injection for database
- Include proper documentation
- Add logging for each endpoint

Return ONLY Python code, no markdown blocks.
"""
        
        try:
            async def groq_call():
                return self.groq_client.chat.completions.create(
                    model="mixtral-8x7b-32768",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=3000
                )
            
            response = await self.groq_limiter.execute_with_retry(groq_call)
            code = response.choices[0].message.content
            
            return self._clean_generated_code(code)
            
        except Exception as e:
            self.logger.error(f"Failed to generate routers: {e}")
            return self._get_fallback_router()
    
    def _clean_generated_code(self, code: str) -> str:
        """Clean generated code by removing markdown blocks"""
        import re
        
        # Remove markdown code blocks
        cleaned = re.sub(r'```python\s*\n?', '', code)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = re.sub(r'^```.*\n', '', cleaned, flags=re.MULTILINE)
        
        # Remove extra whitespace
        cleaned = cleaned.strip()
        
        # Ensure proper Python structure
        if not cleaned.startswith(('import', 'from', '#', '"""', "'''")):
            python_match = re.search(r'((?:import|from|#|"""|\'\'\').*)', cleaned, re.DOTALL)
            if python_match:
                cleaned = python_match.group(1)
        
        return cleaned
    
    def _get_fallback_main_app(self) -> str:
        """Fallback main.py when generation fails"""
        return '''"""
FastAPI Backend Application
"""

import os
import logging
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

# Pydantic models
class HealthResponse(BaseModel):
    status: str
    message: str

class ItemCreate(BaseModel):
    name: str
    description: str = None

class ItemResponse(BaseModel):
    id: int
    name: str
    description: str = None

# Lifespan events
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting up...")
    yield
    logger.info("Application shutting down...")

# FastAPI app
app = FastAPI(
    title="FastAPI Backend",
    version="1.0.0",
    description="Production-ready FastAPI backend",
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(status="ok", message="Service is running")

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "FastAPI Backend is running"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("DEBUG", "false").lower() == "true"
    )
'''
    
    def _get_fallback_models(self) -> str:
        """Fallback models when generation fails"""
        return '''"""
Database Models
"""

from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Item(Base):
    __tablename__ = "items"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Item(id={self.id}, name='{self.name}')>"
'''
    
    def _get_fallback_router(self) -> str:
        """Fallback router when generation fails"""
        return '''"""
API Router
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List
from pydantic import BaseModel

router = APIRouter()

class ItemCreate(BaseModel):
    name: str
    description: str = None

class ItemResponse(BaseModel):
    id: int
    name: str
    description: str = None

@router.get("/items", response_model=List[ItemResponse])
async def list_items():
    """List all items"""
    return []

@router.post("/items", response_model=ItemResponse)
async def create_item(item: ItemCreate):
    """Create a new item"""
    return ItemResponse(id=1, name=item.name, description=item.description)

@router.get("/items/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int):
    """Get item by ID"""
    return ItemResponse(id=item_id, name="Sample Item", description="Sample Description")
'''


class ProductionFileGenerator:
    """Generates production-ready configuration files"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_requirements(self, dependencies: List[str]) -> str:
        """Generate production requirements.txt"""
        
        # Base production requirements
        base_requirements = [
            "fastapi>=0.104.1",
            "uvicorn[standard]>=0.24.0",
            "pydantic>=2.5.0",
            "python-dotenv>=1.0.0"
        ]
        
        # Add dependencies from architecture
        additional_deps = {
            "sqlalchemy": "sqlalchemy>=2.0.23",
            "database": "sqlalchemy>=2.0.23",
            "auth": "python-jose[cryptography]>=3.3.0",
            "authentication": "python-jose[cryptography]>=3.3.0",
            "redis": "redis>=5.0.1",
            "celery": "celery>=5.3.4",
            "postgres": "psycopg2-binary>=2.9.9",
            "postgresql": "psycopg2-binary>=2.9.9",
            "test": "pytest>=7.4.0",
            "testing": "pytest>=7.4.0"
        }
        
        # Add relevant dependencies
        all_deps = set(base_requirements)
        for dep in dependencies:
            dep_lower = dep.lower()
            for key, req in additional_deps.items():
                if key in dep_lower:
                    all_deps.add(req)
        
        return '\n'.join(sorted(all_deps))
    
    def generate_dockerfile(self) -> str:
        """Generate production Dockerfile"""
        return '''FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \\
    && pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \\
    && chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
'''
    
    def generate_docker_compose(self, project_name: str, has_database: bool = True, has_redis: bool = False) -> str:
        """Generate docker-compose.yml"""
        
        db_name = project_name.lower().replace(' ', '_').replace('-', '_')
        
        compose = f'''version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL={"postgresql://postgres:password@db:5432/" + db_name if has_database else "sqlite:///./app.db"}
      - REDIS_URL={"redis://redis:6379/0" if has_redis else ""}
    depends_on:
      {"- db" if has_database else ""}
      {"- redis" if has_redis else ""}
    volumes:
      - .:/app
    restart: unless-stopped
'''
        
        if has_database:
            compose += f'''
  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB={db_name}
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped
'''
        
        if has_redis:
            compose += '''
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped
'''
        
        if has_database or has_redis:
            compose += '''
volumes:'''
            if has_database:
                compose += '''
  postgres_data:'''
            if has_redis:
                compose += '''
  redis_data:'''
        
        return compose
    
    def generate_env_file(self, project_name: str, env_vars: List[str]) -> str:
        """Generate .env file"""
        
        env_content = f'''# Environment Configuration for {project_name}

# Application
APP_NAME={project_name}
APP_VERSION=1.0.0
DEBUG=False
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./app.db
# For production: DATABASE_URL=postgresql://user:password@localhost/{project_name.lower().replace(' ', '_')}

# Security
SECRET_KEY=change-me-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8080

# Server
HOST=0.0.0.0
PORT=8000
'''
        
        # Add custom environment variables
        if env_vars:
            env_content += "\n# Custom Variables\n"
            for var in env_vars:
                if var not in env_content:
                    env_content += f"{var}=your_value_here\n"
        
        return env_content
    
    def generate_basic_test(self, project_name: str) -> str:
        """Generate basic test file"""
        
        return f'''"""
Basic tests for {project_name}
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"

def test_root_endpoint():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data

def test_app_startup():
    """Test that app starts without errors"""
    assert app is not None
    assert app.title is not None

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
'''
