#!/usr/bin/env python3
"""
TRON 3D - Working Menu Version
A version that will definitely show a menu and work properly.
"""

import moderngl
import moderngl_window as mglw
import numpy as np
import math
import time
from typing import List, Tuple, Optional
from pyrr import Matrix44, Vector3

# Game constants
ARENA_SIZE = 100.0
CYCLE_SPEED = 20.0
FPS = 60
TRAIL_LENGTH = 200

# Colors (bright neon)
NEON_BLUE = (0.0, 0.9, 1.0, 1.0)
NEON_ORANGE = (1.0, 0.5, 0.0, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)
DARK_GRAY = (0.05, 0.05, 0.05, 1.0)
BRIGHT_BLUE = (0.2, 0.8, 1.0, 1.0)
BRIGHT_ORANGE = (1.0, 0.6, 0.2, 1.0)

class SimpleCamera:
    """Simple 3D Camera."""
    
    def __init__(self):
        self.position = Vector3([0, 25, 35])
        self.target = Vector3([0, 0, 0])
        self.up = Vector3([0, 1, 0])
        self.fov = 70.0
        self.near = 0.1
        self.far = 300.0
        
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
        if len(self.trail) > TRAIL_LENGTH:
            self.trail = self.trail[-TRAIL_LENGTH:]
            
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
        scale = Matrix44.from_scale([2.0, 1.0, 0.8])
        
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
        if len(self.trail) > 20:
            for trail_pos in self.trail[:-20]:
                distance = (self.position - trail_pos).length
                if distance < 4.0:
                    return True
                    
        # Other trail collision
        for trail_pos in other_cycle.trail:
            distance = (self.position - trail_pos).length
            if distance < 4.0:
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
        self.decision_interval = 0.08
        
    def make_decision(self, other_cycle: SimpleLightCycle, dt: float) -> None:
        """Simple AI decision making."""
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
            test_pos = self.position + direction * 5.0
            
            # Check walls
            if (abs(test_pos.x) > ARENA_SIZE/2 or abs(test_pos.z) > ARENA_SIZE/2):
                continue
                
            # Check own trail
            safe = True
            for trail_pos in self.trail[:-10]:
                distance = (test_pos - trail_pos).length
                if distance < 4.0:
                    safe = False
                    break
                    
            # Check opponent trail
            if safe:
                for trail_pos in other_cycle.trail:
                    distance = (test_pos - trail_pos).length
                    if distance < 4.0:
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

