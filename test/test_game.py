import unittest
import pygame
import sys
import os

# Ensure project root is on path when running from test/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import io
from unittest.mock import patch
from catman import Cat, Mouse, Game, Grain, PowerGrain, Direction, MAZE_WIDTH, MAZE_HEIGHT, CELL_SIZE

class TestCatPacman(unittest.TestCase):
    """Test suite for Cat Pacman game"""
    
    @classmethod
    def setUpClass(cls):
        """Initialize Pygame once for all tests"""
        pygame.init()
        pygame.display.set_mode((800, 600))  # Create a display surface for testing
        
    @classmethod
    def tearDownClass(cls):
        """Clean up Pygame after all tests"""
        pygame.quit()
        
    def setUp(self):
        """Set up fresh game instance before each test"""
        try:
            self.game = Game()
        except Exception as e:
            self.fail(f"Game initialization failed: {str(e)}")
        
    def test_maze_dimensions(self):
        """Test if maze dimensions match the constants"""
        self.assertEqual(len(self.game.maze), MAZE_HEIGHT)
        self.assertTrue(all(len(row) == MAZE_WIDTH for row in self.game.maze))
        
    def test_game_initialization(self):
        """Test game initialization and initial state"""
        self.assertEqual(self.game.lives, 3)
        self.assertEqual(self.game.score, 0)
        self.assertFalse(self.game.game_over)
        self.assertFalse(self.game.won)
        
    def test_cat_initial_position(self):
        """Test if cat is initialized at correct position"""
        self.assertEqual(self.game.cat.x, 14)
        self.assertEqual(self.game.cat.y, 23)  # Updated Y position
        self.assertEqual(self.game.cat.direction, Direction.RIGHT)
        
    def test_cat_movement(self):
        """Test cat movement and wall collision"""
        # Store initial position
        initial_x, initial_y = self.game.cat.x, self.game.cat.y
        
        # Find a valid path
        valid_x, valid_y = initial_x + 1, initial_y
        while self.game.maze[valid_y][valid_x] == '#':
            valid_x += 1
            
        # Test movement to valid position
        self.game.cat.x = valid_x - 1
        self.game.cat.direction = Direction.RIGHT
        self.game.cat.move(self.game.maze)
        self.assertEqual(self.game.cat.x, valid_x)
        
        # Test wall collision
        wall_x, wall_y = valid_x, valid_y
        while self.game.maze[wall_y][wall_x] != '#':
            wall_x += 1
        
        self.game.cat.x = wall_x - 1
        old_x = self.game.cat.x
        self.game.cat.move(self.game.maze)
        self.assertEqual(self.game.cat.x, old_x)  # Should not move into wall

    def test_mouse_behavior(self):
        """Test mouse movement and pen behavior"""
        mouse = self.game.mice[0]
        
        # Test initial pen state
        self.assertTrue(mouse.in_pen)
        self.assertTrue(20 <= mouse.pen_timer <= 60)  # Initial release range
        
        # Test pen exit
        original_timer = mouse.pen_timer
        for _ in range(original_timer):
            mouse.move(self.game.maze, (self.game.cat.x, self.game.cat.y))
        self.assertFalse(mouse.in_pen)
        self.assertEqual(mouse.y, 11)  # Should be at pen exit

    def test_collision_detection(self):
        """Test various collision scenarios"""
        # Test grain collection
        grain = Grain(self.game.cat.x, self.game.cat.y)
        self.game.grains = [grain]  # Reset grains list to just one grain
        initial_score = self.game.score
        self.game.check_collisions()
        self.assertEqual(self.game.score, initial_score + 10)
        self.assertTrue(grain.collected)
        
        # Test power grain effect
        power_grain = PowerGrain(self.game.cat.x, self.game.cat.y)
        self.game.power_grains = [power_grain]  # Reset power grains list
        initial_score = self.game.score
        self.game.check_collisions()
        self.assertTrue(self.game.cat.powered)
        self.assertEqual(self.game.score, initial_score + 50)
        self.assertTrue(power_grain.collected)
        
        # Test mouse collision while powered
        mouse = self.game.mice[0]
        mouse.in_pen = False
        mouse.x, mouse.y = self.game.cat.x, self.game.cat.y
        initial_score = self.game.score
        self.game.check_collisions()
        self.assertEqual(self.game.score, initial_score + 200)
        self.assertTrue(mouse.in_pen)

    def test_game_completion(self):
        """Test win and game over conditions"""
        # Test win condition
        self.game.grains = []
        self.game.power_grains = []
        self.game.update()
        self.assertTrue(self.game.won)
        
        # Test game over
        self.game.won = False
        self.game.lives = 1
        mouse = self.game.mice[0]
        mouse.in_pen = False
        self.game.cat.powered = False
        mouse.x, mouse.y = self.game.cat.x, self.game.cat.y
        self.game.check_collisions()
        self.assertTrue(self.game.game_over)

    def test_terminal_output(self):
        """Test terminal output and error handling"""
        # Test error handling with empty maze
        game = Game()  # Create a valid game first
        with self.assertRaises(ValueError) as cm:  # We expect ValueError specifically
            game.maze = []  # Now clear the maze
            game.initialize_grains()
            
        # Check the error message directly
        self.assertIn("Maze height", str(cm.exception))

    def test_sprite_loading(self):
        """Test if sprites are loaded correctly and have the right dimensions"""
        # Skip test if sprite files don't exist
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if not os.path.exists(os.path.join(root, "sprites/cat.png")) or \
           not os.path.exists(os.path.join(root, "sprites/mouse_red.png")):
            self.skipTest("Sprite files not found")
            
        game = Game()
        
        # Test cat sprite
        self.assertIsNotNone(game.cat.sprite, "Cat sprite should be loaded")
        sprite_size = int(CELL_SIZE * 2)  # Expected size (2x CELL_SIZE for better visibility)
        self.assertEqual(game.cat.sprite.get_size(), (sprite_size, sprite_size), 
                        "Cat sprite should be scaled correctly")
        
        # Test mouse sprites
        for mouse in game.mice:
            self.assertIsNotNone(mouse.sprite, "Mouse sprite should be loaded")
            self.assertEqual(mouse.sprite.get_size(), (CELL_SIZE, CELL_SIZE),
                           "Mouse sprite should be scaled to cell size")

if __name__ == '__main__':
    unittest.main()
