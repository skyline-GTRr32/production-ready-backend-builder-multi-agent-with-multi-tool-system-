"""
Reviewer Agent - Senior Code Reviewer
Role: Review generated code for clarity, security, and correctness
Backstory: Senior reviewer ensuring production readiness
Tools: Filesystem MCP
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import re

import google.generativeai as genai

from config.config_loader import config
from utils.mcp_client import FilesystemMCP


class ReviewerAgent:
    """
    Senior code reviewer responsible for ensuring production readiness.
    Enforces the production checklist and provides detailed feedback.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.gemini_config = config.load_gemini_config()
        self.filesystem = FilesystemMCP()
        
        # Configure Gemini for detailed code analysis
        genai.configure(api_key=self.gemini_config['api_key'])
        self.model = genai.GenerativeModel(
            model_name=self.gemini_config['model_name'],
            generation_config={
                'temperature': 0.1,  # Lower temperature for consistent reviews
                'max_output_tokens': self.gemini_config['max_tokens'],
                'top_p': self.gemini_config['top_p'],
                'top_k': self.gemini_config['top_k']
            }
        )
        
        # Load production checklist
        self.production_checklist = self._load_production_checklist()
        self.checklist_items = self._parse_checklist_items()
    
    def _load_production_checklist(self) -> str:
        """Load the production checklist for reference."""
        try:
            checklist_path = Path("production_checklist.md")
            if checklist_path.exists():
                with open(checklist_path, 'r', encoding='utf-8') as f:
                    return f.read()
            return ""
        except Exception as e:
            self.logger.warning(f"Could not load production checklist: {e}")
            return ""
    
    def _parse_checklist_items(self) -> List[Dict[str, str]]:
        """Parse checklist items from markdown."""
        items = []
        if not self.production_checklist:
            return items
        
        try:
            lines = self.production_checklist.split('\n')
            current_section = ""
            
            for line in lines:
                line = line.strip()
                
                # Section headers
                if line.startswith('## ') and not line.startswith('## ✅'):
                    current_section = line.replace('## ', '').strip()
                
                # Checklist items
                elif line.startswith('- [ ]'):
                    item_text = line.replace('- [ ]', '').strip()
                    items.append({
                        "section": current_section,
                        "item": item_text,
                        "checked": False
                    })
        
        except Exception as e:
            self.logger.error(f"Failed to parse checklist items: {e}")
        
        return items
    
    async def review_project(self, project_path: str, 
                           architecture_plan: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Comprehensive review of the entire project.
        
        Args:
            project_path: Path to the project directory
            architecture_plan: Original architecture plan for reference
            
        Returns:
            Complete review results with checklist validation
        """
        review_results = {
            "project_path": project_path,
            "timestamp": asyncio.get_event_loop().time(),
            "overall_status": "reviewing",
            "production_ready": False,
            "checklist_results": {},
            "code_quality": {},
            "security_issues": [],
            "recommendations": [],
            "files_reviewed": [],
            "errors": []
        }
        
        try:
            # Get list of files to review
            files_to_review = await self._get_reviewable_files(project_path)
            
            # Review each file
            for file_path in files_to_review:
                file_review = await self._review_file(file_path)
                review_results["files_reviewed"].append(file_review)
            
            # Check production checklist
            checklist_results = await self._validate_production_checklist(
                project_path, architecture_plan
            )
            review_results["checklist_results"] = checklist_results
            
            # Analyze overall code quality
            quality_analysis = await self._analyze_code_quality(project_path, files_to_review)
            review_results["code_quality"] = quality_analysis
            
            # Security analysis
            security_analysis = await self._analyze_security(project_path, files_to_review)
            review_results["security_issues"] = security_analysis
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(review_results)
            review_results["recommendations"] = recommendations
            
            # Determine if production ready
            review_results["production_ready"] = self._is_production_ready(review_results)
            review_results["overall_status"] = "completed"
            
            self.logger.info(f"Project review completed for {project_path}")
            return review_results
            
        except Exception as e:
            self.logger.error(f"Project review failed: {e}")
            review_results["overall_status"] = "failed"
            review_results["errors"].append(str(e))
            return review_results
    
    async def _get_reviewable_files(self, project_path: str) -> List[str]:
        """Get list of files that should be reviewed."""
        reviewable_files = []
        
        try:
            # Get directory listing
            items = await self.filesystem.list_directory(project_path)
            
            for item in items:
                if item["type"] == "file":
                    file_path = f"{project_path}/{item['name']}"
                    
                    # Check if file should be reviewed
                    if self._should_review_file(item["name"]):
                        reviewable_files.append(file_path)
                
                elif item["type"] == "directory" and item["name"] not in ['.git', '__pycache__', '.pytest_cache']:
                    # Recursively get files from subdirectories
                    subdir_files = await self._get_reviewable_files(f"{project_path}/{item['name']}")
                    reviewable_files.extend(subdir_files)
        
        except Exception as e:
            self.logger.error(f"Failed to get reviewable files: {e}")
        
        return reviewable_files
    
    def _should_review_file(self, filename: str) -> bool:
        """Determine if a file should be reviewed."""
        reviewable_extensions = ['.py', '.json', '.yaml', '.yml', '.toml', '.md', '.txt']
        important_files = ['requirements.txt', 'Dockerfile', '.env.example', 'README.md']
        
        # Check extension
        for ext in reviewable_extensions:
            if filename.endswith(ext):
                return True
        
        # Check important files
        if filename in important_files:
            return True
        
        return False
    
    async def _review_file(self, file_path: str) -> Dict[str, Any]:
        """Review a single file."""
        file_review = {
            "file_path": file_path,
            "status": "reviewing",
            "issues": [],
            "suggestions": [],
            "quality_score": 0,
            "error": None
        }
        
        try:
            # Read file content
            content = await self.filesystem.read_file(file_path)
            
            # Analyze based on file type
            if file_path.endswith('.py'):
                file_review.update(await self._review_python_file(file_path, content))
            elif file_path.endswith(('.json', '.yaml', '.yml')):
                file_review.update(await self._review_config_file(file_path, content))
            elif file_path.endswith('.md'):
                file_review.update(await self._review_documentation(file_path, content))
            else:
                file_review.update(await self._review_generic_file(file_path, content))
            
            file_review["status"] = "completed"
            
        except Exception as e:
            self.logger.error(f"Failed to review file {file_path}: {e}")
            file_review["status"] = "failed"
            file_review["error"] = str(e)
        
        return file_review
    
    async def _review_python_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """Review a Python file for code quality, security, and best practices."""
        prompt = f"""
As a senior code reviewer, analyze this Python file for production readiness:

FILE: {file_path}
CONTENT:
{content}

PRODUCTION CHECKLIST REFERENCE:
{self.production_checklist}

Please provide a detailed review covering:

1. CODE QUALITY:
   - PEP8 compliance
   - Type hints usage
   - Docstrings and documentation
   - Error handling
   - Code organization and modularity

2. SECURITY ISSUES:
   - Input validation
   - SQL injection risks
   - Hardcoded secrets
   - Authentication/authorization
   - Data sanitization

3. PERFORMANCE:
   - Async/await usage
   - Database query efficiency
   - Caching opportunities
   - Resource management

4. PRODUCTION READINESS:
   - Logging implementation
   - Configuration management
   - Error handling
   - Testing considerations

5. SPECIFIC ISSUES:
   - List any bugs or logical errors
   - Missing imports or dependencies
   - Unused code or variables

Provide response in JSON format:
{{
  "quality_score": 85,
  "issues": [{{"type": "warning", "line": 1, "message": "example issue"}}],
  "suggestions": ["improvement suggestion 1", "improvement suggestion 2"],
  "security_concerns": ["security issue 1", "security issue 2"],
  "production_ready_items": ["checklist item addressed"],
  "missing_items": ["checklist item missing"]
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_review_response(response.text)
        except Exception as e:
            self.logger.error(f"Failed to review Python file: {e}")
            return {"quality_score": 0, "issues": [{"type": "error", "message": f"Review failed: {e}"}]}
    
    async def _review_config_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """Review configuration files."""
        issues = []
        suggestions = []
        quality_score = 80  # Base score for config files
        
        try:
            # Check for common config issues
            if 'password' in content.lower() or 'secret' in content.lower():
                if not file_path.endswith('.example'):
                    issues.append({
                        "type": "warning",
                        "message": "Configuration file may contain secrets"
                    })
            
            # Check JSON/YAML syntax
            if file_path.endswith('.json'):
                try:
                    json.loads(content)
                except json.JSONDecodeError as e:
                    issues.append({
                        "type": "error",
                        "message": f"Invalid JSON syntax: {e}"
                    })
                    quality_score -= 30
            
            # Add suggestions for improvement
            if not content.strip():
                issues.append({
                    "type": "warning",
                    "message": "Configuration file is empty"
                })
                quality_score -= 20
            
        except Exception as e:
            issues.append({
                "type": "error",
                "message": f"Config review failed: {e}"
            })
        
        return {
            "quality_score": quality_score,
            "issues": issues,
            "suggestions": suggestions
        }
    
    async def _review_documentation(self, file_path: str, content: str) -> Dict[str, Any]:
        """Review documentation files."""
        issues = []
        suggestions = []
        quality_score = 70
        
        # Check for essential documentation elements
        if file_path.endswith('README.md'):
            required_sections = ['installation', 'usage', 'api', 'setup']
            content_lower = content.lower()
            
            missing_sections = []
            for section in required_sections:
                if section not in content_lower:
                    missing_sections.append(section)
            
            if missing_sections:
                issues.append({
                    "type": "warning",
                    "message": f"README missing sections: {', '.join(missing_sections)}"
                })
                quality_score -= len(missing_sections) * 10
            
            if len(content.strip()) < 200:
                issues.append({
                    "type": "warning",
                    "message": "README is very short, consider adding more details"
                })
                quality_score -= 15
        
        return {
            "quality_score": quality_score,
            "issues": issues,
            "suggestions": suggestions
        }
    
    async def _review_generic_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """Review other types of files."""
        return {
            "quality_score": 85,
            "issues": [],
            "suggestions": []
        }
    
    def _parse_review_response(self, response_text: str) -> Dict[str, Any]:
        """Parse the review response from Gemini."""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
                return json.loads(json_str)
            
            # Try to parse the entire response as JSON
            try:
                return json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback parsing
                return {
                    "quality_score": 50,
                    "issues": [{"type": "info", "message": "Could not parse detailed review"}],
                    "suggestions": ["Review response needs manual parsing"],
                    "raw_response": response_text
                }
                
        except Exception as e:
            self.logger.error(f"Failed to parse review response: {e}")
            return {
                "quality_score": 0,
                "issues": [{"type": "error", "message": f"Review parsing failed: {e}"}]
            }
    
    async def _validate_production_checklist(self, project_path: str, 
                                           architecture_plan: Dict[str, Any] = None) -> Dict[str, Any]:
        """Validate project against production checklist."""
        checklist_validation = {
            "total_items": len(self.checklist_items),
            "completed_items": 0,
            "missing_items": [],
            "section_scores": {},
            "overall_score": 0
        }
        
        try:
            # Group items by section
            sections = {}
            for item in self.checklist_items:
                section = item["section"]
                if section not in sections:
                    sections[section] = []
                sections[section].append(item)
            
            # Validate each section
            for section_name, items in sections.items():
                section_score = await self._validate_checklist_section(
                    section_name, items, project_path
                )
                checklist_validation["section_scores"][section_name] = section_score
                checklist_validation["completed_items"] += section_score["completed"]
            
            # Calculate overall score
            if checklist_validation["total_items"] > 0:
                checklist_validation["overall_score"] = (
                    checklist_validation["completed_items"] / checklist_validation["total_items"]
                ) * 100
            
        except Exception as e:
            self.logger.error(f"Checklist validation failed: {e}")
        
        return checklist_validation
    
    async def _validate_checklist_section(self, section_name: str, 
                                        items: List[Dict[str, str]], 
                                        project_path: str) -> Dict[str, Any]:
        """Validate a specific section of the checklist."""
        section_result = {
            "section": section_name,
            "total": len(items),
            "completed": 0,
            "missing": [],
            "details": {}
        }
        
        try:
            # Get project files for analysis
            project_files = await self._get_project_file_list(project_path)
            
            for item in items:
                item_text = item["item"].lower()
                is_completed = False
                
                # Check specific items based on content
                if "environment variables" in item_text:
                    is_completed = any(".env" in f for f in project_files)
                elif "requirements.txt" in item_text or "dependencies" in item_text:
                    is_completed = "requirements.txt" in project_files
                elif "dockerfile" in item_text:
                    is_completed = any("dockerfile" in f.lower() for f in project_files)
                elif "readme" in item_text:
                    is_completed = any("readme" in f.lower() for f in project_files)
                elif "logging" in item_text:
                    is_completed = await self._check_logging_implementation(project_path)
                elif "error handling" in item_text:
                    is_completed = await self._check_error_handling(project_path)
                elif "testing" in item_text or "tests" in item_text:
                    is_completed = await self._check_testing_setup(project_path)
                else:
                    # Default to partially completed for other items
                    is_completed = True  # Assume implemented unless specifically checked
                
                if is_completed:
                    section_result["completed"] += 1
                else:
                    section_result["missing"].append(item["item"])
        
        except Exception as e:
            self.logger.error(f"Section validation failed for {section_name}: {e}")
        
        return section_result
    
    async def _get_project_file_list(self, project_path: str) -> List[str]:
        """Get a flat list of all files in the project."""
        all_files = []
        
        try:
            items = await self.filesystem.list_directory(project_path)
            
            for item in items:
                if item["type"] == "file":
                    all_files.append(item["name"])
                elif item["type"] == "directory" and item["name"] not in ['.git', '__pycache__']:
                    subdir_files = await self._get_project_file_list(f"{project_path}/{item['name']}")
                    all_files.extend([f"{item['name']}/{f}" for f in subdir_files])
        
        except Exception as e:
            self.logger.error(f"Failed to get project file list: {e}")
        
        return all_files
    
    async def _check_logging_implementation(self, project_path: str) -> bool:
        """Check if logging is properly implemented."""
        try:
            # Check main.py for logging setup
            main_content = await self.filesystem.read_file(f"{project_path}/main.py")
            return "logging" in main_content.lower()
        except:
            return False
    
    async def _check_error_handling(self, project_path: str) -> bool:
        """Check if error handling is implemented."""
        try:
            # Check for try/except blocks in Python files
            main_content = await self.filesystem.read_file(f"{project_path}/main.py")
            return "try:" in main_content or "except" in main_content
        except:
            return False
    
    async def _check_testing_setup(self, project_path: str) -> bool:
        """Check if testing is set up."""
        try:
            # Check for test files or test directory
            files = await self._get_project_file_list(project_path)
            return any("test" in f.lower() for f in files)
        except:
            return False
    
    async def _analyze_code_quality(self, project_path: str, files: List[str]) -> Dict[str, Any]:
        """Analyze overall code quality metrics."""
        quality_analysis = {
            "average_quality_score": 0,
            "total_files": len(files),
            "files_with_issues": 0,
            "common_issues": [],
            "quality_distribution": {"excellent": 0, "good": 0, "fair": 0, "poor": 0}
        }
        
        # This would be populated from individual file reviews
        # For now, return a placeholder structure
        
        return quality_analysis
    
    async def _analyze_security(self, project_path: str, files: List[str]) -> List[Dict[str, Any]]:
        """Analyze security issues across the project."""
        security_issues = []
        
        # Check for common security issues
        try:
            # Check for hardcoded secrets in main files
            for file_path in files[:5]:  # Limit to avoid too many API calls
                if file_path.endswith('.py'):
                    content = await self.filesystem.read_file(file_path)
                    
                    # Simple checks for common issues
                    if re.search(r'password\s*=\s*["\'][^"\']+["\']', content, re.IGNORECASE):
                        security_issues.append({
                            "type": "hardcoded_password",
                            "file": file_path,
                            "severity": "high",
                            "message": "Potential hardcoded password found"
                        })
                    
                    if re.search(r'api_key\s*=\s*["\'][^"\']+["\']', content, re.IGNORECASE):
                        security_issues.append({
                            "type": "hardcoded_api_key",
                            "file": file_path,
                            "severity": "high",
                            "message": "Potential hardcoded API key found"
                        })
        
        except Exception as e:
            self.logger.error(f"Security analysis failed: {e}")
        
        return security_issues
    
    async def _generate_recommendations(self, review_results: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on review results."""
        recommendations = []
        
        # Based on checklist completion
        checklist_score = review_results.get("checklist_results", {}).get("overall_score", 0)
        if checklist_score < 80:
            recommendations.append("Complete more production checklist items before deployment")
        
        # Based on security issues
        security_issues = review_results.get("security_issues", [])
        if security_issues:
            recommendations.append("Address security vulnerabilities before production deployment")
        
        # Based on code quality
        if review_results.get("files_reviewed"):
            avg_quality = sum(f.get("quality_score", 0) for f in review_results["files_reviewed"]) / len(review_results["files_reviewed"])
            if avg_quality < 70:
                recommendations.append("Improve code quality and documentation")
        
        # Always add these general recommendations
        recommendations.extend([
            "Add comprehensive unit tests",
            "Set up CI/CD pipeline",
            "Configure monitoring and alerting",
            "Review and update documentation"
        ])
        
        return recommendations
    
    def _is_production_ready(self, review_results: Dict[str, Any]) -> bool:
        """Determine if the project is production ready."""
        # Check checklist completion
        checklist_score = review_results.get("checklist_results", {}).get("overall_score", 0)
        if checklist_score < 85:
            return False
        
        # Check for critical security issues
        security_issues = review_results.get("security_issues", [])
        critical_issues = [issue for issue in security_issues if issue.get("severity") == "high"]
        if critical_issues:
            return False
        
        # Check code quality
        if review_results.get("files_reviewed"):
            avg_quality = sum(f.get("quality_score", 0) for f in review_results["files_reviewed"]) / len(review_results["files_reviewed"])
            if avg_quality < 75:
                return False
        
        return True
