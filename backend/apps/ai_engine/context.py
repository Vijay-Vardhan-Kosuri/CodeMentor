"""Source code chunking, token counting, and multi-file context builder."""
import tiktoken


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    """Count tokens using tiktoken with safe fallback."""
    if not text:
        return 0
    try:
        enc = tiktoken.encoding_for_model(model)
    except Exception:
        enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text))


def chunk_source_code(code: str, max_tokens: int = 3500, overlap_lines: int = 10) -> list[dict]:
    """Split large source files into overlapping line-bounded chunks within token budget."""
    lines = code.splitlines()
    if not lines:
        return [{"start_line": 1, "end_line": 1, "content": ""}]
    if count_tokens(code) <= max_tokens:
        return [{"start_line": 1, "end_line": len(lines), "content": code}]

    chunks: list[dict] = []
    idx = 0
    total = len(lines)
    while idx < total:
        current_lines: list[str] = []
        start_line = idx + 1
        while idx < total:
            candidate = "\n".join(current_lines + [lines[idx]])
            if current_lines and count_tokens(candidate) > max_tokens:
                break
            current_lines.append(lines[idx])
            idx += 1
        end_line = start_line + len(current_lines) - 1
        chunks.append(
            {
                "start_line": start_line,
                "end_line": end_line,
                "content": "\n".join(current_lines),
            }
        )
        if idx < total and overlap_lines > 0:
            idx = max(start_line, idx - overlap_lines)
    return chunks


def build_multi_file_context(files: list[dict], max_total_tokens: int = 10000) -> str:
    """Assemble prioritized multi-file context within a strict token budget."""
    sections: list[str] = []
    used_tokens = 0
    for f in files:
        path = f.get("path", "unknown")
        content = f.get("content", "")
        header = f"=== FILE: {path} ===\n"
        block = header + content
        tokens = count_tokens(block)
        if used_tokens + tokens > max_total_tokens:
            remaining = max_total_tokens - used_tokens
            if remaining < 200:
                break
            chunks = chunk_source_code(content, max_tokens=remaining - 50, overlap_lines=0)
            if chunks:
                sections.append(header + chunks[0]["content"] + "\n... [truncated]")
                used_tokens = max_total_tokens
            break
        sections.append(block)
        used_tokens += tokens
    return "\n\n".join(sections)
