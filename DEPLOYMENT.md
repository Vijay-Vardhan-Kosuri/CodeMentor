# Deployment Guide

## Production Docker Compose
1. Copy `.env.example` to `.env` and set strong `DJANGO_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, `DB_PASSWORD`, `DB_ROOT_PASSWORD`, and AI/GitHub credentials.
2. Set `DJANGO_DEBUG=False` and `DB_ENGINE=mysql`.
3. Launch the stack:
   ```bash
   docker compose up -d --build
   ```
4. Services started:
   - `mysql` (MySQL 8.0)
   - `redis` (Redis 7)
   - `backend` (Daphne ASGI + Django REST + Channels)
   - `celery` (Celery background worker)
   - `frontend` (Nginx serving Vite production bundle + proxying `/api/` and `/ws/`)
