# Backend Builder Multi-Agent System (AutoGen + Gemini)

## 📌 Project Overview
This project implements a **multi-agent system** that can **design, generate, and manage backend code** using:
- **Gemini API** as the LLM (via API key).
- **MCP servers** (filesystem + terminal) as external tools.
- **AutoGen framework** for agent orchestration.

The result should be a working system where AI agents collaborate to build and manage a backend (starting with FastAPI).

---

## ⚙️ System Components

### LLM
- **Gemini API**
- Must be integrated directly using the API key (not MCP).

### Tools (MCP Servers)
1. **Filesystem MCP**
   - Can read/write files inside `/workspace`.
   - Restrict access to `/workspace` only.
2. **Terminal MCP**
   - Can execute shell commands.
   - Allowed commands: `pytest`, `uvicorn`, `ls`, `echo` (expand later for Docker, migrations).

### Agents
1. **Architect Agent** 🧠  
   - Role: Plan backend structure (folders, files, APIs).  
   - Backstory: “Senior backend architect who ensures scalable design.”  
   - Output: project plan / file structure.  

2. **Coder Agent** 💻  
   - Role: Generate backend code (FastAPI endpoints, DB models).  
   - Backstory: “Backend developer skilled in Python & FastAPI.”  
   - Tools: Filesystem MCP.  

3. **Ops Agent** ⚙️  
   - Role: Run commands (start server, run migrations, future docker builds).  
   - Backstory: “DevOps engineer responsible for execution.”  
   - Tools: Terminal MCP.  

4. **Reviewer Agent** 🔍  
   - Role: Review generated code for clarity, security, and correctness.  
   - Backstory: “Senior reviewer ensuring production readiness.”  
   - Tools: Filesystem MCP.  

---

## 🔄 Workflow
1. **Architect Agent** generates system design + file structure.  
2. **Coder Agent** implements code based on design.  
3. **Reviewer Agent** inspects code, suggests improvements.  
4. **Ops Agent** executes commands to run/test the system.  
5. Repeat loop until backend is production-ready.  

---

## 📂 File Structure
/agents
 architect.py
 coder.py
 ops.py
 reviewer.py
/config
    gemini_config.json
    tools_config.json
main.py
PROJECT_DETAILS.md
README.md

---

## 🚀 Project Instructions for Windsurf
1. **Follow the agent definitions strictly** — roles, backstories, and tools must match this file.  
2. **Keep files modular** — each agent must be in its own file under `/agents`.  
3. **Do not skip tools** — use Filesystem MCP for file ops and Terminal MCP for shell execution.  
4. **Use Gemini API key directly** — not via MCP server.  
5. **Orchestrator (`main.py`)** must coordinate the agents in workflow order.  
6. **Restrict filesystem access** — all generated code must go inside `/workspace`.  
7. **Restrict terminal commands** — only use whitelisted commands (`pytest`, `uvicorn`, `ls`, `echo`).  
8. **Generate clean, production-ready code** — no half-finished placeholders.  
9. **Document everything** — each agent file must include docstrings explaining its role.  
10. **Iterative improvement loop** — agents must refine outputs until reviewer approves.  

---

## 🔮 Future Expansion
- Add database agent (Postgres + SQLAlchemy).  
- Add Docker agent for containerization.  
- Add security agent to scan vulnerabilities.  
- Expand terminal commands whitelist to support migrations and Docker.  

---
