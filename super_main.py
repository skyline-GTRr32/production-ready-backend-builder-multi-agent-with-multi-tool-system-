"""
Single Agentic AI Backend Builder
Replaces the multi-agent system with one intelligent SuperCoderAgent
"""

import asyncio
import argparse
import logging
import sys
import time
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

# Add the current directory to the path
sys.path.append(str(Path(__file__).parent))

from core.super_coder_agent import SuperCoderAgent


def setup_logging():
    """Setup logging configuration"""
    import sys
    
    # Create handlers with proper encoding
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    
    file_handler = logging.FileHandler('super_coder.log', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(name)s | %(message)s')
    console_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)
    
    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        handlers=[console_handler, file_handler]
    )


def display_banner(console: Console, project_name: str, description: str):
    """Display the application banner"""
    banner_text = f"""🤖 Single Agentic AI Backend Builder

Project: {project_name}
Description: {description[:100]}{'...' if len(description) > 100 else ''}

🧠 One Smart Agent | 🔧 Real Testing | ✅ Actual Quality Validation
"""
    
    console.print(Panel(banner_text, title="SuperCoder AI", border_style="blue"))


def display_phase_progress(console: Console, phase: str, percentage: float):
    """Display current phase progress"""
    phases = [
        ("📋 Planning", 20),
        ("💻 Code Generation", 40), 
        ("🧪 Testing & Validation", 70),
        ("🔍 Production Check", 90),
        ("⚡ Final Optimization", 100)
    ]
    
    current_phase = None
    for phase_name, phase_pct in phases:
        if percentage <= phase_pct:
            current_phase = phase_name
            break
    
    if current_phase:
        console.print(f"\n{current_phase} ({percentage:.1f}%)")


def display_build_results(console: Console, results: dict):
    """Display comprehensive build results"""
    
    # Create results table
    table = Table(title="🎯 Build Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green" if results.get("success") else "red")
    
    # Add key metrics
    table.add_row("Status", "✅ SUCCESS" if results.get("success") else "❌ FAILED")
    table.add_row("Duration", f"{results.get('duration', 0):.1f} seconds")
    table.add_row("Files Generated", str(results.get('files_generated', 0)))
    table.add_row("Tests Run", str(results.get('tests_run', 0)))
    table.add_row("Quality Score", f"{results.get('quality_score', 0):.1f}/100")
    table.add_row("Production Ready", "✅ YES" if results.get('production_ready') else "❌ NO")
    
    console.print(table)
    
    # Show errors if any
    if results.get('errors'):
        console.print("\n❌ Errors:")
        for error in results['errors']:
            console.print(f"  • {error}")
    
    # Show warnings if any
    if results.get('warnings'):
        console.print("\n⚠️ Warnings:")
        for warning in results['warnings']:
            console.print(f"  • {warning}")


async def main():
    """Main entry point for the Single Agentic AI System"""
    
    # Setup
    setup_logging()
    console = Console()
    
    # Parse arguments
    parser = argparse.ArgumentParser(description="Single Agentic AI Backend Builder")
    parser.add_argument("--project", required=True, help="Project name")
    parser.add_argument("--description", required=True, help="Project description")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Display banner
    display_banner(console, args.project, args.description)
    
    # Initialize SuperCoderAgent
    try:
        console.print("🚀 Initializing SuperCoder AI Agent...")
        agent = SuperCoderAgent()
        console.print("✅ SuperCoder AI Agent initialized")
        
    except Exception as e:
        console.print(f"❌ Failed to initialize agent: {e}")
        return 1
    
    # Start the build process
    start_time = time.time()
    
    try:
        console.print("\n🏗️ Starting intelligent backend generation...")
        
        # Create progress tracking
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            
            # Add progress task
            task = progress.add_task("Building backend...", total=100)
            
            # Build the backend
            results = await agent.build_backend(args.project, args.description)
            
            # Update progress to completion
            progress.update(task, completed=100)
        
        # Display results
        console.print("\n" + "="*60)
        display_build_results(console, results)
        
        # Show next steps if successful
        if results.get("success"):
            console.print("\n🎉 Build completed successfully!")
            
            project_path = f"workspace/{args.project.replace(' ', '_').lower()}"
            
            next_steps = f"""
📋 Next Steps:

1. Navigate to your project:
   cd "{project_path}"

2. Install dependencies:
   pip install -r requirements.txt

3. Run the application:
   uvicorn main:app --reload

4. Visit the API documentation:
   http://localhost:8000/docs

5. Test with Docker:
   docker-compose up -d
"""
            
            console.print(Panel(next_steps, title="Next Steps", border_style="green"))
            
            # Export build report
            report_file = f"build_report_{args.project.replace(' ', '_').lower()}.json"
            agent.context.export_to_json(report_file)
            console.print(f"📄 Build report saved to: {report_file}")
            
            return 0
        else:
            console.print("\n❌ Build failed!")
            return 1
            
    except KeyboardInterrupt:
        console.print("\n🛑 Build interrupted by user")
        return 1
        
    except Exception as e:
        console.print(f"\n💥 Unexpected error: {e}")
        logging.exception("Unexpected error during build")
        return 1


def run_comparison_test():
    """Run a comparison between old multi-agent and new single-agent system"""
    console = Console()
    
    console.print(Panel("""
🔬 System Comparison Test

This will compare the old multi-agent system vs the new SuperCoder AI system
using the same project requirements.
""", title="Comparison Test", border_style="yellow"))
    
    test_projects = [
        {
            "name": "Simple API",
            "description": "Basic FastAPI with CRUD operations and health check"
        },
        {
            "name": "Auth Service", 
            "description": "FastAPI with JWT authentication, user management, and database"
        },
        {
            "name": "AI Content API",
            "description": "FastAPI backend for AI content generation with WebSockets and Redis"
        }
    ]
    
    console.print("Test projects prepared:")
    for i, project in enumerate(test_projects, 1):
        console.print(f"{i}. {project['name']}: {project['description']}")
    
    console.print("\nRun: python super_main.py --project 'Test Project' --description 'Your description'")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--compare":
        run_comparison_test()
    else:
        try:
            exit_code = asyncio.run(main())
            sys.exit(exit_code)
        except KeyboardInterrupt:
            print("\n🛑 Interrupted by user")
            sys.exit(1)
