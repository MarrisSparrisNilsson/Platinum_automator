import threading as thread

# import cv2
import time

import pyautogui

from src.audio.sound_player import play_sound
from src.automation import controls
from src.automation.emulator_interactions import switch_LCD_layout
from src.core.App import app_context
from src.core.enums import HuntMode, LCDLayoutOptions, SoftResetTypes
from src.core.Game import normalize_pixel_coords
from src.database.repositories import PokemonHuntRepository as hunt_db
from src.encounter_methods.end_encounter import flee_encounter
from src.states.Hunt import HuntStateManager
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager
from src.vision.battle_detector import (
    find_pokemon_battle_box,
    find_sparkles,
    was_target_pokemon_found,
)
from src.window.focus import find_pause_and_resume
from src.window.game_object_region_definitions import GAME_OBJ_PIXELS


def is_exclamation_mark(x, y) -> bool:
    # TODO: Improve this function to capture/recognize the actual image of exclamation mark popup. Pixels could be inconsistent.
    # Match against red exclamation mark color
    return pyautogui.pixelMatchesColor(x, y, (255, 66, 0))


def find_exclamation_mark() -> bool:
    exc_points = {
        "w": normalize_pixel_coords(*GAME_OBJ_PIXELS["excl_middle_up"]),
        "a": normalize_pixel_coords(*GAME_OBJ_PIXELS["excl_left"]),
        "s": normalize_pixel_coords(*GAME_OBJ_PIXELS["excl_middle_down"]),
        "d": normalize_pixel_coords(*GAME_OBJ_PIXELS["excl_right"]),
    }

    direction = HuntStateManager.get_instance().get_facing_direction()

    try:
        x, y = exc_points[direction]
        pyautogui.moveTo(x, y)
    except ValueError:
        direction = ""

    # Search in all the fishing directions if not specified
    if direction == "":
        for p in exc_points.values():
            x, y = p
            if is_exclamation_mark(x, y):
                return True
        return False
    else:
        return is_exclamation_mark(x, y)


def get_encounter_pixels() -> tuple[tuple[int, int], tuple[int, int]]:
    window_width, window_height = app_context.window_size

    pixel_one = (
        int(window_width * 0.25),
        int(window_height * 0.50),
    )

    pixel_two = (
        int(window_width * 0.75),
        int(window_height * 0.50),
    )

    return normalize_pixel_coords(*pixel_one), normalize_pixel_coords(*pixel_two)


def has_encounter_started(pixel_one: tuple[int, int], pixel_two: tuple[int, int]):
    pixel_screen_one_is_black = pyautogui.pixelMatchesColor(*pixel_one, (0, 0, 0))
    pixel_screen_two_is_black = pyautogui.pixelMatchesColor(*pixel_two, (0, 0, 0))

    if app_context.is_one_lcd():
        screen_pixels = pixel_screen_one_is_black
    else:
        screen_pixels = pixel_screen_one_is_black and pixel_screen_two_is_black

    time.sleep(0.1)
    if screen_pixels:
        encounters = hunt_db.increment_encounters(HuntStateManager.get_instance().get_hunt_id())

        print(f"\n\nEncounter #{encounters} started!👊💥")
        return True
    else:
        return False


@controls.require_desmume_focus
def encounter_detection(
    search_encounter_func,
    end_encounter_func,
    search_args=None,
    flee_from_shiny=False,
):
    if not callable(search_encounter_func) and not callable(end_encounter_func):
        print("Missing encounter functions.")
        exit(-1)

    time.sleep(1)
    find_pause_and_resume()

    p1, p2 = get_encounter_pixels()

    pause_manager = PauseStateManager.get_instance()
    # Pause current encounter_detection_thread until search_encounter_thread has started
    encounter_pause_event = pause_manager.get_encounter_pause_state()
    encounter_pause_event.clear()

    # Resume search function without any blocking
    pause_search_encounter_event = pause_manager.get_search_encounter_pause_state()
    pause_search_encounter_event.set()

    search_encounter_thread = thread.Thread(
        target=search_encounter_func,
        name="___search_encounter_thread___",
        args=[search_args],
        daemon=True,
    )
    search_encounter_thread.start()

    hunt_manager = HuntStateManager.get_instance()
    pokemon_name = hunt_manager.get_hunted_pokemon_name()
    hunt_id = hunt_manager.get_hunt_id()
    hunt_mode = hunt_manager.get_hunt_mode()

    is_starter_hunt = hunt_manager.is_starter_hunt()
    is_radar_hunt = is_soft_reset_hunt = False

    if hunt_mode == HuntMode.SOFT_RESET.value:
        is_soft_reset_hunt = True
    elif hunt_mode == HuntMode.POKERADAR.value:
        is_radar_hunt = True

    shiny_is_found = False
    while not shiny_is_found:
        target_found = False
        PauseStateManager.get_instance().check_encounter_detection_breakpoint()

        if ShutdownStateManager.get_instance().is_shutting_down():
            return

        if has_encounter_started(p1, p2):
            pause_search_encounter_event.clear()  # Pauses search_encounter_func
            controls.clear_movement()  # Stops movement / button presses

            find_pokemon_battle_box(is_starter_hunt)

            if ShutdownStateManager.get_instance().is_shutting_down():
                return

            # Read pokemon encounter name
            if not is_soft_reset_hunt:
                target_found = was_target_pokemon_found(pokemon_name)

            if target_found or is_soft_reset_hunt:
                if not is_soft_reset_hunt:
                    play_sound("Level-up.mp3")
                hunt_manager.set_target_pokemon_found()
                target_encounters = hunt_db.increment_target_encounters(hunt_id)
                print(f"{pokemon_name} #{target_encounters}!")

            shiny_is_found = find_sparkles(is_starter_hunt)

            if ShutdownStateManager.get_instance().is_shutting_down():
                return

            if shiny_is_found:
                print(f"Congratulations! You found a shiny{f' {pokemon_name}' if target_found or is_soft_reset_hunt else ''}!✨")
                play_sound("shiny-pokemon.mp3", volume=0.5)
                if target_found or is_soft_reset_hunt:
                    play_sound("Congratulations.mp3", volume=0.5, block=True)
                    hunt_db.finish_hunt(hunt_id)
                time.sleep(1)

                # --- Shiny tests (Commented/False by default) ---
                if not flee_from_shiny:
                    if app_context.is_one_lcd():
                        switch_LCD_layout(LCDLayoutOptions.HORIZONTAL)
                    return  # Exit encounter_detection loop and function
                else:
                    shiny_is_found = False
                    print("Fleeing from shiny!🏃‍♂️💨")
                    time.sleep(1)
                # -----------------------------------------

            # Pokeradar chain break
            if not target_found and is_radar_hunt:
                flee_encounter()
            else:
                end_encounter_func()
            pause_search_encounter_event.set()  # Resumes search_encounter_func
