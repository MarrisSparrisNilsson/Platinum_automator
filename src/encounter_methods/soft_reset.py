import time

from src.automation import controls
from src.core.enums import StarterNames
from src.core.Game import normalize_pixel_coords
from src.database.repositories import PokemonHuntRepository as hunt_state
from src.encounter_methods.end_encounter import soft_reset
from src.states.Hunt import HuntStateManager
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager
from src.vision.game_ui_detector import has_background_changed
from src.window.game_object_region_definitions import GAME_OBJ_PIXELS


def basic_reset(encounter_phase):
    encounter_pause_event = PauseStateManager.get_instance().get_encounter_pause_state()

    # Time until encounter detection starts after restart
    blue_start_background = (99, 99, 255)
    x, y = normalize_pixel_coords(*GAME_OBJ_PIXELS["blue_start_background_coords"])

    while True:
        encounter_pause_event.clear()  # Pauses encounter detection

        soft_reset()
        print("Soft reset")

        # Press "a" during startup
        print("Looking for blue start screen background...")
        while has_background_changed(x, y, blue_start_background):
            # while duration < encounter_detection_timer:

            if ShutdownStateManager.get_instance().is_shutting_down():
                return

            time.sleep(0.3)
            controls.a_button()
            time.sleep(0.3)

        print("Blue start screen detected.")

        controls.a_button()
        time.sleep(0.2)
        while not has_background_changed(x, y, (0, 0, 0)):
            time.sleep(1)

        print("Encounter phase starts.")
        time.sleep(0.3)

        # Finished waiting
        encounter_phase()
        if ShutdownStateManager.get_instance().is_shutting_down():
            return
        if PauseStateManager.get_instance().get_search_encounter_pause_state().is_set():
            pass


def static_pokemon_encounter_phase():
    encounter_pause_event = PauseStateManager.get_instance().get_encounter_pause_state()

    encounter_pause_event.set()  # Resumes encounter detection

    # Press "A" until static encounter starts
    while True:
        if PauseStateManager.get_instance().check_search_encounter_breakpoint(
            "Button presses is paused.",
            "\nButton presses now continues.",
        ):
            break

        if ShutdownStateManager.get_instance().is_shutting_down():
            return
        time.sleep(0.2)
        controls.a_button()


def starter_pokemon_encounter_phase():

    select_brief_case_starter()

    encounter_pause_event = PauseStateManager.get_instance().get_encounter_pause_state()
    encounter_pause_event.set()  # Resumes encounter detection

    # Press "A" through the dialog until battle starts
    while True:

        if PauseStateManager.get_instance().check_search_encounter_breakpoint(
            "Button presses is paused.",
            "\nButton presses now continues.",
        ):
            break

        if ShutdownStateManager.get_instance().is_shutting_down():
            return

        time.sleep(0.3)
        controls.a_button()


def select_brief_case_starter(starter_pokemon: str = ""):
    if starter_pokemon == "":
        starter_pokemon = HuntStateManager().get_instance().get_hunted_pokemon_name()

    controls.a_button()
    time.sleep(5)
    # Bag open -> Start pressing
    controls.a_button()
    controls.a_button()
    time.sleep(0.6)

    print(f"Selecting {starter_pokemon}...")

    # Move pointer to starter pokemon
    if starter_pokemon == StarterNames.TURTWIG.value:
        pass
    elif starter_pokemon == StarterNames.CHIMCHAR.value:
        controls.turn("d")
    elif starter_pokemon == StarterNames.PIPLUP.value:
        controls.turn("d")
        time.sleep(0.08)
        controls.turn("d")
    else:
        raise ValueError("This starter pokemon can't be chosen.")

    if ShutdownStateManager.get_instance().is_shutting_down():
        return

    time.sleep(0.2)
    # Pick starter
    controls.a_button()
    time.sleep(0.5)
    controls.a_button()
    time.sleep(3)
    print("Starter selected.")
