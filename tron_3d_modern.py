#!/usr/bin/env python3
"""
TRON 3D - Modern Gaming Experience
A proper 2024-style 3D TRON game with neon trails, particles, and modern effects.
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
NEON_PURPLE = (0.8, 0.0, 1.0, 1.0)
NEON_GREEN = (0.0, 1.0, 0.4, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)
DARK_GRAY = (0.05, 0.05, 0.05, 1.0)
BRIGHT_WHITE = (1.0, 1.0, 1.0, 1.0)
BRIGHT_BLUE = (0.2, 0.8, 1.0, 1.0)
BRIGHT_ORANGE = (1.0, 0.6, 0.2, 1.0)

class ModernCamera:
    """Modern 3D Camera with smooth movement."""
    
    def __init__(self):
        self.position = Vector3([0, 25, 35])
        self.target = Vector3([0, 0, 0])
        self.up = Vector3([0, 1, 0])
        self.fov = 70.0
        self.near = 0.1
        self.far = 300.0
        
        # Camera movement
        self.angle_x = 0.0
        self.angle_y = 0.0
        self.distance = 40.0
        
    def update(self, dt: float):
        """Update camera with smooth movement."""
        # Orbit around the arena
        self.angle_y += dt * 0.3
        
        # Calculate position
        x = math.sin(self.angle_y) * self.distance
        z = math.cos(self.angle_y) * self.distance
        
        self.position = Vector3([x, 25, z])
        self.target = Vector3([0, 0, 0])
        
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

class Particle:
    """Individual particle for effects."""
    
    def __init__(self, position: Vector3, velocity: Vector3, color: Tuple[float, float, float, float], life: float = 1.0):
        self.position = position
        self.velocity = velocity
        self.color = color
        self.life = life
        self.max_life = life
        self.size = 0.5
        
    def update(self, dt: float) -> bool:
        """Update particle. Returns True if still alive."""
        self.position += self.velocity * dt
        self.life -= dt
        self.size *= 0.98  # Shrink over time
        
        # Fade color
        alpha = self.life / self.max_life
        self.color = (self.color[0], self.color[1], self.color[2], alpha)
        
        return self.life > 0

class ParticleSystem:
    """Particle system for effects."""
    
    def __init__(self, ctx: moderngl.Context):
        self.ctx = ctx
        self.particles: List[Particle] = []
        self.setup_shaders()
        self.setup_geometry()
        
    def setup_shaders(self):
        """Setup particle shaders."""
        vertex_shader = '''
            #version 330 core
            in vec3 position;
            in float size;
            in vec4 color;
            uniform mat4 mvp;
            out vec4 particle_color;
            void main() {
                particle_color = color;
                gl_Position = mvp * vec4(position, 1.0);
                gl_PointSize = size * 20.0;
            }
        '''
        
        fragment_shader = '''
            #version 330 core
            in vec4 particle_color;
            out vec4 frag_color;
            void main() {
                frag_color = particle_color;
            }
        '''
        
        self.program = self.ctx.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader
        )
        
    def setup_geometry(self):
        """Setup particle geometry."""
        # We'll update this dynamically
        self.vbo = self.ctx.buffer(reserve=10000 * 8 * 4)  # Reserve space for particles
        
    def add_explosion(self, position: Vector3, color: Tuple[float, float, float, float]):
        """Add explosion particles."""
        for _ in range(20):
            # Random velocity
            angle = np.random.uniform(0, 2 * math.pi)
            speed = np.random.uniform(5, 15)
            velocity = Vector3([
                math.cos(angle) * speed,
                np.random.uniform(2, 8),
                math.sin(angle) * speed
            ])
            
            particle = Particle(position, velocity, color, np.random.uniform(0.5, 1.5))
            self.particles.append(particle)
            
    def add_trail_particle(self, position: Vector3, color: Tuple[float, float, float, float]):
        """Add trail particle."""
        velocity = Vector3([0, 0, 0])  # Stationary
        particle = Particle(position, velocity, color, 2.0)
        particle.size = 0.3
        self.particles.append(particle)
        
    def update(self, dt: float):
        """Update all particles."""
        self.particles = [p for p in self.particles if p.update(dt)]
        
    def render(self, mvp_matrix: Matrix44):
        """Render all particles."""
        if not self.particles:
            return
            
        # Prepare particle data
        positions = []
        sizes = []
        colors = []
        
        for particle in self.particles:
            positions.extend([particle.position.x, particle.position.y, particle.position.z])
            sizes.append(particle.size)
            colors.extend(particle.color)
            
        if positions:
            # Update buffer
            data = np.array(positions + sizes + colors, dtype=np.float32)
            self.vbo.write(data)
            
            # Render
            self.program['mvp'].write(mvp_matrix.astype(np.float32))
            
            # Create VAO for this frame
            vao = self.ctx.vertex_array(
                self.program,
                [
                    (self.vbo, '3f', 'position'),
                    (self.vbo, '1f', 'size'),
                    (self.vbo, '4f', 'color')
                ]
            )
            
            self.ctx.enable(moderngl.BLEND)
            vao.render(moderngl.POINTS)
            self.ctx.disable(moderngl.BLEND)

class ModernLightCycle:
    """Modern Light Cycle with neon trail."""
    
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
        
        # Trail timing
        self.last_trail_time = 0
        self.trail_interval = 0.05
        
    def move(self, dt: float, particle_system: ParticleSystem) -> None:
        """Move the cycle with trail effects."""
        if not self.alive:
            return
            
        # Move in direction
        movement = self.direction * self.speed * dt
        self.position += movement
        
        # Add trail particles
        current_time = time.time()
        if current_time - self.last_trail_time > self.trail_interval:
            particle_system.add_trail_particle(self.position.copy(), self.color)
            self.last_trail_time = current_time
        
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
        """Update model matrix for motorcycle shape."""
        translation = Matrix44.from_translation(self.position)
        rotation = Matrix44.from_y_rotation(self.rotation)
        
        # Create motorcycle-like shape
        scale = Matrix44.from_scale([2.5, 1.2, 0.8])
        
        self.model_matrix = translation * rotation * scale
        
    def check_collision(self, other_cycle: 'ModernLightCycle') -> bool:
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
        
    def crash(self, particle_system: ParticleSystem) -> None:
        """Handle crash with explosion."""
        self.alive = False
        particle_system.add_explosion(self.position, self.color)

class ModernAI(ModernLightCycle):
    """Modern AI with better decision making."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], name: str = "AI"):
        super().__init__(position, color, name)
        self.direction = Vector3([-1, 0, 0])
        self.last_decision_time = 0
        self.decision_interval = 0.08
        
    def make_decision(self, other_cycle: ModernLightCycle, dt: float) -> None:
        """Improved AI decision making."""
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

