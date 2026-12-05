#!/usr/bin/env python3
"""
TRON 3D - Modern Gaming Experience (Simplified)
A proper 3D TRON game with modern graphics and effects.
"""

import moderngl
import moderngl_window as mglw
import numpy as np
import math
import time
import random
from typing import List, Tuple, Optional
from pyrr import Matrix44, Vector3

# Game constants
ARENA_SIZE = 50.0
GRID_SIZE = 1.0
CYCLE_SPEED = 15.0
TRAIL_LENGTH = 300
FPS = 60

# Colors (Modern neon)
NEON_BLUE = (0.0, 0.8, 1.0, 1.0)
NEON_ORANGE = (1.0, 0.4, 0.0, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)
DARK_GRAY = (0.05, 0.05, 0.05, 1.0)

# Game states
MENU = 0
PLAYING = 1
GAME_OVER = 2

class ModernCamera:
    """Modern 3D Camera."""
    
    def __init__(self):
        self.position = Vector3([0, 25, 40])
        self.target = Vector3([0, 0, 0])
        self.up = Vector3([0, 1, 0])
        self.fov = 75.0
        self.near = 0.1
        self.far = 200.0
        
        # Camera movement
        self.yaw = -90.0
        self.pitch = -20.0
        self.distance = 50.0
        
        # Smooth following
        self.follow_speed = 3.0
        self.target_position = self.position.copy()
        self.target_target = self.target.copy()
        
    def update(self, dt: float):
        """Update camera with smooth following."""
        # Smooth interpolation
        self.position = self.position + (self.target_position - self.position) * self.follow_speed * dt
        self.target = self.target + (self.target_target - self.target) * self.follow_speed * dt
        
        # Calculate position based on angles
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)
        
        self.position.x = self.target.x + self.distance * math.cos(pitch_rad) * math.cos(yaw_rad)
        self.position.y = self.target.y + self.distance * math.sin(pitch_rad)
        self.position.z = self.target.z + self.distance * math.cos(pitch_rad) * math.sin(yaw_rad)
        
    def set_target(self, target: Vector3):
        """Set camera target for smooth following."""
        self.target_target = target.copy()
        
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

