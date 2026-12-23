"""Real LLM provider abstraction layer with retry, structured JSON parsing, and logging."""
import json
import re
import time
from typing import Any

import httpx
from django.conf import settings

from apps.ai_engine.context import count_tokens
from apps.ai_engine.models import AIRequestLog, PromptTemplate
from apps.ai_providers.models import AIProviderConfig
from apps.usage_management.urls import check_ai_quota, record_ai_usage


class AIProviderNotConfiguredError(Exception):
    """Raised when no active AI provider with credentials is configured."""


class AIProviderQuotaError(Exception):
    """Raised when user exceeds monthly AI quota."""


class AIProviderCallError(Exception):
    """Raised when upstream AI provider fails after retries."""


def _resolve_active_provider(preferred_provider_id: str | None = None) -> dict[str, Any]:
    """Resolve active provider from DB config first, then environment variables."""
    qs = AIProviderConfig.objects.filter(is_active=True)
    cfg = None
    if preferred_provider_id:
        cfg = qs.filter(id=preferred_provider_id).first()
    if not cfg:
        cfg = qs.filter(is_default=True).first() or qs.first()

    if cfg:
        api_key = cfg.get_api_key()
        if cfg.provider_type == "ollama" or api_key:
            return {
                "name": cfg.name,
                "provider_type": cfg.provider_type,
                "base_url": cfg.base_url,
                "api_key": api_key,
                "model": cfg.default_model,
                "timeout": cfg.timeout_seconds,
                "max_retries": cfg.max_retries,
            }

    if getattr(settings, "OPENAI_API_KEY", ""):
        return {
            "name": "env-openai",
            "provider_type": "openai",
            "base_url": "https://api.openai.com/v1",
            "api_key": settings.OPENAI_API_KEY,
            "model": getattr(settings, "OPENAI_DEFAULT_MODEL", "gpt-4o-mini"),
            "timeout": 45,
            "max_retries": 2,
        }
    if getattr(settings, "ANTHROPIC_API_KEY", ""):
        return {
            "name": "env-anthropic",
            "provider_type": "anthropic",
            "base_url": "https://api.anthropic.com/v1",
            "api_key": settings.ANTHROPIC_API_KEY,
            "model": getattr(settings, "ANTHROPIC_DEFAULT_MODEL", "claude-3-5-sonnet-20241022"),
            "timeout": 45,
            "max_retries": 2,
        }
    if getattr(settings, "GEMINI_API_KEY", ""):
        return {
            "name": "env-gemini",
            "provider_type": "gemini",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
            "api_key": settings.GEMINI_API_KEY,
            "model": getattr(settings, "GEMINI_DEFAULT_MODEL", "gemini-2.0-flash"),
            "timeout": 45,
            "max_retries": 2,
        }

    raise AIProviderNotConfiguredError(
        "No active AI provider is configured. Ask a Super Admin to configure an AI provider "
        "in AI Providers settings or set OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY."
    )


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Parse JSON from an LLM response, handling optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        return {"data": parsed}
    except json.JSONDecodeError:
        brace_match = re.search(r"\{[\s\S]*\}", cleaned)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass
        return {"raw_text": raw_text}