class ModernTron3D(mglw.WindowConfig):
    """Modern 3D TRON game with all the effects."""
    
    title = "TRON 3D - Modern Gaming Experience"
    window_size = (1920, 1080)
    resizable = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        print("🎮 TRON 3D - Modern Gaming Experience")
        print("=" * 50)
        print("🚀 Starting modern 3D TRON game...")
        print("🎯 Arrow Keys: Control Player 1 (Blue)")
        print("🎮 WASD: Control Player 2 (Orange)")
        print("🔄 R: Restart Game")
        print("🔊 F: Toggle Fullscreen")
        print("❌ ESC: Exit Game")
        print("=" * 50)
        
        # Game state
        self.game_over = False
        self.winner = None
        self.start_time = time.time()
        
        # Game state
        self.state = "MENU"  # MENU, PLAYING, GAME_OVER
        
        # Players (will be created when game starts)
        self.player1 = None
        self.player2 = None
        
        # Camera
        self.camera = ModernCamera()
        
        # Particle system
        self.particle_system = ParticleSystem(self.ctx)
        
        # Setup
        self.setup_shaders()
        self.setup_geometry()
        
        # Input
        self.keys_pressed = set()
        
        print("✅ Game initialized successfully!")
        print("🎨 Modern effects enabled!")
        print("📋 Press 1 for Two Player Mode")
        print("📋 Press 2 for AI Mode")
        
    def setup_shaders(self):
        """Setup modern shaders."""
        # Main object shader
        vertex_shader = '''
            #version 330 core
            in vec3 position;
            uniform mat4 mvp;
            uniform vec4 color;
            out vec4 vertex_color;
            void main() {
                vertex_color = color;
                gl_Position = mvp * vec4(position, 1.0);
            }
        '''
        
        fragment_shader = '''
            #version 330 core
            in vec4 vertex_color;
            uniform float time;
            out vec4 frag_color;
            void main() {
                // Add pulsing effect
                float pulse = 0.8 + 0.2 * sin(time * 3.0);
                frag_color = vec4(vertex_color.rgb * pulse, vertex_color.a);
            }
        '''
        
        self.program = self.ctx.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader
        )
        
        # Trail shader
        trail_vertex_shader = '''
            #version 330 core
            in vec3 position;
            uniform mat4 mvp;
            uniform vec4 color;
            out vec4 vertex_color;
            void main() {
                vertex_color = color;
                gl_Position = mvp * vec4(position, 1.0);
            }
        '''
        
        trail_fragment_shader = '''
            #version 330 core
            in vec4 vertex_color;
            uniform float time;
            out vec4 frag_color;
            void main() {
                // Glowing trail effect
                float glow = 0.6 + 0.4 * sin(time * 5.0);
                frag_color = vec4(vertex_color.rgb * glow, vertex_color.a * 0.8);
            }
        '''
        
        self.trail_program = self.ctx.program(
            vertex_shader=trail_vertex_shader,
            fragment_shader=trail_fragment_shader
        )
        
    def setup_geometry(self):
        """Setup modern geometry."""
        # Create motorcycle vertices (more detailed)
        vertices = np.array([
            # Main body (motorcycle shape)
            -1.5, -0.3,  0.8,  # Front left
             1.5, -0.3,  0.8,  # Front right
             1.5,  0.3,  0.8,  # Front top right
            -1.5,  0.3,  0.8,  # Front top left
            # Back
            -1.2, -0.3, -0.8,  # Back left
            -1.2,  0.3, -0.8,  # Back top left
             1.2,  0.3, -0.8,  # Back top right
             1.2, -0.3, -0.8,  # Back right
            # Top
            -1.5,  0.3,  0.8,  # Front top left
             1.5,  0.3,  0.8,  # Front top right
             1.2,  0.3, -0.8,  # Back top right
            -1.2,  0.3, -0.8,  # Back top left
            # Bottom
            -1.5, -0.3,  0.8,  # Front left
            -1.2, -0.3, -0.8,  # Back left
             1.2, -0.3, -0.8,  # Back right
             1.5, -0.3,  0.8,  # Front right
            # Right side
             1.5, -0.3,  0.8,  # Front right
             1.5,  0.3,  0.8,  # Front top right
             1.2,  0.3, -0.8,  # Back top right
             1.2, -0.3, -0.8,  # Back right
            # Left side
            -1.5, -0.3,  0.8,  # Front left
            -1.2, -0.3, -0.8,  # Back left
            -1.2,  0.3, -0.8,  # Back top left
            -1.5,  0.3,  0.8,  # Front top left
        ], dtype=np.float32)
        
        indices = np.array([
            0,  1,  2,  2,  3,  0,  # front
            4,  5,  6,  6,  7,  4,  # back
            8,  9, 10, 10, 11,  8,  # top
            12, 13, 14, 14, 15, 12, # bottom
            16, 17, 18, 18, 19, 16, # right
            20, 21, 22, 22, 23, 20, # left
        ], dtype=np.uint32)
        
        self.cycle_vbo = self.ctx.buffer(vertices)
        self.cycle_ibo = self.ctx.buffer(indices)
        self.cycle_vao = self.ctx.vertex_array(
            self.program,
            [(self.cycle_vbo, '3f', 'position')],
            self.cycle_ibo
        )
        
        # Create arena floor with grid
        floor_size = ARENA_SIZE
        grid_resolution = 20
        
        floor_vertices = []
        floor_indices = []
        
        # Create grid
        for i in range(grid_resolution + 1):
            for j in range(grid_resolution + 1):
                x = (i / grid_resolution - 0.5) * floor_size
                z = (j / grid_resolution - 0.5) * floor_size
                floor_vertices.extend([x, 0, z])
                
        # Create triangles
        for i in range(grid_resolution):
            for j in range(grid_resolution):
                base = i * (grid_resolution + 1) + j
                
                # Two triangles per grid cell
                floor_indices.extend([base, base + 1, base + grid_resolution + 1])
                floor_indices.extend([base + 1, base + grid_resolution + 2, base + grid_resolution + 1])
        
        self.floor_vbo = self.ctx.buffer(np.array(floor_vertices, dtype=np.float32))
        self.floor_ibo = self.ctx.buffer(np.array(floor_indices, dtype=np.uint32))
        self.floor_vao = self.ctx.vertex_array(
            self.program,
            [(self.floor_vbo, '3f', 'position')],
            self.floor_ibo
        )
        
    def handle_input(self, dt: float):
        """Handle input."""
        if self.game_over:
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
                
    def start_game(self, ai_mode: bool = False):
        """Start a new game."""
        print(f"🚀 Starting {'AI' if ai_mode else 'Two Player'} mode...")
        
        # Create players
        player1_pos = Vector3([-ARENA_SIZE/3, 1, 0])
        self.player1 = ModernLightCycle(player1_pos, BRIGHT_BLUE, "Player 1")
        
        if ai_mode:
            player2_pos = Vector3([ARENA_SIZE/3, 1, 0])
            self.player2 = ModernAI(player2_pos, BRIGHT_ORANGE, "AI")
        else:
            player2_pos = Vector3([ARENA_SIZE/3, 1, 0])
            self.player2 = ModernLightCycle(player2_pos, BRIGHT_ORANGE, "Player 2")
            
        self.state = "PLAYING"
        self.game_over = False
        self.winner = None
        self.start_time = time.time()
        
        # Clear particles
        self.particle_system.particles.clear()
        
        print("✅ Game started!")
        
    def update(self, dt: float):
        """Update game."""
        if self.state != "PLAYING":
            return
            
        # Update camera
        self.camera.update(dt)
        
        self.handle_input(dt)
        
        # AI decision
        if isinstance(self.player2, ModernAI):
            self.player2.make_decision(self.player1, dt)
            
        # Move players
        if self.player1:
            self.player1.move(dt, self.particle_system)
        if self.player2:
            self.player2.move(dt, self.particle_system)
            
        # Update particles
        self.particle_system.update(dt)
            
        # Check collisions
        if self.player1 and self.player1.check_collision(self.player2):
            self.player1.crash(self.particle_system)
            print("💥 Player 1 crashed!")
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash(self.particle_system)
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
        self.start_time = time.time()
        
        # Clear players
        self.player1 = None
        self.player2 = None
        
        # Clear particles
        self.particle_system.particles.clear()
        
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
                    float pulse = 0.3 + 0.7 * sin(time * 2.0);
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
        
    def render_trail(self, cycle: ModernLightCycle, mvp_matrix: Matrix44):
        """Render neon trail."""
        if len(cycle.trail) < 2:
            return
            
        # Create trail vertices
        trail_vertices = []
        for i, pos in enumerate(cycle.trail):
            trail_vertices.extend([pos.x, pos.y + 0.1, pos.z])
            
        if trail_vertices:
            # Create trail VBO
            trail_vbo = self.ctx.buffer(np.array(trail_vertices, dtype=np.float32))
            trail_vao = self.ctx.vertex_array(
                self.trail_program,
                [(trail_vbo, '3f', 'position')],
            )
            
            # Render trail
            self.trail_program['mvp'].write(mvp_matrix.astype(np.float32))
            self.trail_program['color'].write(np.array(cycle.color, dtype=np.float32))
            self.trail_program['time'].write(np.float32(time.time()))
            
            self.ctx.enable(moderngl.BLEND)
            trail_vao.render(moderngl.LINE_STRIP)
            self.ctx.disable(moderngl.BLEND)
        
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
            
            # Render trails
            if self.player1 and self.player1.alive:
                self.render_trail(self.player1, mvp_matrix)
            if self.player2 and self.player2.alive:
                self.render_trail(self.player2, mvp_matrix)
            
            # Render players
            if self.player1 and self.player1.alive:
                self.render_cycle(self.player1, mvp_matrix, time)
            if self.player2 and self.player2.alive:
                self.render_cycle(self.player2, mvp_matrix, time)
                
            # Render particles
            self.particle_system.render(mvp_matrix)
        
    def render_cycle(self, cycle: ModernLightCycle, mvp_matrix: Matrix44, time: float):
        """Render cycle."""
        cycle_mvp = mvp_matrix * cycle.model_matrix
        self.program['mvp'].write(cycle_mvp.astype(np.float32))
        self.program['color'].write(np.array(cycle.color, dtype=np.float32))
        self.program['time'].write(np.float32(time))
        self.cycle_vao.render()
        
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
    ModernTron3D.run()

if __name__ == "__main__":
    main()