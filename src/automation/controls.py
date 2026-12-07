import sys
import time
from functools import wraps

import keyboard
import pyautogui

from src.core.App import app_context
from src.definitions import DEBUG_MODE
from src.window import focus

# When recording with OBS, use this key to switch (show/hide) code/emulator scene
_IS_RECORDING = False


def require_desmume_focus(func):
    if DEBUG_MODE:
        return func

    @wraps(func)
    def wrapper(*args, **kwargs):
        focus.set_window_focus()
        # print("Window focus")
        return func(*args, **kwargs)

    return wrapper


def clear_movement():
    pyautogui.keyUp("w")
    pyautogui.keyUp("a")
    pyautogui.keyUp("d")
    pyautogui.keyUp("s")
    pyautogui.keyUp("space")


@require_desmume_focus
def turn(key):
    # pyautogui.keyDown(key)
    # pyautogui.keyUp(key)
    keyboard.press(key)
    time.sleep(0.1)
    keyboard.release(key)


def down():
    # keyboard.press('s')
    pyautogui.keyDown("s")
    pyautogui.keyUp("s")


def up():
    #     keyboard.press('w')
    pyautogui.keyDown("w")
    pyautogui.keyUp("w")


def left():
    #     keyboard.press('a')
    pyautogui.keyDown("a")
    pyautogui.keyUp("a")


def right():
    #     keyboard.press('d')
    pyautogui.keyDown("d")
    pyautogui.keyUp("d")


def y_button():
    # print("Y")
    pyautogui.keyDown("b")
    pyautogui.keyUp("b")


def x_button():
    # keyboard.press('x')
    # print("X")
    pyautogui.keyDown("x")
    pyautogui.keyUp("x")


def a_button():
    # print("A")
    pyautogui.keyDown("e")
    pyautogui.keyUp("e")


def b_button():
    #     print("A")
    pyautogui.keyDown("space")
    pyautogui.keyUp("space")


def activate_run():
    pyautogui.keyDown("space")


def deactivate_run():
    pyautogui.keyUp("space")


def console_focus(pycharm=True):
    if pycharm:
        pyautogui.hotkey("alt", "4")
    else:
        pyautogui.hotkey("ctrl", "ö")

        # print("A")


def switch_tab():
    pyautogui.hotkey("alt", "tab")

    if _IS_RECORDING:
        pyautogui.keyDown("ScrollLock")
        pyautogui.keyUp("ScrollLock")


def run_btn_coords():
    # Run button: region = (2300, 1100, 550, 300)
    HORIZONTAL = True
    BTN_X = 0.75 if HORIZONTAL else 0.5
    BTN_Y = 0.88 if HORIZONTAL else 0.95

    window_width, window_height = app_context.window_size
    x = int(window_width * BTN_X)
    y = int(window_height * BTN_Y)
    return x, y


def switch_tab_DEBUG():
    if DEBUG_MODE:
        print("Debug mode tab switch!")
        switch_tab()
        time.sleep(1)
