"""
Project Context Manager - Single Source of Truth
Maintains complete project state throughout the generation process
"""

import json
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import logging


@dataclass
class ProjectRequirements:
    """Project requirements and specifications"""
    name: str
    description: str
    features: List[str]
    tech_stack: List[str]
    database: str = "sqlite"
    authentication: bool = False
    api_type: str = "REST"
    deployment: str = "docker"


@dataclass
class ArchitecturePlan:
    """System architecture and design"""
    project_structure: Dict[str, Any]
    database_schema: Dict[str, Any]
    api_endpoints: List[Dict[str, str]]
    dependencies: List[str]
    environment_vars: List[str]
    docker_config: Dict[str, Any]


@dataclass
class GeneratedFile:
    """Information about a generated file"""
    path: str
    content: str
    file_type: str
    size: int
    created_at: float
    tested: bool = False
    quality_score: float = 0.0


@dataclass
class TestResult:
    """Test execution results"""
    test_type: str
    passed: bool
    output: str
    execution_time: float
    errors: List[str]


@dataclass
class QualityMetrics:
    """Code quality measurements"""
    syntax_valid: bool
    linting_score: float
    test_coverage: float
    security_score: float
    performance_score: float
    overall_score: float


class ProjectContext:
    """
    Central context manager that maintains complete project state.
    Replaces the need for multiple agents passing information.
    """
    
    def __init__(self, project_name: str, description: str):
        self.logger = logging.getLogger(__name__)
        
        # Core project info
        self.requirements = ProjectRequirements(
            name=project_name,
            description=description,
            features=[],
            tech_stack=[]
        )
        
        # Architecture and design
        self.architecture: Optional[ArchitecturePlan] = None
        
        # Generated content
        self.generated_files: Dict[str, GeneratedFile] = {}
        self.project_path: Optional[str] = None
        
        # Testing and quality
        self.test_results: Dict[str, TestResult] = {}
        self.quality_metrics: Optional[QualityMetrics] = None
        
        # Process tracking
        self.current_phase = "initialization"
        self.completion_percentage = 0.0
        self.errors: List[str] = []
        self.warnings: List[str] = []
        
        # Timestamps
        self.created_at = time.time()
        self.last_updated = time.time()
        
        self.logger.info(f"Project context initialized for: {project_name}")
    
    def update_requirements(self, **kwargs):
        """Update project requirements"""
        for key, value in kwargs.items():
            if hasattr(self.requirements, key):
                setattr(self.requirements, key, value)
        self._update_timestamp()
    
    def set_architecture(self, architecture: ArchitecturePlan):
        """Set the architecture plan"""
        self.architecture = architecture
        self.current_phase = "architecture_complete"
        self._update_timestamp()
        self.logger.info("Architecture plan set")
    
    def add_generated_file(self, file_path: str, content: str, file_type: str):
        """Add a generated file to the context"""
        file_info = GeneratedFile(
            path=file_path,
            content=content,
            file_type=file_type,
            size=len(content),
            created_at=time.time()
        )
        self.generated_files[file_path] = file_info
        self._update_timestamp()
        self.logger.info(f"Added generated file: {file_path}")
    
    def add_test_result(self, test_name: str, result: TestResult):
        """Add test execution result"""
        self.test_results[test_name] = result
        self._update_timestamp()
        self.logger.info(f"Added test result: {test_name} - {'PASSED' if result.passed else 'FAILED'}")
    
    def set_quality_metrics(self, metrics: QualityMetrics):
        """Set overall quality metrics"""
        self.quality_metrics = metrics
        self._update_timestamp()
        self.logger.info(f"Quality metrics set - Overall score: {metrics.overall_score:.1f}")
    
    def add_error(self, error: str):
        """Add an error to the context"""
        self.errors.append(error)
        self.logger.error(error)
        self._update_timestamp()
    
    def add_warning(self, warning: str):
        """Add a warning to the context"""
        self.warnings.append(warning)
        self.logger.warning(warning)
        self._update_timestamp()
    
    def update_phase(self, phase: str, completion: float):
        """Update current phase and completion percentage"""
        self.current_phase = phase
        self.completion_percentage = completion
        self._update_timestamp()
        self.logger.info(f"Phase updated: {phase} ({completion:.1f}%)")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the current project state"""
        return {
            "project_name": self.requirements.name,
            "current_phase": self.current_phase,
            "completion_percentage": self.completion_percentage,
            "files_generated": len(self.generated_files),
            "tests_run": len(self.test_results),
            "tests_passed": sum(1 for r in self.test_results.values() if r.passed),
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "quality_score": self.quality_metrics.overall_score if self.quality_metrics else 0.0,
            "duration": time.time() - self.created_at
        }
    
    def is_production_ready(self) -> bool:
        """Determine if the project is truly production ready"""
        if not self.quality_metrics:
            return False
        
        # Strict production criteria
        criteria = [
            self.quality_metrics.syntax_valid,
            self.quality_metrics.overall_score >= 80.0,
            len(self.errors) == 0,
            len([r for r in self.test_results.values() if r.passed]) > 0,
            self.architecture is not None,
            len(self.generated_files) >= 5  # Minimum files for a real project
        ]
        
        return all(criteria)
    
    def export_to_json(self, file_path: str):
        """Export context to JSON file"""
        data = {
            "requirements": asdict(self.requirements),
            "architecture": asdict(self.architecture) if self.architecture else None,
            "generated_files": {k: asdict(v) for k, v in self.generated_files.items()},
            "test_results": {k: asdict(v) for k, v in self.test_results.items()},
            "quality_metrics": asdict(self.quality_metrics) if self.quality_metrics else None,
            "summary": self.get_summary()
        }
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        self.logger.info(f"Context exported to: {file_path}")
    
    def _update_timestamp(self):
        """Update the last modified timestamp"""
        self.last_updated = time.time()
