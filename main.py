#!/usr/bin/env python3
"""
Black Hole Simulation - Python Implementation
Complete replica of C++ black hole visualization with gravitational lensing,
accretion disk, and spacetime curvature visualization.
"""
import sys
import glfw
from OpenGL.GL import *
import numpy as np
import glm
from time import time

from engine import Engine
from camera import Camera
from black_hole import create_default_objects, SagA
from physics import G

# Global state
camera = Camera()
objects = create_default_objects()
engine = None

def setup_camera_callbacks(window):
    """Set up GLFW callbacks for camera control."""
    
    def mouse_button_callback(window, button, action, mods):
        camera.process_mouse_button(button, action, mods, window)
    
    def cursor_pos_callback(window, x, y):
        camera.process_mouse_move(x, y)
    
    def scroll_callback(window, xoffset, yoffset):
        camera.process_scroll(xoffset, yoffset)
    
    def key_callback(window, key, scancode, action, mods):
        camera.process_key(key, scancode, action, mods)
        
        # ESC to close
        if key == glfw.KEY_ESCAPE and action == glfw.PRESS:
            glfw.set_window_should_close(window, True)
    
    glfw.set_mouse_button_callback(window, mouse_button_callback)
    glfw.set_cursor_pos_callback(window, cursor_pos_callback)
    glfw.set_scroll_callback(window, scroll_callback)
    glfw.set_key_callback(window, key_callback)


def update_gravity(objects, dt):
    """Update N-body gravitational simulation."""
    if not camera.gravity_enabled:
        return
    
    # Simple N-body gravity
    for obj in objects:
        for obj2 in objects:
            if obj is obj2:
                continue
            
            # Calculate force vector
            dx = obj2.position[0] - obj.position[0]
            dy = obj2.position[1] - obj.position[1]
            dz = obj2.position[2] - obj.position[2]
            
            distance = np.sqrt(dx*dx + dy*dy + dz*dz)
            
            if distance > 0:
                direction = np.array([dx / distance, dy / distance, dz / distance])
                
                # Gravitational force
                G_force = (G * obj.mass * obj2.mass) / (distance * distance)
                
                # Acceleration
                acc = G_force / obj.mass
                acceleration = direction * acc
                
                # Update velocity and position
                obj.velocity += acceleration.astype(np.float32)
                obj.position += obj.velocity
                
                # Debug output (commented out for performance)
                # print(f"velocity: {obj.velocity[0]}, {obj.velocity[1]}, {obj.velocity[2]}")


def main():
    """Main application loop."""
    global engine
    
    # Initialize engine
    engine = Engine()
    
    # Setup callbacks
    setup_camera_callbacks(engine.window)
    
    # Timing
    last_time = time()
    frame_count = 0
    last_print_time = time()
    
    print("Black Hole Simulation")
    print("Controls:")
    print("  - Left Mouse: Orbit camera")
    print("  - Scroll: Zoom in/out")
    print("  - G or Right Mouse: Toggle gravity simulation")
    print("  - ESC: Exit")
    print()
    
    # Main loop
    while not glfw.window_should_close(engine.window):
        # Calculate delta time
        now = time()
        dt = now - last_time
        last_time = now
        
        # Update gravity simulation
        update_gravity(objects, dt)
        
        # Clear screen
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Generate grid with spacetime curvature
        engine.generate_grid(objects)
        
        # Calculate view-projection matrix for grid
        view = camera.get_view_matrix()
        proj = camera.get_projection_matrix(float(engine.WIDTH) / float(engine.HEIGHT))
        view_proj = proj * view
        
        # Draw spacetime grid
        engine.draw_grid(view_proj)
        
        # Dispatch compute shader for ray tracing
        glViewport(0, 0, engine.WIDTH, engine.HEIGHT)
        engine.upload_objects_ubo(objects)
        engine.dispatch_compute(camera, objects)
        
        # Draw fullscreen quad with ray-traced result
        engine.draw_fullscreen_quad()
        
        # Swap buffers and poll events
        glfw.swap_buffers(engine.window)
        glfw.poll_events()
        
        # FPS counter (print every second)
        frame_count += 1
        if now - last_print_time >= 1.0:
            fps = frame_count / (now - last_print_time)
            print(f"FPS: {fps:.1f}")
            frame_count = 0
            last_print_time = now
    
    # Cleanup
    engine.cleanup()
    print("Simulation ended.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        if engine:
            engine.cleanup()
        sys.exit(1)
