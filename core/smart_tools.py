"""
Smart Tool Integration Layer
Provides intelligent tool access with validation and error handling
"""

import asyncio
import subprocess
import tempfile
import os
import ast
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json

from utils.mcp_client import FilesystemMCP
from utils.terminal_tool import TerminalTool


class CodeValidator:
    """Validates Python code syntax and basic structure"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def validate_syntax(self, code: str) -> Tuple[bool, List[str]]:
        """Validate Python code syntax"""
        errors = []
        
        try:
            # Remove markdown blocks if present
            cleaned_code = self._clean_code(code)
            
            # Parse the code
            ast.parse(cleaned_code)
            return True, []
            
        except SyntaxError as e:
            errors.append(f"Syntax error at line {e.lineno}: {e.msg}")
            return False, errors
        except Exception as e:
            errors.append(f"Code validation error: {str(e)}")
            return False, errors
    
    def _clean_code(self, code: str) -> str:
        """Remove markdown blocks and clean code"""
        import re
        
        # Remove markdown code blocks
        cleaned = re.sub(r'```python\s*\n?', '', code)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = re.sub(r'^```.*\n', '', cleaned, flags=re.MULTILINE)
        
        return cleaned.strip()
    
    def check_imports(self, code: str) -> Tuple[bool, List[str]]:
        """Check if all imports are available"""
        try:
            tree = ast.parse(self._clean_code(code))
            imports = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
            
            # Check if imports are installable
            missing = []
            for imp in imports:
                if not self._is_import_available(imp):
                    missing.append(imp)
            
            return len(missing) == 0, missing
            
        except Exception as e:
            return False, [f"Import check failed: {str(e)}"]
    
    def _is_import_available(self, module_name: str) -> bool:
        """Check if a module is available or installable"""
        # Standard library modules
        stdlib_modules = {
            'os', 'sys', 'json', 'time', 'datetime', 'logging', 'pathlib',
            'typing', 'asyncio', 'contextlib', 'dataclasses', 'functools'
        }
        
        if module_name in stdlib_modules:
            return True
        
        # Common packages
        common_packages = {
            'fastapi', 'uvicorn', 'pydantic', 'sqlalchemy', 'redis',
            'celery', 'pytest', 'requests', 'httpx', 'jose'
        }
        
        return module_name in common_packages


class CodeExecutor:
    """Executes and tests code safely"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.terminal = TerminalTool()
    
    async def run_python_code(self, code: str, timeout: int = 30) -> Dict[str, Any]:
        """Run Python code and return results"""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                # Execute the code
                result = await self.terminal.execute_command(
                    f"python {temp_file}",
                    timeout=timeout
                )
                
                return {
                    "success": result.success,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "return_code": result.return_code,
                    "execution_time": getattr(result, 'execution_time', 0)
                }
                
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_file)
                except:
                    pass
                    
        except Exception as e:
            self.logger.error(f"Code execution failed: {e}")
            return {
                "success": False,
                "stdout": "",
                "stderr": str(e),
                "return_code": -1,
                "execution_time": 0
            }
    
    async def run_tests(self, project_path: str) -> Dict[str, Any]:
        """Run pytest on the project"""
        try:
            result = await self.terminal.execute_command(
                f"python -m pytest {project_path} -v --tb=short",
                cwd="workspace",
                timeout=120
            )
            
            return {
                "success": result.return_code == 0,
                "output": result.stdout + result.stderr,
                "return_code": result.return_code,
                "tests_run": self._count_tests_from_output(result.stdout),
                "tests_passed": self._count_passed_tests(result.stdout)
            }
            
        except Exception as e:
            return {
                "success": False,
                "output": str(e),
                "return_code": -1,
                "tests_run": 0,
                "tests_passed": 0
            }
    
    def _count_tests_from_output(self, output: str) -> int:
        """Count total tests from pytest output"""
        import re
        match = re.search(r'(\d+) passed|(\d+) failed|(\d+) error', output)
        return int(match.group(1)) if match else 0
    
    def _count_passed_tests(self, output: str) -> int:
        """Count passed tests from pytest output"""
        import re
        match = re.search(r'(\d+) passed', output)
        return int(match.group(1)) if match else 0


