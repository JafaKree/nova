"""Functional prompt text: how the mind is told about the world and its body.

Personality lives in persona.md. These lines only explain the mechanics.
"""

QUIET = "[quiet]"

NO_OLLAMA = "I can't reach my language model right now."

WORLD = "What you can tell right now: {summary}"

STIMULUS = (
    "Nobody spoke to you. Something happened: {stimulus}\n"
    f"Reply with what you would say out loud, or reply exactly {QUIET} to stay silent. "
    "Staying silent is often right."
)

ACTIONS = (
    "You have a body that can move. To act, put one line on its own: [do: <behavior> <goal>]. "
    "Behaviors: {behaviors}. Examples: [do: follow Alex], [do: go_to_sound], [do: stop]. "
    "Keep the spoken part short and say what you're doing."
)


def context_for(summary: str, behaviors: list[str] | None) -> str:
    """The extra system text the chat model sees: the world summary, and actions if there is a body."""
    parts = [WORLD.format(summary=summary)] if summary else []
    if behaviors is not None:
        parts.append(ACTIONS.format(behaviors=", ".join(sorted([*behaviors, "stop"]))))
    return "\n".join(parts)