def _invoke_provider_http(
    provider: dict[str, Any], system_prompt: str, user_prompt: str
) -> tuple[str, int, int]:
    """Execute HTTP call to the configured LLM provider."""
    ptype = provider["provider_type"]
    model = provider["model"]
    timeout = float(provider.get("timeout", 45))
    api_key = provider["api_key"]

    with httpx.Client(timeout=timeout) as client:
        if ptype in ("openai", "openai_compatible"):
            base = (provider.get("base_url") or "https://api.openai.com/v1").rstrip("/")
            resp = client.post(
                f"{base}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "temperature": 0.2,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            return (
                text,
                usage.get("prompt_tokens", count_tokens(system_prompt + user_prompt, model)),
                usage.get("completion_tokens", count_tokens(text, model)),
            )

        if ptype == "anthropic":
            base = (provider.get("base_url") or "https://api.anthropic.com/v1").rstrip("/")
            resp = client.post(
                f"{base}/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "max_tokens": 4096,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = "".join(
                block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"
            )
            usage = data.get("usage", {})
            return (
                text,
                usage.get("input_tokens", count_tokens(system_prompt + user_prompt)),
                usage.get("output_tokens", count_tokens(text)),
            )

        if ptype == "gemini":
            base = (provider.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
            resp = client.post(
                f"{base}/models/{model}:generateContent?key={api_key}",
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.2},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            text = candidates[0]["content"]["parts"][0]["text"] if candidates else ""
            meta = data.get("usageMetadata", {})
            return (
                text,
                meta.get("promptTokenCount", count_tokens(system_prompt + user_prompt)),
                meta.get("candidatesTokenCount", count_tokens(text)),
            )

        if ptype == "ollama":
            base = (provider.get("base_url") or "http://localhost:11434").rstrip("/")
            resp = client.post(
                f"{base}/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("message", {}).get("content", "")
            return (
                text,
                count_tokens(system_prompt + user_prompt),
                count_tokens(text),
            )

    raise AIProviderCallError(f"Unsupported AI provider type: {ptype}")


def _execute_local_fallback(task_type: str, variables: dict[str, Any]) -> dict[str, Any] | None:
    from apps.ai_engine.local_analyzer import (
        run_local_code_explanation,
        run_local_debugging,
        run_local_optimization,
        run_local_test_generation,
    )

    code = str(variables.get("code", ""))
    language = str(variables.get("language", "python"))
    if task_type == "code_explanation":
        return run_local_code_explanation(code, language, str(variables.get("level", "intermediate")))
    if task_type == "debugging":
        return run_local_debugging(code, str(variables.get("error_message", "")), language)
    if task_type == "optimization":
        return run_local_optimization(code, language, str(variables.get("focus", "performance_and_readability")))
    if task_type == "test_generation":
        return run_local_test_generation(
            code,
            language,
            str(variables.get("framework", "pytest")),
            str(variables.get("file_path", f"module.{language}")),
        )
    return None


def execute_ai_task(
    *,
    user,
    task_type: str,
    variables: dict[str, Any],
    preferred_provider_id: str | None = None,
    require_ai: bool = False,
) -> dict[str, Any]:
    """Run a prompt template against the active AI provider with retry, logging, and quota tracking."""
    allowed, reason = check_ai_quota(user)
    if not allowed:
        raise AIProviderQuotaError(reason)

    try:
        provider = _resolve_active_provider(preferred_provider_id)
    except AIProviderNotConfiguredError:
        if not require_ai:
            local_result = _execute_local_fallback(task_type, variables)
            if local_result is not None:
                AIRequestLog.objects.create(
                    user=user,
                    provider_name="local-ast-engine",
                    model_name="deterministic-v1",
                    task_type=task_type,
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=5,
                    status="success",
                )
                return {
                    "provider": "local-ast-engine",
                    "model": "deterministic-v1",
                    "tokens": {"prompt": 0, "completion": 0, "total": 0},
                    "latency_ms": 5,
                    "result": local_result,
                }
        raise
    template = PromptTemplate.objects.filter(task_type=task_type, is_active=True).first()
    if template:
        system_prompt = template.system_prompt
        for k, v in variables.items():
            system_prompt = system_prompt.replace(f"{{{{{k}}}}}", str(v))
        user_prompt = template.render_user_prompt(**variables)
    else:
        system_prompt = f"You are CodeMentor AI performing {task_type}. Respond in valid JSON."
        user_prompt = json.dumps(variables)

    max_retries = int(provider.get("max_retries", 2))
    last_error = ""
    start_ts = time.monotonic()

    for attempt in range(max_retries + 1):
        try:
            raw_text, prompt_tokens, completion_tokens = _invoke_provider_http(
                provider, system_prompt, user_prompt
            )
            latency_ms = int((time.monotonic() - start_ts) * 1000)
            total_tokens = prompt_tokens + completion_tokens
            AIRequestLog.objects.create(
                user=user,
                provider_name=provider["name"],
                model_name=provider["model"],
                task_type=task_type,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                latency_ms=latency_ms,
                status="success",
            )
            record_ai_usage(user, total_tokens)
            parsed = extract_json_payload(raw_text)
            return {
                "provider": provider["name"],
                "model": provider["model"],
                "tokens": {
                    "prompt": prompt_tokens,
                    "completion": completion_tokens,
                    "total": total_tokens,
                },
                "latency_ms": latency_ms,
                "result": parsed,
            }
        except Exception as exc:
            last_error = str(exc)
            if attempt < max_retries:
                time.sleep(min(2**attempt, 4))

    latency_ms = int((time.monotonic() - start_ts) * 1000)
    AIRequestLog.objects.create(
        user=user,
        provider_name=provider["name"],
        model_name=provider["model"],
        task_type=task_type,
        latency_ms=latency_ms,
        status="failed",
        error_message=last_error[:2000],
    )
    raise AIProviderCallError(f"AI provider '{provider['name']}' failed: {last_error}")
