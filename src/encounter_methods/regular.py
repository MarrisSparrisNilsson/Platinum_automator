import random
import time

import keyboard

from src.automation import game_world_interactions
from src.states.Pause import PauseStateManager
from src.states.Shutdown import ShutdownStateManager


def walk_random(_):
    last_dir = 10  # Starts as a value with no direction representation

    while True:
        PauseStateManager.get_instance().check_search_encounter_breakpoint("Walking is paused.", "Walking now continues:")

        if ShutdownStateManager.get_instance().is_shutting_down():
            return

        random_dir = random.randint(0, 3)
        if last_dir == random_dir:
            print(f"Duplicate:   ({random_dir})")
            random_dir -= 1  # Prevents the same consecutive walking direction
        last_dir = random_dir

        random_steps = random.randint(1, 4)
        game_world_interactions.move_by_key_idx(random_dir, random_steps)


def lets_try_spinning(steps):
    print("Character is spinning")

    # Resume encounter detection
    PauseStateManager().get_instance().get_encounter_pause_state().set()

    while True:
        for move_key_idx in range(4):
            PauseStateManager.get_instance().check_search_encounter_breakpoint("Spinning is paused.", "Spinning now continues:")
            if ShutdownStateManager.get_instance().is_shutting_down():
                return

            game_world_interactions.move_by_key_idx(move_key_idx, steps)


def walk_straight_down(steps=1):
    start = time.time()
    keyboard.press("s")
    time.sleep(0.25 * steps)
    keyboard.release("s")
    end = time.time()
    print(end - start)
