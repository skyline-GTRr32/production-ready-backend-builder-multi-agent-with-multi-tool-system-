"""
Production Enhancement Utilities
Automatically makes generated code production-ready
"""

import re
import json
from typing import Dict, Any, List
from pathlib import Path


class ProductionEnhancer:
    """Enhances generated code to be production-ready automatically."""
    
    def __init__(self):
        self.production_requirements = [
            "fastapi>=0.104.1",
            "uvicorn[standard]>=0.24.0", 
            "pydantic>=2.5.0",
            "sqlalchemy>=2.0.23",
            "python-jose[cryptography]>=3.3.0",
            "python-multipart>=0.0.6",
            "passlib[bcrypt]>=1.7.4",
            "alembic>=1.13.0",
            "psycopg2-binary>=2.9.9",
            "redis>=5.0.1",
            "celery>=5.3.4",
            "python-dotenv>=1.0.0",
            "pytest>=7.4.0",
            "httpx>=0.25.0"
        ]
    
    def clean_generated_code(self, raw_code: str) -> str:
        """Clean generated code by removing markdown blocks and formatting issues."""
        # Remove markdown code blocks
        cleaned = re.sub(r'```python\s*\n?', '', raw_code)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = re.sub(r'^```.*\n', '', cleaned, flags=re.MULTILINE)
        
        # Remove extra whitespace and normalize
        cleaned = cleaned.strip()
        
        # Ensure proper Python structure
        if not cleaned.startswith(('import', 'from', '#', '"""', "'''")):
            python_match = re.search(r'((?:import|from|#|"""|\'\'\').*)', cleaned, re.DOTALL)
            if python_match:
                cleaned = python_match.group(1)
        
        return cleaned
    
    def generate_production_requirements(self, base_deps: List[str] = None) -> str:
        """Generate production-ready requirements.txt"""
        if base_deps:
            # Merge with production requirements
            all_deps = set(self.production_requirements)
            for dep in base_deps:
                # Add base deps if not already covered
                dep_name = dep.split('>=')[0].split('==')[0]
                if not any(req.startswith(dep_name) for req in all_deps):
                    all_deps.add(dep)
            return '\n'.join(sorted(all_deps))
        return '\n'.join(self.production_requirements)
    
    def generate_production_env(self, project_name: str) -> str:
        """Generate production-ready .env file"""
        return f"""# Environment Configuration
# Production-ready {project_name}

# Database
DATABASE_URL=sqlite:///./app.db
# For production use PostgreSQL:
# DATABASE_URL=postgresql://user:password@localhost/{project_name.lower().replace(' ', '_')}

# API Keys
OPENAI_API_KEY=your_openai_key_here
GEMINI_API_KEY=your_gemini_key_here

# Security
SECRET_KEY={project_name.lower().replace(' ', '-')}-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application
APP_NAME={project_name}
APP_VERSION=1.0.0
DEBUG=False
LOG_LEVEL=INFO
ALLOWED_HOSTS=localhost,127.0.0.1

# Redis (for caching and Celery)
REDIS_URL=redis://localhost:6379/0

# Celery (for async tasks)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Content Generation Settings
MAX_CONTENT_LENGTH=5000
DAILY_QUOTA_LIMIT=100
RATE_LIMIT_PER_MINUTE=10

# External Services
CORS_ORIGINS=http://localhost:3000,http://localhost:8080"""
    
    def generate_dockerfile(self) -> str:
        """Generate production-ready Dockerfile"""
        return """FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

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
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]"""
    
    def generate_docker_compose(self, project_name: str) -> str:
        """Generate production-ready docker-compose.yml"""
        db_name = project_name.lower().replace(' ', '_')
        return f"""version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/{db_name}
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    volumes:
      - .:/app
    restart: unless-stopped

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

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

  celery:
    build: .
    command: celery -A main.celery worker --loglevel=info
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/{db_name}
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/0
      - CELERY_RESULT_BACKEND=redis://redis:6379/0
    depends_on:
      - db
      - redis
    volumes:
      - .:/app
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:"""
    
    def generate_basic_tests(self, project_name: str) -> str:
        """Generate basic test suite"""
        return f'''"""
Test suite for {project_name}
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app, get_db, Base

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={{"check_same_thread": False}})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create test tables
Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

def test_health_check():
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data

def test_login():
    """Test authentication"""
    response = client.post(
        "/token",
        data={{"username": "admin", "password": "secret"}}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    return data["access_token"]

def test_unauthorized_access():
    """Test unauthorized access"""
    response = client.get("/items")
    assert response.status_code == 401

if __name__ == "__main__":
    print("🧪 Running {project_name} Tests")
    print("=" * 50)
    
    try:
        test_health_check()
        print("✅ Health check test passed")
        
        test_login()
        print("✅ Authentication test passed")
        
        test_unauthorized_access()
        print("✅ Authorization test passed")
        
        print("\\n🎉 All tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {{e}}")
        exit(1)'''


# Global instance
production_enhancer = ProductionEnhancer()
