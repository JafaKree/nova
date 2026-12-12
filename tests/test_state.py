from nova.state import NovaState


def test_state_fields():
    assert set(NovaState.__annotations__) >= {"messages", "memory", "memory_action", "stimulus"}
