from nova import prompts


def test_stimulus_prompt_names_the_quiet_answer():
    text = prompts.STIMULUS.format(stimulus="A door slammed.")
    assert "A door slammed." in text and prompts.QUIET in text


def test_actions_prompt_lists_behaviors():
    text = prompts.ACTIONS.format(behaviors="follow, explore")
    assert "follow, explore" in text and "[do:" in text


def test_world_prompt():
    assert prompts.WORLD.format(summary="Alex is here.").endswith("Alex is here.")
