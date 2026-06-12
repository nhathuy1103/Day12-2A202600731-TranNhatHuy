"""Offline mock LLM used by the final project."""


def ask(question: str) -> str:
    normalized = question.lower()
    if "docker" in normalized:
        return "Docker packages an application and its dependencies into a portable container."
    if "deploy" in normalized:
        return "Deployment makes an application available in a target environment such as Railway."
    return f"Mock agent received: {question}"
