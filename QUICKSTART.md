# Quick Start Guide for G.O.A.T Research Agent

## 🚀 Getting Started (5 minutes)

### Windows
```powershell
# Run setup script
.\setup.bat

# Edit .env with your Google API key
# Then launch web UI:
streamlit run app.py
```

### Linux/macOS
```bash
# Run setup script
chmod +x setup.sh
./setup.sh

# Edit .env with your Google API key
# Then launch web UI:
streamlit run app.py
```

### Manual Setup (Alternative)
```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and edit configuration
cp .env.example .env
# Edit .env and add GOOGLE_API_KEY

# 4. Run the system
streamlit run app.py  # Web UI (recommended)
# OR
python main.py --query "Your question"  # CLI
```

## 🎯 First Research Query

### Via Web UI (Recommended)
1. Go to `http://localhost:8501`
2. Type your research question (e.g., "What are Transformers?")
3. Click submit
4. Watch the agent research in real-time:
   - Planning phase shows task decomposition
   - Retrieval phase fetches arXiv papers
   - Execution phase runs code analysis
   - Verification phase validates claims
   - Synthesis phase generates report

### Via Command Line
```bash
python main.py --query "What are Transformers?"
python main.py --query "Explain MoE systems" --preset thorough
python main.py --queries-file examples/sample_queries.txt
```

## 📊 Configuration

Edit `.env` to customize:
```bash
# Model choice
GEMINI_MODEL=gemini-2.0-flash-exp
GEMINI_THINKING_MODEL=gemini-2.0-flash-thinking-exp

# Research depth
MAX_ITERATIONS=3
MAX_PAPERS=10

# Features
ENABLE_THINKING=true
ENABLE_CODE=true
ENABLE_HALLUCINATION_CHECK=true
```

## 🔧 Common Tasks

### Run Thorough Research
```bash
python main.py --query "Your question" --preset thorough
# Takes 10-20 minutes but very comprehensive
```

### Run Fast Research
```bash
python main.py --query "Your question" --preset fast
# Takes 30 seconds for quick answers
```

### Process Multiple Queries
```bash
python main.py --queries-file queries.txt --output results.json
```

### Verbose Logging
```bash
python main.py --query "Your question" -v
```

### Launch Web UI
```bash
streamlit run app.py
# Opens at http://localhost:8501
```

## 📁 Project Structure
```
G.O.A.T/
├── app.py              # Web UI (Streamlit)
├── main.py             # CLI entry point
├── requirements.txt    # Dependencies
├── .env               # Configuration (CREATE THIS)
│
├── src/
│   ├── state.py       # Data models
│   ├── nodes.py       # Workflow nodes
│   ├── graph.py       # LangGraph orchestration
│   └── hallucination_mitigation.py
│
├── utils/
│   └── arxiv_utils.py # Paper retrieval
│
├── config/
│   └── config.py      # Config management
│
└── examples/
    ├── sample_queries.txt
    └── TUTORIAL.md
```

## ✅ Verification

### Check Installation
```bash
# Verify dependencies
pip list | grep -E "google-genai|langgraph|streamlit|arxiv"

# Test imports
python -c "from src.graph import ResearchAgentGraph; print('✓ Ready')"

# Test API connection (after setting GOOGLE_API_KEY)
python -c "from google import genai; print('✓ API configured')"
```

## 🐛 Troubleshooting

### Issue: "GOOGLE_API_KEY not found"
**Solution**: 
```bash
# Set in .env file:
GOOGLE_API_KEY=your_actual_key_here

# Or set environment variable
export GOOGLE_API_KEY="your_key"  # Linux/macOS
set GOOGLE_API_KEY=your_key       # Windows
```

### Issue: "Module not found"
**Solution**:
```bash
pip install --upgrade -r requirements.txt
```

### Issue: "Streamlit connection error"
**Solution**:
```bash
# Try different port
streamlit run app.py --server.port 8502
```

### Issue: Timeout on query
**Solution**:
```bash
# Use fast preset for quicker results
python main.py --query "..." --preset fast

# Or increase timeout
# Edit .env: CODE_TIMEOUT=60
```

## 📚 Next Steps

1. **Read the full README**: `cat README.md`
2. **Check tutorial**: `cat examples/TUTORIAL.md`
3. **Try sample queries**: `python main.py --queries-file examples/sample_queries.txt`
4. **Explore code**: Check `src/` directory for implementation details

## 💡 Tips

- **Research depth**: Preset controls speed vs comprehensiveness
  - Fast: ~30 seconds
  - Balanced: ~2-5 minutes
  - Thorough: ~10-20 minutes

- **Best for**: AIML research questions
  - "What are Transformers?"
  - "Explain sparse attention"
  - "Compare vision models"

- **Features to explore**:
  - Thinking visualization (see model reasoning)
  - Code execution results (empirical verification)
  - Verification dashboard (claim validation)
  - Export reports (JSON, Markdown)

## 🆘 Support

- **Documentation**: [README.md](README.md)
- **Examples**: [examples/TUTORIAL.md](examples/TUTORIAL.md)
- **Logs**: Check `logs/research_agent.log` for detailed info
- **Issues**: Check the error logs for specific problems

---

**You're all set!** 🎉 Start with:
```bash
streamlit run app.py
```
Then ask your first research question!
