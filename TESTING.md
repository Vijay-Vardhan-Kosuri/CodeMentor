# Testing Guide

CodeMentor AI includes **129 automated test files** (109 backend Pytest files + 18 frontend Vitest/RTL files + 2 Playwright E2E specs).

## Backend Tests (Pytest)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## Frontend Unit & Component Tests (Vitest)
```powershell
cd frontend
npm.cmd test
```

## End-to-End Tests (Playwright)
Start both backend and frontend servers, then run:
```powershell
cd frontend
npm.cmd run test:e2e
```
