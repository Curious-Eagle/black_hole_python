"""
Physics constants and Ray structure for black hole simulation.
"""
import numpy as np
from typing import Tuple

# Physical constants
c = 299792458.0  # Speed of light (m/s)
G = 6.67430e-11  # Gravitational constant (m^3 kg^-1 s^-2)

class Ray:
    """
    Represents a light ray in spherical coordinates with derivatives.
    Uses Schwarzschild metric for geodesic calculations.
    """
    def __init__(self):
        # Cartesian coordinates
        self.x: float = 0.0
        self.y: float = 0.0
        self.z: float = 0.0
        
        # Spherical coordinates
        self.r: float = 0.0
        self.theta: float = 0.0
        self.phi: float = 0.0
        
        # Derivatives with respect to affine parameter
        self.dr: float = 0.0
        self.dtheta: float = 0.0
        self.dphi: float = 0.0
        
        # Constants of motion
        self.E: float = 0.0  # Energy
        self.L: float = 0.0  # Angular momentum

def init_ray(pos: np.ndarray, direction: np.ndarray, r_s: float) -> Ray:
    """
    Initialize a ray from position and direction vectors.
    
    Args:
        pos: Position vector [x, y, z]
        direction: Direction vector [dx, dy, dz] (will be normalized)
        r_s: Schwarzschild radius
        
    Returns:
        Initialized Ray object
    """
    ray = Ray()
    
    # Set Cartesian coordinates
    ray.x, ray.y, ray.z = pos[0], pos[1], pos[2]
    
    # Convert to spherical coordinates
    ray.r = np.linalg.norm(pos)
    ray.theta = np.arccos(pos[2] / ray.r) if ray.r > 0 else 0.0
    ray.phi = np.arctan2(pos[1], pos[0])
    
    # Normalize direction
    direction = direction / np.linalg.norm(direction)
    dx, dy, dz = direction[0], direction[1], direction[2]
    
    # Calculate derivatives in spherical coordinates
    sin_theta = np.sin(ray.theta)
    cos_theta = np.cos(ray.theta)
    sin_phi = np.sin(ray.phi)
    cos_phi = np.cos(ray.phi)
    
    ray.dr = sin_theta * cos_phi * dx + sin_theta * sin_phi * dy + cos_theta * dz
    ray.dtheta = (cos_theta * cos_phi * dx + cos_theta * sin_phi * dy - sin_theta * dz) / ray.r
    ray.dphi = (-sin_phi * dx + cos_phi * dy) / (ray.r * sin_theta) if sin_theta > 1e-10 else 0.0
    
    # Calculate constants of motion (Energy and Angular momentum)
    ray.L = ray.r * ray.r * sin_theta * ray.dphi
    
    f = 1.0 - r_s / ray.r
    dt_dL = np.sqrt((ray.dr * ray.dr) / f + 
                    ray.r * ray.r * (ray.dtheta * ray.dtheta + 
                                     sin_theta * sin_theta * ray.dphi * ray.dphi))
    ray.E = f * dt_dL
    
    return ray
