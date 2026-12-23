"""Seed versioned prompt templates for all AI tasks."""
from apps.ai_engine.models import PromptTemplate

TEMPLATES = [
    {
        "name": "code_analysis_v1",
        "task_type": "code_analysis",
        "version": 1,
        "system_prompt": (
            "You are a senior software engineer performing static and semantic code analysis. "
            "Respond strictly with valid JSON containing a 'summary' string, 'quality_score' (0-100), "
            "and 'findings' array. Each finding must have: title, description, line_number (int), "
            "severity (critical|high|medium|low|info), category, explanation, suggested_fix, confidence (0.0-1.0)."
        ),
        "user_prompt_template": (
            "Language: {{language}}\nFile: {{file_path}}\n\nSource Code:\n```{{language}}\n{{code}}\n```"
        ),
    },
    {
        "name": "code_explanation_v1",
        "task_type": "code_explanation",
        "version": 1,
        "system_prompt": (
            "You are an expert programming mentor. Explain the provided code tailored to the requested "
            "audience level ({{level}}). Respond strictly with valid JSON containing: "
            "'overview' (string), 'execution_flow' (array of steps), 'line_explanations' (array of {line_range, explanation}), "
            "'dependencies' (array of strings), 'concepts' (array of {name, description})."
        ),
        "user_prompt_template": (
            "Level: {{level}}\nLanguage: {{language}}\n\nCode:\n```{{language}}\n{{code}}\n```"
        ),
    },
    {
        "name": "debugging_v1",
        "task_type": "debugging",
        "version": 1,
        "system_prompt": (
            "You are an expert debugging assistant. Analyze the source code, error message, and stack trace. "
            "Respond strictly with valid JSON containing: 'root_cause' (string), 'error_type' (string), "
            "'affected_lines' (array of ints), 'explanation' (string), 'suggested_code' (string), "
            "'fix_steps' (array of strings)."
        ),
        "user_prompt_template": (
            "Language: {{language}}\nError/Stack Trace:\n{{error_message}}\n\nSource Code:\n```{{language}}\n{{code}}\n```"
        ),
    },
    {
        "name": "optimization_v1",
        "task_type": "optimization",
        "version": 1,
        "system_prompt": (
            "You are a performance and software architecture specialist. Analyze the code for time/space complexity, "
            "database/query bottlenecks, memory usage, and readability. Respond strictly with valid JSON containing: "
            "'time_complexity_before', 'time_complexity_after', 'space_complexity_before', 'space_complexity_after', "
            "'optimized_code' (string), 'recommendations' (array of {title, category, impact, explanation})."
        ),
        "user_prompt_template": (
            "Language: {{language}}\nFocus: {{focus}}\n\nSource Code:\n```{{language}}\n{{code}}\n```"
        ),
    },
    {
        "name": "test_generation_v1",
        "task_type": "test_generation",
        "version": 1,
        "system_prompt": (
            "You are an expert QA automation engineer. Generate executable, comprehensive unit tests for the target "
            "framework ({{framework}}), covering positive, negative, boundary, and edge cases. "
            "Respond strictly with valid JSON containing: 'test_file_name' (string), 'test_code' (string), "
            "'test_cases' (array of {name, category, description})."
        ),
        "user_prompt_template": (
            "Language: {{language}}\nFramework: {{framework}}\nFile: {{file_path}}\n\nSource Code:\n```{{language}}\n{{code}}\n```"
        ),
    },
    {
        "name": "code_review_v1",
        "task_type": "code_review",
        "version": 1,
        "system_prompt": (
            "You are a principal engineer conducting a thorough code review. "
            "Respond strictly with valid JSON containing: 'summary' (string), 'overall_verdict' (approve|request_changes|comment), "
            "'maintainability_score' (0-100), 'comments' (array of {line_number, severity, category, comment, suggestion})."
        ),
        "user_prompt_template": (
            "Language: {{language}}\nTitle: {{title}}\n\nCode/Diff:\n```{{language}}\n{{code}}\n```"
        ),
    },
]


def seed_prompt_templates() -> int:
    for tpl in TEMPLATES:
        PromptTemplate.objects.update_or_create(name=tpl["name"], defaults=tpl)
    return len(TEMPLATES)
