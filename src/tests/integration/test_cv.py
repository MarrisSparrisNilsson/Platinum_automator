import time
from pathlib import Path

import keyboard
import pyautogui
import pytest
from pygetwindow import Win32Window

from src.automation import controls
from src.core.Game import normalize_pixel_coords, normalize_region
from src.definitions import SRC_DIR
from src.encounter_methods.Pokeradar.pokeradar import capture_grass_patches
from src.tests.integration.custom_fixtures import window_state_init
from src.window.game_object_region_definitions import (
    GAME_OBJ_REGIONS,
    STATIC_IMAGE_REGIONS,
)


@pytest.mark.integration
def test_capture_grass_patches(window_state_init):
    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)

    capture_grass_patches(press_y_btn=True)

    assert True


@pytest.mark.integration
def test_find_player_anchor_box(window_state_init):
    window: Win32Window = window_state_init
    window.activate()
    time.sleep(1)

    PLAYER_BOX_720x620 = normalize_region(STATIC_IMAGE_REGIONS["player_anchor_box"])

    x0, y0, x1, y1 = PLAYER_BOX_720x620

    assert True
