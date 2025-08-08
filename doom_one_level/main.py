import math
import os
import sys
import pygame

# Application metadata
WINDOW_TITLE = "DOOM One Level"
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 600
FOV_DEGREES = 66.0
MOVE_SPEED_UNITS_PER_SEC = 3.0
ROTATE_SPEED_DEG_PER_SEC = 120.0
SPRINT_MULTIPLIER = 1.6

# Colors
COLOR_CEILING = (20, 20, 30)
COLOR_FLOOR = (35, 30, 25)
COLOR_WALL_LIGHT = (200, 200, 210)
COLOR_WALL_DARK = (140, 140, 150)
COLOR_EXIT = (80, 200, 120)
COLOR_TEXT = (240, 240, 240)

# Map legend: 0 empty, 1 wall, 2 exit
# The map is surrounded by walls; there is an exit on the far side.
WORLD_MAP_STR = [
    "1111111111111111",
    "1E00000000000001",
    "1011110111110101",
    "1000010100000101",
    "1111010101111101",
    "1001010101000001",
    "1011010101011101",
    "1000000001000001",
    "1011111101110101",
    "1000000000010101",
    "1011110111010101",
    "1000010100010101",
    "1111010111010101",
    "1E00000000000E01",
    "1000000000000001",
    "1111111111111211",
]

# Convert to numeric grid
WORLD_MAP = []
for row in WORLD_MAP_STR:
    numeric_row = []
    for ch in row:
        if ch == '1':
            numeric_row.append(1)
        elif ch == 'E' or ch == '2':
            numeric_row.append(2)
        else:
            numeric_row.append(0)
    WORLD_MAP.append(numeric_row)

MAP_HEIGHT = len(WORLD_MAP)
MAP_WIDTH = len(WORLD_MAP[0]) if MAP_HEIGHT > 0 else 0

START_POS_X = 2.5
START_POS_Y = 2.5
START_ANGLE_DEG = 0.0

ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(ASSETS_DIR, "icon.png")


def set_window_icon_if_available() -> None:
    try:
        if os.path.isfile(ICON_PATH):
            icon_surface = pygame.image.load(ICON_PATH)
            pygame.display.set_icon(icon_surface)
        else:
            # Fallback simple icon
            surface = pygame.Surface((64, 64))
            surface.fill((180, 0, 0))
            pygame.draw.rect(surface, (0, 0, 0), (8, 8, 48, 48), 6)
            pygame.display.set_icon(surface)
    except Exception:
        # Ignore icon errors
        pass


def is_blocking_tile(tile_value: int) -> bool:
    return tile_value == 1


def is_exit_tile(tile_value: int) -> bool:
    return tile_value == 2


def get_map_tile(x: int, y: int) -> int:
    if x < 0 or y < 0 or x >= MAP_WIDTH or y >= MAP_HEIGHT:
        return 1  # treat out-of-bounds as wall
    return WORLD_MAP[y][x]


