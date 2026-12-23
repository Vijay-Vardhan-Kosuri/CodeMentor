# AI Engine Documentation

## Provider Abstraction (`apps/ai_engine/llm_client.py`)
Supports:
- **OpenAI** & **OpenAI-Compatible** endpoints (`/chat/completions`)
- **Anthropic** (`/messages`)
- **Google Gemini** (`:generateContent`)
- **Ollama** (`/api/chat`)

## Key Features
- **Prompt Templates**: Stored in `cm_prompt_templates` with versioned system and user templates.
- **Context & Chunking**: `apps/ai_engine/context.py` counts tokens via `tiktoken`, splits large files with `chunk_source_code`, and enforces token budgets with `build_multi_file_context`.
- **Retries & Telemetry**: Exponential backoff retries on transient HTTP failures; all requests log provider, model, token counts, latency, and status to `cm_ai_request_logs`.
- **No Simulated Responses**: If no provider is configured, the engine raises `AIProviderNotConfiguredError` (HTTP 503).
