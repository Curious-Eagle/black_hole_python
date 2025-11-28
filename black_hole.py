"""
Black hole and celestial object definitions.
"""
import numpy as np
from physics import G, c

class BlackHole:
    """Represents a black hole with Schwarzschild geometry."""
    
    def __init__(self, position: np.ndarray, mass: float):
        """
        Initialize a black hole.
        
        Args:
            position: Position vector [x, y, z]
            mass: Mass in kilograms
        """
        self.position = np.array(position, dtype=np.float32)
        self.mass = mass
        # Calculate Schwarzschild radius: r_s = 2GM/c^2
        self.r_s = 2.0 * G * mass / (c * c)
        self.radius = self.r_s
    
    def intercept(self, px: float, py: float, pz: float) -> bool:
        """
        Check if a point is inside the event horizon.
        
        Args:
            px, py, pz: Point coordinates
            
        Returns:
            True if point is inside event horizon
        """
        dx = px - self.position[0]
        dy = py - self.position[1]
        dz = pz - self.position[2]
        dist_sq = dx * dx + dy * dy + dz * dz
        return dist_sq < self.r_s * self.r_s


class ObjectData:
    """Represents a celestial object (star, black hole, etc.)."""
    
    def __init__(self, position: np.ndarray, radius: float, color: np.ndarray, mass: float):
        """
        Initialize a celestial object.
        
        Args:
            position: Position vector [x, y, z]
            radius: Visual radius
            color: Color vector [r, g, b, a]
            mass: Mass in kilograms
        """
        self.pos_radius = np.array([position[0], position[1], position[2], radius], dtype=np.float32)
        self.color = np.array(color, dtype=np.float32)
        self.mass = float(mass)
        self.velocity = np.array([0.0, 0.0, 0.0], dtype=np.float32)
    
    @property
    def position(self) -> np.ndarray:
        """Get position as [x, y, z]."""
        return self.pos_radius[:3]
    
    @position.setter
    def position(self, value: np.ndarray):
        """Set position from [x, y, z]."""
        self.pos_radius[:3] = value
    
    @property
    def radius(self) -> float:
        """Get radius."""
        return self.pos_radius[3]


# Sagittarius A* black hole at origin
SagA = BlackHole(np.array([0.0, 0.0, 0.0]), 8.54e36)

# Default objects in the simulation
def create_default_objects():
    """Create the default set of objects for the simulation."""
    objects = [
        # Yellow star
        ObjectData(
            position=np.array([4e11, 0.0, 0.0]),
            radius=4e10,
            color=np.array([1.0, 1.0, 0.0, 1.0]),
            mass=1.98892e30
        ),
        # Red star
        ObjectData(
            position=np.array([0.0, 0.0, 4e11]),
            radius=4e10,
            color=np.array([1.0, 0.0, 0.0, 1.0]),
            mass=1.98892e30
        ),
        # Black hole (Sagittarius A*)
        ObjectData(
            position=np.array([0.0, 0.0, 0.0]),
            radius=SagA.r_s,
            color=np.array([0.0, 0.0, 0.0, 1.0]),
            mass=SagA.mass
        ),
    ]
    return objects
