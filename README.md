# Black Hole Simulation - Python

A complete Python replica of the C++ black hole simulation featuring:
- GPU-accelerated gravitational lensing via compute shaders
- Accretion disk rendering with proper physics
- Spacetime curvature visualization (warped grid)
- Interactive orbital camera
- N-body gravity simulation

## Requirements

- Python 3.8+
- OpenGL 4.3+ support (for compute shaders)
- Graphics card with compute shader support

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the simulation:
```bash
python main.py
```

## Controls

- **Left Mouse Drag**: Orbit camera around black hole
- **Scroll Wheel**: Zoom in/out
- **G Key** or **Right Mouse**: Toggle gravity simulation on/off
- **ESC**: Exit

## Project Structure

- `main.py` - Main application and render loop
- `engine.py` - OpenGL rendering engine
- `camera.py` - Camera controls and view management
- `black_hole.py` - Black hole and celestial object classes
- `physics.py` - Physics constants and ray calculations
- `shaders/` - GLSL shader programs
  - `geodesic.glsl` - Compute shader for ray tracing
  - `grid.vert/frag` - Spacetime grid shaders
  - `quad.vert/frag` - Fullscreen quad shaders

## Physics

The simulation uses the **Schwarzschild metric** to compute geodesics (light paths) around the black hole:

- Schwarzschild radius: r_s = 2GM/c²
- Geodesic integration: 4th-order Runge-Kutta (RK4)
- Constants of motion: Energy (E) and Angular momentum (L)

The spacetime grid deformation uses: Δy = 2√(r_s(r - r_s))

## Features

### Gravitational Lensing
Light rays are traced through curved spacetime using geodesic equations. Rays can:
- Fall into the black hole (event horizon)
- Orbit and escape
- Cross the accretion disk

### Accretion Disk
A glowing disk of matter in the equatorial plane between 2.2r_s and 5.2r_s.

### Spacetime Curvature
A 3D grid shows the "trapdoor" effect - how mass warps spacetime geometry.

### N-Body Gravity
Toggle Newtonian gravity to see stars orbit or fall into the black hole.

## Performance

- Compute shader resolution: 200×150 (adjustable)
- Ray tracing steps: 60,000 per ray
- Target: 30+ FPS on modern hardware

## Comparison with C++ Version

This Python implementation is a complete functional replica of the original C++ version:
- ✅ Identical physics (Schwarzschild metric, RK4 integration)
- ✅ Same visual output (lensing, disk, grid)
- ✅ Same camera controls
- ✅ Same accretion disk parameters
- ⚠️ Slightly slower startup (Python interpreter overhead)
- ✅ GPU compute shader does the heavy lifting (minimal performance difference)

## Credits

Based on the C++ black hole simulation by kavan010.
Original: https://github.com/kavan010/black_hole
