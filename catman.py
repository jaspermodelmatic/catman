import pygame
import random
import sys
import os
from enum import Enum
import math

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
CELL_SIZE = 20  # Smaller cells to match classic size
MAZE_WIDTH = 28
MAZE_HEIGHT = 30  # Updated to match actual maze height
FPS = 10

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
BLUE = (33, 33, 255)  # Classic Pac-Man blue
PINK = (255, 192, 203)
ORANGE = (255, 182, 85)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)

# Ghost (mouse) behavior settings tuned to mirror Pac-Man pacing
SCATTER_CORNERS = {
    "red": (MAZE_WIDTH - 2, 0),
    "pink": (1, 0),
    "blue": (MAZE_WIDTH - 2, MAZE_HEIGHT - 1),
    "orange": (1, MAZE_HEIGHT - 1)
}
MOUSE_RELEASE_THRESHOLDS = {
    "red": 0,
    "pink": 30,
    "blue": 60,
    "orange": 90
}
FRIGHTENED_DURATION = FPS * 10  # 10 seconds - enough time to catch mice
FRIGHTENED_BLINK_START = FPS * 7  # Start blinking with 3 seconds left

# Sound effects
try:
    CHOMP_SOUND = pygame.mixer.Sound("sounds/chomp.wav")
    POWER_SOUND = pygame.mixer.Sound("sounds/power.wav")
    DEATH_SOUND = pygame.mixer.Sound("sounds/death.wav")
    EAT_MOUSE_SOUND = pygame.mixer.Sound("sounds/eat_mouse.wav")
    WIN_SOUND = pygame.mixer.Sound("sounds/win.wav")
    GAME_OVER_SOUND = pygame.mixer.Sound("sounds/game_over.wav")
except:
    # Create dummy sound objects if sound files are not found
    CHOMP_SOUND = pygame.mixer.Sound(buffer=b'')
    POWER_SOUND = pygame.mixer.Sound(buffer=b'')
    DEATH_SOUND = pygame.mixer.Sound(buffer=b'')
    EAT_MOUSE_SOUND = pygame.mixer.Sound(buffer=b'')
    WIN_SOUND = pygame.mixer.Sound(buffer=b'')
    GAME_OVER_SOUND = pygame.mixer.Sound(buffer=b'')

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

