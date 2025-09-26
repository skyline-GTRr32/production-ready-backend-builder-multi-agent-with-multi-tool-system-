"""
Ops Agent - DevOps Engineer
Role: Run commands (start server, run migrations, future docker builds)
Backstory: DevOps engineer responsible for execution
Tools: Terminal MCP
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
import time

from config.config_loader import config
from utils.terminal_tool import terminal_tool


class OpsAgent:
    """
    DevOps engineer responsible for executing commands, testing, and deployment.
    Uses Terminal MCP for safe command execution within workspace.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.terminal_tool = terminal_tool
        self.workspace_path = config.get_workspace_path()
        self.allowed_commands = config.get_allowed_commands()
        
    async def setup_project_environment(self, project_path: str) -> Dict[str, Any]:
        """
        Set up the project environment (install dependencies, etc.).
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            Setup results with status and logs
        """
        setup_results = {
            "project_path": project_path,
            "steps_completed": [],
            "status": "in_progress",
            "logs": [],
            "errors": []
        }
        
        try:
            # Change to project directory
            full_project_path = self.workspace_path / project_path
            
            # Check if requirements.txt exists
            requirements_file = full_project_path / "requirements.txt"
            if requirements_file.exists():
                self.logger.info("Checking for requirements.txt...")
                requirements_check = await self.terminal_tool.execute_command(
                    "ls requirements.txt", cwd=project_path
                )
                
                if requirements_check.success:
                    # Install dependencies
                    self.logger.info("Installing Python dependencies...")
                    install_result = await self.terminal_tool.execute_command(
                        "pip install -r requirements.txt", cwd=project_path
                    )
                    
                    setup_results["steps_completed"].append("dependency_installation")
                    setup_results["logs"].append({
                        "step": "install_dependencies",
                        "stdout": install_result.stdout,
                        "stderr": install_result.stderr,
                        "success": install_result.success
                    })
                    
                    if not install_result.success:
                        setup_results["errors"].append(f"Dependency installation failed: {install_result.stderr}")
            
            # Create .env file if .env.example exists
            env_check = await self.terminal_tool.execute_command(
                f"ls {project_path}/.env.example"
            )
            
            if env_check.success:
                # Copy .env.example to .env
                copy_env = await self.terminal_tool.execute_command(
                    f"cd {project_path} && cp .env.example .env"
                )
                
                if copy_env.success:
                    setup_results["steps_completed"].append("env_file_creation")
                    setup_results["logs"].append({
                        "step": "create_env_file",
                        "message": "Created .env file from template"
                    })
            
            setup_results["status"] = "completed" if not setup_results["errors"] else "completed_with_errors"
            self.logger.info(f"Project environment setup completed for {project_path}")
            
            return setup_results
            
        except Exception as e:
            self.logger.error(f"Project setup failed: {e}")
            setup_results["status"] = "failed"
            setup_results["errors"].append(str(e))
            return setup_results
    
    async def run_tests(self, project_path: str, test_path: str = "") -> Dict[str, Any]:
        """
        Run tests for the project.
        
        Args:
            project_path: Path to the project directory
            test_path: Specific test path (optional)
            
        Returns:
            Test results with status and output
        """
        test_results = {
            "project_path": project_path,
            "test_path": test_path,
            "status": "running",
            "output": "",
            "errors": [],
            "test_summary": {}
        }
        
        try:
            # Run pytest
            test_command = f"cd {project_path} && pytest -v"
            if test_path:
                test_command += f" {test_path}"
            
            self.logger.info(f"Running tests for {project_path}")
            result = await self.terminal_tool.execute_command(test_command)
            
            test_results["output"] = result.stdout + result.stderr
            test_results["success"] = result.success
            test_results["return_code"] = result.return_code
            
            if result.success:
                test_results["status"] = "passed"
                # Parse test output for summary
                test_results["test_summary"] = self._parse_pytest_output(result.stdout)
            else:
                test_results["status"] = "failed"
                test_results["errors"].append(result.stderr or "Test execution failed")
            
            return test_results
            
        except Exception as e:
            self.logger.error(f"Test execution failed: {e}")
            test_results["status"] = "error"
            test_results["errors"].append(str(e))
            return test_results
    
    def _parse_pytest_output(self, output: str) -> Dict[str, Any]:
        """Parse pytest output to extract test summary."""
        summary = {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "errors": 0
        }
        
        try:
            lines = output.split('\n')
            for line in lines:
                if "passed" in line and "failed" in line:
                    # Parse summary line like "5 passed, 2 failed in 1.23s"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part.isdigit():
                            count = int(part)
                            if i + 1 < len(parts):
                                status = parts[i + 1]
                                if "passed" in status:
                                    summary["passed"] = count
                                elif "failed" in status:
                                    summary["failed"] = count
                                elif "skipped" in status:
                                    summary["skipped"] = count
                                elif "error" in status:
                                    summary["errors"] = count
            
            summary["total_tests"] = summary["passed"] + summary["failed"] + summary["skipped"] + summary["errors"]
            
        except Exception as e:
            self.logger.warning(f"Failed to parse pytest output: {e}")
        
        return summary
    
    async def start_development_server(self, project_path: str, 
                                     app_module: str = "main:app",
                                     host: str = "127.0.0.1", 
                                     port: int = 8000) -> Dict[str, Any]:
        """
        Start the development server.
        
        Args:
            project_path: Path to the project directory
            app_module: FastAPI app module (e.g., "main:app")
            host: Host to bind to
            port: Port to bind to
            
        Returns:
            Server start results
        """
        server_results = {
            "project_path": project_path,
            "app_module": app_module,
            "host": host,
            "port": port,
            "status": "starting",
            "pid": None,
            "logs": []
        }
        
        try:
            # Start uvicorn server
            start_command = f"cd {project_path} && uvicorn {app_module} --host {host} --port {port} --reload"
            
            self.logger.info(f"Starting development server for {project_path}")
            result = await self.terminal_tool.execute_command(start_command)
            
            server_results["logs"].append({
                "timestamp": time.time(),
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.success
            })
            
            if result.success:
                server_results["status"] = "running"
                server_results["message"] = f"Server started at http://{host}:{port}"
            else:
                server_results["status"] = "failed"
                server_results["error"] = result.stderr or "Failed to start server"
            
            return server_results
            
        except Exception as e:
            self.logger.error(f"Failed to start server: {e}")
            server_results["status"] = "error"
            server_results["error"] = str(e)
            return server_results
    
    async def check_server_health(self, host: str = "127.0.0.1", 
                                port: int = 8000) -> Dict[str, Any]:
        """
        Check if the server is running and healthy.
        
        Args:
            host: Server host
            port: Server port
            
        Returns:
            Health check results
        """
        health_results = {
            "host": host,
            "port": port,
            "status": "checking",
            "response_time": None,
            "error": None
        }
        
        try:
            # Use curl to check health endpoint
            health_url = f"http://{host}:{port}/health"
            curl_command = f"curl -s -o /dev/null -w '%{{http_code}}' {health_url}"
            
            result = await self.terminal_tool.execute_command(curl_command)
            
            if result.success:
                status_code = result.stdout.strip()
                if status_code == "200":
                    health_results["status"] = "healthy"
                else:
                    health_results["status"] = "unhealthy"
                    health_results["error"] = f"HTTP {status_code}"
            else:
                health_results["status"] = "unreachable"
                health_results["error"] = result.stderr or "Connection failed"
            
            return health_results
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            health_results["status"] = "error"
            health_results["error"] = str(e)
            return health_results
    
    async def run_linting(self, project_path: str) -> Dict[str, Any]:
        """
        Run code linting and formatting checks.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            Linting results
        """
        linting_results = {
            "project_path": project_path,
            "checks": {},
            "status": "running",
            "errors": []
        }
        
        try:
            # Run black formatting check
            black_result = await self.terminal_tool.execute_command(
                f"cd {project_path} && python -m black --check ."
            )
            
            linting_results["checks"]["black"] = {
                "passed": black_result.return_code == 0,
                "output": black_result.stdout + black_result.stderr
            }
            
            # Run flake8 linting
            flake8_result = await self.terminal_tool.execute_command(
                f"cd {project_path} && python -m flake8 ."
            )
            
            linting_results["checks"]["flake8"] = {
                "passed": flake8_result.return_code == 0,
                "output": flake8_result.stdout + flake8_result.stderr
            }
            
            # Determine overall status
            all_passed = all(check["passed"] for check in linting_results["checks"].values())
            linting_results["status"] = "passed" if all_passed else "failed"
            
            return linting_results
            
        except Exception as e:
            self.logger.error(f"Linting failed: {e}")
            linting_results["status"] = "error"
            linting_results["errors"].append(str(e))
            return linting_results
    
    async def generate_project_report(self, project_path: str) -> Dict[str, Any]:
        """
        Generate a comprehensive project report.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            Project report with various metrics
        """
        report = {
            "project_path": project_path,
            "timestamp": time.time(),
            "file_structure": {},
            "dependencies": {},
            "code_metrics": {},
            "status": "generating"
        }
        
        try:
            # Get file structure
            ls_result = await self.terminal_tool.execute_command(f"ls -la {project_path}")
            if ls_result.success:
                report["file_structure"]["root_files"] = ls_result.stdout
            
            # Get Python file count
            py_files_result = await self.terminal_tool.execute_command(
                f"find {project_path} -name '*.py' | wc -l"
            )
            if py_files_result.success:
                report["code_metrics"]["python_files"] = py_files_result.stdout.strip()
            
            # Get line count
            line_count_result = await self.terminal_tool.execute_command(
                f"find {project_path} -name '*.py' -exec wc -l {{}} + | tail -1"
            )
            if line_count_result.success:
                report["code_metrics"]["total_lines"] = line_count_result.stdout.strip()
            
            # Check if requirements.txt exists and get dependency count
            req_check = await self.terminal_tool.execute_command(f"wc -l {project_path}/requirements.txt")
            if req_check.success:
                report["dependencies"]["count"] = req_check.stdout.strip()
            
            report["status"] = "completed"
            return report
            
        except Exception as e:
            self.logger.error(f"Report generation failed: {e}")
            report["status"] = "error"
            report["error"] = str(e)
            return report
    
    async def cleanup_project(self, project_path: str) -> Dict[str, Any]:
        """
        Clean up project artifacts (cache files, etc.).
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            Cleanup results
        """
        cleanup_results = {
            "project_path": project_path,
            "cleaned_items": [],
            "status": "running",
            "errors": []
        }
        
        try:
            # Remove __pycache__ directories
            pycache_result = await self.terminal_tool.execute_command(
                f"find {project_path} -type d -name '__pycache__' -exec rm -rf {{}} +"
            )
            
            if pycache_result.success:
                cleanup_results["cleaned_items"].append("__pycache__ directories")
            
            # Remove .pyc files
            pyc_result = await self.terminal_tool.execute_command(
                f"find {project_path} -name '*.pyc' -delete"
            )
            
            if pyc_result.success:
                cleanup_results["cleaned_items"].append(".pyc files")
            
            cleanup_results["status"] = "completed"
            return cleanup_results
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")
            cleanup_results["status"] = "error"
            cleanup_results["errors"].append(str(e))
            return cleanup_results
