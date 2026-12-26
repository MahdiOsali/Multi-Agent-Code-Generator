from core.state import SharedState


def test_initial_state():

    state = SharedState()

    assert state.status == "idle"
    assert state.iteration == 0
    assert state.max_iterations == 3


def test_update():

    state = SharedState()

    state.update("project_name", "MAS")

    assert state.project_name == "MAS"


def test_history():

    state = SharedState()

    state.add_history("Test message")

    assert len(state.history) == 1
    assert state.history[0]["message"] == "Test message"


def test_invalid_attribute():

    state = SharedState()

    try:
        state.update("unknown", "value")
        assert False

    except AttributeError:
        assert True