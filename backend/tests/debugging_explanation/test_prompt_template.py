"""Test prompt template rendering replaces variables."""
from apps.ai_engine.models import PromptTemplate


def test_prompt_template_rendering(seeded_rbac):
    tpl = PromptTemplate.objects.get(name="code_explanation_v1")
    rendered = tpl.render_user_prompt(level="beginner", language="python", code="print(1)")
    assert "beginner" in rendered
    assert "print(1)" in rendered
