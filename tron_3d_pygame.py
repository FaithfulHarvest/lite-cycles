#!/usr/bin/env python3
"""
TRON 3D - Pygame Version
A 3D-style TRON game using pygame with OpenGL for better compatibility.
"""

import pygame
import pygame.gfxdraw
import numpy as np
import math
import time
import random
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
ARENA_SIZE = 100.0
GRID_SIZE = 2.0
CYCLE_SPEED = 20.0
TRAIL_LENGTH = 200
FPS = 60

# Colors (Neon TRON aesthetic)
NEON_BLUE = (0, 255, 255)
NEON_ORANGE = (255, 128, 0)
NEON_GREEN = (0, 255, 0)
NEON_PURPLE = (255, 0, 255)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK_GRAY = (20, 20, 20)

# Game states
MENU = 0
PLAYING = 1
GAME_OVER = 2

class Vector3:
    """Simple 3D vector class."""
    
    def __init__(self, x=0, y=0, z=0):
        if isinstance(x, (list, tuple)):
            self.x, self.y, self.z = x[0], x[1], x[2]
        else:
            self.x, self.y, self.z = x, y, z
    
    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, scalar):
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)
    
    def __neg__(self):
        return Vector3(-self.x, -self.y, -self.z)
    
    def length(self):
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)
    
    def normalized(self):
        length = self.length()
        if length == 0:
            return Vector3(0, 0, 0)
        return Vector3(self.x / length, self.y / length, self.z / length)
    
    def copy(self):
        return Vector3(self.x, self.y, self.z)