class Cat:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.queued_direction = None  # Store the player's intended direction
        self.speed = 1
        self.powered = False
        self.power_timer = 0
        self.mouth_open = True
        self.mouth_timer = 0
        self.pixel_x = x * CELL_SIZE
        self.pixel_y = y * CELL_SIZE
        self.sprite_error = None
        # Load cat sprite and scale it to fit the cell size
        try:
            if not os.path.exists("sprites/cat.png"):
                raise FileNotFoundError("Cat sprite 'sprites/cat.png' not found")
            self.sprite = pygame.image.load("sprites/cat.png").convert_alpha()
            # Scale to be larger than one cell for better visibility
            sprite_size = int(CELL_SIZE * 2)  # 40 pixels (2x CELL_SIZE)
            original_size = self.sprite.get_size()
            self.sprite = pygame.transform.scale(self.sprite, (sprite_size, sprite_size))
            # Load red version for powered state
            try:
                self.powered_sprite = pygame.image.load("sprites/cat_red.png").convert_alpha()
                self.powered_sprite = pygame.transform.scale(self.powered_sprite, (sprite_size, sprite_size))
            except:
                # Fallback to red overlay if red sprite not found
                self.powered_sprite = self.sprite.copy()
                red_overlay = pygame.Surface(self.powered_sprite.get_size()).convert_alpha()
                red_overlay.fill((255, 0, 0, 128))
                self.powered_sprite.blit(red_overlay, (0, 0))
            print(f"Loaded cat sprite: Original size {original_size}, scaled to {sprite_size}x{sprite_size}")
        except Exception as e:
            self.sprite_error = f"Failed to load cat sprite: {str(e)}"
            print(f"Warning: {self.sprite_error}")
            self.sprite = None
            self.powered_sprite = None
        
    def change_direction(self, new_direction, maze):
        # Store the intended direction even if we can't turn yet
        self.queued_direction = new_direction
        # If we can turn now, do it immediately
        if self.can_move(new_direction, maze):
            self.next_direction = new_direction
            self.queued_direction = None
            
    def can_move(self, direction, maze):
        # Check if the cat can move in the given direction
        dx, dy = direction.value
        # Use rounded current position for tile-based movement
        current_x = round(self.x)
        current_y = round(self.y)
        next_x = current_x + dx
        next_y = current_y + dy

        # Allow horizontal wrapping at tunnel row (y=14)
        if next_y == 14 and (next_x < 0 or next_x >= MAZE_WIDTH):
            return True

        # Check maze boundaries and walls
        if 0 <= next_x < MAZE_WIDTH and 0 <= next_y < MAZE_HEIGHT:
            return maze[next_y][next_x] != '#'
        return False
        
    def is_center_of_tile(self):
        # Check if we're close to the center of a tile
        return (abs(self.x - round(self.x)) < 0.1 and 
                abs(self.y - round(self.y)) < 0.1)
        
    def move(self, maze):
        # Snap to tile center when close enough to prevent drift
        if self.is_center_of_tile():
            self.x = round(self.x)
            self.y = round(self.y)

        # Try to move in queued_direction if we're at a tile center
        if self.queued_direction and self.is_center_of_tile():
            if self.can_move(self.queued_direction, maze):
                self.next_direction = self.queued_direction
                self.queued_direction = None

        # Try to move in next_direction
        if self.can_move(self.next_direction, maze):
            self.direction = self.next_direction

        # Move in current direction if possible
        if self.can_move(self.direction, maze):
            dx, dy = self.direction.value
            self.x += dx
            self.y += dy
            
        # Update mouth animation
        self.mouth_timer += 1
        if self.mouth_timer >= 5:  # Faster animation
            self.mouth_open = not self.mouth_open
            self.mouth_timer = 0
            
        # Update power timer (synced with FRIGHTENED_DURATION)
        if self.powered:
            self.power_timer += 1
            if self.power_timer >= FRIGHTENED_DURATION:
                self.powered = False
                self.power_timer = 0

    def draw(self, screen, offset_x, offset_y):
        # Draw cat using sprite if available, otherwise fallback to circle
        current_sprite = self.powered_sprite if self.powered else self.sprite
        if current_sprite:
            sprite_x = self.x * CELL_SIZE + offset_x - CELL_SIZE // 4  # Center the sprite
            sprite_y = self.y * CELL_SIZE + offset_y - CELL_SIZE // 4
            screen.blit(current_sprite, (sprite_x, sprite_y))
        else:
            # Fallback to circle drawing
            cat_color = (255, 0, 0) if self.powered else (255, 200, 0)
            pygame.draw.circle(screen, cat_color,
                             (self.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                              self.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                             CELL_SIZE // 2)

    def reset_position(self):
        """Restore the classic spawn location and basic movement intent."""
        self.x = 14
        self.y = 23
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.queued_direction = None
        self.powered = False
        self.power_timer = 0

class Mouse:
    def __init__(self, x, y, color, scatter_target=None, release_threshold=None):
        self.x = x
        self.y = y
        self.start_pos = (x, y)
        self.color = color
        self.direction = Direction.LEFT if color in ("red", "orange") else Direction.RIGHT
        self.start_direction = self.direction
        self.speed = 0.95  # Feels closer to Pac-Man ghost pacing
        self.frightened_speed = 0.6
        self.eaten_speed = 1.2
        self.state = "scatter"  # scatter, chase, frightened, eaten
        self.previous_mode = "scatter"
        self.state_timer = 0
        self.in_pen = True
        self.has_left_pen_once = False
        wait_range = (60, 150) if self.has_left_pen_once else (20, 60)
        self.pen_timer = random.randint(*wait_range)
        self.scatter_target = scatter_target or SCATTER_CORNERS.get(color, (1, 1))
        default_threshold = MOUSE_RELEASE_THRESHOLDS.get(color, 0)
        self.release_threshold = release_threshold if release_threshold is not None else default_threshold
        self.base_release_threshold = self.release_threshold
        self.pending_mode = "scatter"
        self.frightened_blink = False
        # Load mouse sprite
        try:
            self.sprite = pygame.image.load(f"sprites/mouse_{color}.png").convert_alpha()
            self.sprite = pygame.transform.scale(self.sprite, (CELL_SIZE, CELL_SIZE))
            # Load frightened version (dark blue sprite)
            try:
                self.frightened_sprite = pygame.image.load(f"sprites/mouse_{color}_dark_blue.png").convert_alpha()
                self.frightened_sprite = pygame.transform.scale(self.frightened_sprite, (CELL_SIZE, CELL_SIZE))
            except:
                # Fallback to blue overlay if dark blue sprite not found
                self.frightened_sprite = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                self.frightened_sprite.fill((0, 0, 255, 200))
        except:
            print(f"Warning: Could not load mouse sprite for color {color}")
            self.sprite = None
            self.frightened_sprite = None

    def reset_position(self, reset_release=False, resume_mode=None):
        """Return the mouse to its initial pen location."""
        self.x, self.y = self.start_pos
        self.direction = self.start_direction
        self.in_pen = True
        self.pen_timer = random.randint(60, 150)
        self.state = "scatter"
        if resume_mode:
            self.previous_mode = resume_mode
            self.pending_mode = resume_mode
        self.state_timer = 0
        if reset_release:
            self.has_left_pen_once = False
            self.release_threshold = self.base_release_threshold

    def get_opposite_direction(self):
        if self.direction == Direction.UP:
            return Direction.DOWN
        if self.direction == Direction.DOWN:
            return Direction.UP
        if self.direction == Direction.LEFT:
            return Direction.RIGHT
        return Direction.LEFT

    def is_center_of_tile(self):
        return abs(self.x - round(self.x)) < 0.1 and abs(self.y - round(self.y)) < 0.1

    def leave_pen(self):
        """Move the mouse to the pen exit and start roaming."""
        self.in_pen = False
        self.x = 14
        self.y = 11
        self.direction = Direction.LEFT
        self.has_left_pen_once = True
        if self.pending_mode in ("scatter", "chase"):
            self.state = self.pending_mode

    def handle_pen(self):
        """Simple in-pen jiggle until it's time to leave."""
        self.pen_timer -= 1
        if self.pen_timer <= 0:
            self.leave_pen()

    def set_state(self, new_state, reverse_on_change=True):
        if new_state == self.state:
            return
        should_reverse = reverse_on_change and self.state not in ("eaten",) and new_state not in ("eaten",)
        self.state = new_state
        if new_state in ("scatter", "chase"):
            self.previous_mode = new_state
            self.pending_mode = new_state
        if new_state == "frightened":
            self.state_timer = 0
            self.frightened_blink = False
        if should_reverse:
            self.direction = self.get_opposite_direction()

    def enter_frightened(self, fallback_mode):
        self.previous_mode = fallback_mode
        self.pending_mode = fallback_mode
        self.set_state("frightened")

    def update_state_timers(self):
        if self.state == "frightened":
            self.state_timer += 1
            if self.state_timer >= FRIGHTENED_BLINK_START:
                self.frightened_blink = True
            if self.state_timer >= FRIGHTENED_DURATION:
                self.set_state(self.pending_mode, reverse_on_change=True)
        elif self.state == "eaten":
            # No timer; handled by position
            return

    def get_speed(self):
        if self.state == "frightened":
            return self.frightened_speed
        if self.state == "eaten":
            return self.eaten_speed
        return self.speed

    def get_valid_directions(self, maze, allow_reverse=False):
        valid = []
        # Use rounded position (tile center) for direction decisions
        current_x = round(self.x)
        current_y = round(self.y)
        for direction in Direction:
            if not allow_reverse and direction == self.get_opposite_direction():
                continue
            dx, dy = direction.value
            next_x = current_x + dx
            next_y = current_y + dy
            # Allow horizontal wrapping at tunnel row (y=14)
            if next_y == 14 and (next_x < 0 or next_x >= MAZE_WIDTH):
                valid.append(direction)
            elif 0 <= next_x < MAZE_WIDTH and 0 <= next_y < MAZE_HEIGHT:
                if maze[next_y][next_x] != '#':
                    valid.append(direction)
        if not valid:
            valid.append(self.get_opposite_direction())
        return valid

    def choose_direction_towards(self, maze, target):
        target_x, target_y = target
        best_direction = self.direction
        best_distance = float('inf')
        # Use rounded position (tile center) for direction decisions
        current_x = round(self.x)
        current_y = round(self.y)
        order = [Direction.UP, Direction.LEFT, Direction.DOWN, Direction.RIGHT]
        for direction in order:
            if direction == self.get_opposite_direction():
                continue
            dx, dy = direction.value
            next_x = current_x + dx
            next_y = current_y + dy
            # Allow horizontal wrapping at tunnel row (y=14)
            if next_y == 14 and (next_x < 0 or next_x >= MAZE_WIDTH):
                # Wrap the position for distance calculation
                wrapped_x = MAZE_WIDTH - 1 if next_x < 0 else 0
                dist = (target_x - wrapped_x) ** 2 + (target_y - next_y) ** 2
                if dist < best_distance:
                    best_distance = dist
                    best_direction = direction
            elif 0 <= next_x < MAZE_WIDTH and 0 <= next_y < MAZE_HEIGHT:
                if maze[next_y][next_x] == '#':
                    continue
                dist = (target_x - next_x) ** 2 + (target_y - next_y) ** 2
                if dist < best_distance:
                    best_distance = dist
                    best_direction = direction
        return best_direction

    def get_target_tile(self, cat, blinky=None):
        if isinstance(cat, tuple):
            cat_x, cat_y = cat
            cat_dir = Direction.RIGHT
        else:
            cat_x, cat_y = cat.x, cat.y
            cat_dir = cat.direction

        if self.state == "scatter":
            return self.scatter_target
        if self.state == "eaten":
            return (14, 11)
        if self.state == "frightened":
            return (random.randint(0, MAZE_WIDTH - 1), random.randint(0, MAZE_HEIGHT - 1))

        # Chase state logic (rough Pac-Man approximations)
        dx, dy = cat_dir.value
        if self.color == "red":
            return (cat_x, cat_y)
        if self.color == "pink":
            return (cat_x + dx * 4, cat_y + dy * 4)
        if self.color == "blue" and blinky is not None:
            ahead_x = cat_x + dx * 2
            ahead_y = cat_y + dy * 2
            vector_x = ahead_x - blinky.x
            vector_y = ahead_y - blinky.y
            return (blinky.x + vector_x * 2, blinky.y + vector_y * 2)
        if self.color == "orange":
            distance = math.hypot(self.x - cat_x, self.y - cat_y)
            if distance > 8:
                return (cat_x, cat_y)
            return self.scatter_target
        return (cat_x, cat_y)

    def move(self, maze, cat, blinky=None):
        if self.in_pen:
            self.handle_pen()
            return

        self.update_state_timers()

        # If eaten and reached the pen, reset
        if self.state == "eaten" and abs(self.x - 14) < 0.2 and abs(self.y - 11) < 0.2:
            self.reset_position(reset_release=False, resume_mode=self.pending_mode)
            return

        if self.is_center_of_tile():
            # Snap to exact tile center to prevent drift
            self.x = round(self.x)
            self.y = round(self.y)
            if self.state == "frightened":
                options = self.get_valid_directions(maze)
                self.direction = random.choice(options) if options else self.direction
            else:
                target = self.get_target_tile(cat, blinky)
                self.direction = self.choose_direction_towards(maze, target)

        dx, dy = self.direction.value
        speed = self.get_speed()
        new_x = self.x + dx * speed
        new_y = self.y + dy * speed

        # Allow horizontal wrapping at tunnel row (y=14)
        if round(new_y) == 14 and (new_x < 0 or new_x >= MAZE_WIDTH):
            self.x = new_x
            self.y = new_y
        elif 0 <= new_x < MAZE_WIDTH and 0 <= new_y < MAZE_HEIGHT:
            # Check the tile we're moving into using rounded position
            check_x = round(new_x) if dx != 0 else round(self.x)
            check_y = round(new_y) if dy != 0 else round(self.y)
            if 0 <= check_x < MAZE_WIDTH and 0 <= check_y < MAZE_HEIGHT:
                if maze[check_y][check_x] != '#':
                    self.x = new_x
                    self.y = new_y

    def draw(self, screen, offset_x, offset_y):
        use_sprite = self.sprite
        if self.state == "frightened" and self.frightened_sprite:
            # Blink between frightened and normal colors near the end of the timer
            if not self.frightened_blink or (pygame.time.get_ticks() // 200) % 2 == 0:
                use_sprite = self.frightened_sprite
        if use_sprite:
            sprite_x = self.x * CELL_SIZE + offset_x
            sprite_y = self.y * CELL_SIZE + offset_y
            screen.blit(use_sprite, (sprite_x, sprite_y))
        else:
            # Fallback to circle or frightened state
            color = (0, 0, 255) if self.state == "frightened" else \
                   (255, 0, 0) if self.color == "red" else \
                   (255, 182, 255) if self.color == "pink" else \
                   (0, 0, 255) if self.color == "blue" else \
                   (255, 182, 85)
            pygame.draw.circle(screen, color,
                             (self.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                              self.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                             CELL_SIZE // 2)

class Grain:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False

class PowerGrain(Grain):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.power = True

class Game:
    def __init__(self):
        # Initialize game state
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Cat-Man")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        
        # Initialize game variables
        self.score = 0
        self.lives = 3
        self.frame_count = 0
        self.game_over = False
        self.won = False
        self.pellets_eaten = 0
        self.mode_schedule = [
            ("scatter", self.seconds_to_frames(7)),
            ("chase", self.seconds_to_frames(20)),
            ("scatter", self.seconds_to_frames(7)),
            ("chase", self.seconds_to_frames(20)),
            ("scatter", self.seconds_to_frames(5)),
            ("chase", -1)  # Run chase indefinitely afterwards
        ]
        self.current_mode_index = 0
        self.mode_timer = 0
        self.global_mode = self.mode_schedule[0][0]
        
        # Pause state
        self.is_paused = False
        
        # View model state
        self.view_model = False
        self.captured_image = None
        self.config_mode = False
        self.captured_image_offset_x = 0
        self.captured_image_offset_y = 0
        
        # Initialize maze layout (exact Pac-Man layout)
        self.maze = [
            "############################",
            "#............##............#",
            "#.####.#####.##.#####.####.#",
            "#o####.#####.##.#####.####o#",
            "#.####.#####.##.#####.####.#",
            "#..........................#",
            "#.####.##.########.##.####.#",
            "#.####.##.########.##.####.#",
            "#......##....##....##......#",
            "######.#####.##.#####.######",
            "     #.#####.##.#####.#     ",
            "     #.##          ##.#     ",
            "     #.## ###--### ##.#     ",
            "######.## #      # ##.######",
            "      .   #      #   .      ",
            "######.## #      # ##.######",
            "     #.## ######## ##.#     ",
            "     #.##          ##.#     ",
            "     #.## ######## ##.#     ",
            "######.## ######## ##.######",
            "#............##............#",
            "#.####.#####.##.#####.####.#",
            "#.####.#####.##.#####.####.#",
            "#o..##................##..o#",
            "###.##.##.########.##.##.###",
            "#......##....##....##......#",
            "#.####.#####.##.#####.####.#",
            "#.####.#####.##.#####.####.#",
            "#..........................#",
            "############################"
        ]
        
        # Initialize grains
        self.grains = []
        self.power_grains = []
        self.initialize_grains()
        
        # Initialize game objects
        self.cat = Cat(14, 23)  # Classic starting position
        self.mice = [
            Mouse(14, 11, "red"),
            Mouse(13, 11, "pink"),
            Mouse(14, 11, "blue"),
            Mouse(15, 11, "orange")
        ]

    def seconds_to_frames(self, seconds):
        return int(seconds * FPS)

    def initialize_grains(self):
        # Debug: Print maze dimensions only in test mode
        if 'unittest' in sys.modules:
            if not self.maze:
                print("Error: Empty maze")
            else:
                print(f"Maze dimensions: {len(self.maze)} rows x {len(self.maze[0])} columns")
                print(f"Expected dimensions: {MAZE_HEIGHT} rows x {MAZE_WIDTH} columns")
        
        # Verify maze dimensions
        if not self.maze:
            raise ValueError("Empty maze: Maze height is 0")
        if len(self.maze) != MAZE_HEIGHT:
            raise ValueError(f"Maze height {len(self.maze)} does not match MAZE_HEIGHT {MAZE_HEIGHT}")
        if any(len(row) != MAZE_WIDTH for row in self.maze):
            raise ValueError(f"Maze width does not match MAZE_WIDTH {MAZE_WIDTH}")
            
        # Initialize grains
        for y in range(MAZE_HEIGHT):
            for x in range(MAZE_WIDTH):
                if self.maze[y][x] == '.':
                    self.grains.append(Grain(x, y))
                elif self.maze[y][x] == 'o':
                    self.power_grains.append(PowerGrain(x, y))

    def update_global_mode(self):
        """Advance the global scatter/chase schedule and inform mice."""
        if self.current_mode_index >= len(self.mode_schedule):
            return
        mode, duration = self.mode_schedule[self.current_mode_index]
        if duration == -1:
            return
        self.mode_timer += 1
        if self.mode_timer >= duration:
            self.current_mode_index = min(self.current_mode_index + 1, len(self.mode_schedule) - 1)
            self.mode_timer = 0
            self.global_mode = self.mode_schedule[self.current_mode_index][0]
            self.apply_mode_to_mice(self.global_mode)

    def apply_mode_to_mice(self, new_mode):
        """Apply scatter/chase changes, respecting frightened/eaten overrides."""
        for mouse in self.mice:
            if mouse.state in ("scatter", "chase"):
                mouse.set_state(new_mode)
            else:
                mouse.pending_mode = new_mode

    def release_mice_if_ready(self):
        """Unlock mice based on pellet count to mirror Pac-Man pacing."""
        for mouse in self.mice:
            if mouse.in_pen and not mouse.has_left_pen_once:
                if self.pellets_eaten >= mouse.release_threshold:
                    mouse.leave_pen()

    def reset_positions_after_life_loss(self):
        """Reset actor positions while keeping collected pellets and score."""
        self.cat.reset_position()
        self.current_mode_index = 0
        self.mode_timer = 0
        self.global_mode = self.mode_schedule[0][0]
        for mouse in self.mice:
            mouse.reset_position(reset_release=True, resume_mode="scatter")
        self.apply_mode_to_mice(self.global_mode)
                    
    def check_teleport(self):
        # Teleport at maze edges
        if self.cat.x < 0:
            self.cat.x = MAZE_WIDTH - 1
        elif self.cat.x >= MAZE_WIDTH:
            self.cat.x = 0
            
        # Teleport mice at maze edges
        for mouse in self.mice:
            if mouse.x < 0:
                mouse.x = MAZE_WIDTH - 1
            elif mouse.x >= MAZE_WIDTH:
                mouse.x = 0
                    
    def draw(self):
        self.screen.fill(BLACK)
        
        # If in view_model mode, show captured image
        if self.view_model and self.captured_image:
            # Draw the captured image with offset
            self.screen.blit(
                self.captured_image,
                (self.captured_image_offset_x, self.captured_image_offset_y)
            )
            
            # Show config mode indicator
            if self.config_mode:
                config_text = self.font.render("CONFIG MODE - Use arrow keys to adjust offset", True, YELLOW)
                config_rect = config_text.get_rect(center=(SCREEN_WIDTH // 2, 30))
                self.screen.blit(config_text, config_rect)
                
                # Show current offset
                offset_text = self.font.render(
                    f"Offset: ({self.captured_image_offset_x}, {self.captured_image_offset_y})",
                    True, WHITE
                )
                offset_rect = offset_text.get_rect(center=(SCREEN_WIDTH // 2, 70))
                self.screen.blit(offset_text, offset_rect)
            else:
                # Show instructions
                help_text = self.font.render("Press C to enter config mode, V to exit view mode", True, WHITE)
                help_rect = help_text.get_rect(center=(SCREEN_WIDTH // 2, 30))
                self.screen.blit(help_text, help_rect)
            
            pygame.display.flip()
            return
        
        # Calculate offset to center the maze
        offset_x = (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2
        offset_y = (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2
        
        # Draw maze
        for y in range(MAZE_HEIGHT):
            for x in range(MAZE_WIDTH):
                if self.maze[y][x] == '#':
                    # Draw wall segments with classic style
                    wall_rect = pygame.Rect(
                        x * CELL_SIZE + offset_x,
                        y * CELL_SIZE + offset_y,
                        CELL_SIZE, CELL_SIZE
                    )
                    pygame.draw.rect(self.screen, BLUE, wall_rect)
                    
                    # Add darker inner part for 3D effect
                    inner_rect = pygame.Rect(
                        x * CELL_SIZE + offset_x + 2,
                        y * CELL_SIZE + offset_y + 2,
                        CELL_SIZE - 4, CELL_SIZE - 4
                    )
                    pygame.draw.rect(self.screen, (0, 0, 170), inner_rect)
                    
        # Draw dots (grains) - smaller like classic Pac-Man
        for grain in self.grains:
            if not grain.collected:
                pygame.draw.circle(self.screen, YELLOW,
                                 (grain.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                                  grain.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                                 2)  # Classic small dot size
                                 
        # Draw power pellets with pulsing effect
        for grain in self.power_grains:
            if not grain.collected:
                size = 6 + abs(math.sin(pygame.time.get_ticks() * 0.01)) * 2  # Classic power pellet size
                pygame.draw.circle(self.screen, YELLOW,
                                 (grain.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                                  grain.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                                 size)
                                 
        # Draw mice
        for mouse in self.mice:
            mouse.draw(self.screen, offset_x, offset_y)
            
        # Draw cat
        self.cat.draw(self.screen, offset_x, offset_y)
        
        # Draw score and lives
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        lives_text = self.font.render(f"Lives: {self.lives}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(lives_text, (10, 50))
        
        # Draw game over or win message
        if self.game_over:
            text = self.font.render("GAME OVER", True, RED)
        elif self.won:
            text = self.font.render("YOU WIN!", True, GREEN)
        else:
            text = None
            
        if text:
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(text, text_rect)
        
        # Draw pause menu
        if self.is_paused:
            self.draw_pause_menu()
            
        pygame.display.flip()
    
    def render_text_with_outline(self, text, font, text_color, outline_color):
        """Render text with outline"""
        # Render outline (black) in 8 directions
        outline_surfaces = []
        for dx in [-2, -1, 0, 1, 2]:
            for dy in [-2, -1, 0, 1, 2]:
                if dx != 0 or dy != 0:
                    outline_surf = font.render(text, True, outline_color)
                    outline_surfaces.append((outline_surf, (dx, dy)))
        
        # Render main text
        main_surf = font.render(text, True, text_color)
        
        # Create a surface large enough to hold outline and text
        padding = 3
        width = main_surf.get_width() + padding * 2
        height = main_surf.get_height() + padding * 2
        result = pygame.Surface((width, height), pygame.SRCALPHA)
        
        # Blit outline surfaces
        for outline_surf, (dx, dy) in outline_surfaces:
            result.blit(outline_surf, (padding + dx, padding + dy))
        
        # Blit main text on top
        result.blit(main_surf, (padding, padding))
        
        return result
    
    def draw_pause_menu(self):
        """Draw the pause menu popup with options"""
        # Create a semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # More opaque for better visibility
        self.screen.blit(overlay, (0, 0))
        
        # Create fonts
        title_font = pygame.font.Font(None, 96)
        option_font = pygame.font.Font(None, 48)
        
        # Render "PAUSED" title
        paused_text = self.render_text_with_outline(
            "PAUSED",
            title_font,
            YELLOW,
            BLACK
        )
        
        # Menu options
        options = [
            ("P / SPACE", "Resume Game"),
            ("R", "Restart Game"),
            ("Q / ESC", "Quit Game")
        ]
        
        # Calculate menu box dimensions
        menu_padding = 40
        option_spacing = 20
        option_height = option_font.get_height() + option_spacing
        menu_width = 500
        menu_height = paused_text.get_height() + menu_padding * 2 + len(options) * option_height
        
        # Draw menu background box
        menu_x = (SCREEN_WIDTH - menu_width) // 2
        menu_y = (SCREEN_HEIGHT - menu_height) // 2
        menu_rect = pygame.Rect(menu_x, menu_y, menu_width, menu_height)
        pygame.draw.rect(self.screen, (40, 40, 40), menu_rect)
        pygame.draw.rect(self.screen, WHITE, menu_rect, 3)  # Border
        
        # Draw "PAUSED" title
        paused_x = (SCREEN_WIDTH - paused_text.get_width()) // 2
        paused_y = menu_y + menu_padding
        self.screen.blit(paused_text, (paused_x, paused_y))
        
        # Draw menu options
        current_y = paused_y + paused_text.get_height() + menu_padding
        
        for key, description in options:
            # Render key and description
            key_text = self.render_text_with_outline(
                key,
                option_font,
                (100, 200, 255),  # Light blue for keys
                BLACK
            )
            desc_text = self.render_text_with_outline(
                description,
                option_font,
                WHITE,
                BLACK
            )
            
            # Position key and description side by side
            key_x = menu_x + menu_padding
            key_y = current_y
            desc_x = key_x + key_text.get_width() + 30
            desc_y = current_y
            
            self.screen.blit(key_text, (key_x, key_y))
            self.screen.blit(desc_text, (desc_x, desc_y))
            
            current_y += option_height
        
    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_p:
                    # Toggle pause/unpause
                    if self.is_paused:
                        # If paused, P or Space resumes
                        self.is_paused = False
                        self.unpause_all_sounds()
                    else:
                        # Pause the game
                        self.is_paused = True
                        self.pause_all_sounds()
                elif event.key == pygame.K_SPACE:
                    # Space also resumes when paused
                    if self.is_paused:
                        self.is_paused = False
                        self.unpause_all_sounds()
                elif self.is_paused:
                    # Handle pause menu options
                    if event.key == pygame.K_r:
                        # Restart game from pause menu
                        self.is_paused = False
                        self.unpause_all_sounds()
                        self.restart_game()
                    elif event.key == pygame.K_q:
                        # Quit to index (return False to exit game)
                        return False
                elif not self.is_paused:
                    # Handle view_model mode
                    if self.view_model:
                        if event.key == pygame.K_c:
                            # Toggle configuration mode
                            self.config_mode = not self.config_mode
                            if not self.config_mode:
                                # Save offset when exiting config mode
                                self.save_image_offset()
                        elif self.config_mode:
                            # In config mode, cursor keys adjust offset
                            if event.key == pygame.K_UP:
                                self.captured_image_offset_y -= 1
                            elif event.key == pygame.K_DOWN:
                                self.captured_image_offset_y += 1
                            elif event.key == pygame.K_LEFT:
                                self.captured_image_offset_x -= 1
                            elif event.key == pygame.K_RIGHT:
                                self.captured_image_offset_x += 1
                        elif event.key == pygame.K_v:
                            # Exit view_model mode
                            self.view_model = False
                            self.captured_image = None
                    else:
                        # Normal game mode
                        if event.key == pygame.K_v:
                            # Enter view_model mode and capture current screen
                            self.capture_current_screen()
                            self.view_model = True
                            self.config_mode = False
                            self.load_image_offset()
                        elif event.key == pygame.K_UP:
                            self.cat.change_direction(Direction.UP, self.maze)
                        elif event.key == pygame.K_DOWN:
                            self.cat.change_direction(Direction.DOWN, self.maze)
                        elif event.key == pygame.K_LEFT:
                            self.cat.change_direction(Direction.LEFT, self.maze)
                        elif event.key == pygame.K_RIGHT:
                            self.cat.change_direction(Direction.RIGHT, self.maze)
        return True
        
    def pause_all_sounds(self):
        """Pause all sounds (background music and sound effects)"""
        # Pause background music
        pygame.mixer.music.pause()
        # Pause all sound effect channels
        pygame.mixer.pause()
    
    def unpause_all_sounds(self):
        """Unpause all sounds (background music and sound effects)"""
        # Unpause background music
        pygame.mixer.music.unpause()
        # Unpause all sound effect channels
        pygame.mixer.unpause()
    
    def capture_current_screen(self):
        """Capture the current screen as an image"""
        # Draw everything first
        self.screen.fill(BLACK)
        
        # Calculate offset to center the maze
        offset_x = (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2
        offset_y = (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2
        
        # Draw maze
        for y in range(MAZE_HEIGHT):
            for x in range(MAZE_WIDTH):
                if self.maze[y][x] == '#':
                    wall_rect = pygame.Rect(
                        x * CELL_SIZE + offset_x,
                        y * CELL_SIZE + offset_y,
                        CELL_SIZE, CELL_SIZE
                    )
                    pygame.draw.rect(self.screen, BLUE, wall_rect)
                    inner_rect = pygame.Rect(
                        x * CELL_SIZE + offset_x + 2,
                        y * CELL_SIZE + offset_y + 2,
                        CELL_SIZE - 4, CELL_SIZE - 4
                    )
                    pygame.draw.rect(self.screen, (0, 0, 170), inner_rect)
        
        # Draw dots (grains)
        for grain in self.grains:
            if not grain.collected:
                pygame.draw.circle(self.screen, YELLOW,
                                 (grain.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                                  grain.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                                 2)
        
        # Draw power pellets
        for grain in self.power_grains:
            if not grain.collected:
                size = 6 + abs(math.sin(pygame.time.get_ticks() * 0.01)) * 2
                pygame.draw.circle(self.screen, YELLOW,
                                 (grain.x * CELL_SIZE + offset_x + CELL_SIZE // 2,
                                  grain.y * CELL_SIZE + offset_y + CELL_SIZE // 2),
                                 size)
        
        # Draw mice
        for mouse in self.mice:
            mouse.draw(self.screen, offset_x, offset_y)
        
        # Draw cat
        self.cat.draw(self.screen, offset_x, offset_y)
        
        # Draw score and lives
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        lives_text = self.font.render(f"Lives: {self.lives}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(lives_text, (10, 50))
        
        # Capture the screen
        self.captured_image = self.screen.copy()
    
    def save_image_offset(self):
        """Save the image offset to a configuration file"""
        config_file = "catman_image_offset.txt"
        try:
            with open(config_file, 'w') as f:
                f.write(f"{self.captured_image_offset_x}\n")
                f.write(f"{self.captured_image_offset_y}\n")
        except Exception as e:
            print(f"Warning: Could not save image offset: {e}")
    
    def load_image_offset(self):
        """Load the image offset from a configuration file"""
        config_file = "catman_image_offset.txt"
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    lines = f.readlines()
                    if len(lines) >= 2:
                        self.captured_image_offset_x = int(lines[0].strip())
                        self.captured_image_offset_y = int(lines[1].strip())
        except Exception as e:
            print(f"Warning: Could not load image offset: {e}")
            # Use default values
            self.captured_image_offset_x = 0
            self.captured_image_offset_y = 0
    
    def restart_game(self):
        """Restart the game by reinitializing"""
        self.score = 0
        self.lives = 3
        self.frame_count = 0
        self.game_over = False
        self.won = False
        self.pellets_eaten = 0
        self.current_mode_index = 0
        self.mode_timer = 0
        self.global_mode = self.mode_schedule[0][0]
        
        # Reinitialize grains
        self.grains = []
        self.power_grains = []
        self.initialize_grains()
        
        # Reset game objects
        self.cat = Cat(14, 23)
        self.mice = [
            Mouse(14, 11, "red"),
            Mouse(13, 11, "pink"),
            Mouse(14, 11, "blue"),
            Mouse(15, 11, "orange")
        ]
        self.apply_mode_to_mice(self.global_mode)
    
    def update(self):
        # If paused, don't update anything (freeze the screen)
        if self.is_paused:
            return
        
        # If in view_model mode, don't update the game
        if self.view_model:
            return
            
        if self.game_over or self.won:
            return

        self.update_global_mode()
        # Update cat
        self.cat.move(self.maze)
        
        # Update mice
        red_mouse = self.mice[0] if self.mice else None
        for mouse in self.mice:
            mouse.move(self.maze, self.cat, red_mouse)
            
        # Check teleportation
        self.check_teleport()
            
        # Check collisions
        self.check_collisions()

        # Release mice if pellet thresholds met (after scoring updates)
        self.release_mice_if_ready()
        
        # Check win condition
        if not any(not grain.collected for grain in self.grains) and \
           not any(not grain.collected for grain in self.power_grains):
            self.won = True
            WIN_SOUND.play()
            
    def check_collisions(self):
        cat_rect = pygame.Rect(
            self.cat.x * CELL_SIZE + (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2,
            self.cat.y * CELL_SIZE + (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2,
            CELL_SIZE, CELL_SIZE
        )
        
        # Check grain collisions with a smaller collision box
        grain_margin = CELL_SIZE // 3
        for grain in self.grains[:]:  # Create a copy of the list to avoid modification during iteration
            if not grain.collected:
                grain_rect = pygame.Rect(
                    grain.x * CELL_SIZE + (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2 + grain_margin,
                    grain.y * CELL_SIZE + (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2 + grain_margin,
                    CELL_SIZE - 2 * grain_margin, CELL_SIZE - 2 * grain_margin
                )
                if cat_rect.colliderect(grain_rect):
                    grain.collected = True
                    self.score += 10
                    self.pellets_eaten += 1
                    CHOMP_SOUND.play()
                
        # Check power grain collisions
        for grain in self.power_grains[:]:  # Create a copy of the list to avoid modification during iteration
            if not grain.collected:
                power_rect = pygame.Rect(
                    grain.x * CELL_SIZE + (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2 + grain_margin,
                    grain.y * CELL_SIZE + (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2 + grain_margin,
                    CELL_SIZE - 2 * grain_margin, CELL_SIZE - 2 * grain_margin
                )
                if cat_rect.colliderect(power_rect):
                    grain.collected = True
                    self.score += 50
                    self.pellets_eaten += 1
                    self.cat.powered = True
                    self.cat.power_timer = 0
                    # Make all mice frightened
                    for mouse in self.mice:
                        if mouse.state != "eaten":
                            mouse.enter_frightened(self.global_mode)
                    POWER_SOUND.play()
                
        # Check mouse collisions with a smaller collision box
        mouse_margin = CELL_SIZE // 4
        for mouse in self.mice:
            if not mouse.in_pen:  # Only check collisions if mouse is out of pen
                mouse_rect = pygame.Rect(
                    mouse.x * CELL_SIZE + (SCREEN_WIDTH - MAZE_WIDTH * CELL_SIZE) // 2 + mouse_margin,
                    mouse.y * CELL_SIZE + (SCREEN_HEIGHT - MAZE_HEIGHT * CELL_SIZE) // 2 + mouse_margin,
                    CELL_SIZE - 2 * mouse_margin, CELL_SIZE - 2 * mouse_margin
                )
                if cat_rect.colliderect(mouse_rect):
                    if self.cat.powered:
                        # Mouse gets eaten
                        mouse.set_state("eaten", reverse_on_change=False)
                        mouse.in_pen = True  # Return mouse to pen after being eaten
                        mouse.pen_timer = random.randint(40, 120)
                        mouse.pending_mode = self.global_mode
                        self.score += 200
                        EAT_MOUSE_SOUND.play()
                    else:
                        # Cat loses a life
                        self.lives -= 1
                        DEATH_SOUND.play()
                        if self.lives <= 0:
                            self.game_over = True
                            GAME_OVER_SOUND.play()
                        else:
                            # Reset positions
                            self.reset_positions_after_life_loss()

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)  # Control game speed
            running = self.handle_input()
            self.update()
            self.draw()
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run() 
