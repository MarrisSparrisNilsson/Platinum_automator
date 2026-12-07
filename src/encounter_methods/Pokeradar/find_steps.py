from collections import deque

# right, left, down, up  (horizontal first, y grows downwards)
DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def sign(n):
    return (n > 0) - (n < 0)


def tiles_along(segments):
    """
    Every tile stepped on (start tile excluded) when walking the segments in order.
    A segment (dx, dy) is walked x first, then y - just like move_by_dx_dy(x_first=True).
    """
    x, y = 0, 0
    tiles = []
    for seg_dx, seg_dy in segments:
        for _ in range(abs(seg_dx)):
            x += sign(seg_dx)
            tiles.append((x, y))
        for _ in range(abs(seg_dy)):
            y += sign(seg_dy)
            tiles.append((x, y))
    return tiles


def find_target_tile_steps(target: tuple, blocked: set, walkable: set):
    """
    Route from the player (0, 0) to `target`, as a list of straight moves.
        [(3, -4)]                      -> x first, then y (a single move_by_dx_dy call)
        [(0, -4), (3, 0)]              -> y first, then x
        [(-1, 0), (0, -4), (4, 0)]     -> detour around the blocked tiles
    Returns None if the target can't be reached.

    target   : (dx, dy) of the grass tile we want to step on
    blocked  : tiles we must not step on (the other shaking grass tiles, ...)
    walkable : tiles we are allowed to walk on (grass_map.grass)
    """
    dx, dy = target
    walkable = walkable | {(0, 0), target}

    def is_free(tile):
        return tile in walkable and tile not in blocked

    # 1. Simplest case: x first, then y
    if all(is_free(tile) for tile in tiles_along([(dx, 0), (0, dy)])):
        return [(dx, dy)]

    # 2. Next simplest: y first, then x
    if all(is_free(tile) for tile in tiles_along([(0, dy), (dx, 0)])):
        return [(0, dy), (dx, 0)]

    # 3. Both are blocked. Flood fill outwards from the target and write down
    #    how many steps every free tile is away from it.
    steps_to_target = {target: 0}
    queue = deque([target])
    while queue:
        x, y = queue.popleft()
        for step_x, step_y in DIRECTIONS:
            neighbor = (x + step_x, y + step_y)
            if neighbor in steps_to_target or not is_free(neighbor):
                continue
            steps_to_target[neighbor] = steps_to_target[(x, y)] + 1
            queue.append(neighbor)

    if (0, 0) not in steps_to_target:
        return None  # the player is boxed in

    # 4. Walk "downhill" from the player: every step must get one step closer.
    #    Keep going in the same direction when possible so we turn as little as we can.
    x, y = 0, 0
    direction = None
    steps = []
    while (x, y) != target:
        closer = [d for d in DIRECTIONS if steps_to_target.get((x + d[0], y + d[1])) == steps_to_target[(x, y)] - 1]
        if direction not in closer:
            direction = closer[0]
        x, y = x + direction[0], y + direction[1]
        steps.append(direction)

    # 5. Merge consecutive steps in the same direction: [(0,-1),(0,-1),(1,0)] -> [(0,-2),(1,0)]
    route = []
    for step_x, step_y in steps:
        same_direction = route and (route[-1][0] * step_x > 0 or route[-1][1] * step_y > 0)
        if same_direction:
            route[-1] = (route[-1][0] + step_x, route[-1][1] + step_y)
        else:
            route.append((step_x, step_y))
    return route
