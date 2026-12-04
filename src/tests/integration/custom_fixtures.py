import pytest

from src.core.App import app_context


@pytest.fixture
def window_state_init():
    app_context.set_window_state()
    print()

    return app_context.get_window()
