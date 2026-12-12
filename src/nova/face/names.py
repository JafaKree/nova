"""Checks mood and reaction names before they reach a screen."""


def check_name(name: str, known: dict) -> None:
    if name not in known:
        raise ValueError(f"unknown name: {name}")