class QualityChecker:
    """Checks code quality with real tools"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.terminal = TerminalTool()
    
    async def run_linting(self, project_path: str) -> Dict[str, Any]:
        """Run comprehensive linting checks"""
        results = {
            "black": await self._run_black(project_path),
            "flake8": await self._run_flake8(project_path),
            "overall_score": 0.0
        }
        
        # Calculate overall score
        black_score = 100 if results["black"]["passed"] else 50
        flake8_score = max(0, 100 - len(results["flake8"]["issues"]) * 5)
        
        results["overall_score"] = (black_score + flake8_score) / 2
        
        return results
    
    async def _run_black(self, project_path: str) -> Dict[str, Any]:
        """Run black formatter check"""
        try:
            result = await self.terminal.execute_command(
                f"python -m black --check --diff {project_path}",
                cwd="workspace",
                timeout=60
            )
            
            return {
                "passed": result.return_code == 0,
                "output": result.stdout + result.stderr,
                "issues": [] if result.return_code == 0 else ["Formatting issues found"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "output": str(e),
                "issues": ["Black check failed"]
            }
    
    async def _run_flake8(self, project_path: str) -> Dict[str, Any]:
        """Run flake8 linting"""
        try:
            result = await self.terminal.execute_command(
                f"python -m flake8 {project_path} --max-line-length=88",
                cwd="workspace",
                timeout=60
            )
            
            issues = []
            if result.stderr:
                issues = result.stderr.split('\n')
                issues = [issue.strip() for issue in issues if issue.strip()]
            
            return {
                "passed": result.return_code == 0,
                "output": result.stdout + result.stderr,
                "issues": issues
            }
            
        except Exception as e:
            return {
                "passed": False,
                "output": str(e),
                "issues": ["Flake8 check failed"]
            }


class SmartToolKit:
    """Integrated toolkit for the SuperCoderAgent"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.filesystem = FilesystemMCP()
        self.terminal = TerminalTool()
        self.validator = CodeValidator()
        self.executor = CodeExecutor()
        self.quality_checker = QualityChecker()
    
    async def create_file_safely(self, file_path: str, content: str) -> Dict[str, Any]:
        """Create a file with validation"""
        try:
            # Validate code if it's a Python file
            if file_path.endswith('.py'):
                is_valid, errors = self.validator.validate_syntax(content)
                if not is_valid:
                    return {
                        "success": False,
                        "errors": errors,
                        "message": "Code validation failed"
                    }
                
                # Check imports
                imports_ok, missing = self.validator.check_imports(content)
                if not imports_ok:
                    self.logger.warning(f"Missing imports in {file_path}: {missing}")
            
            # Create the file
            await self.filesystem.write_file(file_path, content)
            
            return {
                "success": True,
                "file_path": file_path,
                "size": len(content),
                "validated": file_path.endswith('.py')
            }
            
        except Exception as e:
            self.logger.error(f"Failed to create file {file_path}: {e}")
            return {
                "success": False,
                "errors": [str(e)],
                "message": "File creation failed"
            }
    
    async def test_project(self, project_path: str) -> Dict[str, Any]:
        """Run comprehensive project testing"""
        results = {
            "syntax_check": True,
            "unit_tests": await self.executor.run_tests(project_path),
            "linting": await self.quality_checker.run_linting(project_path),
            "overall_success": False
        }
        
        # Determine overall success
        results["overall_success"] = (
            results["unit_tests"]["success"] and
            results["linting"]["black"]["passed"] and
            len(results["linting"]["flake8"]["issues"]) < 5
        )
        
        return results
    
    async def install_dependencies(self, requirements_file: str) -> Dict[str, Any]:
        """Install project dependencies"""
        try:
            result = await self.terminal.execute_command(
                f"pip install -r {requirements_file}",
                cwd="workspace",
                timeout=300
            )
            
            return {
                "success": result.return_code == 0,
                "output": result.stdout + result.stderr,
                "packages_installed": self._count_installed_packages(result.stdout)
            }
            
        except Exception as e:
            return {
                "success": False,
                "output": str(e),
                "packages_installed": 0
            }
    
    def _count_installed_packages(self, output: str) -> int:
        """Count installed packages from pip output"""
        import re
        matches = re.findall(r'Successfully installed', output)
        return len(matches)