class ModernLightCycle:
    """Modern 3D Light Cycle."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], name: str = "Player"):
        self.position = position
        self.color = color
        self.name = name
        self.direction = Vector3([1, 0, 0])
        self.trail: List[Vector3] = [position.copy()]
        self.alive = True
        self.speed = CYCLE_SPEED
        self.rotation = 0.0
        
        # Animation
        self.bob_offset = 0.0
        self.bob_speed = 6.0
        self.glow_intensity = 1.0
        
        # Model matrix
        self.model_matrix = Matrix44.identity()
        self.update_model_matrix()
        
    def move(self, dt: float) -> None:
        """Move with animation."""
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
            
        # Update animation
        self.bob_offset += self.bob_speed * dt
        self.rotation = math.atan2(self.direction.z, self.direction.x)
        
        # Pulsing glow
        self.glow_intensity = 0.8 + 0.2 * math.sin(time.time() * 4.0)
        
        self.update_model_matrix()
        
    def change_direction(self, new_direction: Vector3) -> None:
        """Change direction."""
        if not self.alive:
            return
            
        opposite = -self.direction
        if not np.allclose(new_direction, opposite, atol=0.1):
            self.direction = new_direction.normalised
            
    def update_model_matrix(self) -> None:
        """Update model matrix with animation."""
        # Bob animation
        bob_y = math.sin(self.bob_offset) * 0.3
        
        # Create transformation
        translation = Matrix44.from_translation(self.position + Vector3([0, bob_y, 0]))
        rotation = Matrix44.from_y_rotation(self.rotation)
        scale = Matrix44.from_scale([3.0, 1.5, 1.0])
        
        self.model_matrix = translation * rotation * scale
        
    def check_collision(self, other_cycle: 'ModernLightCycle') -> bool:
        """Check collision."""
        if not self.alive:
            return False
            
        # Wall collision
        if (abs(self.position.x) > ARENA_SIZE/2 or 
            abs(self.position.z) > ARENA_SIZE/2):
            return True
            
        # Own trail collision (skip recent points)
        if len(self.trail) > 15:
            for trail_pos in self.trail[:-15]:
                distance = (self.position - trail_pos).length
                if distance < GRID_SIZE * 1.2:
                    return True
                    
        # Other trail collision
        for trail_pos in other_cycle.trail:
            distance = (self.position - trail_pos).length
            if distance < GRID_SIZE * 1.2:
                return True
                
        return False
        
    def crash(self) -> None:
        """Handle crash."""
        self.alive = False

class ModernAI(ModernLightCycle):
    """Advanced AI."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], name: str = "AI"):
        super().__init__(position, color, name)
        self.direction = Vector3([-1, 0, 0])
        self.last_decision_time = 0
        self.decision_interval = 0.08
        
    def make_decision(self, other_cycle: ModernLightCycle, dt: float) -> None:
        """Advanced AI decision making."""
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
        
        # Score each direction
        best_direction = None
        best_score = -float('inf')
        
        for direction in directions:
            test_pos = self.position + direction * GRID_SIZE * 2
            
            # Wall penalty
            if (abs(test_pos.x) > ARENA_SIZE/2 or abs(test_pos.z) > ARENA_SIZE/2):
                continue
                
            score = 0
            
            # Distance to walls (prefer center)
            wall_distance = min(
                ARENA_SIZE/2 - abs(test_pos.x),
                ARENA_SIZE/2 - abs(test_pos.z)
            )
            score += wall_distance * 0.1
            
            # Avoid own trail
            min_trail_distance = float('inf')
            for trail_pos in self.trail[:-10]:
                distance = (test_pos - trail_pos).length
                min_trail_distance = min(min_trail_distance, distance)
            
            if min_trail_distance < GRID_SIZE * 2:
                score -= 100
            else:
                score += min_trail_distance * 0.2
                
            # Avoid opponent trail
            min_opponent_distance = float('inf')
            for trail_pos in other_cycle.trail:
                distance = (test_pos - trail_pos).length
                min_opponent_distance = min(min_opponent_distance, distance)
                
            if min_opponent_distance < GRID_SIZE * 2:
                score -= 50
            else:
                score += min_opponent_distance * 0.1
                
            # Prefer current direction
            if np.allclose(direction, self.direction, atol=0.1):
                score += 10
                
            if score > best_score:
                best_score = score
                best_direction = direction
                
        if best_direction is not None:
            self.change_direction(best_direction)

class ModernParticleSystem:
    """Advanced particle system."""
    
    def __init__(self, ctx: moderngl.Context):
        self.ctx = ctx
        self.particles: List[dict] = []
        self.max_particles = 2000
        
        # Trail particles
        self.trail_program = ctx.program(
            vertex_shader='''
                #version 330 core
                in vec3 position;
                in vec4 color;
                in float size;
                
                uniform mat4 mvp;
                
                out vec4 frag_color;
                
                void main() {
                    gl_Position = mvp * vec4(position, 1.0);
                    gl_PointSize = size;
                    frag_color = color;
                }
            ''',
            fragment_shader='''
                #version 330 core
                in vec4 frag_color;
                out vec4 color;
                
                void main() {
                    vec2 coord = gl_PointCoord - vec2(0.5);
                    float dist = length(coord);
                    
                    // Create glow effect
                    float alpha = frag_color.a * (1.0 - smoothstep(0.0, 0.5, dist));
                    color = vec4(frag_color.rgb, alpha);
                }
            '''
        )
        
    def add_trail_particle(self, position: Vector3, color: Tuple[float, float, float, float], 
                          size: float = 3.0, lifetime: float = 2.0):
        """Add trail particle."""
        if len(self.particles) >= self.max_particles:
            self.particles.pop(0)
            
        self.particles.append({
            'position': position.copy(),
            'color': color,
            'size': size,
            'lifetime': lifetime,
            'age': 0.0,
            'type': 'trail'
        })
        
    def add_explosion(self, position: Vector3, color: Tuple[float, float, float, float]):
        """Add explosion particles."""
        for _ in range(30):
            if len(self.particles) >= self.max_particles:
                break
                
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(8, 20)
            direction = Vector3(math.cos(angle), random.uniform(-0.5, 0.5), math.sin(angle))
            
            self.particles.append({
                'position': position.copy(),
                'velocity': direction * speed,
                'color': color,
                'size': random.uniform(4, 10),
                'lifetime': random.uniform(0.8, 2.0),
                'age': 0.0,
                'type': 'explosion'
            })
        
    def update(self, dt: float):
        """Update particles."""
        for particle in self.particles[:]:
            particle['age'] += dt
            
            if particle['type'] == 'explosion' and 'velocity' in particle:
                particle['position'] += particle['velocity'] * dt
                particle['velocity'] *= 0.92  # Damping
                
            if particle['age'] >= particle['lifetime']:
                self.particles.remove(particle)
            else:
                # Fade out
                alpha = 1.0 - (particle['age'] / particle['lifetime'])
                particle['color'] = (*particle['color'][:3], alpha)
                
    def render(self, mvp_matrix: Matrix44):
        """Render particles."""
        if not self.particles:
            return
            
        # Prepare data
        positions = np.array([p['position'] for p in self.particles], dtype=np.float32)
        colors = np.array([p['color'] for p in self.particles], dtype=np.float32)
        sizes = np.array([p['size'] for p in self.particles], dtype=np.float32)
        
        # Create buffers
        vbo = self.ctx.buffer(np.column_stack([positions, colors, sizes]).astype(np.float32))
        vao = self.ctx.vertex_array(
            self.trail_program,
            [(vbo, '3f 4f 1f', 'position', 'color', 'size')]
        )
        
        # Render
        self.trail_program['mvp'].write(mvp_matrix.astype(np.float32))
        
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        vao.render(moderngl.POINTS)
        self.ctx.disable(moderngl.BLEND)
        
        vbo.release()
        vao.release()

