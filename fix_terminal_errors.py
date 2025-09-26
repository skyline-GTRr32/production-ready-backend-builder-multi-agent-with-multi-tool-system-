"""
Script to fix all terminal-related errors in the ops agent.
"""

import re

def fix_ops_agent():
    """Fix all terminal-related errors in ops.py"""
    
    with open('agents/ops.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Fix all terminal references
    fixes = [
        # Fix terminal references
        (r'await self\.terminal\.execute_command', 'await self.terminal_tool.execute_command'),
        
        # Fix dict-style access to object attributes
        (r'result\["success"\]', 'result.success'),
        (r'result\["return_code"\]', 'result.return_code'),
        (r'result\.get\("stdout", ""\)', 'result.stdout'),
        (r'result\.get\("stderr", ""\)', 'result.stderr'),
        (r'result\.get\("error", "([^"]+)"\)', r'result.stderr or "\1"'),
        (r'result\.get\("return_code", -1\)', 'result.return_code'),
        
        # Fix specific patterns
        (r'if ([a-zA-Z_]+)\["success"\]:', r'if \1.success:'),
        (r'([a-zA-Z_]+)\["success"\]', r'\1.success'),
    ]
    
    for pattern, replacement in fixes:
        content = re.sub(pattern, replacement, content)
    
    # Write back the fixed content
    with open('agents/ops.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Fixed ops.py terminal errors")

def fix_reviewer_agent():
    """Fix any similar issues in reviewer.py"""
    
    try:
        with open('agents/reviewer.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for similar patterns and fix if needed
        if 'terminal' in content and 'execute_command' in content:
            content = re.sub(r'self\.terminal\.execute_command', 'self.terminal_tool.execute_command', content)
            content = re.sub(r'result\["success"\]', 'result.success', content)
            
            with open('agents/reviewer.py', 'w', encoding='utf-8') as f:
                f.write(content)
            
            print("✅ Fixed reviewer.py terminal errors")
        else:
            print("✅ No terminal errors found in reviewer.py")
            
    except Exception as e:
        print(f"⚠️ Could not check reviewer.py: {e}")

if __name__ == "__main__":
    print("🔧 Fixing terminal-related errors...")
    fix_ops_agent()
    fix_reviewer_agent()
    print("🎉 All terminal errors fixed!")
