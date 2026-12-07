from threading import current_thread

import keyboard

from src.automation import controls, game_menu_interactions
from src.core.App import app_context
from src.core.enums import InGameMenuSlots
from src.encounter_methods import egg, end_encounter, soft_reset
from src.encounter_methods.Pokeradar.pokeradar import pokeradar
from src.states.Hunt import HuntStateManager
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager
from src.UI.CLI.SoftReset.soft_reset_menus import do_save_today
from src.vision import encounter_detector


def pokeradar_hunt(_a, _b):
    hunt_manager = HuntStateManager.get_instance()

    is_new_day = not hunt_manager.get_was_hunted_today()
    if is_new_day:
        # No reason to save if you are at the same location,
        # even if its a new day.
        if do_save_today():
            game_menu_interactions.execute_inGame_menu_action(InGameMenuSlots.SAVE)
    if ShutdownStateManager.get_instance().is_shutting_down():
        return

    encounter_detector.encounter_detection(
        search_encounter_func=pokeradar,
        end_encounter_func=end_encounter.soft_reset,
    )


def fishing_hunt(search_encounter_func, search_args):
    encounter_detector.encounter_detection(search_encounter_func, end_encounter_func=end_encounter.flee_encounter, search_args=search_args)


def egg_hunt(_a, _b):
    egg.hatch_egg()

    # encounter_detector.encounter_detection(search_encounter_func, end_encounter_func=Flee.flee_encounter, search_args=search_args)


def soft_reset_hunt(encounter_phase, _b):
    hunt_manager = HuntStateManager.get_instance()

    is_new_day = not hunt_manager.get_was_hunted_today()
    if is_new_day:
        # No reason to save if you are at the same location,
        # even if its a new day.
        if do_save_today():
            game_menu_interactions.execute_inGame_menu_action(InGameMenuSlots.SAVE)
    if ShutdownStateManager.get_instance().is_shutting_down():
        return

    encounter_detector.encounter_detection(
        search_encounter_func=lambda arg: soft_reset.basic_reset(encounter_phase),
        end_encounter_func=end_encounter.soft_reset,
    )


def regular_hunt(search_encounter_func, search_args):
    encounter_detector.encounter_detection(search_encounter_func, end_encounter_func=end_encounter.flee_encounter, search_args=search_args)


def watch_exit():
    """
    Await the escape button being pressed to signal a shutdown request.
    """
    shutdown_manager = ShutdownStateManager.get_instance()
    shutdown_event = shutdown_manager.get_state()

    keyboard.wait("esc")
    print("\nEscape was pressed!🚨")
    shutdown_event.set()  # Send Shutdown signal

    pause_manager = PauseStateManager.get_instance()

    # Clear all event locks to finish execution
    pause_manager.get_search_encounter_pause_state().set()  # Signal search encounter pause event to get out of wait states.
    pause_manager.get_encounter_pause_state().set()  # Signal encounter detection pause event to get out of wait states.

    controls.clear_movement()
    print(f"Thread: {current_thread().name} is shutting down...")
