#!/usr/bin/env python3
"""
TRON 3D - Working Version
A simple but working 3D TRON game that will definitely show something.
"""

import moderngl
import moderngl_window as mglw
import numpy as np
import math
import time
from typing import List, Tuple, Optional
from pyrr import Matrix44, Vector3

# Game constants
ARENA_SIZE = 50.0
CYCLE_SPEED = 15.0
FPS = 60

# Colors
NEON_BLUE = (0.0, 0.8, 1.0, 1.0)
NEON_ORANGE = (1.0, 0.4, 0.0, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)
DARK_GRAY = (0.1, 0.1, 0.1, 1.0)

# Game states
MENU = 0
PLAYING = 1
GAME_OVER = 2

class SimpleCamera:
    """Simple 3D Camera."""
    
    def __init__(self):
        self.position = Vector3([0, 20, 30])
        self.target = Vector3([0, 0, 0])
        self.up = Vector3([0, 1, 0])
        self.fov = 60.0
        self.near = 0.1
        self.far = 200.0
        
    def get_view_matrix(self) -> Matrix44:
        """Get view matrix."""
        return Matrix44.look_at(
            self.position,
            self.target,
            self.up
        )
        
    def get_projection_matrix(self, width: int, height: int) -> Matrix44:
        """Get projection matrix."""
        aspect = width / height
        return Matrix44.perspective_projection(
            self.fov, aspect, self.near, self.far
        )

class SimpleLightCycle:
    """Simple Light Cycle."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], name: str = "Player"):
        self.position = position
        self.color = color
        self.name = name
        self.direction = Vector3([1, 0, 0])
        self.trail: List[Vector3] = [position.copy()]
        self.alive = True
        self.speed = CYCLE_SPEED
        self.rotation = 0.0
        
        # Model matrix
        self.model_matrix = Matrix44.identity()
        self.update_model_matrix()
        
    def move(self, dt: float) -> None:
        """Move the cycle."""
        if not self.alive:
            return
            
        # Move in direction
        movement = self.direction * self.speed * dt
        self.position += movement
        
        # Add to trail
        self.trail.append(self.position.copy())
        
        # Limit trail
        if len(self.trail) > 100:
            self.trail = self.trail[-100:]
            
        # Update rotation
        self.rotation = math.atan2(self.direction.z, self.direction.x)
        self.update_model_matrix()
        
    def change_direction(self, new_direction: Vector3) -> None:
        """Change direction."""
        if not self.alive:
            return
            
        opposite = -self.direction
        if not np.allclose(new_direction, opposite, atol=0.1):
            self.direction = new_direction.normalised
            
    def update_model_matrix(self) -> None:
        """Update model matrix."""
        translation = Matrix44.from_translation(self.position)
        rotation = Matrix44.from_y_rotation(self.rotation)
        scale = Matrix44.from_scale([2.0, 1.0, 1.0])
        
        self.model_matrix = translation * rotation * scale
        
    def check_collision(self, other_cycle: 'SimpleLightCycle') -> bool:
        """Check collision."""
        if not self.alive:
            return False
            
        # Wall collision
        if (abs(self.position.x) > ARENA_SIZE/2 or 
            abs(self.position.z) > ARENA_SIZE/2):
            return True
            
        # Own trail collision
        if len(self.trail) > 10:
            for trail_pos in self.trail[:-10]:
                distance = (self.position - trail_pos).length
                if distance < 2.0:
                    return True
                    
        # Other trail collision
        for trail_pos in other_cycle.trail:
            distance = (self.position - trail_pos).length
            if distance < 2.0:
                return True
                
        return False
        
    def crash(self) -> None:
        """Handle crash."""
        self.alive = False

class SimpleAI(SimpleLightCycle):
    """Simple AI."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], name: str = "AI"):
        super().__init__(position, color, name)
        self.direction = Vector3([-1, 0, 0])
        self.last_decision_time = 0
        self.decision_interval = 0.1
        
    def make_decision(self, other_cycle: SimpleLightCycle, dt: float) -> None:
        """Simple AI decision."""
        if not self.alive:
            return
            
        current_time = time.time()
        if current_time - self.last_decision_time < self.decision_interval:
            return
            
        self.last_decision_time = current_time
        
        # Available directions
        directions = [
            Vector3([1, 0, 0]),   # Right
            Vector3([-1, 0, 0]),  # Left
            Vector3([0, 0, 1]),   # Forward
            Vector3([0, 0, -1])   # Backward
        ]
        
        # Remove opposite direction
        opposite = -self.direction
        directions = [d for d in directions if not np.allclose(d, opposite, atol=0.1)]
        
        # Find safe directions
        safe_directions = []
        for direction in directions:
            test_pos = self.position + direction * 3.0
            
            # Check walls
            if (abs(test_pos.x) > ARENA_SIZE/2 or abs(test_pos.z) > ARENA_SIZE/2):
                continue
                
            # Check own trail
            safe = True
            for trail_pos in self.trail[:-5]:
                distance = (test_pos - trail_pos).length
                if distance < 2.0:
                    safe = False
                    break
                    
            # Check opponent trail
            if safe:
                for trail_pos in other_cycle.trail:
                    distance = (test_pos - trail_pos).length
                    if distance < 2.0:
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

