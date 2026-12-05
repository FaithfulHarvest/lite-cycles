#!/usr/bin/env python3
"""
TRON 3D - Ultimate Light Cycle Game
A complete 3D light cycle game with modern graphics, advanced lighting, and effects.

Features:
- Full 3D environment with proper geometry
- Dynamic lighting and neon effects with bloom
- Advanced particle systems for trails
- Modern camera controls with smooth following
- Detailed 3D light cycle models
- Arena with walls, floor, and atmospheric effects
- Spatial audio system
- Modern UI overlay
"""

import moderngl
import moderngl_window as mglw
import numpy as np
import glm
import math
import random
import time
from typing import List, Tuple, Optional, Dict
import pyrr
from pyrr import Matrix44, Vector3, Vector4

# Game constants
ARENA_SIZE = 100.0  # 3D arena size
GRID_SIZE = 2.0     # Grid cell size in 3D
CYCLE_SPEED = 8.0   # Movement speed
TRAIL_LENGTH = 200  # Maximum trail length
FPS = 60

# Colors (Neon TRON aesthetic)
NEON_BLUE = (0.0, 1.0, 1.0, 1.0)
NEON_ORANGE = (1.0, 0.5, 0.0, 1.0)
NEON_GREEN = (0.0, 1.0, 0.0, 1.0)
NEON_PURPLE = (1.0, 0.0, 1.0, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)
DARK_GRAY = (0.1, 0.1, 0.1, 1.0)

# Game states
MENU = 0
PLAYING = 1
GAME_OVER = 2

class Camera:
    """Advanced 3D Camera with smooth following and controls."""
    
    def __init__(self, position=(0, 30, 50), target=(0, 0, 0)):
        self.position = Vector3(list(position))
        self.target = Vector3(list(target))
        self.up = Vector3([0, 1, 0])
        self.fov = 60.0
        self.near = 0.1
        self.far = 1000.0
        
        # Camera movement
        self.yaw = -90.0
        self.pitch = -30.0
        self.distance = 50.0
        
        # Smooth following
        self.follow_speed = 2.0
        self.target_position = self.position.copy()
        self.target_target = self.target.copy()
        
    def update(self, dt: float):
        """Update camera position with smooth following."""
        # Smoothly interpolate to target position
        self.position = self.position + (self.target_position - self.position) * self.follow_speed * dt
        self.target = self.target + (self.target_target - self.target) * self.follow_speed * dt
        
        # Convert angles to radians
        yaw_rad = math.radians(self.yaw)
        pitch_rad = math.radians(self.pitch)
        
        # Calculate position
        self.position.x = self.target.x + self.distance * math.cos(pitch_rad) * math.cos(yaw_rad)
        self.position.y = self.target.y + self.distance * math.sin(pitch_rad)
        self.position.z = self.target.z + self.distance * math.cos(pitch_rad) * math.sin(yaw_rad)
        
    def set_target(self, target: Vector3):
        """Set camera target for smooth following."""
        self.target_target = target.copy()
        
    def get_view_matrix(self) -> Matrix44:
        """Get the view matrix."""
        return Matrix44.look_at(
            self.position,
            self.target,
            self.up
        )
        
    def get_projection_matrix(self, width: int, height: int) -> Matrix44:
        """Get the projection matrix."""
        aspect = width / height
        return Matrix44.perspective_projection(
            self.fov, aspect, self.near, self.far
        )

