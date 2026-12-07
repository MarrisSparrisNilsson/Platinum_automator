import threading as thread
import time

import keyboard
import pyautogui
import pytest
from pygetwindow import Win32Window

from src.automation import controls
from src.automation.actions import watch_exit
from src.automation.emulator_interactions import move, move_by_dx_dy
from src.core.enums import StarterNames
from src.encounter_methods.soft_reset import select_brief_case_starter
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager
from src.tests.integration.custom_fixtures import activate_window, window_state_init


@pytest.mark.integration
def test_move(
    window_state_init,
    movement=[
        ("a", 2),
        ("s", 2),
        ("d", 2),
    ],
):
    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)

    PauseStateManager.get_instance().get_search_encounter_pause_state().set()

    try:
        for direction, steps in movement:
            print(direction, steps)
            move(direction, steps)
        assert True
    except Exception as e:
        print(e)
        assert False


@pytest.mark.integration
def test_move_by_dx_dy(
    window_state_init,
    movements=[
        # (8, -13, True),
        # (2, 2, True),
        (8, -13, True),
        (39, 0, True),
        (0, -1, False),
        (18, 0, True),
        (11, 9, False),
        (4, 4, False),
        (25, 0, True),
    ],
    run=True,
):
    # Race to Sunnyshore city

    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)

    PauseStateManager.get_instance().get_search_encounter_pause_state().set()

    esc_btn = thread.Thread(target=watch_exit, daemon=True)
    esc_btn.start()

    try:
        for dx, dy, x_first in movements:
            move_by_dx_dy(dx, dy, x_first, run)
            if ShutdownStateManager.get_instance().is_shutting_down():
                break
        assert True
    except Exception as e:
        print(e)
        assert False

    # controls.switch_tab()


@pytest.mark.integration
def test_clear_movement(window_state_init):
    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)

    PauseStateManager.get_instance().get_search_encounter_pause_state().set()

    keyboard.press("d")
    time.sleep(1)
    controls.clear_movement()

    assert True


def test_select_brief_case_starter(
    activate_window,
    starter_pokemon=StarterNames.PIPLUP.value,
):
    select_brief_case_starter(starter_pokemon)
