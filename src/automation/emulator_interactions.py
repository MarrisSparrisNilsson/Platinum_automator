import time

import keyboard
import pyautogui

from src.automation import controls
from src.automation.controls import a_button, require_desmume_focus
from src.automation.game_menu_interactions import check_repel_status
from src.core.enums import LCDLayoutOptions
from src.core.Game import game_context
from src.states.Hunt import HuntStateManager
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager
from src.vision.game_ui_detector import (
    dialog_is_open,
)
from src.window.game_object_region_definitions import GAME_OBJ_PIXELS


@controls.require_desmume_focus
def use_registered_key_item():
    game_context.set_dialog_pixels()
    controls.b_button()  # Get out of potential dialog block
    controls.y_button()  # Use registered item
    time.sleep(0.5)

    # If dialog is shown immediately after using the item, assume it's not used in an appropriate location
    if dialog_is_open():
        raise EnvironmentError()


@require_desmume_focus
def move(key: str, steps=1, run=False, use_repel=False):
    """
    Move the player by turning (steps=0), walking (steps>0) or running (run=True)

    key: Movement key ("a", "w", "d", "s").
    steps: How many steps.
    run: Run is active (True/False).
    """
    # switch_tab_DEBUG()
    PauseStateManager.get_instance().check_search_encounter_breakpoint()  # Ensure moving has the green light without any pause messages
    if steps == 0:  # Don't bother with turn movements
        if ShutdownStateManager.get_instance().is_shutting_down():
            return
        if run:
            return

    # Circular movements
    move_keys = ["a", "w", "d", "s"]
    if not key in move_keys:
        raise ValueError("Invalid movement key")

    # print(f"{steps} step(s): {key}")
    # start = time.time()

    if steps == 0:  # Bey-blade
        keyboard.press(key)
        time.sleep(0.05)  # Turn time
    else:

        if run:
            keyboard.press("space")

        # We need a for loop in order to be able to check for shutdowns,
        # pause states and repel status during the movement
        for _ in range(steps):
            keyboard.press(key)

            if run:
                time.sleep(0.1344558)  # Run time (TESTED)
            else:
                time.sleep(0.267)  # Walk time (~TESTED)

            if ShutdownStateManager.get_instance().is_shutting_down():
                keyboard.release(key)
                if run:
                    keyboard.release("space")
                return

            # Check if a new repel needs to be activated after moving, and we should continue fishing instead of walking
            if use_repel:
                check_repel_status()

            PauseStateManager.get_instance().check_search_encounter_breakpoint()  # Ensure moving has the green light without any pause messages
            # time.sleep(0.05)  # Step time

        # time.sleep(0.08 * steps)  # Walk time

    keyboard.release(key)

    if run:
        keyboard.release("space")

    # TODO: Update with new Game_context class
    HuntStateManager.get_instance().set_facing_direction(key)

    # TODO: IS THIS TIMEOUT REALLY NEEDED?
    # if not run:
    #     time.sleep(0.1)  # Don't touch

    # time.sleep(0.5)  # Don't touch
    # end = time.time()
    # print(f"Step active for: {end - start}s")
    # switch_tab_DEBUG()


def move_by_dx_dy(dx: int, dy: int, x_first: bool = True, run=False, use_repel=False):
    """
    (dx, dy): destination offset, e.g. (-2, 2) -> move (2x left + 2x down).
    (-2, 2) -> movement = [("a", 2), ("s", 2)]
    """
    movement = []
    if dx < 0:
        movement.append(("a", abs(dx)))  # LEFT
    else:
        movement.append(("d", abs(dx)))  # RIGHT

    if dy < 0:
        movement.append(("w", abs(dy)))  # UP
    else:
        movement.append(("s", abs(dy)))  # DOWN

    if not x_first:
        movement.reverse()

    for key, steps in movement:
        print(key, steps)
        move(key, steps, run, use_repel)


def move_by_key_idx(move_key_idx: int, distance: int):
    """
    (move_key_idx, distance): movement specified by an index and how far.
    """
    # Circular movements
    move_dirs = ["a", "w", "d", "s"]
    key = move_dirs[move_key_idx]

    move(key, distance)


@require_desmume_focus
def in_game_click():
    pyautogui.mouseDown()
    time.sleep(0.1)
    pyautogui.mouseUp()


@require_desmume_focus
def click_coord(x, y):
    pyautogui.moveTo(x, y)
    time.sleep(0.1)
    in_game_click()


@require_desmume_focus
def surf():
    for _ in range(7):
        time.sleep(0.5)
        a_button()


def switch_LCD_layout(layout_type: LCDLayoutOptions):
    click_coord(*GAME_OBJ_PIXELS["emulator_view_btn"])
    time.sleep(0.1)
    pyautogui.moveTo(*GAME_OBJ_PIXELS["LCD_layout"])
    time.sleep(0.1)
    pyautogui.moveTo(*GAME_OBJ_PIXELS["LCD_option"], duration=0.2)

    option = (
        GAME_OBJ_PIXELS["LCD_option"][0],
        GAME_OBJ_PIXELS["LCD_option"][1] + layout_type.value * GAME_OBJ_PIXELS["LCD_option_offset"],
    )
    pyautogui.moveTo(
        *option,
        duration=0.2,
    )
    click_coord(*option)
    #     return True
    # return False
