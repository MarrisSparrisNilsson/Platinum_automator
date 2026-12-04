import time

from src.automation import controls
from src.core.enums import StarterNames
from src.database.repositories import PokemonHuntRepository as hunt_state
from src.encounter_methods.end_encounter import soft_reset
from src.states.Hunt import HuntStateManager
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager


def basic_reset(encounter_phase):
    encounter_pause_event = PauseStateManager.get_instance().get_encounter_pause_state()

    # Time until encounter detection starts after restart
    encounter_detection_timer = 15

    while True:
        encounter_pause_event.clear()  # Pauses encounter detection

        soft_reset()

        start_time = time.time()
        duration = 0

        # Press "a" during startup
        print(f"Waiting for startup ({encounter_detection_timer}s)")
        while duration < encounter_detection_timer:

            if ShutdownStateManager.get_instance().is_shutting_down():
                return

            time.sleep(0.3)
            controls.a_button()
            end_time = time.time()
            duration = end_time - start_time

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
    starter_pokemon = HuntStateManager().get_instance().get_hunted_pokemon_name()

    controls.a_button()
    time.sleep(4)
    # Bag open -> Start pressing
    controls.a_button()
    controls.a_button()
    time.sleep(0.7)

    # Move pointer to starter pokemon
    if starter_pokemon == StarterNames.TURTWIG.value:
        controls.left()
    elif starter_pokemon == StarterNames.CHIMCHAR.value:
        controls.turn("d")
    elif starter_pokemon == StarterNames.PIPLUP.value:
        controls.turn("d")
        time.sleep(0.2)
        controls.turn("d")
    else:
        raise ValueError("This starter pokemon can't be chosen.")

    if ShutdownStateManager.get_instance().is_shutting_down():
        return

    time.sleep(0.7)
    # Pick starter
    controls.a_button()
    time.sleep(0.5)
    controls.a_button()
    time.sleep(3)
    print("Starter selected.")

    start_time = time.time()
    duration = 0
    encounter_detection_timer = 38

    encounter_pause_event = PauseStateManager.get_instance().get_encounter_pause_state()
    encounter_pause_event.set()  # Resumes encounter detection

    # Press "A" through the dialog
    while duration < encounter_detection_timer:

        if PauseStateManager.get_instance().check_search_encounter_breakpoint(
            "Button presses is paused.",
            "\nButton presses now continues.",
        ):
            break

        if ShutdownStateManager.get_instance().is_shutting_down():
            return

        time.sleep(0.3)
        controls.a_button()
        end_time = time.time()
        duration = end_time - start_time
