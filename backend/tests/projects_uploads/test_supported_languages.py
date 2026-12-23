"""Test language detection across all supported programming languages."""
from apps.projects.models import SUPPORTED_LANGUAGES


def test_supported_languages_mapping():
    expected = {
        ".py": "python", ".java": "java", ".js": "javascript", ".ts": "typescript",
        ".c": "c", ".cpp": "cpp", ".cs": "csharp", ".php": "php",
        ".go": "go", ".rs": "rust", ".rb": "ruby", ".kt": "kotlin",
        ".swift": "swift", ".html": "html", ".css": "css", ".sql": "sql",
    }
    for ext, lang in expected.items():
        assert SUPPORTED_LANGUAGES[ext] == lang
