#!/usr/bin/env python3
"""
Simple validation script to test the black hole simulation without running the GUI.
Tests physics calculations, object creation, and module imports.
"""
import sys
import numpy as np

def test_physics():
    """Test physics module."""
    print("Testing physics module...")
    from physics import c, G, Ray, init_ray
    
    # Test constants
    assert c == 299792458.0, "Speed of light incorrect"
    assert G == 6.67430e-11, "Gravitational constant incorrect"
    
    # Test ray initialization
    pos = np.array([1e12, 0.0, 0.0])
    direction = np.array([0.0, 1.0, 0.0])
    ray = init_ray(pos, direction, 1e10)
    
    assert abs(ray.r - 1e12) < 1e6, f"Ray r incorrect: {ray.r}"
    assert ray.E > 0, f"Ray energy should be positive: {ray.E}"
    
    print(f"  ✓ Ray initialized: r={ray.r:.2e}, E={ray.E:.4f}")
    print("  ✓ Physics module OK\n")

def test_black_hole():
    """Test black hole module."""
    print("Testing black hole module...")
    from black_hole import BlackHole, SagA, create_default_objects
    
    # Test Schwarzschild radius calculation
    expected_rs = 2.0 * 6.67430e-11 * 8.54e36 / (299792458.0 ** 2)
    assert abs(SagA.r_s - expected_rs) < 1e6, f"Schwarzschild radius incorrect: {SagA.r_s}"
    
    print(f"  ✓ Sgr A* r_s = {SagA.r_s:.3e} m")
    
    # Test objects
    objects = create_default_objects()
    assert len(objects) == 3, f"Should have 3 objects, got {len(objects)}"
    
    print(f"  ✓ Created {len(objects)} default objects")
    print("  ✓ Black hole module OK\n")

def test_camera():
    """Test camera module."""
    print("Testing camera module...")
    from camera import Camera
    import glm
    
    cam = Camera()
    
    # Test position calculation
    pos = cam.get_position()
    assert isinstance(pos, glm.vec3), "Position should be glm.vec3"
    
    # Test that camera is at expected radius
    actual_radius = np.sqrt(pos.x**2 + pos.y**2 + pos.z**2)
    assert abs(actual_radius - cam.radius) < 1e3, f"Camera radius mismatch: {actual_radius} vs {cam.radius}"
    
    print(f"  ✓ Camera position: ({pos.x:.2e}, {pos.y:.2e}, {pos.z:.2e})")
    print(f"  ✓ Camera radius: {actual_radius:.2e} m")
    print("  ✓ Camera module OK\n")

def test_shaders():
    """Test that shader files exist."""
    print("Testing shader files...")
    import os
    
    shaders = [
        'shaders/geodesic.glsl',
        'shaders/grid.vert',
        'shaders/grid.frag',
        'shaders/quad.vert',
        'shaders/quad.frag'
    ]
    
    for shader in shaders:
        assert os.path.exists(shader), f"Shader {shader} not found"
        print(f"  ✓ {shader} exists")
    
    print("  ✓ All shaders OK\n")

def main():
    """Run all tests."""
    print("=" * 60)
    print("Black Hole Simulation - Validation Tests")
    print("=" * 60)
    print()
    
    try:
        test_physics()
        test_black_hole()
        test_camera()
        test_shaders()
        
        print("=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        print()
        print("The simulation is ready to run:")
        print("  python3 main.py")
        print()
        
        return 0
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
