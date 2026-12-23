# System Architecture

CodeMentor AI follows a modular, layered architecture separating presentation, API transport, domain services, AI orchestration, and persistence.

```
[React + TypeScript + Vite SPA]
   |-- REST (Axios + JWT Refresh Interceptor) --> [Django REST Framework + Daphne ASGI]
   |-- WebSocket (JWT ?token=) ------------------> [Django Channels Consumers]
                                                       |-- Service Layer & RBAC Engine
                                                       |-- Static Analyzers (AST, Radon, Bandit)
                                                       |-- AI Engine (OpenAI / Anthropic / Gemini / Ollama)
                                                       |-- Isolated Test Sandbox (Subprocess / Docker)
                                                       |-- Celery Workers + Redis
                                                       |-- MySQL 8.0 / SQLite
```

## Backend Django Applications (`backend/apps/`)
- Identity & RBAC: `accounts`, `authentication`, `users`, `roles`, `permissions`, `audit_logs`
- Collaboration: `organizations`, `teams`, `notifications`, `support`
- Codebase & Analysis: `projects`, `code_uploads`, `code_parser`, `code_analysis`, `debugging`, `code_explanation`, `optimization`, `test_generation`, `test_execution`, `github_integration`, `code_review`, `security_analysis`
- AI & Operations: `ai_engine`, `ai_providers`, `usage_management`, `subscriptions`, `analytics`, `reports`, `system_settings`
