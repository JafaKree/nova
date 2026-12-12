from nova import prompts


def test_stimulus_prompt_names_the_quiet_answer():
    text = prompts.STIMULUS.format(stimulus="A door slammed.")
    assert "A door slammed." in text and prompts.QUIET in text


def test_actions_prompt_lists_behaviors():
    text = prompts.ACTIONS.format(behaviors="follow, explore")
    assert "follow, explore" in text and "[do:" in text


def test_world_prompt():
    assert prompts.WORLD.format(summary="Alex is here.").endswith("Alex is here.")


def test_context_for_has_the_summary_and_actions_only_with_a_body():
    assert prompts.context_for("", None) == ""
    assert prompts.context_for("Alex is here.", None) == prompts.WORLD.format(summary="Alex is here.")
    with_body = prompts.context_for("", ["follow", "explore"])
    assert "explore, follow, stop" in with_body
