import time
from pathlib import Path

import cv2
import keyboard
import pyautogui

from src.automation import controls
from src.automation.game_menu_interactions import execute_inGame_menu_action
from src.automation.game_world_interactions import move_by_dx_dy
from src.core.enums import InGameMenuSlots, UtilityItems
from src.core.Game import normalize_pixel_coords, normalize_region
from src.definitions import SRC_DIR
from src.encounter_methods.Pokeradar.find_steps import find_target_tile_steps
from src.encounter_methods.Pokeradar.grass_outline import classify_tiles
from src.encounter_methods.Pokeradar.grass_tile_diff_detection import (
    detect_changed_tiles_multi,
)
from src.encounter_methods.Pokeradar.grid_calibration import (
    auto_calibrate,
    draw_grid_check,
)
from src.utils.helpers import get_date
from src.window.game_object_region_definitions import GAME_OBJ_REGIONS

pokeradar_area_frames_location = SRC_DIR / "assets/images/local/pokeradar/pokeradar_area_frames"


def pokeradar():
    start_frame_name = "pokeradar_area_frame0.png"

    # while not keyboard.is_pressed("q"):
    is_start_phase = True
    # Start the hunt by pressing the y button (only in the start)
    press_y_btn = True

    # Use Max Repel
    execute_inGame_menu_action(
        InGameMenuSlots.BAG,
        [UtilityItems.MAX_REPEL],
    )
    use_repel = True

    steps = 0
    while True:
        capture_grass_patches(press_y_btn)
        press_y_btn = False
        start_frame = cv2.imread(str(pokeradar_area_frames_location / start_frame_name))

        if is_start_phase or get_date("%H:%M") >= "17:00":
            grid, info = auto_calibrate(start_frame, anchor=(360, 285))
            print(info)
            draw_grid_check(start_frame, grid)  # writes grid_check.png to eyeball it
            is_start_phase = False

        grass_map = classify_tiles(start_frame, grid=grid)  # frame = BGR screenshot, player standing still

        before_frames = [start_frame]  # or a single frame
        after_frames = [cv2.imread(f"{pokeradar_area_frames_location} / pokeradar_area_frame{num}.png") for num in range(1, 26)]

        changes = detect_changed_tiles_multi(
            before_frames,
            after_frames,
            min_vote=0.6,
            ignore={(0, 0)},
        )

        # TODO: Changes should contain "gras type".
        """
        We have: 
        - Type 1 (normal dark grass)
        - Type 2 (normal light grass)
        - Type 3 (shiny grass)
        """

        shaking_tiles = [change["offset"] for change in changes]

        # Target = first shaking tile 4 tiles away that is not on the edge
        target_grass_tile = None
        for offset in shaking_tiles:
            offset_x, offset_y = offset
            if abs(offset_x) != 4 and abs(offset_y) != 4 and not is_start_phase:
                continue
            if offset in grass_map.edge and not is_start_phase:
                print(f"Edge grass tile detected at offset: ({offset_x}, {offset_y})")
                continue
            # Offset must be 4 tiles away except in the start
            if offset in grass_map.valid_grass:
                print(f"Target grass located at: {offset}")
                target_grass_tile = offset
                break

        # Never step on any other shaking tile
        avoid_tiles = [offset for offset in shaking_tiles if offset != target_grass_tile]

        # Fewer than 4 found: one could be hidden behind the player's head, so don't go up
        block_up = len(shaking_tiles) < 4
        if block_up:
            print("Not all 4 shaking grass tiles were detected. Moving UP is risky so it will be blocked.")

        if target_grass_tile is None:
            print("No valid grass tile found 4 tiles away. Need to find a safe zone and recharge radar.")

            while steps < 50:
                steps += 1
                move_by_dx_dy(0, 1, x_first=True, run=True, use_repel=use_repel)
                time.sleep(0.1)

            continue

        blocked = set(avoid_tiles)
        if block_up:
            blocked.add((0, -1))

        route = find_target_tile_steps(target_grass_tile, blocked, grass_map.grass)
        if route is None:
            print("No safe route to the target. Need to recharge radar.")
            break

        print(f"Route to {target_grass_tile}: {route}")
        for step_dx, step_dy in route:
            move_by_dx_dy(step_dx, step_dy, x_first=True, run=False, use_repel=use_repel)
            steps += 1

        # ==========================================================

        # block_up = False
        # target_grass_tile = None
        # avoid_tiles = []

        # for change in changes:
        #     offset = change["offset"]
        #     offset_x, offset_y = offset

        #     # TODO: Look for shiny grass tiles and prioritize them over normal grass tiles

        #     # Take the first best shaking grass 4 tiles away and make sure its not an edge grass tile
        #     if abs(offset_x) == 4 or abs(offset_y) == 4:
        #         if offset in grass_map.edge:
        #             print(f"Edge grass tile detected at offset: ({offset_x}, {offset_y})")
        #             avoid_tiles.append(offset)
        #             continue
        #         if offset in grass_map.valid_grass:
        #             print(f"Target grass located at: {offset}")
        #             target_grass_tile = offset

        #     else:
        #         avoid_tiles.append(offset)

        # if len(avoid_tiles) < 4:
        #     print("Not all 4 shaking grass tiles were detected. Moving UP is risky so it will be blocked.")
        #     block_up = True

        # if target_grass_tile is None:
        #     print("No valid grass tile found 4 tiles away. Need to find a safe zone and recharge radar.")
        #     # Implement logic to find a safe zone and recharge radar
        #     # Move away to a straight line where unwanted grass tiles are not present
        #     # and run back and forth until the radar is recharged.
        #     # Then continue the loop to find a valid grass tile.
        #     # For now, we will just print a message and break the loop
        #     break
        # else:
        #     shaking_grass_tiles = {change["offset"] for change in changes}
        #     goal, route = plan(shaking_grass_tiles)

        #     movement = []
        #     dx, dy = target_grass_tile

        #     x_step = 1 if dx > 0 else -1
        #     y_step = 1 if dy > 0 else -1

        #     # fmt: off
        #     grass_quadrant = [(q_dx, q_dy)
        #                         for q_dx in range(-x_step, dx, x_step)
        #                         for q_dy in range(-y_step, dy, y_step)
        #                         if (q_dx, q_dy) in grass_map.grass]

        #     if block_up:
        #         grass_quadrant.remove((0, -1))  # Remove possibility of player going up

        #     filtered_grass_quadrant = grass_quadrant.copy()
        #     for tile in grass_quadrant:
        #         if tile in avoid_tiles:
        #             filtered_grass_quadrant.remove(tile)

        #     # Do inner iteration of x first to fit the logic
        #     for y in range(0, dy, y_step):
        #         for x in range(0, dx, x_step):
        #             if (x, y) in avoid_tiles:
        #                 print(f"Avoid tile at: ({x}, {y})")
        #                 continue
        #             movement.append(("d", 1))  # Move right

        #     # Going up is allowed if all shaking grass tiles have been found and
        #     if not block_up and dy <= 0:
        #         # Move to target grass tile
        #         controls.move_by_dx_dy(dx, dy, x_first=True, run=True)

        # for tile in avoid_tiles:
        #     print(f"Grass tile to avoid: {tile}")

        # ==========================================================

        # while - begin
        # Press b

        # --- Locate 1st grass patch to follow ---
        # Out of the maximum 4 patches that can spawn,
        # locate the furthest away grass patch of the same type (4 tiles away)
        # if it is an edge grass -> continue
        # elseif no grass patch of the same type was spotted 4 tiles away ->
        # - Find_safe_zone()
        # - Recharge_radar() (Run back and forth x steps in a safe direction and length until it's recharged.)
        # else -> break (Valid grass patch was located)

        # while - end

        # Walk into that grass patch

        # Faint pokemon


def capture_grass_patches(press_y_btn=False):
    # Capture initial state
    x, y, w, h = normalize_region(GAME_OBJ_REGIONS["pokeradar_area"])
    imageFilename = pokeradar_area_frames_location / "pokeradar_area_frame0.png"
    pyautogui.screenshot(imageFilename, region=(x, y, w, h))

    capture_window = 1.5  # Seconds
    frame_counter = 1
    start_time = time.time()
    duration = 0

    if press_y_btn:
        controls.y_button()

    """
    WARNING: In case something goes wrong with the stopping condition,
            it will produce a lot of images...
    """
    while duration < capture_window:

        imageFilename = pokeradar_area_frames_location / f"pokeradar_area_frame{frame_counter}.png"
        pyautogui.screenshot(imageFilename, region=(x, y, w, h))

        frame_counter += 1
        elapse_time = time.time()
        duration = elapse_time - start_time
