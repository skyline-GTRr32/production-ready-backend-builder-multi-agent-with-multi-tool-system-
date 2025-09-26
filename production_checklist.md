# ✅ Production Checklist for Multi-Agent LLM Backend Builder

This checklist ensures that all generated backends and LLM-powered applications are **production-ready**.  
Every agent must reference this before claiming completion.  

---

## 1. Core Application
- [ ] Clear **use case definition** (problem statement, expected behavior, success criteria)
- [ ] Well-structured **project scaffolding** (folders, configs, entrypoints)
- [ ] **Environment variables** managed securely (`.env`, never hardcoded secrets)
- [ ] Versioned **dependencies** (requirements.txt / poetry.lock)

---

## 2. Code Quality
- [ ] Follows Python best practices (PEP8, typing where helpful)
- [ ] Proper **modularization** (separation of concerns, reusable code)
- [ ] **Error handling** for expected + unexpected failures
- [ ] **Logging** with appropriate levels (DEBUG, INFO, WARNING, ERROR)

---

## 3. Security
- [ ] **Input validation** & sanitization (prevent injections, unsafe data)
- [ ] **Authentication & Authorization** if applicable
- [ ] Secrets never exposed (keys, DB creds, API tokens)
- [ ] Apply **security headers** for APIs (CORS, rate limiting if needed)

---

## 4. LLM-Specific Safeguards
- [ ] **Prompt templates** stored & versioned (no hardcoded ad-hoc prompts)
- [ ] **Output validation** (JSON schema checks, regex checks, guardrails)
- [ ] **Hallucination awareness**: don’t claim “production-ready” unless checklist passes
- [ ] **Cost tracking**: token usage monitored, limits enforced
- [ ] **Caching** of repeated LLM queries for performance

---

## 5. Testing
- [ ] Unit tests for core logic (≥70% coverage goal)
- [ ] Integration tests for APIs / DB
- [ ] Example-based tests for LLM outputs
- [ ] Local testing before deployment (docker / venv)

---

## 6. Observability
- [ ] Structured **logs** (JSON or consistent format)
- [ ] **Metrics** collection (latency, error rate, request counts)
- [ ] **Tracing** for request → response flows
- [ ] Health check endpoints (`/health`, `/ready`)

---

## 7. Performance
- [ ] Efficient DB queries (use indexes, pooling)
- [ ] Async / concurrency where useful (FastAPI async endpoints, etc.)
- [ ] Minimize unnecessary LLM calls
- [ ] Use response caching when safe

---

## 8. Deployment & Ops
- [ ] **Dockerfile** or deployment config ready
- [ ] Runs inside a restricted **workspace directory**
- [ ] Works with **MCP servers** for file + terminal access
- [ ] **Environment-specific configs** (dev, staging, prod)
- [ ] CI/CD or at least automated build/test script

---

## 9. Documentation
- [ ] README with setup + usage instructions
- [ ] API docs (OpenAPI/Swagger for FastAPI projects)
- [ ] In-code docstrings for public methods
- [ ] Changelog or versioning notes

---

## 10. Feedback & Iteration
- [ ] Incremental delivery (20% → test → next 20%)
- [ ] User feedback loop
- [ ] Regular reviews against this checklist
- [ ] No “production-ready” claim unless **all boxes checked**

---

📌 **Note:**  
Agents MUST use this checklist as a gatekeeper.  
Incomplete items → system is *not* production-ready.  
