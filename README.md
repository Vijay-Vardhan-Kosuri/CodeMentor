# CodeMentor AI — Intelligent Coding Assistant

CodeMentor AI is a full-stack, production-oriented AI-powered developer platform built with **React + TypeScript + Vite + Tailwind CSS** and **Django + Django REST Framework + Channels + Celery + MySQL/Redis**.

## Core Capabilities

- **RBAC & Security**: 6-tier role hierarchy (`super_admin`, `admin`, `team_lead`, `code_reviewer`, `developer`, `viewer`), custom roles, resource-level permissions, JWT with refresh token rotation, optional TOTP MFA, and immutable audit logs.
- **Project & Code Management**: Upload individual/multiple source files or ZIP archives (with Zip-Slip and zip-bomb protection), browse project trees, edit in Monaco Editor, archive, and export ZIPs across 16 programming languages.
- **Static & AI Code Analysis**: Python AST + Radon cyclomatic complexity + duplicate block detection, combined with live LLM deep analysis.
- **Line-by-Line Code Explanation**: Beginner, Intermediate, and Advanced explanation modes alongside source code.
- **AI Debugging Assistant**: Diagnose stack traces and bugs with side-by-side diff comparison and explicit Accept/Reject confirmation.
- **Code Optimization Engine**: Time & space complexity analysis, refactoring suggestions, and side-by-side diff view.
- **AI Unit Test Generator & Isolated Sandbox**: Generate tests for Pytest, unittest, JUnit, Jest, Vitest, NUnit, and Go testing; execute Python tests in an isolated sandbox.
- **GitHub Integration**: OAuth / encrypted token connection, repository browsing, file import, commit & PR inspection, and AI PR review.
- **Security Scanner**: Bandit + pattern scanning distinguishing confirmed vs. potential vulnerabilities.
- **Dashboards, Notifications & Reports**: Role-specific live database analytics, real-time WebSocket notifications, and JSON/PDF report exports.

## Quick Start (Localhost)

### 1. Backend

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_rbac
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 8000
```

### 2. Frontend

```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173`. Demo accounts created by `seed_demo` use password `CodeMentor!2026` (e.g., `superadmin@codementor.local`, `dev@codementor.local`).

## Docker Compose (MySQL 8.0 + Redis + Celery + Daphne + Nginx)

```bash
cp .env.example .env
docker compose up --build
```
