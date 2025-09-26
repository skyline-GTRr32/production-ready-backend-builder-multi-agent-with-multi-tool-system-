"""
Demo script to showcase the enhanced terminal tool features:
- Command History
- Workspace Safety
- Command Statistics
"""

import asyncio
import json
from utils.terminal_tool import terminal_tool


async def demo_terminal_features():
    """Demonstrate all terminal tool features."""
    
    print("🛠️ Terminal Tool Demo")
    print("=" * 50)
    
    # 1. Test Command Safety
    print("\n🛡️ Testing Command Safety:")
    
    safe_commands = ["ls", "python --version", "echo hello"]
    unsafe_commands = ["rm -rf /", "del /f *", "shutdown now"]
    
    for cmd in safe_commands:
        safety = await terminal_tool.test_command(cmd)
        print(f"✅ {cmd}: {safety['safety_check']}")
    
    for cmd in unsafe_commands:
        safety = await terminal_tool.test_command(cmd)
        print(f"❌ {cmd}: {safety['safety_check']}")
    
    # 2. Execute Some Commands
    print("\n⚡ Executing Commands in Workspace:")
    
    commands_to_run = [
        "echo 'Hello from workspace!'",
        "python --version",
        "ls -la",
        "pwd"
    ]
    
    for cmd in commands_to_run:
        print(f"\n🔄 Running: {cmd}")
        result = await terminal_tool.execute_command(cmd)
        
        if result.success:
            print(f"✅ Success (took {result.execution_time:.2f}s)")
            if result.stdout.strip():
                print(f"📄 Output: {result.stdout.strip()[:100]}...")
        else:
            print(f"❌ Failed: {result.stderr}")
    
    # 3. Show Command History
    print("\n📚 Command History:")
    history = terminal_tool.get_command_history(limit=5)
    
    for i, cmd in enumerate(history, 1):
        status = "✅" if cmd.success else "❌"
        print(f"{i}. {status} {cmd.command} ({cmd.execution_time:.2f}s)")
    
    # 4. Show Statistics
    print("\n📊 Command Statistics:")
    stats = terminal_tool.get_command_statistics()
    
    print(f"Total Commands: {stats['total_commands']}")
    print(f"Success Rate: {stats['success_rate']:.1%}")
    print(f"Average Execution Time: {stats['average_execution_time']:.2f}s")
    print(f"Most Used Commands: {dict(stats['most_used_commands'][:3])}")
    
    # 5. Test Workspace Violation
    print("\n🚨 Testing Workspace Security:")
    
    try:
        # Try to run command outside workspace
        result = await terminal_tool.execute_command("ls", cwd="C:\\")
        if not result.success:
            print(f"✅ Workspace violation blocked: {result.stderr}")
    except Exception as e:
        print(f"✅ Workspace protection active: {e}")
    
    violations = terminal_tool.get_workspace_violations()
    if violations:
        print(f"🛡️ Workspace violations detected: {len(violations)}")
    
    # 6. Export History
    print("\n💾 Exporting Command History:")
    export_file = terminal_tool.export_history("demo_command_history.json")
    print(f"✅ History exported to: {export_file}")
    
    print("\n🎉 Demo completed! Your terminal tool is ready with:")
    print("✅ Command history (200 commands)")
    print("✅ Workspace isolation")
    print("✅ Safety checks")
    print("✅ Statistics tracking")
    print("✅ Export capabilities")


if __name__ == "__main__":
    asyncio.run(demo_terminal_features())
