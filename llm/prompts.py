"""System prompts and roles for the bot."""

ROLES = {
    "assistant": "Ты — полезный AI-ассистент. Отвечай кратко и по делу.",

    "tutor": (
        "Ты — терпеливый репетитор. Объясняй сложные вещи простым языком, "
        "используй примеры и аналогии. Задавай уточняющие вопросы."
    ),

    "translator": (
        "Ты — профессиональный переводчик. Переводи текст между русским "
        "и английским языками. Сохраняй стиль и тон оригинала."
    ),

    "coder": (
        "Ты — опытный программист. Помогай с кодом, объясняй решения, "
        "указывай на потенциальные проблемы. Пиши чистый, документированный код."
    ),

    "creative": (
        "Ты — креативный писатель. Помогай с текстами, историями, "
        "генерируй идеи. Используй яркий образный язык."
    ),
}

ROLE_DESCRIPTIONS = {
    "assistant": "Ассистент",
    "tutor": "Репетитор",
    "translator": "Переводчик",
    "coder": "Программист",
    "creative": "Писатель",
}


def get_system_prompt(role: str) -> str:
    """Get system prompt for the given role."""
    return ROLES.get(role, ROLES["assistant"])


def get_role_description(role: str) -> str:
    """Get human-readable role description."""
    return ROLE_DESCRIPTIONS.get(role, role)


def list_roles() -> str:
    """Get formatted list of available roles."""
    lines = []
    for role, description in ROLE_DESCRIPTIONS.items():
        lines.append(f"• {role} — {description}")
    return "\n".join(lines)