class Tron3DWorking(mglw.WindowConfig):
    """Working 3D TRON game."""
    
    title = "TRON 3D - Working Version"
    window_size = (1280, 720)
    resizable = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        print("🎮 TRON 3D - Working Version")
        print("=" * 40)
        print("Game started successfully!")
        print("Press 1 for Two Player Mode")
        print("Press 2 for AI Mode")
        print("=" * 40)
        
        # Game state
        self.state = MENU
        self.winner = None
        
        # Players
        self.player1: Optional[SimpleLightCycle] = None
        self.player2: Optional[SimpleLightCycle] = None
        self.ai_mode = False
        
        # Camera
        self.camera = SimpleCamera()
        
        # Setup
        self.setup_shaders()
        self.setup_geometry()
        
        # Input
        self.keys_pressed = set()
        
    def setup_shaders(self):
        """Setup simple shaders."""
        vertex_shader = '''
            #version 330 core
            in vec3 position;
            uniform mat4 mvp;
            void main() {
                gl_Position = mvp * vec4(position, 1.0);
            }
        '''
        
        fragment_shader = '''
            #version 330 core
            uniform vec4 color;
            out vec4 frag_color;
            void main() {
                frag_color = color;
            }
        '''
        
        self.program = self.ctx.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader
        )
        
    def setup_geometry(self):
        """Setup geometry."""
        # Create cube vertices
        vertices = np.array([
            # Front face
            -1.0, -1.0,  1.0,
             1.0, -1.0,  1.0,
             1.0,  1.0,  1.0,
            -1.0,  1.0,  1.0,
            # Back face
            -1.0, -1.0, -1.0,
            -1.0,  1.0, -1.0,
             1.0,  1.0, -1.0,
             1.0, -1.0, -1.0,
            # Top face
            -1.0,  1.0, -1.0,
            -1.0,  1.0,  1.0,
             1.0,  1.0,  1.0,
             1.0,  1.0, -1.0,
            # Bottom face
            -1.0, -1.0, -1.0,
             1.0, -1.0, -1.0,
             1.0, -1.0,  1.0,
            -1.0, -1.0,  1.0,
            # Right face
             1.0, -1.0, -1.0,
             1.0,  1.0, -1.0,
             1.0,  1.0,  1.0,
             1.0, -1.0,  1.0,
            # Left face
            -1.0, -1.0, -1.0,
            -1.0, -1.0,  1.0,
            -1.0,  1.0,  1.0,
            -1.0,  1.0, -1.0,
        ], dtype=np.float32)
        
        indices = np.array([
            0,  1,  2,  2,  3,  0,  # front
            4,  5,  6,  6,  7,  4,  # back
            8,  9, 10, 10, 11,  8,  # top
            12, 13, 14, 14, 15, 12, # bottom
            16, 17, 18, 18, 19, 16, # right
            20, 21, 22, 22, 23, 20, # left
        ], dtype=np.uint32)
        
        self.cube_vbo = self.ctx.buffer(vertices)
        self.cube_ibo = self.ctx.buffer(indices)
        self.cube_vao = self.ctx.vertex_array(
            self.program,
            [(self.cube_vbo, '3f', 'position')],
            self.cube_ibo
        )
        
        # Create arena floor
        floor_vertices = np.array([
            -ARENA_SIZE/2, 0, -ARENA_SIZE/2,
             ARENA_SIZE/2, 0, -ARENA_SIZE/2,
             ARENA_SIZE/2, 0,  ARENA_SIZE/2,
            -ARENA_SIZE/2, 0,  ARENA_SIZE/2,
        ], dtype=np.float32)
        
        floor_indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
        
        self.floor_vbo = self.ctx.buffer(floor_vertices)
        self.floor_ibo = self.ctx.buffer(floor_indices)
        self.floor_vao = self.ctx.vertex_array(
            self.program,
            [(self.floor_vbo, '3f', 'position')],
            self.floor_ibo
        )
        
    def reset_game(self):
        """Reset game."""
        print("Starting new game...")
        
        # Player 1 (blue)
        player1_pos = Vector3([-ARENA_SIZE/3, 0, 0])
        self.player1 = SimpleLightCycle(player1_pos, NEON_BLUE, "Player 1")
        
        if self.ai_mode:
            # AI opponent (orange)
            player2_pos = Vector3([ARENA_SIZE/3, 0, 0])
            self.player2 = SimpleAI(player2_pos, NEON_ORANGE, "AI")
            print("AI Mode started!")
        else:
            # Player 2 (orange)
            player2_pos = Vector3([ARENA_SIZE/3, 0, 0])
            self.player2 = SimpleLightCycle(player2_pos, NEON_ORANGE, "Player 2")
            print("Two Player Mode started!")
            
        self.state = PLAYING
        self.winner = None
        
    def handle_input(self, dt: float):
        """Handle input."""
        if self.state != PLAYING:
            return
            
        # Player 1 controls
        if self.player1 and self.player1.alive:
            if self.wnd.keys.UP in self.keys_pressed:
                self.player1.change_direction(Vector3([0, 0, -1]))
            if self.wnd.keys.DOWN in self.keys_pressed:
                self.player1.change_direction(Vector3([0, 0, 1]))
            if self.wnd.keys.LEFT in self.keys_pressed:
                self.player1.change_direction(Vector3([-1, 0, 0]))
            if self.wnd.keys.RIGHT in self.keys_pressed:
                self.player1.change_direction(Vector3([1, 0, 0]))
                
        # Player 2 controls
        if not self.ai_mode and self.player2 and self.player2.alive:
            if self.wnd.keys.W in self.keys_pressed:
                self.player2.change_direction(Vector3([0, 0, -1]))
            if self.wnd.keys.S in self.keys_pressed:
                self.player2.change_direction(Vector3([0, 0, 1]))
            if self.wnd.keys.A in self.keys_pressed:
                self.player2.change_direction(Vector3([-1, 0, 0]))
            if self.wnd.keys.D in self.keys_pressed:
                self.player2.change_direction(Vector3([1, 0, 0]))
                
    def update(self, dt: float):
        """Update game."""
        if self.state != PLAYING:
            return
            
        self.handle_input(dt)
        
        # AI decision
        if self.ai_mode and isinstance(self.player2, SimpleAI):
            self.player2.make_decision(self.player1, dt)
            
        # Move players
        if self.player1:
            self.player1.move(dt)
        if self.player2:
            self.player2.move(dt)
            
        # Check collisions
        if self.player1 and self.player1.check_collision(self.player2):
            self.player1.crash()
            print("Player 1 crashed!")
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash()
            print("Player 2 crashed!")
            
        # Check game over
        if (self.player1 and not self.player1.alive) or (self.player2 and not self.player2.alive):
            if self.state == PLAYING:
                self.state = GAME_OVER
                
                if (self.player1 and not self.player1.alive) and (self.player2 and not self.player2.alive):
                    self.winner = "Tie"
                elif self.player1 and not self.player1.alive:
                    self.winner = self.player2.name
                else:
                    self.winner = self.player1.name
                    
                print(f"Game Over! Winner: {self.winner}")
                
    def on_render(self, time: float, frame_time: float):
        """Render scene."""
        dt = frame_time
        self.update(dt)
        
        # Clear screen with a visible color
        if self.state == MENU:
            self.ctx.clear(0.0, 0.2, 0.4, 1.0)  # Blue background for menu
        elif self.state == PLAYING:
            self.ctx.clear(0.0, 0.0, 0.0, 1.0)  # Black background for game
        else:
            self.ctx.clear(0.4, 0.0, 0.0, 1.0)  # Red background for game over
        
        self.ctx.enable(moderngl.DEPTH_TEST)
        
        if self.state == PLAYING:
            # Get matrices
            view_matrix = self.camera.get_view_matrix()
            projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
            mvp_matrix = projection_matrix * view_matrix
            
            # Render arena floor
            self.program['mvp'].write(mvp_matrix.astype(np.float32))
            self.program['color'].write(np.array(DARK_GRAY, dtype=np.float32))
            self.floor_vao.render()
            
            # Render players
            if self.player1 and self.player1.alive:
                self.render_cycle(self.player1, mvp_matrix)
            if self.player2 and self.player2.alive:
                self.render_cycle(self.player2, mvp_matrix)
        
    def render_cycle(self, cycle: SimpleLightCycle, mvp_matrix: Matrix44):
        """Render cycle."""
        cycle_mvp = mvp_matrix * cycle.model_matrix
        self.program['mvp'].write(cycle_mvp.astype(np.float32))
        self.program['color'].write(np.array(cycle.color, dtype=np.float32))
        self.cube_vao.render()
        
    def key_event(self, key, action, modifiers):
        """Handle key events."""
        if action == self.wnd.keys.ACTION_PRESS:
            self.keys_pressed.add(key)
            
            if key == self.wnd.keys.ESCAPE:
                self.wnd.close()
            elif key == self.wnd.keys.F:
                self.wnd.fullscreen = not self.wnd.fullscreen
                
            if self.state == MENU:
                if key == self.wnd.keys.NUMBER_1:
                    self.ai_mode = False
                    self.reset_game()
                elif key == self.wnd.keys.NUMBER_2:
                    self.ai_mode = True
                    self.reset_game()
                    
            elif self.state == GAME_OVER:
                if key == self.wnd.keys.R:
                    self.reset_game()
                elif key == self.wnd.keys.M:
                    self.state = MENU
                    
        elif action == self.wnd.keys.ACTION_RELEASE:
            self.keys_pressed.discard(key)

def main():
    """Main function."""
    Tron3DWorking.run()

if __name__ == "__main__":
    main()



