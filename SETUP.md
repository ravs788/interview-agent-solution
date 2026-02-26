# Interview Agent Setup Guide

This guide will help you set up and run the Interview Agent application with LLM capabilities.

## Prerequisites

- Python 3.9+ 
- Git
- Ollama (for LLM capabilities)

## Installation Steps

### 1. Clone the Repository

```bash
git clone https://github.com/ravs788/interview-agent-solution.git
cd interview-agent-solution
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Install and Configure Ollama (Optional but Recommended)

The application uses Ollama for LLM capabilities. If Ollama is not available, the system will fall back to heuristic methods.

#### macOS
```bash
brew install ollama
ollama serve  # Start Ollama server
ollama pull mistral  # Download the Mistral model
```

#### Linux
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve  # Start Ollama server
ollama pull mistral  # Download the Mistral model
```

#### Windows
Download and install from: https://ollama.com/download/windows

Then run:
```bash
ollama serve  # Start Ollama server
ollama pull mistral  # Download the Mistral model
```

### 4. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your preferred settings (optional)
# The defaults should work for local development
```

Default configuration:
- **Ollama URL**: http://localhost:11434
- **Model**: mistral
- **Database**: data/interview_agent.db
- **API Port**: 8000
- **Frontend Port**: 8080

### 5. Initialize Database

The database will be automatically created on first run, but you can verify it:

```bash
# Database will be created at data/interview_agent.db
mkdir -p data
```

## Running the Application

### Option 1: Using Start Scripts

#### macOS/Linux
```bash
# Start backend
./scripts/start-backend.sh

# In a new terminal, start frontend
./scripts/start-frontend.sh
```

#### Windows
```bash
# Start backend
scripts\start-backend.bat

# In a new terminal, start frontend
scripts\start-frontend.bat
```

### Option 2: Manual Start

```bash
# Start backend
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000

# In a new terminal, start frontend
cd frontend
python -m http.server 8080
```

### Option 3: Development Mode with Auto-reload

```bash
# Backend with auto-reload
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000

# Frontend (open in browser)
open http://localhost:8080  # macOS
# or
xdg-open http://localhost:8080  # Linux
# or
start http://localhost:8080  # Windows
```

## Verifying the Setup

### 1. Check Backend Health
```bash
curl http://localhost:8000/health
# Should return: {"ok": true}
```

### 2. Check Ollama Connection (if installed)
```bash
curl http://localhost:11434/api/tags
# Should list available models including "mistral"
```

### 3. Access the Application
Open your browser and navigate to: http://localhost:8080

## Features

### With Ollama (LLM Mode)
- Adaptive follow-up questions based on candidate responses
- Intelligent scoring with detailed strengths/improvements
- Context-aware interviewing
- Dynamic question generation

### Without Ollama (Fallback Mode)
- Pre-defined questions from question bank
- Heuristic scoring based on answer length and keywords
- Basic feedback generation
- Still fully functional for interviews

## Troubleshooting

### Ollama Not Connecting
- Ensure Ollama is running: `ollama serve`
- Check if model is downloaded: `ollama list`
- Verify connection: `curl http://localhost:11434/api/tags`

### Database Issues
- Delete the database file and restart: `rm data/interview_agent.db`
- The database will be recreated automatically

### Port Conflicts
- Change ports in `.env` file:
  - `API_PORT=8001` (for backend)
  - `FRONTEND_PORT=8081` (for frontend)

### Python Import Errors
- Ensure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

## Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
./scripts/coverage.sh

# View coverage report
open htmlcov/index.html  # macOS
# or
xdg-open htmlcov/index.html  # Linux
```

## Development

### Project Structure
```
interview-agent/
├── backend/          # FastAPI backend
│   ├── app.py       # Main API endpoints
│   ├── config.py    # Configuration management
│   ├── llm_*.py     # LLM integration modules
│   └── prompts/     # System prompts for different tracks
├── frontend/        # Static HTML/JS frontend
├── data/           # SQLite database
├── tests/          # Test suite
└── scripts/        # Utility scripts
```

### Adding New Interview Tracks

1. Create a new prompt file: `backend/prompts/<track_name>_system.txt`
2. Add track to `BUCKET_ORDERS` in `backend/app.py`
3. Update question bank: `backend/question_bank.json`

### Customizing LLM Behavior

Edit the prompt files in `backend/prompts/`:
- `principal_engineer_system.txt` - Principal QA track prompts
- `qa_manager_system.txt` - QA Manager track prompts
- `scoring_system.txt` - Scoring rubric

## API Documentation

Once the backend is running, access the interactive API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Support

For issues or questions:
1. Check the [troubleshooting section](#troubleshooting)
2. Review the [architecture documentation](docs/architecture.md)
3. Report bugs via `/reportbug` in the chat interface