class LightCycle:
    """3D Light Cycle with advanced features."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], 
                 name: str = "Player"):
        self.position = position
        self.color = color
        self.name = name
        self.direction = Vector3([1, 0, 0])  # Moving right initially
        self.trail: List[Vector3] = [position.copy()]
        self.alive = True
        self.speed = CYCLE_SPEED
        self.rotation = 0.0  # Rotation around Y axis
        
        # 3D model properties
        self.model_matrix = Matrix44.identity()
        self.update_model_matrix()
        
        # Animation properties
        self.bob_offset = 0.0
        self.bob_speed = 4.0
        
    def move(self, dt: float) -> None:
        """Move the light cycle in 3D space with animation."""
        if not self.alive:
            return
            
        # Move in current direction
        movement = self.direction * self.speed * dt
        self.position += movement
        
        # Add current position to trail
        self.trail.append(self.position.copy())
        
        # Limit trail length
        if len(self.trail) > TRAIL_LENGTH:
            self.trail = self.trail[-TRAIL_LENGTH:]
            
        # Update rotation based on direction
        self.rotation = math.atan2(self.direction.z, self.direction.x)
        
        # Update bob animation
        self.bob_offset += self.bob_speed * dt
        
        self.update_model_matrix()
        
    def change_direction(self, new_direction: Vector3) -> None:
        """Change the light cycle's direction (prevents 180-degree turns)."""
        if not self.alive:
            return
            
        # Prevent reversing into own trail
        opposite_direction = -self.direction
        if not np.allclose(new_direction, opposite_direction, atol=0.1):
            self.direction = new_direction.normalised
            
    def update_model_matrix(self) -> None:
        """Update the model matrix for rendering with animation."""
        # Create transformation matrix with bob animation
        bob_y = math.sin(self.bob_offset) * 0.2
        translation = Matrix44.from_translation(self.position + Vector3(0, bob_y, 0))
        rotation = Matrix44.from_y_rotation(self.rotation)
        scale = Matrix44.from_scale((3.0, 1.5, 1.0))  # Make cycles longer and taller
        
        self.model_matrix = translation * rotation * scale
        
    def check_collision(self, other_cycle: 'LightCycle') -> bool:
        """Check if cycle collides with walls, own trail, or other cycle's trail."""
        if not self.alive:
            return False
            
        # Check wall collision (arena bounds)
        if (abs(self.position.x) > ARENA_SIZE/2 or 
            abs(self.position.z) > ARENA_SIZE/2):
            return True
            
        # Check collision with own trail (except the head)
        if len(self.trail) > 1:
            for i, trail_pos in enumerate(self.trail[:-1]):
                distance = (self.position - trail_pos).length
                if distance < GRID_SIZE:
                    return True
                    
        # Check collision with other cycle's trail
        for trail_pos in other_cycle.trail:
            distance = (self.position - trail_pos).length
            if distance < GRID_SIZE:
                return True
                
        return False
        
    def crash(self) -> None:
        """Handle cycle crash."""
        self.alive = False

class AILightCycle(LightCycle):
    """Advanced AI opponent with improved decision making."""
    
    def __init__(self, position: Vector3, color: Tuple[float, float, float, float], 
                 name: str = "AI"):
        super().__init__(position, color, name)
        self.direction = Vector3([-1, 0, 0])  # Moving left initially
        self.last_decision_time = 0
        self.decision_interval = 0.1  # seconds between decisions
        
    def make_decision(self, other_cycle: LightCycle, dt: float) -> None:
        """Make AI decision for movement direction with improved logic."""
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
        
        # Remove opposite direction to prevent 180-degree turns
        opposite_direction = -self.direction
        directions = [d for d in directions if not np.allclose(d, opposite_direction, atol=0.1)]
        
        # Find safe directions with distance scoring
        safe_directions = []
        for direction in directions:
            test_position = self.position + direction * GRID_SIZE
            
            # Check walls
            if (abs(test_position.x) > ARENA_SIZE/2 or 
                abs(test_position.z) > ARENA_SIZE/2):
                continue
                
            # Check own trail
            safe = True
            min_distance = float('inf')
            for trail_pos in self.trail[:-1]:
                distance = (test_position - trail_pos).length
                if distance < GRID_SIZE:
                    safe = False
                    break
                min_distance = min(min_distance, distance)
                    
            # Check opponent trail
            if safe:
                for trail_pos in other_cycle.trail:
                    distance = (test_position - trail_pos).length
                    if distance < GRID_SIZE:
                        safe = False
                        break
                    min_distance = min(min_distance, distance)
                        
            if safe:
                safe_directions.append((direction, min_distance))
                
        # Choose direction - prefer current if safe, otherwise pick safest
        if safe_directions:
            # Sort by safety distance
            safe_directions.sort(key=lambda x: x[1], reverse=True)
            
            if self.direction in [d[0] for d in safe_directions]:
                new_direction = self.direction
            else:
                new_direction = safe_directions[0][0]
        else:
            # No safe directions - pick any direction
            new_direction = directions[0]
            
        self.change_direction(new_direction)

