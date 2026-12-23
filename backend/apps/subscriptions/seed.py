"""Seed default Free, Pro, and Team subscription plans."""
from apps.subscriptions.models import SubscriptionPlan

PLANS = [
    {
        "name": "Free",
        "slug": "free",
        "monthly_price_usd": "0.00",
        "monthly_ai_requests_limit": 100,
        "monthly_tokens_limit": 250000,
        "max_file_size_mb": 5,
        "max_projects": 10,
        "max_github_repos": 3,
        "features": ["Static analysis", "Basic AI explanations", "10 projects", "3 GitHub repos"],
    },
    {
        "name": "Pro",
        "slug": "pro",
        "monthly_price_usd": "29.00",
        "monthly_ai_requests_limit": 2500,
        "monthly_tokens_limit": 5000000,
        "max_file_size_mb": 25,
        "max_projects": 100,
        "max_github_repos": 25,
        "features": ["Full AI analysis", "Unit test sandbox", "25 GitHub repos", "PDF/JSON export"],
    },
    {
        "name": "Team",
        "slug": "team",
        "monthly_price_usd": "99.00",
        "monthly_ai_requests_limit": 15000,
        "monthly_tokens_limit": 25000000,
        "max_file_size_mb": 50,
        "max_projects": 500,
        "max_github_repos": 100,
        "features": ["Team analytics", "Code review workflows", "100 GitHub repos", "Priority support"],
    },
]


def seed_subscription_plans() -> int:
    for plan_data in PLANS:
        SubscriptionPlan.objects.update_or_create(slug=plan_data["slug"], defaults=plan_data)
    return len(PLANS)
