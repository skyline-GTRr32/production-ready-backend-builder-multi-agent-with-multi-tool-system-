"""
Multi-Agent Backend Builder System
Main orchestrator that coordinates all agents to build production-ready backends.

Usage:
    python main.py --project "AI Chat Backend" --description "Build a FastAPI backend for AI chat"
"""

import asyncio
import argparse
import logging
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.logging import RichHandler

from config.config_loader import config
from agents.architect import ArchitectAgent
from agents.coder import CoderAgent
from agents.ops import OpsAgent
from agents.reviewer import ReviewerAgent

# Import resilience utilities
from utils.error_handler import (
    error_handler, context_manager, mcp_fallback, validator,
    retry_on_failure, CircuitBreaker, SystemError
)
from utils.memory_manager import memory_manager, context_window_manager, ProjectMemory
from utils.agent_communication import message_bus, conversation_visualizer, AgentCommunicator


class MultiAgentOrchestrator:
    """
    Main orchestrator for the multi-agent backend builder system.
    Coordinates the workflow between Architect, Coder, Ops, and Reviewer agents.
    """
    
    def __init__(self):
        self.console = Console()
        self.logger = self._setup_logging()
        
        # Initialize resilience components
        self.circuit_breakers = {
            "architect": CircuitBreaker(failure_threshold=3, recovery_timeout=60),
            "coder": CircuitBreaker(failure_threshold=3, recovery_timeout=60),
            "ops": CircuitBreaker(failure_threshold=5, recovery_timeout=30),
            "reviewer": CircuitBreaker(failure_threshold=3, recovery_timeout=60)
        }
        
        # Initialize agents with communication
        self.architect = ArchitectAgent()
        self.coder = CoderAgent()
        self.ops = OpsAgent()
        self.reviewer = ReviewerAgent()
        
        # Setup agent communication
        self.agent_communicators = {
            "architect": AgentCommunicator("architect", message_bus),
            "coder": AgentCommunicator("coder", message_bus),
            "ops": AgentCommunicator("ops", message_bus),
            "reviewer": AgentCommunicator("reviewer", message_bus)
        }
        
        # Workflow state with resilience
        self.current_project = None
        self.session_id = None
        self.workflow_state = {
            "phase": "initialized",
            "progress": 0,
            "results": {},
            "retry_counts": {},
            "error_history": []
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging with Rich handler."""
        logging.basicConfig(
            level=getattr(logging, config.get_log_level()),
            format="%(message)s",
            datefmt="[%X]",
            handlers=[RichHandler(console=self.console, rich_tracebacks=True)]
        )
        return logging.getLogger(__name__)
    
    @retry_on_failure(max_retries=2, delay=2.0)
    async def _safe_agent_call(self, agent_name: str, method_name: str, *args, **kwargs):
        """Safely call an agent method with circuit breaker protection."""
        
        circuit_breaker = self.circuit_breakers[agent_name]
        agent = getattr(self, agent_name)
        method = getattr(agent, method_name)
        
        # Wrap with circuit breaker
        protected_method = circuit_breaker.call(method)
        
        try:
            # Prepare context for the agent
            if hasattr(context_window_manager, 'current_project'):
                context_window_manager.current_project = self.current_project
            
            result = await protected_method(*args, **kwargs)
            
            # Validate result if validator exists
            if agent_name == "architect" and method_name == "plan_backend_architecture":
                validation = validator.validate_architecture_plan(result)
                if not validation["is_valid"]:
                    raise SystemError(f"Invalid architecture plan: {validation['errors']}")
            
            elif agent_name == "coder" and method_name == "implement_architecture":
                validation = validator.validate_implementation_result(result)
                if not validation["is_valid"]:
                    raise SystemError(f"Invalid implementation result: {validation['errors']}")
            
            # Log successful interaction
            context_window_manager.log_agent_interaction(
                agent_name=agent_name,
                input_text=f"{method_name}({args}, {kwargs})",
                output_text=str(result)[:500],  # Truncate for logging
                metadata={"method": method_name, "success": True}
            )
            
            return result
            
        except Exception as e:
            # Log failed interaction
            error_handler.log_error(
                f"agent_{agent_name}_error",
                f"Agent {agent_name}.{method_name} failed: {e}",
                {"agent": agent_name, "method": method_name, "args": str(args)[:200]}
            )
            
            context_window_manager.log_agent_interaction(
                agent_name=agent_name,
                input_text=f"{method_name}({args}, {kwargs})",
                output_text=f"ERROR: {str(e)}",
                metadata={"method": method_name, "success": False, "error": str(e)}
            )
            
            # Add to workflow error history
            self.workflow_state["error_history"].append({
                "timestamp": time.time(),
                "agent": agent_name,
                "method": method_name,
                "error": str(e)
            })
            
            raise
    
    async def build_backend(self, project_name: str, project_description: str, 
                          incremental: bool = True) -> Dict[str, Any]:
        """
        Main workflow to build a backend application.
        
        Args:
            project_name: Name of the project to build
            project_description: Description of what to build
            incremental: Whether to use incremental development (20% chunks)
            
        Returns:
            Complete build results
        """
        build_results = {
            "project_name": project_name,
            "description": project_description,
            "start_time": time.time(),
            "phases": {},
            "final_status": "in_progress",
            "production_ready": False
        }
        
        try:
            # Initialize session and memory
            self.session_id = memory_manager.start_session(project_name)
            self.current_project = project_name
            
            # Check for existing project memory
            existing_memory = memory_manager.load_project_memory(project_name)
            if existing_memory:
                self.console.print(f"📚 Found existing project memory for {project_name}")
                build_results["existing_memory"] = True
            
            self.console.print(Panel.fit(
                f"🚀 Starting Multi-Agent Backend Builder\n"
                f"Project: {project_name}\n"
                f"Description: {project_description}\n"
                f"Session: {self.session_id}",
                title="Multi-Agent System",
                border_style="blue"
            ))
            
            # Validate configuration with retry
            config_valid = False
            for attempt in range(3):
                try:
                    if config.validate_config():
                        config_valid = True
                        break
                except Exception as e:
                    self.logger.warning(f"Config validation attempt {attempt + 1} failed: {e}")
                    if attempt < 2:
                        await asyncio.sleep(1)
            
            if not config_valid:
                raise SystemError("Configuration validation failed after 3 attempts")
            
            if incremental:
                build_results = await self._incremental_build(
                    project_name, project_description, build_results
                )
            else:
                build_results = await self._full_build(
                    project_name, project_description, build_results
                )
            
            build_results["end_time"] = time.time()
            build_results["duration"] = build_results["end_time"] - build_results["start_time"]
            
            # Display final results
            await self._display_final_results(build_results)
            
            return build_results
            
        except Exception as e:
            self.logger.error(f"Backend build failed: {e}")
            build_results["final_status"] = "failed"
            build_results["error"] = str(e)
            return build_results
    
    async def _incremental_build(self, project_name: str, project_description: str, 
                               build_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute incremental build with 20% phases and user feedback."""
        
        phases = [
            ("Architecture Planning", 20, self._phase_architecture),
            ("Core Implementation", 40, self._phase_core_implementation),
            ("API & Features", 60, self._phase_api_features),
            ("Testing & Quality", 80, self._phase_testing_quality),
            ("Production Readiness", 100, self._phase_production_readiness)
        ]
        
        for phase_name, progress, phase_func in phases:
            self.console.print(f"\n📋 Phase: {phase_name} ({progress}%)")
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=self.console
            ) as progress_bar:
                task = progress_bar.add_task(f"Executing {phase_name}...", total=None)
                
                phase_results = await phase_func(project_name, project_description)
                build_results["phases"][phase_name] = phase_results
                
                progress_bar.update(task, description=f"✅ {phase_name} completed")
            
            # Display phase results
            await self._display_phase_results(phase_name, phase_results)
            
            # Ask for user feedback (except for last phase)
            if progress < 100:
                should_continue = await self._get_user_feedback(phase_name, phase_results)
                if not should_continue:
                    build_results["final_status"] = "stopped_by_user"
                    return build_results
        
        build_results["final_status"] = "completed"
        return build_results
    
    async def _full_build(self, project_name: str, project_description: str, 
                        build_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute full build without incremental feedback."""
        
        # Execute all phases
        architecture_results = await self._phase_architecture(project_name, project_description)
        build_results["phases"]["Architecture"] = architecture_results
        
        implementation_results = await self._phase_core_implementation(project_name, project_description)
        build_results["phases"]["Implementation"] = implementation_results
        
        testing_results = await self._phase_testing_quality(project_name, project_description)
        build_results["phases"]["Testing"] = testing_results
        
        production_results = await self._phase_production_readiness(project_name, project_description)
        build_results["phases"]["Production"] = production_results
        
        build_results["final_status"] = "completed"
        return build_results
    
    async def _phase_architecture(self, project_name: str, project_description: str) -> Dict[str, Any]:
        """Phase 1: Architecture Planning (20%)"""
        phase_results = {
            "phase": "architecture",
            "status": "running",
            "outputs": {}
        }
        
        try:
            # Generate architecture plan with resilience
            self.console.print("🧠 Architect Agent: Planning system architecture...")
            architecture_plan = await self._safe_agent_call(
                "architect", "plan_backend_architecture", project_description
            )
            phase_results["outputs"]["architecture_plan"] = architecture_plan
            
            # Validate architecture (not async)
            validation_results = self.architect.validate_architecture(architecture_plan)
            phase_results["outputs"]["validation"] = validation_results
            
            # Store for next phases
            self.workflow_state["architecture_plan"] = architecture_plan
            
            phase_results["status"] = "completed"
            return phase_results
            
        except Exception as e:
            self.logger.error(f"Architecture phase failed: {e}")
            phase_results["status"] = "failed"
            phase_results["error"] = str(e)
            return phase_results
    
    async def _phase_core_implementation(self, project_name: str, project_description: str) -> Dict[str, Any]:
        """Phase 2: Core Implementation (40%)"""
        phase_results = {
            "phase": "core_implementation",
            "status": "running",
            "outputs": {}
        }
        
        try:
            # Get architecture plan from previous phase
            architecture_plan = self.workflow_state.get("architecture_plan", {})
            
            # Generate code
            self.console.print("💻 Coder Agent: Implementing core backend...")
            implementation_results = await self.coder.implement_architecture(
                architecture_plan, project_name
            )
            phase_results["outputs"]["implementation"] = implementation_results
            
            # Setup project environment
            self.console.print("⚙️ Ops Agent: Setting up project environment...")
            setup_results = await self.ops.setup_project_environment(project_name)
            phase_results["outputs"]["environment_setup"] = setup_results
            
            # Store project path for next phases
            self.workflow_state["project_path"] = project_name
            
            phase_results["status"] = "completed"
            return phase_results
            
        except Exception as e:
            self.logger.error(f"Core implementation phase failed: {e}")
            phase_results["status"] = "failed"
            phase_results["error"] = str(e)
            return phase_results
    
    async def _phase_api_features(self, project_name: str, project_description: str) -> Dict[str, Any]:
        """Phase 3: API & Features Implementation (60%)"""
        phase_results = {
            "phase": "api_features",
            "status": "running",
            "outputs": {}
        }
        
        try:
            project_path = self.workflow_state.get("project_path", project_name)
            
            # This phase would extend the implementation with more features
            # For now, we'll do a basic review to check current state
            self.console.print("🔍 Reviewer Agent: Checking current implementation...")
            review_results = await self.reviewer.review_project(
                project_path, 
                self.workflow_state.get("architecture_plan")
            )
            phase_results["outputs"]["review"] = review_results
            
            phase_results["status"] = "completed"
            return phase_results
            
        except Exception as e:
            self.logger.error(f"API features phase failed: {e}")
            phase_results["status"] = "failed"
            phase_results["error"] = str(e)
            return phase_results
    
    async def _phase_testing_quality(self, project_name: str, project_description: str) -> Dict[str, Any]:
        """Phase 4: Testing & Quality Assurance (80%)"""
        phase_results = {
            "phase": "testing_quality",
            "status": "running",
            "outputs": {}
        }
        
        try:
            project_path = self.workflow_state.get("project_path", project_name)
            
            # Run tests
            self.console.print("🧪 Ops Agent: Running tests...")
            test_results = await self.ops.run_tests(project_path)
            phase_results["outputs"]["tests"] = test_results
            
            # Run linting
            self.console.print("📝 Ops Agent: Running code quality checks...")
            linting_results = await self.ops.run_linting(project_path)
            phase_results["outputs"]["linting"] = linting_results
            
            # Comprehensive review
            self.console.print("🔍 Reviewer Agent: Comprehensive code review...")
            review_results = await self.reviewer.review_project(
                project_path,
                self.workflow_state.get("architecture_plan")
            )
            phase_results["outputs"]["review"] = review_results
            
            phase_results["status"] = "completed"
            return phase_results
            
        except Exception as e:
            self.logger.error(f"Testing quality phase failed: {e}")
            phase_results["status"] = "failed"
            phase_results["error"] = str(e)
            return phase_results
    
    async def _phase_production_readiness(self, project_name: str, project_description: str) -> Dict[str, Any]:
        """Phase 5: Production Readiness (100%)"""
        phase_results = {
            "phase": "production_readiness",
            "status": "running",
            "outputs": {}
        }
        
        try:
            project_path = self.workflow_state.get("project_path", project_name)
            
            # Final review with production checklist
            self.console.print("✅ Reviewer Agent: Final production readiness check...")
            final_review = await self.reviewer.review_project(
                project_path,
                self.workflow_state.get("architecture_plan")
            )
            phase_results["outputs"]["final_review"] = final_review
            
            # Generate project report
            self.console.print("📊 Ops Agent: Generating project report...")
            project_report = await self.ops.generate_project_report(project_path)
            phase_results["outputs"]["project_report"] = project_report
            
            # Determine production readiness
            is_production_ready = final_review.get("production_ready", False)
            phase_results["outputs"]["production_ready"] = is_production_ready
            
            if is_production_ready:
                self.console.print("🎉 Project is PRODUCTION READY!")
            else:
                self.console.print("⚠️ Project needs more work before production deployment")
            
            phase_results["status"] = "completed"
            return phase_results
            
        except Exception as e:
            self.logger.error(f"Production readiness phase failed: {e}")
            phase_results["status"] = "failed"
            phase_results["error"] = str(e)
            return phase_results
    
    async def _display_phase_results(self, phase_name: str, phase_results: Dict[str, Any]):
        """Display results of a completed phase."""
        
        if phase_results["status"] == "completed":
            self.console.print(f"✅ {phase_name} completed successfully")
            
            # Display key outputs
            outputs = phase_results.get("outputs", {})
            
            if "architecture_plan" in outputs:
                self.console.print("📋 Architecture plan generated")
            
            if "implementation" in outputs:
                impl = outputs["implementation"]
                files_created = len(impl.get("files_created", []))
                self.console.print(f"💻 {files_created} files implemented")
            
            if "review" in outputs:
                review = outputs["review"]
                production_ready = review.get("production_ready", False)
                checklist_score = review.get("checklist_results", {}).get("overall_score", 0)
                self.console.print(f"🔍 Code review completed (Checklist: {checklist_score:.1f}%)")
            
            if "tests" in outputs:
                tests = outputs["tests"]
                test_status = tests.get("status", "unknown")
                self.console.print(f"🧪 Tests: {test_status}")
        
        else:
            self.console.print(f"❌ {phase_name} failed: {phase_results.get('error', 'Unknown error')}")
    
    async def _get_user_feedback(self, phase_name: str, phase_results: Dict[str, Any]) -> bool:
        """Get user feedback and decide whether to continue."""
        
        self.console.print(f"\n📋 {phase_name} completed. Review the results above.")
        
        while True:
            response = input("\nContinue to next phase? (y/n/r for review): ").lower().strip()
            
            if response in ['y', 'yes']:
                return True
            elif response in ['n', 'no']:
                self.console.print("🛑 Build stopped by user")
                return False
            elif response in ['r', 'review']:
                await self._show_detailed_results(phase_results)
            else:
                self.console.print("Please enter 'y' (yes), 'n' (no), or 'r' (review)")
    
    async def _show_detailed_results(self, phase_results: Dict[str, Any]):
        """Show detailed results of a phase."""
        
        self.console.print(Panel(
            json.dumps(phase_results, indent=2, default=str),
            title="Detailed Phase Results",
            border_style="cyan"
        ))
    
    async def _display_final_results(self, build_results: Dict[str, Any]):
        """Display final build results."""
        
        # Create summary table
        table = Table(title="🎯 Build Summary")
        table.add_column("Phase", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Key Results", style="yellow")
        
        for phase_name, phase_data in build_results.get("phases", {}).items():
            status = phase_data.get("status", "unknown")
            
            # Extract key results
            key_results = []
            outputs = phase_data.get("outputs", {})
            
            if "architecture_plan" in outputs:
                key_results.append("Architecture planned")
            if "implementation" in outputs:
                files_count = len(outputs["implementation"].get("files_created", []))
                key_results.append(f"{files_count} files created")
            if "review" in outputs:
                score = outputs["review"].get("checklist_results", {}).get("overall_score", 0)
                key_results.append(f"Quality: {score:.1f}%")
            
            table.add_row(phase_name, status, ", ".join(key_results))
        
        self.console.print(table)
        
        # Final status
        final_status = build_results.get("final_status", "unknown")
        duration = build_results.get("duration", 0)
        
        if final_status == "completed":
            self.console.print(Panel.fit(
                f"🎉 Build completed successfully!\n"
                f"Duration: {duration:.1f} seconds\n"
                f"Project: {build_results['project_name']}",
                title="Success",
                border_style="green"
            ))
        else:
            self.console.print(Panel.fit(
                f"❌ Build failed or stopped\n"
                f"Status: {final_status}\n"
                f"Duration: {duration:.1f} seconds",
                title="Build Result",
                border_style="red"
            ))


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Multi-Agent Backend Builder")
    parser.add_argument("--project", required=True, help="Project name")
    parser.add_argument("--description", required=True, help="Project description")
    parser.add_argument("--full", action="store_true", help="Run full build without incremental feedback")
    
    args = parser.parse_args()
    
    orchestrator = MultiAgentOrchestrator()
    
    results = await orchestrator.build_backend(
        project_name=args.project,
        project_description=args.description,
        incremental=not args.full
    )
    
    # Save results
    results_file = f"build_results_{args.project.replace(' ', '_').lower()}.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Build results saved to: {results_file}")


if __name__ == "__main__":
    asyncio.run(main())