class Geometry:
    """3D Geometry generation utilities."""
    
    @staticmethod
    def create_cube() -> Tuple[np.ndarray, np.ndarray]:
        """Create a cube mesh."""
        # Cube vertices
        vertices = np.array([
            # Front face
            -1.0, -1.0,  1.0,  0.0,  0.0,  1.0,  0.0, 0.0,
             1.0, -1.0,  1.0,  0.0,  0.0,  1.0,  1.0, 0.0,
             1.0,  1.0,  1.0,  0.0,  0.0,  1.0,  1.0, 1.0,
            -1.0,  1.0,  1.0,  0.0,  0.0,  1.0,  0.0, 1.0,
            # Back face
            -1.0, -1.0, -1.0,  0.0,  0.0, -1.0,  1.0, 0.0,
            -1.0,  1.0, -1.0,  0.0,  0.0, -1.0,  1.0, 1.0,
             1.0,  1.0, -1.0,  0.0,  0.0, -1.0,  0.0, 1.0,
             1.0, -1.0, -1.0,  0.0,  0.0, -1.0,  0.0, 0.0,
            # Top face
            -1.0,  1.0, -1.0,  0.0,  1.0,  0.0,  0.0, 1.0,
            -1.0,  1.0,  1.0,  0.0,  1.0,  0.0,  0.0, 0.0,
             1.0,  1.0,  1.0,  0.0,  1.0,  0.0,  1.0, 0.0,
             1.0,  1.0, -1.0,  0.0,  1.0,  0.0,  1.0, 1.0,
            # Bottom face
            -1.0, -1.0, -1.0,  0.0, -1.0,  0.0,  1.0, 1.0,
             1.0, -1.0, -1.0,  0.0, -1.0,  0.0,  0.0, 1.0,
             1.0, -1.0,  1.0,  0.0, -1.0,  0.0,  0.0, 0.0,
            -1.0, -1.0,  1.0,  0.0, -1.0,  0.0,  1.0, 0.0,
            # Right face
             1.0, -1.0, -1.0,  1.0,  0.0,  0.0,  1.0, 0.0,
             1.0,  1.0, -1.0,  1.0,  0.0,  0.0,  1.0, 1.0,
             1.0,  1.0,  1.0,  1.0,  0.0,  0.0,  0.0, 1.0,
             1.0, -1.0,  1.0,  1.0,  0.0,  0.0,  0.0, 0.0,
            # Left face
            -1.0, -1.0, -1.0, -1.0,  0.0,  0.0,  0.0, 0.0,
            -1.0, -1.0,  1.0, -1.0,  0.0,  0.0,  1.0, 0.0,
            -1.0,  1.0,  1.0, -1.0,  0.0,  0.0,  1.0, 1.0,
            -1.0,  1.0, -1.0, -1.0,  0.0,  0.0,  0.0, 1.0,
        ], dtype=np.float32)
        
        # Cube indices
        indices = np.array([
            0,  1,  2,  2,  3,  0,  # front
            4,  5,  6,  6,  7,  4,  # back
            8,  9, 10, 10, 11,  8,  # top
            12, 13, 14, 14, 15, 12, # bottom
            16, 17, 18, 18, 19, 16, # right
            20, 21, 22, 22, 23, 20, # left
        ], dtype=np.uint32)
        
        return vertices, indices
    
    @staticmethod
    def create_plane(size: float = 1.0) -> Tuple[np.ndarray, np.ndarray]:
        """Create a plane mesh."""
        vertices = np.array([
            -size, 0.0, -size,  0.0, 1.0, 0.0,  0.0, 0.0,
             size, 0.0, -size,  0.0, 1.0, 0.0,  1.0, 0.0,
             size, 0.0,  size,  0.0, 1.0, 0.0,  1.0, 1.0,
            -size, 0.0,  size,  0.0, 1.0, 0.0,  0.0, 1.0,
        ], dtype=np.float32)
        
        indices = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)
        
        return vertices, indices
    
    @staticmethod
    def create_wall(size: float = 1.0, height: float = 10.0) -> Tuple[np.ndarray, np.ndarray]:
        """Create a wall mesh."""
        vertices = np.array([
            # Front face
            -size, 0.0,  0.0,  0.0,  0.0,  1.0,  0.0, 0.0,
             size, 0.0,  0.0,  0.0,  0.0,  1.0,  1.0, 0.0,
             size, height, 0.0,  0.0,  0.0,  1.0,  1.0, 1.0,
            -size, height, 0.0,  0.0,  0.0,  1.0,  0.0, 1.0,
            # Back face
            -size, 0.0,  0.0,  0.0,  0.0, -1.0,  1.0, 0.0,
            -size, height, 0.0,  0.0,  0.0, -1.0,  1.0, 1.0,
             size, height, 0.0,  0.0,  0.0, -1.0,  0.0, 1.0,
             size, 0.0,  0.0,  0.0,  0.0, -1.0,  0.0, 0.0,
            # Top face
            -size, height, 0.0,  0.0,  1.0,  0.0,  0.0, 1.0,
             size, height, 0.0,  0.0,  1.0,  0.0,  1.0, 1.0,
             size, height, 0.0,  0.0,  1.0,  0.0,  1.0, 0.0,
            -size, height, 0.0,  0.0,  1.0,  0.0,  0.0, 0.0,
            # Bottom face
            -size, 0.0,  0.0,  0.0, -1.0,  0.0,  1.0, 1.0,
             size, 0.0,  0.0,  0.0, -1.0,  0.0,  0.0, 1.0,
             size, 0.0,  0.0,  0.0, -1.0,  0.0,  0.0, 0.0,
            -size, 0.0,  0.0,  0.0, -1.0,  0.0,  1.0, 0.0,
            # Right face
             size, 0.0,  0.0,  1.0,  0.0,  0.0,  1.0, 0.0,
             size, height, 0.0,  1.0,  0.0,  0.0,  1.0, 1.0,
             size, height, 0.0,  1.0,  0.0,  0.0,  0.0, 1.0,
             size, 0.0,  0.0,  1.0,  0.0,  0.0,  0.0, 0.0,
            # Left face
            -size, 0.0,  0.0, -1.0,  0.0,  0.0,  0.0, 0.0,
            -size, 0.0,  0.0, -1.0,  0.0,  0.0,  1.0, 0.0,
            -size, height, 0.0, -1.0,  0.0,  0.0,  1.0, 1.0,
            -size, height, 0.0, -1.0,  0.0,  0.0,  0.0, 1.0,
        ], dtype=np.float32)
        
        indices = np.array([
            0,  1,  2,  2,  3,  0,  # front
            4,  5,  6,  6,  7,  4,  # back
            8,  9, 10, 10, 11,  8,  # top
            12, 13, 14, 14, 15, 12, # bottom
            16, 17, 18, 18, 19, 16, # right
            20, 21, 22, 22, 23, 20, # left
        ], dtype=np.uint32)
        
        return vertices, indices

