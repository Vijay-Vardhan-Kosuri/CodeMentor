# Environment Setup & Troubleshooting

## Prerequisites
- Python 3.12+ (tested on Python 3.14)
- Node.js 20+ (tested on Node 24)
- MySQL 8.0 & Redis (optional for quick local dev with SQLite + eager Celery; required for production)

## Local Setup Commands
1. **Backend**:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_rbac
   .\.venv\Scripts\python.exe manage.py seed_demo
   .\.venv\Scripts\python.exe manage.py runserver 8000
   ```
2. **Frontend**:
   ```powershell
   cd frontend
   npm.cmd install
   npm.cmd run dev
   ```

## Troubleshooting
- **PowerShell `npm.ps1` execution policy error**: Use `npm.cmd` instead of `npm` in Windows PowerShell.
- **AI endpoints return HTTP 503**: Sign in as Super Admin (`superadmin@codementor.local`), open **AI Providers**, and add an OpenAI, Anthropic, Gemini, or Ollama configuration.