def raycast(screen: pygame.Surface, player_x: float, player_y: float, player_angle_rad: float) -> None:
    screen.fill(COLOR_CEILING, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT // 2))
    screen.fill(COLOR_FLOOR, (0, SCREEN_HEIGHT // 2, SCREEN_WIDTH, SCREEN_HEIGHT // 2))

    fov_rad = math.radians(FOV_DEGREES)
    half_fov = fov_rad / 2.0

    for column in range(SCREEN_WIDTH):
        camera_x = (2 * column / float(SCREEN_WIDTH)) - 1  # range [-1, 1]
        ray_angle = player_angle_rad + math.atan(camera_x * math.tan(half_fov))

        ray_dir_x = math.cos(ray_angle)
        ray_dir_y = math.sin(ray_angle)

        map_x = int(player_x)
        map_y = int(player_y)

        delta_dist_x = abs(1.0 / ray_dir_x) if ray_dir_x != 0 else 1e30
        delta_dist_y = abs(1.0 / ray_dir_y) if ray_dir_y != 0 else 1e30

        if ray_dir_x < 0:
            step_x = -1
            side_dist_x = (player_x - map_x) * delta_dist_x
        else:
            step_x = 1
            side_dist_x = (map_x + 1.0 - player_x) * delta_dist_x

        if ray_dir_y < 0:
            step_y = -1
            side_dist_y = (player_y - map_y) * delta_dist_y
        else:
            step_y = 1
            side_dist_y = (map_y + 1.0 - player_y) * delta_dist_y

        hit = False
        side = 0  # 0: x-side, 1: y-side
        tile_value = 0

        # DDA loop
        for _ in range(128):  # fail-safe max steps
            if side_dist_x < side_dist_y:
                side_dist_x += delta_dist_x
                map_x += step_x
                side = 0
            else:
                side_dist_y += delta_dist_y
                map_y += step_y
                side = 1

            tile_value = get_map_tile(map_x, map_y)
            if is_blocking_tile(tile_value) or is_exit_tile(tile_value):
                hit = True
                break

        if not hit:
            continue

        if side == 0:
            perp_wall_dist = (map_x - player_x + (1 - step_x) / 2) / (ray_dir_x if ray_dir_x != 0 else 1e-6)
        else:
            perp_wall_dist = (map_y - player_y + (1 - step_y) / 2) / (ray_dir_y if ray_dir_y != 0 else 1e-6)

        if perp_wall_dist <= 0:
            perp_wall_dist = 0.001

        line_height = int(SCREEN_HEIGHT / perp_wall_dist)
        draw_start = max(0, -line_height // 2 + SCREEN_HEIGHT // 2)
        draw_end = min(SCREEN_HEIGHT - 1, line_height // 2 + SCREEN_HEIGHT // 2)

        if is_exit_tile(tile_value):
            color = COLOR_EXIT
        else:
            color = COLOR_WALL_DARK if side == 1 else COLOR_WALL_LIGHT

        pygame.draw.line(screen, color, (column, draw_start), (column, draw_end))


def draw_text_center(screen: pygame.Surface, text: str, size: int, color: tuple[int, int, int], y: int) -> None:
    font = pygame.font.SysFont(None, size)
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(SCREEN_WIDTH // 2, y))
    screen.blit(surf, rect)


def main() -> int:
    pygame.init()
    pygame.display.set_caption(WINDOW_TITLE)
    set_window_icon_if_available()

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    player_x = START_POS_X
    player_y = START_POS_Y
    player_angle_deg = START_ANGLE_DEG

    won = False
    win_timer_ms = 0

    while True:
        delta_ms = clock.tick(60)
        delta_sec = delta_ms / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return 0

        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            pygame.quit()
            return 0

        if not won:
            move_speed = MOVE_SPEED_UNITS_PER_SEC * (SPRINT_MULTIPLIER if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1.0)
            rotate_speed = ROTATE_SPEED_DEG_PER_SEC

            # Rotation: arrow left/right, or Q/E
            if keys[pygame.K_LEFT] or keys[pygame.K_q]:
                player_angle_deg -= rotate_speed * delta_sec
            if keys[pygame.K_RIGHT] or keys[pygame.K_e]:
                player_angle_deg += rotate_speed * delta_sec

            player_angle_rad = math.radians(player_angle_deg)
            dir_x = math.cos(player_angle_rad)
            dir_y = math.sin(player_angle_rad)

            # Perpendicular vector for strafing
            strafe_x = -dir_y
            strafe_y = dir_x

            # Movement: W/S or Up/Down
            move_forward = (keys[pygame.K_w] or keys[pygame.K_UP])
            move_backward = (keys[pygame.K_s] or keys[pygame.K_DOWN])
            strafe_left = keys[pygame.K_a]
            strafe_right = keys[pygame.K_d]

            delta_move_x = 0.0
            delta_move_y = 0.0

            if move_forward:
                delta_move_x += dir_x * move_speed * delta_sec
                delta_move_y += dir_y * move_speed * delta_sec
            if move_backward:
                delta_move_x -= dir_x * move_speed * delta_sec
                delta_move_y -= dir_y * move_speed * delta_sec
            if strafe_left:
                delta_move_x += strafe_x * move_speed * delta_sec
                delta_move_y += strafe_y * move_speed * delta_sec
            if strafe_right:
                delta_move_x -= strafe_x * move_speed * delta_sec
                delta_move_y -= strafe_y * move_speed * delta_sec

            # Collision: attempt X and Y moves separately to slide along walls
            next_x = player_x + delta_move_x
            next_y = player_y + delta_move_y

            # X axis
            if not is_blocking_tile(get_map_tile(int(next_x), int(player_y))):
                player_x = next_x
            # Y axis
            if not is_blocking_tile(get_map_tile(int(player_x), int(next_y))):
                player_y = next_y

            # Check for exit tile to win
            tile_here = get_map_tile(int(player_x), int(player_y))
            if is_exit_tile(tile_here):
                won = True
                win_timer_ms = 0

        # Render
        player_angle_rad = math.radians(player_angle_deg)
        raycast(screen, player_x, player_y, player_angle_rad)

        # Crosshair
        pygame.draw.line(screen, (240, 80, 80), (SCREEN_WIDTH // 2 - 6, SCREEN_HEIGHT // 2), (SCREEN_WIDTH // 2 + 6, SCREEN_HEIGHT // 2), 2)
        pygame.draw.line(screen, (240, 80, 80), (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 6), (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 6), 2)

        # HUD text
        draw_text_center(screen, "Arrows/QE: Turn  WASD: Move  Shift: Sprint  Esc: Quit", 20, COLOR_TEXT, 20)

        if won:
            win_timer_ms += delta_ms
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            draw_text_center(screen, "YOU WIN!", 64, (255, 230, 120), SCREEN_HEIGHT // 2 - 30)
            draw_text_center(screen, "Thanks for playing.", 28, (230, 230, 230), SCREEN_HEIGHT // 2 + 20)
            if win_timer_ms > 2200:
                pygame.display.flip()
                pygame.time.delay(400)
                pygame.quit()
                return 0

        pygame.display.flip()


if __name__ == "__main__":
    sys.exit(main())