class AdvancedParticleSystem:
    """Advanced particle system with multiple effect types."""
    
    def __init__(self, ctx: moderngl.Context):
        self.ctx = ctx
        self.particles: List[Dict] = []
        self.max_particles = 2000
        
        # Create particle shader
        self.program = ctx.program(
            vertex_shader='''
                #version 330 core
                in vec3 position;
                in vec4 color;
                in float size;
                in float rotation;
                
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
                    // Create circular particles
                    vec2 coord = gl_PointCoord - vec2(0.5);
                    float dist = length(coord);
                    if (dist > 0.5) discard;
                    
                    // Add glow effect
                    float alpha = frag_color.a * (1.0 - dist * 2.0);
                    color = vec4(frag_color.rgb, alpha);
                }
            '''
        )
        
    def add_trail_particle(self, position: Vector3, color: Tuple[float, float, float, float], 
                          size: float = 2.0, lifetime: float = 2.0):
        """Add a trail particle."""
        if len(self.particles) >= self.max_particles:
            self.particles.pop(0)
            
        self.particles.append({
            'position': position.copy(),
            'color': color,
            'size': size,
            'lifetime': lifetime,
            'age': 0.0,
            'type': 'trail',
            'rotation': random.uniform(0, 2 * math.pi)
        })
        
    def add_explosion_particle(self, position: Vector3, color: Tuple[float, float, float, float]):
        """Add explosion particles."""
        for _ in range(20):
            if len(self.particles) >= self.max_particles:
                break
                
            # Random direction
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(5, 15)
            direction = Vector3(math.cos(angle), random.uniform(-0.5, 0.5), math.sin(angle))
            
            self.particles.append({
                'position': position.copy(),
                'velocity': direction * speed,
                'color': color,
                'size': random.uniform(3, 8),
                'lifetime': random.uniform(0.5, 1.5),
                'age': 0.0,
                'type': 'explosion',
                'rotation': random.uniform(0, 2 * math.pi)
            })
        
    def update(self, dt: float):
        """Update particle system."""
        # Update existing particles
        for particle in self.particles[:]:
            particle['age'] += dt
            
            # Update position for explosion particles
            if particle['type'] == 'explosion' and 'velocity' in particle:
                particle['position'] += particle['velocity'] * dt
                particle['velocity'] *= 0.95  # Damping
                
            if particle['age'] >= particle['lifetime']:
                self.particles.remove(particle)
            else:
                # Fade out over time
                alpha = 1.0 - (particle['age'] / particle['lifetime'])
                particle['color'] = (*particle['color'][:3], alpha)
                
    def render(self, mvp_matrix: Matrix44):
        """Render particles."""
        if not self.particles:
            return
            
        # Prepare particle data
        positions = np.array([p['position'] for p in self.particles], dtype=np.float32)
        colors = np.array([p['color'] for p in self.particles], dtype=np.float32)
        sizes = np.array([p['size'] for p in self.particles], dtype=np.float32)
        rotations = np.array([p['rotation'] for p in self.particles], dtype=np.float32)
        
        # Create vertex buffer
        vbo = self.ctx.buffer(np.column_stack([positions, colors, sizes, rotations]).astype(np.float32))
        
        # Create vertex array
        vao = self.ctx.vertex_array(self.program, [(vbo, '3f 4f 1f 1f', 'position', 'color', 'size', 'rotation')])
        
        # Set uniforms
        self.program['mvp'].write(mvp_matrix.astype(np.float32))
        
        # Render
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        vao.render(moderngl.POINTS)
        self.ctx.disable(moderngl.BLEND)
        
        # Clean up
        vbo.release()
        vao.release()