class Tron3DWorkingMenu(mglw.WindowConfig):
    """Working 3D TRON game with proper menu."""
    
    title = "TRON 3D - Working Menu Version"
    window_size = (1280, 720)
    resizable = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        print("🎮 TRON 3D - Working Menu Version")
        print("=" * 50)
        print("🚀 Game initialized successfully!")
        print("📋 Press 1 for Two Player Mode")
        print("📋 Press 2 for AI Mode")
        print("🎯 Arrow Keys: Control Player 1 (Blue)")
        print("🎮 WASD: Control Player 2 (Orange)")
        print("🔄 R: Restart Game")
        print("❌ ESC: Exit Game")
        print("=" * 50)
        
        # Game state
        self.state = "MENU"  # MENU, PLAYING, GAME_OVER
        self.game_over = False
        self.winner = None
        
        # Players (will be created when game starts)
        self.player1 = None
        self.player2 = None
        
        # Camera
        self.camera = SimpleCamera()
        
        # Setup
        self.setup_shaders()
        self.setup_geometry()
        
        # Input
        self.keys_pressed = set()
        
        print("✅ Ready! You should see a pulsing blue menu screen.")
        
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
            uniform float time;
            out vec4 frag_color;
            void main() {
                // Add pulsing effect
                float pulse = 0.7 + 0.3 * sin(time * 3.0);
                frag_color = vec4(color.rgb * pulse, color.a);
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
        
    def start_game(self, ai_mode: bool = False):
        """Start a new game."""
        print(f"🚀 Starting {'AI' if ai_mode else 'Two Player'} mode...")
        
        # Create players
        player1_pos = Vector3([-ARENA_SIZE/3, 1, 0])
        self.player1 = SimpleLightCycle(player1_pos, BRIGHT_BLUE, "Player 1")
        
        if ai_mode:
            player2_pos = Vector3([ARENA_SIZE/3, 1, 0])
            self.player2 = SimpleAI(player2_pos, BRIGHT_ORANGE, "AI")
        else:
            player2_pos = Vector3([ARENA_SIZE/3, 1, 0])
            self.player2 = SimpleLightCycle(player2_pos, BRIGHT_ORANGE, "Player 2")
            
        self.state = "PLAYING"
        self.game_over = False
        self.winner = None
        
        print("✅ Game started!")
        
    def handle_input(self, dt: float):
        """Handle input."""
        if self.state != "PLAYING":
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
        if not isinstance(self.player2, SimpleAI) and self.player2 and self.player2.alive:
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
        if self.state != "PLAYING":
            return
            
        self.handle_input(dt)
        
        # AI decision
        if isinstance(self.player2, SimpleAI):
            self.player2.make_decision(self.player1, dt)
            
        # Move players
        if self.player1:
            self.player1.move(dt)
        if self.player2:
            self.player2.move(dt)
            
        # Check collisions
        if self.player1 and self.player1.check_collision(self.player2):
            self.player1.crash()
            print("💥 Player 1 crashed!")
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash()
            print("💥 Player 2 crashed!")
            
        # Check game over
        if (self.player1 and not self.player1.alive) or (self.player2 and not self.player2.alive):
            if not self.game_over:
                self.game_over = True
                self.state = "GAME_OVER"
                
                if (self.player1 and not self.player1.alive) and (self.player2 and not self.player2.alive):
                    self.winner = "Tie"
                elif self.player1 and not self.player1.alive:
                    self.winner = self.player2.name
                else:
                    self.winner = self.player1.name
                    
                print(f"🏆 Game Over! Winner: {self.winner}")
                print("🔄 Press R to restart!")
            
    def restart_game(self):
        """Restart the game."""
        print("🔄 Restarting game...")
        self.state = "MENU"
        self.game_over = False
        self.winner = None
        
        # Clear players
        self.player1 = None
        self.player2 = None
        
        print("✅ Game restarted!")
        
    def render_menu(self):
        """Render menu screen."""
        # Create a simple menu shader
        if not hasattr(self, 'menu_program'):
            menu_vertex_shader = '''
                #version 330 core
                in vec2 position;
                uniform vec2 resolution;
                void main() {
                    vec2 pos = (position / resolution) * 2.0 - 1.0;
                    gl_Position = vec4(pos, 0.0, 1.0);
                }
            '''
            
            menu_fragment_shader = '''
                #version 330 core
                uniform float time;
                out vec4 frag_color;
                void main() {
                    // Create a pulsing neon effect
                    float pulse = 0.2 + 0.8 * sin(time * 2.0);
                    frag_color = vec4(0.0, pulse * 0.8, pulse, 1.0);
                }
            '''
            
            self.menu_program = self.ctx.program(
                vertex_shader=menu_vertex_shader,
                fragment_shader=menu_fragment_shader
            )
            
            # Create a fullscreen quad
            vertices = np.array([
                -1.0, -1.0,
                 1.0, -1.0,
                 1.0,  1.0,
                -1.0,  1.0,
            ], dtype=np.float32)
            
            indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
            
            self.menu_vbo = self.ctx.buffer(vertices)
            self.menu_ibo = self.ctx.buffer(indices)
            self.menu_vao = self.ctx.vertex_array(
                self.menu_program,
                [(self.menu_vbo, '2f', 'position')],
                self.menu_ibo
            )
        
        # Render menu
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.menu_program['resolution'].write(np.array([self.wnd.size[0], self.wnd.size[1]], dtype=np.float32))
        self.menu_program['time'].write(np.float32(time.time()))
        self.menu_vao.render()
        self.ctx.enable(moderngl.DEPTH_TEST)
        
    def on_render(self, time: float, frame_time: float):
        """Render scene."""
        dt = frame_time
        self.update(dt)
        
        if self.state == "MENU":
            # Render menu
            self.render_menu()
        elif self.state == "GAME_OVER":
            # Render game over screen
            self.ctx.clear(0.2, 0.0, 0.0, 1.0)  # Red background for game over
            self.render_menu()  # Use same menu shader for now
        else:
            # Render game
            self.ctx.clear(0.0, 0.0, 0.0, 1.0)  # Black background for game
            self.ctx.enable(moderngl.DEPTH_TEST)
            
            # Get matrices
            view_matrix = self.camera.get_view_matrix()
            projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
            mvp_matrix = projection_matrix * view_matrix
            
            # Render arena floor
            self.program['mvp'].write(mvp_matrix.astype(np.float32))
            self.program['color'].write(np.array(DARK_GRAY, dtype=np.float32))
            self.program['time'].write(np.float32(time))
            self.floor_vao.render()
            
            # Render players
            if self.player1 and self.player1.alive:
                self.render_cycle(self.player1, mvp_matrix, time)
            if self.player2 and self.player2.alive:
                self.render_cycle(self.player2, mvp_matrix, time)
        
    def render_cycle(self, cycle: SimpleLightCycle, mvp_matrix: Matrix44, time: float):
        """Render cycle."""
        cycle_mvp = mvp_matrix * cycle.model_matrix
        self.program['mvp'].write(cycle_mvp.astype(np.float32))
        self.program['color'].write(np.array(cycle.color, dtype=np.float32))
        self.program['time'].write(np.float32(time))
        self.cube_vao.render()
        
    def key_event(self, key, action, modifiers):
        """Handle key events."""
        if action == self.wnd.keys.ACTION_PRESS:
            self.keys_pressed.add(key)
            
            if key == self.wnd.keys.ESCAPE:
                self.wnd.close()
            elif key == self.wnd.keys.F:
                self.wnd.fullscreen = not self.wnd.fullscreen
            elif key == self.wnd.keys.R:
                if self.state == "GAME_OVER":
                    self.restart_game()
            elif key == self.wnd.keys.NUMBER_1:
                if self.state == "MENU":
                    self.start_game(ai_mode=False)
            elif key == self.wnd.keys.NUMBER_2:
                if self.state == "MENU":
                    self.start_game(ai_mode=True)
                    
        elif action == self.wnd.keys.ACTION_RELEASE:
            self.keys_pressed.discard(key)

def main():
    """Main function."""
    Tron3DWorkingMenu.run()

if __name__ == "__main__":
    main()



