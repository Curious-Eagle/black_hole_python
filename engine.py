"""
OpenGL rendering engine for black hole simulation.
Handles window creation, shader compilation, and GPU-accelerated ray tracing.
"""
import os
import sys
import glfw
from OpenGL.GL import *
from OpenGL.GL import shaders
import numpy as np
import glm
from typing import List, Tuple
from black_hole import ObjectData, SagA
from physics import G, c

class Engine:
    """Main rendering engine using OpenGL and compute shaders."""
    
    def __init__(self):
        # Window dimensions
        self.WIDTH = 800
        self.HEIGHT = 600
        
        # Compute resolution (lower for performance)
        self.COMPUTE_WIDTH = 200
        self.COMPUTE_HEIGHT = 150
        
        # Viewport dimensions in meters
        self.width = 100000000000.0
        self.height = 75000000000.0
        
        # Initialize GLFW
        if not glfw.init():
            print("Failed to initialize GLFW")
            sys.exit(1)
        
        # Set OpenGL version (4.1 for macOS compatibility, 4.3 would need compute shaders)
        # Note: macOS doesn't support OpenGL 4.3, max is 4.1
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 1)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)  # For macOS
        
        # Create window
        self.window = glfw.create_window(self.WIDTH, self.HEIGHT, "Black Hole Simulation", None, None)
        if not self.window:
            print("Failed to create GLFW window")
            print("Your system may not support OpenGL 4.1")
            glfw.terminate()
            sys.exit(1)
        
        glfw.make_context_current(self.window)
        
        # Print OpenGL version
        version = glGetString(GL_VERSION).decode()
        renderer = glGetString(GL_RENDERER).decode()
        print(f"OpenGL {version}")
        print(f"Renderer: {renderer}")
        
        # Check OpenGL version
        major = glGetIntegerv(GL_MAJOR_VERSION)
        minor = glGetIntegerv(GL_MINOR_VERSION)
        print(f"OpenGL Version: {major}.{minor}")
        
        if major < 4 or (major == 4 and minor < 1):
            print(f"ERROR: OpenGL 4.1+ required, but only {major}.{minor} is available")
            print("The simulation requires a more modern graphics card/driver")
            glfw.terminate()
            sys.exit(1)
        
        # Initialize shaders
        self.quad_shader_program = self._create_quad_shader_program()
        self.grid_shader_program = self._create_grid_shader_program()
        
        # Try to create compute shader, fall back to CPU if not available
        self.use_cpu_raytracing = False
        self.compute_program = self._create_compute_program()
        
        if self.use_cpu_raytracing:
            print("\n" + "="*60)
            print("⚠️  macOS COMPATIBILITY MODE")
            print("="*60)
            print("Compute shaders not available - using CPU ray tracing")
            print("Performance: ~1-5 FPS (slower than GPU)")
            print("This is normal on macOS which doesn't support OpenGL 4.3")
            print("="*60 + "\n")
        
        # Create UBOs (Uniform Buffer Objects)
        self.camera_ubo = glGenBuffers(1)
        glBindBuffer(GL_UNIFORM_BUFFER, self.camera_ubo)
        glBufferData(GL_UNIFORM_BUFFER, 128, None, GL_DYNAMIC_DRAW)
        glBindBufferBase(GL_UNIFORM_BUFFER, 1, self.camera_ubo)
        
        self.disk_ubo = glGenBuffers(1)
        glBindBuffer(GL_UNIFORM_BUFFER, self.disk_ubo)
        glBufferData(GL_UNIFORM_BUFFER, 4 * 4, None, GL_DYNAMIC_DRAW)
        glBindBufferBase(GL_UNIFORM_BUFFER, 2, self.disk_ubo)
        
        self.objects_ubo = glGenBuffers(1)
        glBindBuffer(GL_UNIFORM_BUFFER, self.objects_ubo)
        obj_ubo_size = 4 + 3 * 4 + 16 * (4 * 4 + 4 * 4) + 16 * 4
        glBufferData(GL_UNIFORM_BUFFER, obj_ubo_size, None, GL_DYNAMIC_DRAW)
        glBindBufferBase(GL_UNIFORM_BUFFER, 3, self.objects_ubo)
        
        # Create fullscreen quad and texture
        self.quad_vao, self.texture = self._create_quad_vao()
        
        # Grid rendering
        self.grid_vao = None
        self.grid_vbo = None
        self.grid_ebo = None
        self.grid_index_count = 0
    
    def _load_shader(self, filepath: str) -> str:
        """Load shader source from file."""
        with open(filepath, 'r') as f:
            return f.read()
    
    def _create_quad_shader_program(self) -> int:
        """Create shader program for fullscreen quad rendering."""
        vert_src = self._load_shader('shaders/quad.vert')
        frag_src = self._load_shader('shaders/quad.frag')
        
        vertex_shader = shaders.compileShader(vert_src, GL_VERTEX_SHADER)
        fragment_shader = shaders.compileShader(frag_src, GL_FRAGMENT_SHADER)
        
        # Don't validate during compilation (causes issues on macOS Metal)  
        program = glCreateProgram()
        glAttachShader(program, vertex_shader)
        glAttachShader(program, fragment_shader)
        glLinkProgram(program)
        
        # Check for link errors
        if glGetProgramiv(program, GL_LINK_STATUS) != GL_TRUE:
            error = glGetProgramInfoLog(program)
            raise RuntimeError(f"Quad shader link error: {error}")
        
        glDeleteShader(vertex_shader)
        glDeleteShader(fragment_shader)
        
        return program
    
    def _create_grid_shader_program(self) -> int:
        """Create shader program for grid rendering."""
        vert_src = self._load_shader('shaders/grid.vert')
        frag_src = self._load_shader('shaders/grid.frag')
        
        vertex_shader = shaders.compileShader(vert_src, GL_VERTEX_SHADER)
        fragment_shader = shaders.compileShader(frag_src, GL_FRAGMENT_SHADER)
        
        # Don't validate during compilation (causes issues on macOS Metal)
        program = glCreateProgram()
        glAttachShader(program, vertex_shader)
        glAttachShader(program, fragment_shader)
        glLinkProgram(program)
        
        # Check for link errors
        if glGetProgramiv(program, GL_LINK_STATUS) != GL_TRUE:
            error = glGetProgramInfoLog(program)
            raise RuntimeError(f"Grid shader link error: {error}")
        
        glDeleteShader(vertex_shader)
        glDeleteShader(fragment_shader)
        
        return program
    
    def _create_compute_program(self) -> int:
        """Create compute shader program for ray tracing."""
        try:
            comp_src = self._load_shader('shaders/geodesic.glsl')
            
            compute_shader = shaders.compileShader(comp_src, GL_COMPUTE_SHADER)
            program = shaders.compileProgram(compute_shader)
            
            glDeleteShader(compute_shader)
            
            print("✓ Compute shader compiled successfully - using GPU ray tracing")
            return program
        except Exception as e:
            # Fall back to CPU ray tracing
            print(f"⚠️  Compute shader not available (macOS limitation)")
            print(f"   Enabling CPU fallback mode...")
            self.use_cpu_raytracing = True
            return 0  # Dummy program ID
    
    def _create_quad_vao(self) -> Tuple[int, int]:
        """Create VAO and texture for fullscreen quad."""
        # Quad vertices (position + texcoord)
        quad_vertices = np.array([
            -1.0,  1.0,  0.0, 1.0,  # top left
            -1.0, -1.0,  0.0, 0.0,  # bottom left
             1.0, -1.0,  1.0, 0.0,  # bottom right
            
            -1.0,  1.0,  0.0, 1.0,  # top left
             1.0, -1.0,  1.0, 0.0,  # bottom right
             1.0,  1.0,  1.0, 1.0   # top right
        ], dtype=np.float32)
        
        vao = glGenVertexArrays(1)
        vbo = glGenBuffers(1)
        
        glBindVertexArray(vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
        
        # Position attribute
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 4 * 4, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        
        # Texcoord attribute
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 4 * 4, ctypes.c_void_p(2 * 4))
        glEnableVertexAttribArray(1)
        
        # Create texture
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, self.COMPUTE_WIDTH, self.COMPUTE_HEIGHT,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        
        return vao, texture
    
    def generate_grid(self, objects: List[ObjectData]):
        """Generate grid mesh with Schwarzschild curvature."""
        grid_size = 25
        spacing = 1e10
        
        vertices = []
        indices = []
        
        # Generate grid vertices
        for z in range(grid_size + 1):
            for x in range(grid_size + 1):
                world_x = (x - grid_size / 2) * spacing
                world_z = (z - grid_size / 2) * spacing
                
                y = 0.0
                
                # Apply Schwarzschild deformation
                for obj in objects:
                    obj_pos = obj.position
                    mass = obj.mass
                    radius = obj.radius
                    
                    r_s = 2.0 * G * mass / (c * c)
                    dx = world_x - obj_pos[0]
                    dz = world_z - obj_pos[2]
                    dist = np.sqrt(dx * dx + dz * dz)
                    
                    # Warp grid based on distance
                    if dist > r_s:
                        delta_y = 2.0 * np.sqrt(r_s * (dist - r_s))
                        y += delta_y - 3e10
                    else:
                        # Inside event horizon - deep pit
                        y += 2.0 * np.sqrt(r_s * r_s) - 3e10
                
                vertices.extend([world_x, y, world_z])
        
        # Generate line indices
        for z in range(grid_size):
            for x in range(grid_size):
                i = z * (grid_size + 1) + x
                # Horizontal line
                indices.extend([i, i + 1])
                # Vertical line
                indices.extend([i, i + grid_size + 1])
        
        vertices = np.array(vertices, dtype=np.float32)
        indices = np.array(indices, dtype=np.uint32)
        
        # Upload to GPU
        if self.grid_vao is None:
            self.grid_vao = glGenVertexArrays(1)
            self.grid_vbo = glGenBuffers(1)
            self.grid_ebo = glGenBuffers(1)
        
        glBindVertexArray(self.grid_vao)
        
        glBindBuffer(GL_ARRAY_BUFFER, self.grid_vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_DYNAMIC_DRAW)
        
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.grid_ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
        
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
        
        self.grid_index_count = len(indices)
        
        glBindVertexArray(0)
    
    def draw_grid(self, view_proj: glm.mat4):
        """Render the spacetime grid."""
        glUseProgram(self.grid_shader_program)
        
        loc = glGetUniformLocation(self.grid_shader_program, "viewProj")
        glUniformMatrix4fv(loc, 1, GL_FALSE, glm.value_ptr(view_proj))
        
        glBindVertexArray(self.grid_vao)
        
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        glDrawElements(GL_LINES, self.grid_index_count, GL_UNSIGNED_INT, None)
        
        glBindVertexArray(0)
        glEnable(GL_DEPTH_TEST)
    
    def dispatch_compute(self, camera, objects):
        """Dispatch compute shader for ray tracing (or use CPU fallback)."""
        # Determine resolution
        cw = self.COMPUTE_WIDTH if camera.moving else 200
        ch = self.COMPUTE_HEIGHT if camera.moving else 150
        
        # Use lower resolution for CPU mode
        if self.use_cpu_raytracing:
            cw = 100 if camera.moving else 100
            ch = 75 if camera.moving else 75
        
        # Reallocate texture if needed
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, cw, ch, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        
        if self.use_cpu_raytracing:
            # CPU ray tracing
            from cpu_raytracer import render_cpu
            
            # Get disk parameters
            r1 = SagA.r_s * 2.2
            r2 = SagA.r_s * 5.2
            
            # Render on CPU
            image_data = render_cpu(cw, ch, camera, objects, r1, r2)
            
            # Upload to texture
            glBindTexture(GL_TEXTURE_2D, self.texture)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, cw, ch, 0, GL_RGBA, GL_UNSIGNED_BYTE, image_data)
        else:
            # GPU compute shader
            glUseProgram(self.compute_program)
            self.upload_camera_ubo(camera)
            self.upload_disk_ubo()
            
            # Bind texture as image unit 0
            glBindImageTexture(0, self.texture, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RGBA8)
            
            # Dispatch compute shader
            groups_x = int(np.ceil(cw / 16.0))
            groups_y = int(np.ceil(ch / 16.0))
            glDispatchCompute(groups_x, groups_y, 1)
            
            # Synchronize
            glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT)
    
    def upload_camera_ubo(self, camera):
        """Upload camera data to UBO."""
        pos = camera.get_position()
        target = camera.target
        
        fwd = glm.normalize(target - pos)
        up = glm.vec3(0, 1, 0)
        right = glm.normalize(glm.cross(fwd, up))
        up = glm.cross(right, fwd)
        
        tan_half_fov = np.tan(np.radians(60.0 * 0.5))
        aspect = float(self.WIDTH) / float(self.HEIGHT)
        moving = camera.dragging or camera.panning
        
        # Pack data (with padding for std140 alignment)
        data = np.array([
            pos.x, pos.y, pos.z, 0.0,
            right.x, right.y, right.z, 0.0,
            up.x, up.y, up.z, 0.0,
            fwd.x, fwd.y, fwd.z, 0.0,
            tan_half_fov, aspect, float(moving), 0.0
        ], dtype=np.float32)
        
        glBindBuffer(GL_UNIFORM_BUFFER, self.camera_ubo)
        glBufferSubData(GL_UNIFORM_BUFFER, 0, data.nbytes, data)
    
    def upload_objects_ubo(self, objects: List[ObjectData]):
        """Upload object data to UBO."""
        count = min(len(objects), 16)
        
        # Pack data with std140 alignment
        num_objects = np.array([count, 0.0, 0.0, 0.0], dtype=np.float32)
        pos_radius = np.zeros((16, 4), dtype=np.float32)
        colors = np.zeros((16, 4), dtype=np.float32)
        masses = np.zeros(16, dtype=np.float32)
        
        for i in range(count):
            pos_radius[i] = objects[i].pos_radius
            colors[i] = objects[i].color
            masses[i] = objects[i].mass
        
        # Combine all data
        data = np.concatenate([
            num_objects,
            pos_radius.flatten(),
            colors.flatten(),
            masses
        ])
        
        glBindBuffer(GL_UNIFORM_BUFFER, self.objects_ubo)
        glBufferSubData(GL_UNIFORM_BUFFER, 0, data.nbytes, data)
    
    def upload_disk_ubo(self):
        """Upload accretion disk parameters to UBO."""
        r1 = SagA.r_s * 2.2  # Inner radius
        r2 = SagA.r_s * 5.2  # Outer radius
        num = 2.0
        thickness = 1e9
        
        data = np.array([r1, r2, num, thickness], dtype=np.float32)
        
        glBindBuffer(GL_UNIFORM_BUFFER, self.disk_ubo)
        glBufferSubData(GL_UNIFORM_BUFFER, 0, data.nbytes, data)
    
    def draw_fullscreen_quad(self):
        """Render fullscreen quad with texture."""
        glUseProgram(self.quad_shader_program)
        glBindVertexArray(self.quad_vao)
        
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        loc = glGetUniformLocation(self.quad_shader_program, "screenTexture")
        glUniform1i(loc, 0)
        
        glDisable(GL_DEPTH_TEST)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glEnable(GL_DEPTH_TEST)
    
    def cleanup(self):
        """Clean up OpenGL resources."""
        glfw.destroy_window(self.window)
        glfw.terminate()