class Tron3DModern(mglw.WindowConfig):
    """Modern 3D TRON game."""
    
    title = "TRON 3D - Modern Gaming Experience"
    window_size = (1920, 1080)
    resizable = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Game state
        self.state = MENU
        self.winner = None
        
        print("🎮 TRON 3D - Modern Gaming Experience")
        print("=" * 50)
        print("Game initialized successfully!")
        print("Controls:")
        print("  1 - Two Player Mode")
        print("  2 - AI Opponent Mode")
        print("  Arrow Keys - Player 1")
        print("  WASD - Player 2")
        print("  F - Toggle Fullscreen")
        print("  ESC - Exit Game")
        print("=" * 50)
        
        # Players
        self.player1: Optional[ModernLightCycle] = None
        self.player2: Optional[ModernLightCycle] = None
        self.ai_mode = False
        
        # Camera
        self.camera = ModernCamera()
        
        # Particle system
        self.particle_system = ModernParticleSystem(self.ctx)
        
        # Setup
        self.setup_shaders()
        self.setup_geometry()
        
        # Input
        self.keys_pressed = set()
        
        # Lighting
        self.light_positions = [
            Vector3([0, 20, 0]),
            Vector3([15, 10, 15]),
            Vector3([-15, 10, 15]),
            Vector3([15, 10, -15]),
            Vector3([-15, 10, -15]),
        ]
        
    def setup_shaders(self):
        """Setup modern shaders."""
        vertex_shader = '''
            #version 330 core
            in vec3 position;
            in vec3 normal;
            
            uniform mat4 model;
            uniform mat4 view;
            uniform mat4 projection;
            
            out vec3 frag_pos;
            out vec3 frag_normal;
            
            void main() {
                frag_pos = vec3(model * vec4(position, 1.0));
                frag_normal = mat3(transpose(inverse(model))) * normal;
                
                gl_Position = projection * view * vec4(frag_pos, 1.0);
            }
        '''
        
        fragment_shader = '''
            #version 330 core
            in vec3 frag_pos;
            in vec3 frag_normal;
            
            uniform vec4 color;
            uniform vec3 light_positions[5];
            uniform vec3 view_pos;
            uniform float time;
            uniform float glow_intensity;
            
            out vec4 frag_color;
            
            void main() {
                vec3 norm = normalize(frag_normal);
                vec3 view_dir = normalize(view_pos - frag_pos);
                
                // Multiple light sources
                vec3 total_light = vec3(0.0);
                
                for (int i = 0; i < 5; i++) {
                    vec3 light_dir = normalize(light_positions[i] - frag_pos);
                    float distance = length(light_positions[i] - frag_pos);
                    float attenuation = 1.0 / (1.0 + 0.1 * distance + 0.01 * distance * distance);
                    
                    float diff = max(dot(norm, light_dir), 0.0);
                    total_light += diff * attenuation;
                }
                
                // Rim lighting for neon effect
                float rim = 1.0 - max(dot(view_dir, norm), 0.0);
                rim = pow(rim, 1.5);
                
                // Pulsing effect
                float pulse = 0.7 + 0.3 * sin(time * 3.0);
                
                vec3 final_color = color.rgb * (0.2 + 0.8 * total_light) + rim * color.rgb * 0.8;
                final_color *= pulse * glow_intensity;
                
                frag_color = vec4(final_color, color.a);
            }
        '''
        
        self.program = self.ctx.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader
        )
        
    def setup_geometry(self):
        """Setup 3D geometry."""
        # Create cube vertices (position + normal)
        vertices = np.array([
            # Front face
            -1.0, -1.0,  1.0,  0.0,  0.0,  1.0,
             1.0, -1.0,  1.0,  0.0,  0.0,  1.0,
             1.0,  1.0,  1.0,  0.0,  0.0,  1.0,
            -1.0,  1.0,  1.0,  0.0,  0.0,  1.0,
            # Back face
            -1.0, -1.0, -1.0,  0.0,  0.0, -1.0,
            -1.0,  1.0, -1.0,  0.0,  0.0, -1.0,
             1.0,  1.0, -1.0,  0.0,  0.0, -1.0,
             1.0, -1.0, -1.0,  0.0,  0.0, -1.0,
            # Top face
            -1.0,  1.0, -1.0,  0.0,  1.0,  0.0,
            -1.0,  1.0,  1.0,  0.0,  1.0,  0.0,
             1.0,  1.0,  1.0,  0.0,  1.0,  0.0,
             1.0,  1.0, -1.0,  0.0,  1.0,  0.0,
            # Bottom face
            -1.0, -1.0, -1.0,  0.0, -1.0,  0.0,
             1.0, -1.0, -1.0,  0.0, -1.0,  0.0,
             1.0, -1.0,  1.0,  0.0, -1.0,  0.0,
            -1.0, -1.0,  1.0,  0.0, -1.0,  0.0,
            # Right face
             1.0, -1.0, -1.0,  1.0,  0.0,  0.0,
             1.0,  1.0, -1.0,  1.0,  0.0,  0.0,
             1.0,  1.0,  1.0,  1.0,  0.0,  0.0,
             1.0, -1.0,  1.0,  1.0,  0.0,  0.0,
            # Left face
            -1.0, -1.0, -1.0, -1.0,  0.0,  0.0,
            -1.0, -1.0,  1.0, -1.0,  0.0,  0.0,
            -1.0,  1.0,  1.0, -1.0,  0.0,  0.0,
            -1.0,  1.0, -1.0, -1.0,  0.0,  0.0,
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
            [(self.cube_vbo, '3f 3f', 'position', 'normal')],
            self.cube_ibo
        )
        
        # Create arena floor
        floor_vertices = np.array([
            -ARENA_SIZE/2, 0, -ARENA_SIZE/2,  0, 1, 0,
             ARENA_SIZE/2, 0, -ARENA_SIZE/2,  0, 1, 0,
             ARENA_SIZE/2, 0,  ARENA_SIZE/2,  0, 1, 0,
            -ARENA_SIZE/2, 0,  ARENA_SIZE/2,  0, 1, 0,
        ], dtype=np.float32)
        
        floor_indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
        
        self.floor_vbo = self.ctx.buffer(floor_vertices)
        self.floor_ibo = self.ctx.buffer(floor_indices)
        self.floor_vao = self.ctx.vertex_array(
            self.program,
            [(self.floor_vbo, '3f 3f', 'position', 'normal')],
            self.floor_ibo
        )
        
    def reset_game(self):
        """Reset game."""
        # Player 1 (blue)
        player1_pos = Vector3([-ARENA_SIZE/3, 0, 0])
        self.player1 = ModernLightCycle(player1_pos, NEON_BLUE, "Player 1")
        
        if self.ai_mode:
            # AI opponent (orange)
            player2_pos = Vector3([ARENA_SIZE/3, 0, 0])
            self.player2 = ModernAI(player2_pos, NEON_ORANGE, "AI")
        else:
            # Player 2 (orange)
            player2_pos = Vector3([ARENA_SIZE/3, 0, 0])
            self.player2 = ModernLightCycle(player2_pos, NEON_ORANGE, "Player 2")
            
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
        if self.ai_mode and isinstance(self.player2, ModernAI):
            self.player2.make_decision(self.player1, dt)
            
        # Move players
        if self.player1:
            self.player1.move(dt)
        if self.player2:
            self.player2.move(dt)
            
        # Check collisions
        if self.player1 and self.player1.check_collision(self.player2):
            self.player1.crash()
            self.particle_system.add_explosion(self.player1.position, self.player1.color)
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash()
            self.particle_system.add_explosion(self.player2.position, self.player2.color)
            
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
                
        # Update camera
        if self.player1 and self.player2:
            center = (self.player1.position + self.player2.position) * 0.5
            self.camera.set_target(center)
            
        # Update particles
        self.particle_system.update(dt)
        
        # Add trail particles
        if self.player1 and self.player1.alive:
            self.particle_system.add_trail_particle(self.player1.position, self.player1.color, 2.0, 1.5)
        if self.player2 and self.player2.alive:
            self.particle_system.add_trail_particle(self.player2.position, self.player2.color, 2.0, 1.5)
            
    def on_render(self, time: float, frame_time: float):
        """Render scene."""
        dt = frame_time
        self.update(dt)
        
        # Clear screen
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)
        self.ctx.enable(moderngl.DEPTH_TEST)
        
        # Get matrices
        view_matrix = self.camera.get_view_matrix()
        projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
        mvp_matrix = projection_matrix * view_matrix
        
        if self.state == PLAYING:
            # Render arena floor
            self.render_arena_floor(mvp_matrix)
            
            # Render players
            if self.player1:
                self.render_cycle(self.player1, mvp_matrix)
            if self.player2:
                self.render_cycle(self.player2, mvp_matrix)
                
            # Render particles
            self.particle_system.render(mvp_matrix)
        else:
            # Render menu or game over screen
            self.render_menu_screen()
        
    def render_arena_floor(self, mvp_matrix: Matrix44):
        """Render arena floor."""
        view_matrix = self.camera.get_view_matrix()
        projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
        
        self.program['model'].write(Matrix44.identity().astype(np.float32))
        self.program['view'].write(view_matrix.astype(np.float32))
        self.program['projection'].write(projection_matrix.astype(np.float32))
        self.program['color'].write(np.array(DARK_GRAY, dtype=np.float32))
        self.program['light_positions'].write(np.array([light.astype(np.float32) for light in self.light_positions]).flatten())
        self.program['view_pos'].write(np.array(self.camera.position, dtype=np.float32))
        self.program['time'].write(np.float32(time.time()))
        self.program['glow_intensity'].write(np.float32(1.0))
        
        self.floor_vao.render()
        
    def render_cycle(self, cycle: ModernLightCycle, mvp_matrix: Matrix44):
        """Render cycle."""
        if not cycle.alive:
            return
            
        view_matrix = self.camera.get_view_matrix()
        projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
        
        self.program['model'].write(cycle.model_matrix.astype(np.float32))
        self.program['view'].write(view_matrix.astype(np.float32))
        self.program['projection'].write(projection_matrix.astype(np.float32))
        self.program['color'].write(np.array(cycle.color, dtype=np.float32))
        self.program['light_positions'].write(np.array([light.astype(np.float32) for light in self.light_positions]).flatten())
        self.program['view_pos'].write(np.array(self.camera.position, dtype=np.float32))
        self.program['time'].write(np.float32(time.time()))
        self.program['glow_intensity'].write(np.float32(cycle.glow_intensity))
        
        self.cube_vao.render()
        
    def render_menu_screen(self):
        """Render menu or game over screen using OpenGL."""
        # For now, just render a simple colored quad to show something
        # In a full implementation, you'd use text rendering or UI elements
        
        # Create a simple shader for menu rendering
        if not hasattr(self, 'menu_program'):
            self.menu_program = self.ctx.program(
                vertex_shader='''
                    #version 330 core
                    in vec2 position;
                    uniform vec2 resolution;
                    void main() {
                        vec2 pos = (position / resolution) * 2.0 - 1.0;
                        gl_Position = vec4(pos, 0.0, 1.0);
                    }
                ''',
                fragment_shader='''
                    #version 330 core
                    uniform float time;
                    out vec4 color;
                    void main() {
                        // Create a pulsing neon effect
                        float pulse = 0.5 + 0.5 * sin(time * 2.0);
                        color = vec4(0.0, pulse, pulse, 1.0);
                    }
                '''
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
    Tron3DModern.run()

if __name__ == "__main__":
    main()