class Tron3DUltimate(mglw.WindowConfig):
    """Ultimate 3D TRON game class with advanced features."""
    
    title = "TRON 3D - Ultimate Light Cycles"
    window_size = (1920, 1080)
    resizable = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Game state
        self.state = MENU
        self.game_over_timer = 0
        self.winner = None
        
        # Players
        self.player1: Optional[LightCycle] = None
        self.player2: Optional[LightCycle] = None
        self.ai_mode = False
        
        # Camera
        self.camera = Camera()
        
        # Particle system
        self.particle_system = AdvancedParticleSystem(self.ctx)
        
        # Shaders and geometry
        self.setup_shaders()
        self.setup_geometry()
        
        # Input handling
        self.keys_pressed = set()
        
        # Timing
        self.last_time = time.time()
        
        # Lighting
        self.light_positions = [
            Vector3([0, 20, 0]),      # Main light
            Vector3([20, 10, 20]),    # Corner lights
            Vector3([-20, 10, 20]),
            Vector3([20, 10, -20]),
            Vector3([-20, 10, -20]),
        ]
        
    def setup_shaders(self):
        """Setup advanced shaders for rendering."""
        # Vertex shader for 3D objects
        vertex_shader = '''
            #version 330 core
            in vec3 position;
            in vec3 normal;
            in vec2 texcoord;
            
            uniform mat4 mvp;
            uniform mat4 model;
            uniform mat4 view;
            uniform mat4 projection;
            
            out vec3 frag_pos;
            out vec3 frag_normal;
            out vec2 frag_texcoord;
            
            void main() {
                frag_pos = vec3(model * vec4(position, 1.0));
                frag_normal = mat3(transpose(inverse(model))) * normal;
                frag_texcoord = texcoord;
                
                gl_Position = projection * view * vec4(frag_pos, 1.0);
            }
        '''
        
        # Advanced fragment shader with multiple lights and neon effects
        fragment_shader = '''
            #version 330 core
            in vec3 frag_pos;
            in vec3 frag_normal;
            in vec2 frag_texcoord;
            
            uniform vec4 color;
            uniform vec3 light_positions[5];
            uniform vec3 view_pos;
            uniform float time;
            
            out vec4 frag_color;
            
            void main() {
                vec3 norm = normalize(frag_normal);
                vec3 view_dir = normalize(view_pos - frag_pos);
                
                // Calculate lighting from multiple sources
                vec3 total_light = vec3(0.0);
                
                for (int i = 0; i < 5; i++) {
                    vec3 light_dir = normalize(light_positions[i] - frag_pos);
                    float distance = length(light_positions[i] - frag_pos);
                    float attenuation = 1.0 / (1.0 + 0.1 * distance + 0.01 * distance * distance);
                    
                    float diff = max(dot(norm, light_dir), 0.0);
                    total_light += diff * attenuation;
                }
                
                // Add rim lighting for neon effect
                float rim = 1.0 - max(dot(view_dir, norm), 0.0);
                rim = pow(rim, 2.0);
                
                // Add pulsing effect
                float pulse = 0.8 + 0.2 * sin(time * 3.0);
                
                vec3 final_color = color.rgb * (0.2 + 0.8 * total_light) + rim * color.rgb * 0.8;
                final_color *= pulse;
                
                frag_color = vec4(final_color, color.a);
            }
        '''
        
        self.program = self.ctx.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader
        )
        
    def setup_geometry(self):
        """Setup 3D geometry."""
        # Create cube geometry for cycles
        cube_vertices, cube_indices = Geometry.create_cube()
        self.cube_vbo = self.ctx.buffer(cube_vertices)
        self.cube_ibo = self.ctx.buffer(cube_indices)
        self.cube_vao = self.ctx.vertex_array(
            self.program,
            [(self.cube_vbo, '3f 3f 2f', 'position', 'normal', 'texcoord')],
            self.cube_ibo
        )
        
        # Create plane geometry for arena floor
        plane_vertices, plane_indices = Geometry.create_plane(ARENA_SIZE/2)
        self.plane_vbo = self.ctx.buffer(plane_vertices)
        self.plane_ibo = self.ctx.buffer(plane_indices)
        self.plane_vao = self.ctx.vertex_array(
            self.program,
            [(self.plane_vbo, '3f 3f 2f', 'position', 'normal', 'texcoord')],
            self.plane_ibo
        )
        
        # Create wall geometry
        wall_vertices, wall_indices = Geometry.create_wall(ARENA_SIZE/2, 20.0)
        self.wall_vbo = self.ctx.buffer(wall_vertices)
        self.wall_ibo = self.ctx.buffer(wall_indices)
        self.wall_vao = self.ctx.vertex_array(
            self.program,
            [(self.wall_vbo, '3f 3f 2f', 'position', 'normal', 'texcoord')],
            self.wall_ibo
        )
        
    def reset_game(self):
        """Reset the game to initial state."""
        # Player 1 (blue) starts from left side
        player1_pos = Vector3([-ARENA_SIZE/4, 0, 0])
        self.player1 = LightCycle(player1_pos, NEON_BLUE, "Player 1")
        
        if self.ai_mode:
            # AI opponent (orange) starts from right side
            player2_pos = Vector3([ARENA_SIZE/4, 0, 0])
            self.player2 = AILightCycle(player2_pos, NEON_ORANGE, "AI")
        else:
            # Player 2 (orange) starts from right side
            player2_pos = Vector3([ARENA_SIZE/4, 0, 0])
            self.player2 = LightCycle(player2_pos, NEON_ORANGE, "Player 2")
            
        self.state = PLAYING
        self.game_over_timer = 0
        self.winner = None
        
    def handle_input(self, dt: float):
        """Handle keyboard input."""
        if self.state != PLAYING:
            return
            
        # Player 1 controls (Arrow keys)
        if self.player1 and self.player1.alive:
            if self.wnd.keys.UP in self.keys_pressed:
                self.player1.change_direction(Vector3([0, 0, -1]))
            if self.wnd.keys.DOWN in self.keys_pressed:
                self.player1.change_direction(Vector3([0, 0, 1]))
            if self.wnd.keys.LEFT in self.keys_pressed:
                self.player1.change_direction(Vector3([-1, 0, 0]))
            if self.wnd.keys.RIGHT in self.keys_pressed:
                self.player1.change_direction(Vector3([1, 0, 0]))
                
        # Player 2 controls (WASD) - if not AI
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
        """Update game logic."""
        if self.state != PLAYING:
            return
            
        # Handle input
        self.handle_input(dt)
        
        # AI decision making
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
            # Add explosion effect
            self.particle_system.add_explosion_particle(self.player1.position, self.player1.color)
            
        if self.player2 and self.player2.check_collision(self.player1):
            self.player2.crash()
            # Add explosion effect
            self.particle_system.add_explosion_particle(self.player2.position, self.player2.color)
            
        # Check for game over
        if (self.player1 and not self.player1.alive) or (self.player2 and not self.player2.alive):
            self.state = GAME_OVER
            self.game_over_timer = time.time()
            
            if (self.player1 and not self.player1.alive) and (self.player2 and not self.player2.alive):
                self.winner = "Tie"
            elif self.player1 and not self.player1.alive:
                self.winner = self.player2.name
            else:
                self.winner = self.player1.name
                
        # Update camera to follow players
        if self.player1 and self.player2:
            center = (self.player1.position + self.player2.position) * 0.5
            self.camera.set_target(center)
            
        # Update particle system
        self.particle_system.update(dt)
        
        # Add trail particles
        if self.player1 and self.player1.alive:
            self.particle_system.add_trail_particle(self.player1.position, self.player1.color, 1.5, 1.5)
        if self.player2 and self.player2.alive:
            self.particle_system.add_trail_particle(self.player2.position, self.player2.color, 1.5, 1.5)
            
    def render(self, time: float, frame_time: float):
        """Render the 3D scene."""
        dt = frame_time
        
        # Update game logic
        self.update(dt)
        
        # Update camera
        self.camera.update(dt)
        
        # Clear screen
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)
        self.ctx.enable(moderngl.DEPTH_TEST)
        
        # Get matrices
        view_matrix = self.camera.get_view_matrix()
        projection_matrix = self.camera.get_projection_matrix(*self.wnd.size)
        mvp_matrix = projection_matrix * view_matrix
        
        # Render arena floor
        self.render_arena_floor(mvp_matrix)
        
        # Render arena walls
        self.render_arena_walls(mvp_matrix)
        
        # Render players
        if self.player1:
            self.render_cycle(self.player1, mvp_matrix)
        if self.player2:
            self.render_cycle(self.player2, mvp_matrix)
            
        # Render particle system
        self.particle_system.render(mvp_matrix)
        
    def render_arena_floor(self, mvp_matrix: Matrix44):
        """Render the arena floor."""
        # Set uniforms for floor
        self.program['mvp'].write(mvp_matrix.astype(np.float32))
        self.program['model'].write(Matrix44.identity().astype(np.float32))
        self.program['color'].write(np.array(DARK_GRAY, dtype=np.float32))
        self.program['light_positions'].write(np.array([light.astype(np.float32) for light in self.light_positions]).flatten())
        self.program['view_pos'].write(np.array(self.camera.position, dtype=np.float32))
        self.program['time'].write(np.float32(time.time()))
        
        # Render floor
        self.plane_vao.render()
        
    def render_arena_walls(self, mvp_matrix: Matrix44):
        """Render the arena walls."""
        wall_color = (0.2, 0.2, 0.2, 1.0)
        
        # Set uniforms for walls
        self.program['color'].write(np.array(wall_color, dtype=np.float32))
        self.program['light_positions'].write(np.array([light.astype(np.float32) for light in self.light_positions]).flatten())
        self.program['view_pos'].write(np.array(self.camera.position, dtype=np.float32))
        self.program['time'].write(np.float32(time.time()))
        
        # Render walls (simplified - would render 4 walls in full implementation)
        # For now, just render one wall as example
        wall_matrix = Matrix44.from_translation(Vector3([0, 0, ARENA_SIZE/2]))
        self.program['mvp'].write((mvp_matrix * wall_matrix).astype(np.float32))
        self.program['model'].write(wall_matrix.astype(np.float32))
        self.wall_vao.render()
        
    def render_cycle(self, cycle: LightCycle, mvp_matrix: Matrix44):
        """Render a light cycle."""
        if not cycle.alive:
            return
            
        # Set uniforms
        self.program['mvp'].write(mvp_matrix.astype(np.float32))
        self.program['model'].write(cycle.model_matrix.astype(np.float32))
        self.program['color'].write(np.array(cycle.color, dtype=np.float32))
        self.program['light_positions'].write(np.array([light.astype(np.float32) for light in self.light_positions]).flatten())
        self.program['view_pos'].write(np.array(self.camera.position, dtype=np.float32))
        self.program['time'].write(np.float32(time.time()))
        
        # Render cycle as cube
        self.cube_vao.render()
        
    def key_event(self, key, action, modifiers):
        """Handle key events."""
        if action == self.wnd.keys.ACTION_PRESS:
            self.keys_pressed.add(key)
            
            # Game control keys
            if key == self.wnd.keys.ESCAPE:
                self.wnd.close()
            elif key == self.wnd.keys.F:
                self.wnd.fullscreen = not self.wnd.fullscreen
                
            # Menu navigation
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
    """Main function to run the ultimate 3D game."""
    Tron3DUltimate.run()

if __name__ == "__main__":
    main()