class Camera:
    """3D Camera for perspective projection."""
    
    def __init__(self):
        self.position = Vector3(0, 30, 50)
        self.target = Vector3(0, 0, 0)
        self.up = Vector3(0, 1, 0)
        self.fov = 60.0
        self.near = 0.1
        self.far = 1000.0
        
    def project_3d_to_2d(self, point_3d: Vector3, screen_width: int, screen_height: int) -> Tuple[int, int]:
        """Project 3D point to 2D screen coordinates."""
        # Simple orthographic projection for better gameplay
        # Scale the 3D coordinates to screen coordinates
        scale = 3.0  # Adjust this to zoom in/out
        
        screen_x = int(screen_width // 2 + point_3d.x * scale)
        screen_y = int(screen_height // 2 - point_3d.z * scale)  # Use Z for depth, Y for height
        
        return (screen_x, screen_y)

class LightCycle:
    """3D Light Cycle."""
    
    def __init__(self, position: Vector3, color: Tuple[int, int, int], name: str = "Player"):
        self.position = position
        self.color = color
        self.name = name
        self.direction = Vector3(1, 0, 0)
        self.trail: List[Vector3] = [position.copy()]
        self.alive = True
        self.speed = CYCLE_SPEED
        self.rotation = 0.0
        
    def move(self, dt: float) -> None:
        """Move the light cycle."""
        if not self.alive:
            return
            
        # Move in current direction
        movement = self.direction * self.speed * dt
        self.position = self.position + movement
        
        # Add current position to trail
        self.trail.append(self.position.copy())
        
        # Limit trail length
        if len(self.trail) > TRAIL_LENGTH:
            self.trail = self.trail[-TRAIL_LENGTH:]
            
        # Update rotation
        self.rotation = math.atan2(self.direction.z, self.direction.x)
        
    def change_direction(self, new_direction: Vector3) -> None:
        """Change direction."""
        if not self.alive:
            return
            
        # Prevent reversing
        opposite_direction = -self.direction
        if not (abs(new_direction.x - opposite_direction.x) < 0.1 and 
                abs(new_direction.y - opposite_direction.y) < 0.1 and 
                abs(new_direction.z - opposite_direction.z) < 0.1):
            self.direction = new_direction.normalized()
            
    def check_collision(self, other_cycle: 'LightCycle') -> bool:
        """Check collision."""
        if not self.alive:
            return False
            
        # Check walls
        if (abs(self.position.x) > ARENA_SIZE/2 or 
            abs(self.position.z) > ARENA_SIZE/2):
            return True
            
        # Check own trail (skip recent points to avoid immediate collision)
        if len(self.trail) > 10:
            for trail_pos in self.trail[:-10]:
                distance = (self.position - trail_pos).length()
                if distance < GRID_SIZE * 1.5:  # More lenient collision
                    return True
                    
        # Check other trail
        for trail_pos in other_cycle.trail:
            distance = (self.position - trail_pos).length()
            if distance < GRID_SIZE * 1.5:  # More lenient collision
                return True
                
        return False
        
    def crash(self) -> None:
        """Handle crash."""
        self.alive = False

class AILightCycle(LightCycle):
    """AI opponent."""
    
    def __init__(self, position: Vector3, color: Tuple[int, int, int], name: str = "AI"):
        super().__init__(position, color, name)
        self.direction = Vector3(-1, 0, 0)
        self.last_decision_time = 0
        self.decision_interval = 0.1
        
    def make_decision(self, other_cycle: LightCycle, dt: float) -> None:
        """Make AI decision."""
        if not self.alive:
            return
            
        current_time = time.time()
        if current_time - self.last_decision_time < self.decision_interval:
            return
            
        self.last_decision_time = current_time
        
        # Available directions
        directions = [
            Vector3(1, 0, 0),   # Right
            Vector3(-1, 0, 0),  # Left
            Vector3(0, 0, 1),   # Forward
            Vector3(0, 0, -1)   # Backward
        ]
        
        # Remove opposite direction
        opposite_direction = -self.direction
        directions = [d for d in directions if not (abs(d.x - opposite_direction.x) < 0.1 and 
                                                   abs(d.y - opposite_direction.y) < 0.1 and 
                                                   abs(d.z - opposite_direction.z) < 0.1)]
        
        # Find safe directions
        safe_directions = []
        for direction in directions:
            test_position = self.position + direction * GRID_SIZE
            
            # Check walls
            if (abs(test_position.x) > ARENA_SIZE/2 or 
                abs(test_position.z) > ARENA_SIZE/2):
                continue
                
            # Check own trail (skip recent positions)
            safe = True
            for trail_pos in self.trail[:-3]:
                distance = (test_position - trail_pos).length()
                if distance < GRID_SIZE:
                    safe = False
                    break
                    
            # Check opponent trail
            if safe:
                for trail_pos in other_cycle.trail:
                    distance = (test_position - trail_pos).length()
                    if distance < GRID_SIZE:
                        safe = False
                        break
                        
            if safe:
                safe_directions.append(direction)
                
        # Choose direction
        if safe_directions:
            if self.direction in safe_directions:
                new_direction = self.direction
            else:
                new_direction = safe_directions[0]
        else:
            new_direction = directions[0]
            
        self.change_direction(new_direction)

class Tron3DPygame:
    """3D TRON game using pygame."""
    
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("TRON 3D - Pygame Version")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.title_font = pygame.font.Font(None, 72)
        
        # Game state
        self.state = MENU
        self.winner = None
        
        # Players
        self.player1: Optional[LightCycle] = None
        self.player2: Optional[LightCycle] = None
        self.ai_mode = False
        
        # Camera
        self.camera = Camera()
        
        # Input
        self.keys_pressed = set()
        
    def reset_game(self):
        """Reset game."""
        # Player 1 (blue) - start further apart
        player1_pos = Vector3(-ARENA_SIZE/3, 0, 0)
        self.player1 = LightCycle(player1_pos, NEON_BLUE, "Player 1")
        
        if self.ai_mode:
            # AI opponent (orange) - start further apart
            player2_pos = Vector3(ARENA_SIZE/3, 0, 0)
            self.player2 = AILightCycle(player2_pos, NEON_ORANGE, "AI")
        else:
            # Player 2 (orange) - start further apart
            player2_pos = Vector3(ARENA_SIZE/3, 0, 0)
            self.player2 = LightCycle(player2_pos, NEON_ORANGE, "Player 2")
            
        self.state = PLAYING
        self.winner = None
        print("Game Reset - Players positioned safely apart")
        
    def handle_input(self, dt: float):
        """Handle input."""
        if self.state != PLAYING:
            return
            
        # Player 1 controls
        if self.player1 and self.player1.alive:
            if pygame.K_UP in self.keys_pressed:
                self.player1.change_direction(Vector3(0, 0, -1))
            if pygame.K_DOWN in self.keys_pressed:
                self.player1.change_direction(Vector3(0, 0, 1))
            if pygame.K_LEFT in self.keys_pressed:
                self.player1.change_direction(Vector3(-1, 0, 0))
            if pygame.K_RIGHT in self.keys_pressed:
                self.player1.change_direction(Vector3(1, 0, 0))
                
        # Player 2 controls
        if not self.ai_mode and self.player2 and self.player2.alive:
            if pygame.K_w in self.keys_pressed:
                self.player2.change_direction(Vector3(0, 0, -1))
            if pygame.K_s in self.keys_pressed:
                self.player2.change_direction(Vector3(0, 0, 1))
            if pygame.K_a in self.keys_pressed:
                self.player2.change_direction(Vector3(-1, 0, 0))
            if pygame.K_d in self.keys_pressed:
                self.player2.change_direction(Vector3(1, 0, 0))
                
    def update(self, dt: float):
        """Update game."""
        if self.state != PLAYING:
            return
            
        self.handle_input(dt)
        
        # AI decision
        if self.ai_mode and isinstance(self.player2, AILightCycle):
            self.player2.make_decision(self.player1, dt)
            
        # Move players
        if self.player1:
            self.player1.move(dt)
        if self.player2:
            self.player2.move(dt)
            
        # Check collisions
        if self.player1 and self.player1.check_collision(self.player2):
            self.player1.crash()
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash()
            
        # Check game over
        if (self.player1 and not self.player1.alive) or (self.player2 and not self.player2.alive):
            if self.state == PLAYING:  # Only set game over once
                self.state = GAME_OVER
                print(f"Game Over! Winner: {self.winner}")
                
                if (self.player1 and not self.player1.alive) and (self.player2 and not self.player2.alive):
                    self.winner = "Tie"
                elif self.player1 and not self.player1.alive:
                    self.winner = self.player2.name
                else:
                    self.winner = self.player1.name
                
        # Update camera
        if self.player1 and self.player2:
            center = (self.player1.position + self.player2.position) * 0.5
            self.camera.target = center
            
    def draw_trail(self, trail: List[Vector3], color: Tuple[int, int, int]):
        """Draw 3D trail."""
        for i, point in enumerate(trail):
            screen_x, screen_y = self.camera.project_3d_to_2d(point, WINDOW_WIDTH, WINDOW_HEIGHT)
            
            # Fade effect
            alpha = int(255 * (i / len(trail)) if len(trail) > 0 else 255)
            fade_color = tuple(int(c * alpha / 255) for c in color)
            
            # Draw trail segment
            pygame.draw.circle(self.screen, fade_color, (screen_x, screen_y), 3)
            
    def draw_cycle(self, cycle: LightCycle):
        """Draw 3D cycle."""
        if not cycle.alive:
            return
            
        # Draw trail
        self.draw_trail(cycle.trail, cycle.color)
        
        # Draw cycle head
        screen_x, screen_y = self.camera.project_3d_to_2d(cycle.position, WINDOW_WIDTH, WINDOW_HEIGHT)
        
        # Draw cycle as glowing circle with direction indicator
        pygame.draw.circle(self.screen, cycle.color, (screen_x, screen_y), 12)
        pygame.draw.circle(self.screen, WHITE, (screen_x, screen_y), 6)
        
        # Draw direction arrow
        direction_end = cycle.position + cycle.direction * 5
        end_screen = self.camera.project_3d_to_2d(direction_end, WINDOW_WIDTH, WINDOW_HEIGHT)
        pygame.draw.line(self.screen, WHITE, (screen_x, screen_y), end_screen, 3)
        
    def draw_menu(self):
        """Draw menu."""
        self.screen.fill(BLACK)
        
        # Title
        title_text = self.title_font.render("TRON 3D", True, NEON_BLUE)
        title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//4))
        self.screen.blit(title_text, title_rect)
        
        # Instructions
        instructions = [
            "Choose Game Mode:",
            "",
            "1 - Two Player Mode",
            "   Player 1: Arrow Keys",
            "   Player 2: WASD",
            "",
            "2 - AI Opponent Mode",
            "   Player 1: Arrow Keys",
            "   AI: Automatic",
            "",
            "F - Toggle Fullscreen",
            "ESC - Exit Game"
        ]
        
        y_offset = WINDOW_HEIGHT//3
        for instruction in instructions:
            if instruction.startswith("TRON") or instruction.startswith("Choose"):
                color = NEON_BLUE
                font = self.title_font if instruction.startswith("TRON") else self.font
            elif instruction.startswith("1") or instruction.startswith("2"):
                color = NEON_ORANGE
                font = self.font
            else:
                color = WHITE
                font = self.font
                
            text = font.render(instruction, True, color)
            text_rect = text.get_rect(center=(WINDOW_WIDTH//2, y_offset))
            self.screen.blit(text, text_rect)
            y_offset += 40
            
    def draw_game(self):
        """Draw game."""
        self.screen.fill(BLACK)
        
        # Draw arena boundaries
        arena_corners = [
            Vector3(-ARENA_SIZE/2, 0, -ARENA_SIZE/2),
            Vector3(ARENA_SIZE/2, 0, -ARENA_SIZE/2),
            Vector3(ARENA_SIZE/2, 0, ARENA_SIZE/2),
            Vector3(-ARENA_SIZE/2, 0, ARENA_SIZE/2)
        ]
        
        # Draw arena border
        for i in range(len(arena_corners)):
            start = arena_corners[i]
            end = arena_corners[(i + 1) % len(arena_corners)]
            
            start_screen = self.camera.project_3d_to_2d(start, WINDOW_WIDTH, WINDOW_HEIGHT)
            end_screen = self.camera.project_3d_to_2d(end, WINDOW_WIDTH, WINDOW_HEIGHT)
            
            pygame.draw.line(self.screen, NEON_BLUE, start_screen, end_screen, 2)
        
        # Draw center cross
        center = Vector3(0, 0, 0)
        center_screen = self.camera.project_3d_to_2d(center, WINDOW_WIDTH, WINDOW_HEIGHT)
        pygame.draw.circle(self.screen, DARK_GRAY, center_screen, 5)
        
        # Draw players
        if self.player1:
            self.draw_cycle(self.player1)
        if self.player2:
            self.draw_cycle(self.player2)
            
        # Draw UI
        if self.player1:
            player1_text = self.font.render(f"{self.player1.name}: ALIVE" if self.player1.alive else f"{self.player1.name}: CRASHED", True, NEON_BLUE)
            self.screen.blit(player1_text, (10, 10))
        if self.player2:
            player2_text = self.font.render(f"{self.player2.name}: ALIVE" if self.player2.alive else f"{self.player2.name}: CRASHED", True, NEON_ORANGE)
            self.screen.blit(player2_text, (10, 40))
            
    def draw_game_over(self):
        """Draw game over screen."""
        self.screen.fill(BLACK)
        
        # Winner announcement
        if self.winner == "Tie":
            winner_text = self.title_font.render("TIE GAME!", True, WHITE)
        else:
            winner_text = self.title_font.render(f"{self.winner} WINS!", True, NEON_BLUE)
            
        winner_rect = winner_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 100))
        self.screen.blit(winner_text, winner_rect)
        
        # Instructions
        instructions = [
            "R - Play Again",
            "M - Main Menu",
            "F - Toggle Fullscreen",
            "ESC - Exit Game"
        ]
        
        y_offset = WINDOW_HEIGHT//2 + 50
        for instruction in instructions:
            text = self.font.render(instruction, True, WHITE)
            text_rect = text.get_rect(center=(WINDOW_WIDTH//2, y_offset))
            self.screen.blit(text, text_rect)
            y_offset += 40
            
    def draw(self):
        """Main draw method."""
        if self.state == MENU:
            self.draw_menu()
        elif self.state == PLAYING:
            self.draw_game()
        elif self.state == GAME_OVER:
            self.draw_game_over()
            
        pygame.display.flip()
        
    def run(self):
        """Main game loop."""
        running = True
        
        print("🎮 TRON 3D - Pygame Version")
        print("=" * 40)
        print("Controls:")
        print("  Player 1: Arrow Keys")
        print("  Player 2: WASD Keys")
        print("  F: Toggle Fullscreen")
        print("  ESC: Exit Game")
        print("=" * 40)
        
        while running:
            dt = self.clock.tick(FPS) / 1000.0  # Convert to seconds
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self.keys_pressed.add(event.key)
                    
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_f:
                        pygame.display.toggle_fullscreen()
                        
                    if self.state == MENU:
                        if event.key == pygame.K_1:
                            self.ai_mode = False
                            self.reset_game()
                        elif event.key == pygame.K_2:
                            self.ai_mode = True
                            self.reset_game()
                            
                    elif self.state == GAME_OVER:
                        if event.key == pygame.K_r:
                            self.reset_game()
                        elif event.key == pygame.K_m:
                            self.state = MENU
                            
                elif event.type == pygame.KEYUP:
                    self.keys_pressed.discard(event.key)
                    
            self.update(dt)
            self.draw()
            
        pygame.quit()

def main():
    """Main function."""
    game = Tron3DPygame()
    game.run()

if __name__ == "__main__":
    main()
