"""
Quick script to continue the AI Content Generator build with improved validation.
"""

import asyncio
from main import MultiAgentOrchestrator


async def continue_ai_content_generator():
    """Continue building the AI Content Generator project."""
    
    print("🔄 Continuing AI Content Generator Build with Improved Validation")
    print("=" * 70)
    
    orchestrator = MultiAgentOrchestrator()
    
    project_name = "AI Content Generator"
    project_description = """Create a FastAPI backend for AI content generation. Features: 
    - User registration and login with JWT authentication
    - Content generation using external AI APIs (OpenAI/Anthropic)
    - Content history and user management
    - Usage quotas per user with tracking
    - Async processing for long-running tasks
    - WebSocket notifications for real-time updates
    - PostgreSQL database for data persistence
    - Redis caching for performance
    - Comprehensive error handling and logging
    - Rate limiting and security measures
    - API documentation with Swagger/OpenAPI
    """
    
    try:
        # Build the backend with improved validation
        result = await orchestrator.build_backend(
            project_name=project_name,
            project_description=project_description,
            incremental=True
        )
        
        print("\n🎉 Build Results:")
        print(f"Status: {result.get('final_status', 'Unknown')}")
        print(f"Production Ready: {result.get('production_ready', False)}")
        
        if result.get('final_status') == 'completed':
            print("\n✅ AI Content Generator backend successfully built!")
            print(f"📁 Project location: workspace/{project_name.lower().replace(' ', '-')}")
            print("\n🚀 Next steps:")
            print("1. cd workspace/ai-content-generator")
            print("2. pip install -r requirements.txt")
            print("3. uvicorn main:app --reload")
            print("4. Visit http://localhost:8000/docs for API documentation")
        else:
            print(f"\n⚠️ Build status: {result.get('final_status')}")
            print("Check the logs above for details.")
        
    except Exception as e:
        print(f"\n❌ Build failed: {e}")
        print("The improved validation should handle this better now.")


if __name__ == "__main__":
    asyncio.run(continue_ai_content_generator())
