"""
Camera system with orbital controls.
"""
import numpy as np
import glm
from typing import Tuple

class Camera:
    """
    Orbital camera system centered on black hole.
    Supports mouse orbit, zoom, and keyboard controls.
    """
    
    def __init__(self):
        # Camera always orbits around origin (black hole center)
        self.target = glm.vec3(0.0, 0.0, 0.0)
        
        # Orbital parameters
        self.radius = 6.34194e10
        self.min_radius = 1e10
        self.max_radius = 1e12
        
        self.azimuth = 0.0  # Horizontal angle
        self.elevation = np.pi / 2.0  # Vertical angle
        
        # Control speeds
        self.orbit_speed = 0.01
        self.pan_speed = 0.01
        self.zoom_speed = 25e9
        
        # Mouse state
        self.dragging = False
        self.panning = False
        self.moving = False  # For compute shader optimization
        self.last_x = 0.0
        self.last_y = 0.0
        
        # Gravity toggle
        self.gravity_enabled = False
    
    def get_position(self) -> glm.vec3:
        """Calculate camera position in world space from orbital parameters."""
        # Clamp elevation to avoid gimbal lock
        clamped_elevation = np.clip(self.elevation, 0.01, np.pi - 0.01)
        
        # Spherical to Cartesian conversion
        x = self.radius * np.sin(clamped_elevation) * np.cos(self.azimuth)
        y = self.radius * np.cos(clamped_elevation)
        z = self.radius * np.sin(clamped_elevation) * np.sin(self.azimuth)
        
        return glm.vec3(x, y, z)
    
    def update(self):
        """Update camera state."""
        # Always keep target at origin
        self.target = glm.vec3(0.0, 0.0, 0.0)
        
        # Update moving flag for compute shader optimization
        if self.dragging or self.panning:
            self.moving = True
        else:
            self.moving = False
    
    def process_mouse_move(self, x: float, y: float):
        """Process mouse movement for camera control."""
        dx = x - self.last_x
        dy = y - self.last_y
        
        if self.dragging and self.panning:
            # Panning disabled - keep camera centered on black hole
            pass
        elif self.dragging and not self.panning:
            # Orbit mode
            self.azimuth += dx * self.orbit_speed
            self.elevation -= dy * self.orbit_speed
            self.elevation = np.clip(self.elevation, 0.01, np.pi - 0.01)
        
        self.last_x = x
        self.last_y = y
        self.update()
    
    def process_mouse_button(self, button: int, action: int, mods: int, window):
        """Process mouse button events."""
        import glfw
        
        if button == glfw.MOUSE_BUTTON_LEFT or button == glfw.MOUSE_BUTTON_MIDDLE:
            if action == glfw.PRESS:
                self.dragging = True
                # Disable panning - always orbit
                self.panning = False
                self.last_x, self.last_y = glfw.get_cursor_pos(window)
            elif action == glfw.RELEASE:
                self.dragging = False
                self.panning = False
        
        if button == glfw.MOUSE_BUTTON_RIGHT:
            if action == glfw.PRESS:
                self.gravity_enabled = True
            elif action == glfw.RELEASE:
                self.gravity_enabled = False
    
    def process_scroll(self, xoffset: float, yoffset: float):
        """Process mouse scroll for zoom."""
        self.radius -= yoffset * self.zoom_speed
        self.radius = np.clip(self.radius, self.min_radius, self.max_radius)
        self.update()
    
    def process_key(self, key: int, scancode: int, action: int, mods: int):
        """Process keyboard input."""
        import glfw
        
        if action == glfw.PRESS and key == glfw.KEY_G:
            self.gravity_enabled = not self.gravity_enabled
            state = "ON" if self.gravity_enabled else "OFF"
            print(f"[INFO] Gravity turned {state}")
    
    def get_view_matrix(self) -> glm.mat4:
        """Get the view matrix for rendering."""
        return glm.lookAt(self.get_position(), self.target, glm.vec3(0, 1, 0))
    
    def get_projection_matrix(self, aspect: float) -> glm.mat4:
        """Get the projection matrix."""
        return glm.perspective(glm.radians(60.0), aspect, 1e9, 1e14)
