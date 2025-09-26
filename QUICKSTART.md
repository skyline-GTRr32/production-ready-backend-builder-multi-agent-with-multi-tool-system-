# 🚀 Quick Start Guide

Get your Multi-Agent Backend Builder System up and running in 5 minutes!

## ⚡ Prerequisites

- Python 3.8+ with venv activated ✅ (You have this!)
- Gemini API key ✅ (You have this!)
- Groq API key (optional but recommended)
- Node.js & npm (for MCP Terminal server)

## 🔧 Setup (2 minutes)

### 1. Install Dependencies
```bash
# Install Python packages
pip install -r requirements.txt

# Install MCP Terminal server (requires Node.js)
npm install -g @dillip285/mcp-terminal
```

### 2. Configure API Keys
Edit the `.env` file with your actual API keys:
```bash
GEMINI_API_KEY=your_actual_gemini_api_key_here
GROQ_API_KEY=your_actual_groq_api_key_here  # Optional
```

### 3. Test the System
```bash
python test_system.py
```

## 🎯 First Run (3 minutes)

### Build Your First AI Backend
```bash
python main.py --project "AI Chat Backend" --description "Build a FastAPI backend for AI-powered chat with user authentication and rate limiting"
```

### What Happens:
1. **🧠 Architect Agent** plans the system (20%)
2. **💻 Coder Agent** implements core structure (40%) 
3. **🔍 Reviewer Agent** checks quality (60%)
4. **⚙️ Ops Agent** sets up testing (80%)
5. **✅ Final Review** ensures production readiness (100%)

### Interactive Mode:
- System will pause at each 20% increment
- Review the generated code
- Type `y` to continue, `n` to stop, `r` to review details

## 📁 Generated Output

Your backend will be created in:
```
workspace/ai-chat-backend/
├── main.py              # FastAPI application
├── app/
│   ├── config.py        # Configuration
│   ├── models.py        # Database models  
│   └── routers/         # API endpoints
├── tests/               # Test suite
├── requirements.txt     # Dependencies
├── .env.example        # Environment template
└── README.md           # Project docs
```

## 🧪 Test Your Generated Backend

```bash
cd workspace/ai-chat-backend

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload

# Visit: http://localhost:8000
# API docs: http://localhost:8000/docs
```

## 🎛️ Advanced Usage

### Full Build (No Incremental Feedback)
```bash
python main.py --project "Content API" --description "AI content generation service" --full
```

### Different Project Types
```bash
# E-commerce Backend
python main.py --project "E-commerce API" --description "Product catalog with AI recommendations and payment processing"

# Document Processing
python main.py --project "Doc Processor" --description "AI-powered document analysis and extraction service"

# Social Media Backend  
python main.py --project "Social API" --description "Social media backend with AI content moderation"
```

## 🔍 Quality Assurance

The system enforces a comprehensive production checklist:
- ✅ Security (auth, validation, rate limiting)
- ✅ Error handling & logging
- ✅ Testing setup
- ✅ Documentation
- ✅ Performance optimization
- ✅ Deployment readiness

## 🛠️ Troubleshooting

### Common Issues:

**"Configuration validation failed"**
```bash
# Check your .env file has valid API keys
cat .env
```

**"MCP server connection failed"**
```bash
# Install MCP Terminal server
npm install -g @dillip285/mcp-terminal

# Test it works
npx @dillip285/mcp-terminal --help
```

**"Permission denied"**
```bash
# Ensure workspace is writable
chmod 755 workspace/
```

### Debug Mode:
```bash
export LOG_LEVEL=DEBUG
python main.py --project "Debug Test" --description "Test project"
```

## 🎉 Success!

You now have a production-ready AI backend builder that can:
- Generate complete FastAPI applications
- Enforce production best practices
- Include security, testing, and documentation
- Create deployment-ready code

## 📚 Next Steps

1. **Explore the generated code** in `workspace/`
2. **Customize the production checklist** in `production_checklist.md`
3. **Add new agent capabilities** in `agents/`
4. **Deploy your backends** using the generated Docker configs

---

**Need help?** Check the full `README.md` or open an issue!
