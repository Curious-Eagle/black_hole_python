"""
CPU-based ray tracer for macOS compatibility.
Falls back to CPU ray tracing when OpenGL compute shaders are not available.
"""
import numpy as np
from typing import Tuple, List
from black_hole import ObjectData, SagA
from physics import G, c

# Constants
SAGA_RS = SagA.r_s
D_LAMBDA = 1e7  # Integration step size
ESCAPE_R = 1e30  # Escape radius

class CPURay:
    """Ray structure for CPU ray tracing."""
    
    def __init__(self):
        # Cartesian coordinates
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        
        # Spherical coordinates
        self.r = 0.0
        self.theta = 0.0
        self.phi = 0.0
        
        # Derivatives
        self.dr = 0.0
        self.dtheta = 0.0
        self.dphi = 0.0
        
        # Constants of motion
        self.E = 0.0
        self.L = 0.0

def init_ray(pos: np.ndarray, direction: np.ndarray) -> CPURay:
    """Initialize a ray from position and direction."""
    ray = CPURay()
    
    # Position
    ray.x = pos[0]
    ray.y = pos[1]
    ray.z = pos[2]
    
    # Spherical coordinates
    ray.r = np.sqrt(pos[0]**2 + pos[1]**2 + pos[2]**2)
    if ray.r > 0:
        ray.theta = np.arccos(pos[2] / ray.r)
    else:
        ray.theta = 0.0
    ray.phi = np.arctan2(pos[1], pos[0])
    
    # Direction derivatives
    dx, dy, dz = direction[0], direction[1], direction[2]
    
    sin_theta = np.sin(ray.theta)
    cos_theta = np.cos(ray.theta)
    sin_phi = np.sin(ray.phi)
    cos_phi = np.cos(ray.phi)
    
    ray.dr = sin_theta * cos_phi * dx + sin_theta * sin_phi * dy + cos_theta * dz
    ray.dtheta = (cos_theta * cos_phi * dx + cos_theta * sin_phi * dy - sin_theta * dz) / ray.r if ray.r > 0 else 0.0
    ray.dphi = (-sin_phi * dx + cos_phi * dy) / (ray.r * sin_theta) if ray.r * sin_theta > 1e-10 else 0.0
    
    # Constants of motion
    ray.L = ray.r * ray.r * sin_theta * ray.dphi
    f = 1.0 - SAGA_RS / ray.r
    dt_dL = np.sqrt((ray.dr * ray.dr) / f + ray.r * ray.r * (ray.dtheta * ray.dtheta + sin_theta * sin_theta * ray.dphi * ray.dphi))
    ray.E = f * dt_dL
    
    return ray

def geodesic_rhs(ray: CPURay) -> Tuple[np.ndarray, np.ndarray]:
    """Compute right-hand side of geodesic equations."""
    r = ray.r
    theta = ray.theta
    dr = ray.dr
    dtheta = ray.dtheta
    dphi = ray.dphi
    
    f = 1.0 - SAGA_RS / r
    dt_dL = ray.E / f
    
    # First derivatives
    d1 = np.array([dr, dtheta, dphi])
    
    # Second derivatives
    d2_r = (-(SAGA_RS / (2.0 * r * r)) * f * dt_dL * dt_dL +
            (SAGA_RS / (2.0 * r * r * f)) * dr * dr +
            r * (dtheta * dtheta + np.sin(theta) * np.sin(theta) * dphi * dphi))
    
    d2_theta = -2.0 * dr * dtheta / r + np.sin(theta) * np.cos(theta) * dphi * dphi
    
    d2_phi = -2.0 * dr * dphi / r - 2.0 * np.cos(theta) / np.sin(theta) * dtheta * dphi if abs(np.sin(theta)) > 1e-10 else 0.0
    
    d2 = np.array([d2_r, d2_theta, d2_phi])
    
    return d1, d2

def rk4_step(ray: CPURay, dL: float):
    """Perform RK4 integration step."""
    k1a, k1b = geodesic_rhs(ray)
    
    # Update state
    ray.r += dL * k1a[0]
    ray.theta += dL * k1a[1]
    ray.phi += dL * k1a[2]
    ray.dr += dL * k1b[0]
    ray.dtheta += dL * k1b[1]
    ray.dphi += dL * k1b[2]
    
    # Update Cartesian coordinates
    ray.x = ray.r * np.sin(ray.theta) * np.cos(ray.phi)
    ray.y = ray.r * np.sin(ray.theta) * np.sin(ray.phi)
    ray.z = ray.r * np.cos(ray.theta)

def intercept_black_hole(ray: CPURay) -> bool:
    """Check if ray hit the black hole event horizon."""
    return ray.r <= SAGA_RS

def intercept_object(ray: CPURay, objects: List[ObjectData]) -> Tuple[bool, np.ndarray, np.ndarray, float]:
    """Check if ray hit any object. Returns (hit, color, center, radius)."""
    pos = np.array([ray.x, ray.y, ray.z])
    
    for obj in objects:
        center = obj.position
        radius = obj.radius
        distance = np.linalg.norm(pos - center)
        
        if distance <= radius:
            return True, obj.color, center, radius
    
    return False, np.array([0, 0, 0, 0]), np.array([0, 0, 0]), 0.0

