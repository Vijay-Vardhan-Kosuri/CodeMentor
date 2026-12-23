# Contributing to CodeMentor AI

1. Branch from `main` using a descriptive feature branch (`feat/...`, `fix/...`, `docs/...`). Never create a `develop` branch.
2. Follow conventional commit naming (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`).
3. Ensure backend changes include Pytest tests in `backend/tests/` and pass `ruff check .`.
4. Ensure frontend changes include Vitest tests in `frontend/src/test/` and pass `npm run build`.
5. Keep `main` green across all `.github/workflows/` checks before merging.
