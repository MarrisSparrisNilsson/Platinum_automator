import time

import pytest
from pygetwindow import Win32Window

from src.core.App import app_context


@pytest.fixture
def window_state_init():
    app_context.set_window_state()
    print()

    return app_context.get_window()


@pytest.fixture
def activate_window(window_state_init):
    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)