def crosses_equatorial_plane(old_pos: np.ndarray, new_pos: np.ndarray, disk_r1: float, disk_r2: float) -> bool:
    """Check if ray crossed the accretion disk."""
    crossed = (old_pos[1] * new_pos[1] < 0.0)
    r = np.sqrt(new_pos[0]**2 + new_pos[2]**2)
    return crossed and (disk_r1 <= r <= disk_r2)

def trace_ray(pos: np.ndarray, direction: np.ndarray, objects: List[ObjectData], 
              disk_r1: float, disk_r2: float, cam_pos: np.ndarray, max_steps: int = 30000) -> np.ndarray:
    """
    Trace a single ray and return its color.
    
    Args:
        pos: Starting position
        direction: Ray direction (normalized)
        objects: List of objects to check for intersection
        disk_r1: Inner disk radius
        disk_r2: Outer disk radius
        cam_pos: Camera position for shading
        max_steps: Maximum integration steps
        
    Returns:
        RGBA color as numpy array
    """
    ray = init_ray(pos, direction)
    
    prev_pos = np.array([ray.x, ray.y, ray.z])
    
    for _ in range(max_steps):
        # Check black hole intercept
        if intercept_black_hole(ray):
            return np.array([0.0, 0.0, 0.0, 1.0])
        
        # Integrate
        rk4_step(ray, D_LAMBDA)
        
        new_pos = np.array([ray.x, ray.y, ray.z])
        
        # Check disk crossing
        if crosses_equatorial_plane(prev_pos, new_pos, disk_r1, disk_r2):
            r = np.linalg.norm(new_pos) / disk_r2
            disk_color = np.array([1.0, r, 0.2])
            return np.array([disk_color[0], disk_color[1], disk_color[2], r])
        
        # Check object intercept
        hit, color, center, radius = intercept_object(ray, objects)
        if hit:
            # Compute shading
            P = new_pos
            N = (P - center) / np.linalg.norm(P - center)
            V = (cam_pos - P) / np.linalg.norm(cam_pos - P)
            
            ambient = 0.1
            diff = max(np.dot(N, V), 0.0)
            intensity = ambient + (1.0 - ambient) * diff
            
            shaded = color[:3] * intensity
            return np.array([shaded[0], shaded[1], shaded[2], color[3]])
        
        prev_pos = new_pos
        
        # Check escape
        if ray.r > ESCAPE_R:
            break
    
    # Empty space
    return np.array([0.0, 0.0, 0.0, 0.0])

def render_cpu(width: int, height: int, camera, objects: List[ObjectData], 
               disk_r1: float, disk_r2: float) -> np.ndarray:
    """
    Render the scene using CPU ray tracing.
    
    Args:
        width: Image width
        height: Image height
        camera: Camera object
        objects: List of objects in scene
        disk_r1: Inner disk radius
        disk_r2: Outer disk radius
        
    Returns:
        RGBA image as numpy array (height, width, 4)
    """
    import glm
    
    # Get camera parameters
    cam_pos = camera.get_position()
    cam_pos_np = np.array([cam_pos.x, cam_pos.y, cam_pos.z])
    target = camera.target
    
    # Calculate camera basis vectors
    fwd = glm.normalize(target - cam_pos)
    up = glm.vec3(0, 1, 0)
    right = glm.normalize(glm.cross(fwd, up))
    up = glm.cross(right, fwd)
    
    # Convert to numpy
    right_np = np.array([right.x, right.y, right.z])
    up_np = np.array([up.x, up.y, up.z])
    fwd_np = np.array([fwd.x, fwd.y, fwd.z])
    
    tan_half_fov = np.tan(np.radians(60.0 * 0.5))
    aspect = float(width) / float(height)
    
    # Create image buffer
    image = np.zeros((height, width, 4), dtype=np.float32)
    
    # Reduced steps for CPU performance
    max_steps = 15000  # Half of GPU version for better performance
    
    print(f"CPU rendering {width}x{height} (this will take a while...)")
    
    # Trace rays for each pixel
    for y in range(height):
        if y % 10 == 0:
            progress = (y / height) * 100
            print(f"  Progress: {progress:.1f}%", end='\r')
        
        for x in range(width):
            # Calculate ray direction
            u = (2.0 * (x + 0.5) / width - 1.0) * aspect * tan_half_fov
            v = (1.0 - 2.0 * (y + 0.5) / height) * tan_half_fov
            
            direction = u * right_np - v * up_np + fwd_np
            direction = direction / np.linalg.norm(direction)
            
            # Trace ray
            color = trace_ray(cam_pos_np, direction, objects, disk_r1, disk_r2, cam_pos_np, max_steps)
            image[y, x] = color
    
    print("  Progress: 100.0% - Done!")
    
    # Convert to 0-255 range for texture upload
    image_bytes = (np.clip(image, 0, 1) * 255).astype(np.uint8)
    
    return image_bytes
