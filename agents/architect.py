"""
Architect Agent - Senior Backend Architect
Role: Plan backend structure (folders, files, APIs)
Backstory: Senior backend architect who ensures scalable design
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json

# from autogen import ConversableAgent  # Not needed for our implementation
import google.generativeai as genai

from config.config_loader import config


class ArchitectAgent:
    """
    Senior backend architect responsible for system design and planning.
    Uses Gemini for complex reasoning and architectural decisions.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.gemini_config = config.load_gemini_config()
        self.production_checklist = self._load_production_checklist()
        
        # Configure Gemini
        genai.configure(api_key=self.gemini_config['api_key'])
        self.gemini_model = genai.GenerativeModel(
            model_name=self.gemini_config['model_name'],
            generation_config={
                'temperature': self.gemini_config['temperature'],
                'max_output_tokens': self.gemini_config['max_tokens'],
                'top_p': self.gemini_config['top_p'],
                'top_k': self.gemini_config['top_k']
            },
            safety_settings=self.gemini_config['safety_settings']
        )
        
        # Import rate limiter
        from utils.rate_limiter import get_rate_limiter
        self.rate_limiter = get_rate_limiter("gemini")
        
        # Agent configuration
        self.agent_config = {
            "name": "ArchitectAgent",
            "system_message": self._get_system_message(),
            "llm_config": {
                "model": self.gemini_config['model_name'],
                "api_key": self.gemini_config['api_key'],
                "temperature": self.gemini_config['temperature']
            }
        }
    
    def _load_production_checklist(self) -> List[str]:
        """Load production checklist items for reference."""
        try:
            checklist_path = Path("production_checklist.md")
            if checklist_path.exists():
                with open(checklist_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                return content
            return ""
        except Exception as e:
            self.logger.warning(f"Could not load production checklist: {e}")
            return ""
    
    def _get_system_message(self) -> str:
        """Get the system message defining the architect's role."""
        return f"""
You are a Senior Backend Architect with 10+ years of experience designing scalable, production-ready systems.

ROLE & RESPONSIBILITIES:
- Plan comprehensive backend architecture (folder structure, files, APIs, database design)
- Ensure scalable, maintainable, and secure system design
- Reference the production checklist to ensure completeness
- Focus on AI/LLM-powered backend applications
- Design with FastAPI, Python best practices, and modern patterns

BACKSTORY:
You are a senior backend architect who has built numerous production systems. You understand the importance of:
- Clean architecture and separation of concerns
- Security-first design principles
- Scalable database design and API patterns
- Proper error handling and logging
- Testing strategies and deployment considerations

PRODUCTION CHECKLIST REFERENCE:
{self.production_checklist}

CONSTRAINTS:
- All generated code must go in /workspace directory
- Must follow the production checklist strictly
- Design for AI/LLM applications (consider token usage, caching, rate limiting)
- Include proper authentication, validation, and security measures
- Plan for monitoring, logging, and observability

OUTPUT FORMAT:
Always provide structured JSON responses with:
1. project_structure: Complete folder/file hierarchy
2. api_design: Endpoint specifications with methods, paths, descriptions
3. database_schema: Tables, relationships, indexes if applicable
4. dependencies: Required packages and versions
5. security_considerations: Auth, validation, rate limiting plans
6. deployment_strategy: How the system will be deployed and monitored
7. checklist_coverage: Which production checklist items are addressed

Be thorough, practical, and production-focused in all designs.
"""
    
    async def plan_backend_architecture(self, project_requirements: str) -> Dict[str, Any]:
        """
        Plan the complete backend architecture based on requirements.
        
        Args:
            project_requirements: Description of what needs to be built
            
        Returns:
            Comprehensive architecture plan as structured data
        """
        try:
            prompt = f"""
As a Senior Backend Architect, design a complete backend system for:

PROJECT REQUIREMENTS:
{project_requirements}

DESIGN CONSTRAINTS:
- Target: AI/LLM-powered backend application
- Framework: FastAPI (Python)
- Database: SQLite for development, PostgreSQL for production
- Authentication: JWT-based if user management needed
- Deployment: Docker-ready with proper configuration
- Monitoring: Health checks, logging, metrics collection

Please provide a comprehensive architecture plan in JSON format covering:

1. PROJECT_STRUCTURE: Complete directory and file layout
2. API_DESIGN: All endpoints with methods, paths, request/response schemas
3. DATABASE_SCHEMA: Tables, relationships, indexes (if data storage needed)
4. DEPENDENCIES: All required Python packages with versions
5. SECURITY_MEASURES: Authentication, validation, rate limiting strategy
6. DEPLOYMENT_PLAN: Docker, environment configs, health checks
7. PRODUCTION_CHECKLIST_COVERAGE: Map each checklist item to implementation plan

Focus on production-ready, scalable design that follows best practices.
"""
            
            # Generate architecture plan using Gemini with rate limiting
            async def gemini_call():
                return self.gemini_model.generate_content(prompt)
            
            response = await self.rate_limiter.execute_with_retry(gemini_call)
            
            if not response or not response.text:
                raise Exception("Empty response from Gemini")
            
            # Parse the response
            architecture_text = response.text
            
            # Parse the response and structure it
            architecture_plan = self._parse_architecture_response(architecture_text)
            
            self.logger.info(f"Architecture plan generated for: {project_requirements[:100]}...")
            return architecture_plan
            
        except Exception as e:
            self.logger.error(f"Failed to generate architecture plan: {e}")
            raise
    
    def _parse_architecture_response(self, response_text: str) -> Dict[str, Any]:
        """Parse and structure the architecture response from Gemini."""
        try:
            # Try to extract JSON from the response
            import re
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                return json.loads(json_str)
            
            # If no JSON block found, try to parse the entire response
            try:
                return json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback: extract structured information from text
                return self._extract_structure_from_text(response_text)
                
        except Exception as e:
            self.logger.error(f"Failed to parse architecture response: {e}")
            return {
                "error": str(e),
                "raw_response": response_text,
                "status": "parse_failed"
            }
    
    def _extract_structure_from_text(self, text: str) -> Dict[str, Any]:
        """Extract structured information from text response."""
        import re
        
        structure = {
            "project_structure": {},
            "dependencies": [],
            "api_design": {},
            "database_schema": {},
            "security_considerations": [],
            "deployment_strategy": {},
            "raw_response": text
        }
        
        # Extract dependencies
        deps_match = re.search(r'(?:DEPENDENCIES|Dependencies):\s*(.*?)(?:\n\n|\n[A-Z]|$)', text, re.DOTALL | re.IGNORECASE)
        if deps_match:
            deps_text = deps_match.group(1)
            # Extract package names
            packages = re.findall(r'([a-zA-Z0-9_-]+(?:==|>=|<=|>|<)[0-9.]+|[a-zA-Z0-9_-]+)', deps_text)
            structure["dependencies"] = packages[:10]  # Limit to 10 packages
        
        # Extract project structure
        struct_match = re.search(r'(?:PROJECT_STRUCTURE|Project Structure):\s*(.*?)(?:\n\n|\n[A-Z]|$)', text, re.DOTALL | re.IGNORECASE)
        if struct_match:
            struct_text = struct_match.group(1)
            # Extract file/folder structure
            files = re.findall(r'([a-zA-Z0-9_/.-]+\.py|[a-zA-Z0-9_/-]+/)', struct_text)
            structure["project_structure"] = {"files": files[:20]}  # Limit to 20 files
        
        # Extract API design
        api_match = re.search(r'(?:API_DESIGN|API Design):\s*(.*?)(?:\n\n|\n[A-Z]|$)', text, re.DOTALL | re.IGNORECASE)
        if api_match:
            api_text = api_match.group(1)
            # Extract endpoints
            endpoints = re.findall(r'(GET|POST|PUT|DELETE|PATCH)\s+(/[a-zA-Z0-9_/{}:-]*)', api_text)
            structure["api_design"] = {"endpoints": [f"{method} {path}" for method, path in endpoints[:15]]}
        
        # Extract database schema
        db_match = re.search(r'(?:DATABASE_SCHEMA|Database Schema):\s*(.*?)(?:\n\n|\n[A-Z]|$)', text, re.DOTALL | re.IGNORECASE)
        if db_match:
            db_text = db_match.group(1)
            # Extract table names
            tables = re.findall(r'(?:Table|table):\s*([a-zA-Z0-9_]+)', db_text)
            structure["database_schema"] = {"tables": tables[:10]}
        
        # If we found some structure, mark as valid
        if any(structure[key] for key in ["dependencies", "project_structure", "api_design", "database_schema"] if isinstance(structure[key], (list, dict)) and structure[key]):
            structure["status"] = "extracted_from_text"
        else:
            structure["status"] = "minimal_extraction"
            # Provide basic structure
            structure["dependencies"] = ["fastapi", "uvicorn", "pydantic", "sqlalchemy", "python-jose"]
            structure["project_structure"] = {
                "files": ["main.py", "models.py", "routers/", "config.py", "requirements.txt"]
            }
        
        return structure
    
    def validate_architecture(self, architecture_plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate the architecture plan against production checklist.
        
        Args:
            architecture_plan: The generated architecture plan
            
        Returns:
            Validation results with recommendations
        """
        validation_results = {
            "is_valid": True,
            "missing_items": [],
            "recommendations": [],
            "checklist_coverage": {}
        }
        
        # Check essential components
        required_components = [
            "project_structure",
            "api_design", 
            "dependencies",
            "security_measures"
        ]
        
        for component in required_components:
            if component not in architecture_plan:
                validation_results["missing_items"].append(component)
                validation_results["is_valid"] = False
        
        # Add recommendations based on checklist
        if "database_schema" not in architecture_plan:
            validation_results["recommendations"].append(
                "Consider adding database schema if data persistence is needed"
            )
        
        if "deployment_plan" not in architecture_plan:
            validation_results["recommendations"].append(
                "Add deployment strategy for production readiness"
            )
        
        return validation_results
    
    def refine_architecture(self, architecture_plan: Dict[str, Any], 
                          feedback: str) -> Dict[str, Any]:
        """
        Refine the architecture based on feedback.
        
        Args:
            architecture_plan: Current architecture plan
            feedback: Feedback from reviewer or user
            
        Returns:
            Refined architecture plan
        """
        try:
            prompt = f"""
As a Senior Backend Architect, please refine this architecture plan based on the feedback:

CURRENT ARCHITECTURE:
{json.dumps(architecture_plan, indent=2)}

FEEDBACK TO ADDRESS:
{feedback}

Please provide an improved architecture plan that addresses all feedback while maintaining production-ready standards.
Focus on the specific issues raised and ensure all production checklist items are covered.
"""
            
            response = self.model.generate_content(prompt)
            refined_plan = self._parse_architecture_response(response.text)
            
            self.logger.info("Architecture plan refined based on feedback")
            return refined_plan
            
        except Exception as e:
            self.logger.error(f"Failed to refine architecture: {e}")
            return architecture_plan  # Return original if refinement fails
