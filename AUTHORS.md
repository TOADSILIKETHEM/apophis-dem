# Authors and credits

**Max Boyle**: the simulation runner, sweeps, results and analysis; the Blender renderer; the interface; and the integration with PHANTOM, including torque-aligned spin and corrections to damping and to the flyby setup.

**Mia Eng**: the discrete element physics and tools in the PHANTOM fork: contacts for particles, friction, grain spin, cohesion, bonds and boulders, settling, shape cropping, the hyperbolic flyby, and the shape and unbound-mass analysis.

Both worked on this in 2026 as honours students at Monash University.

## Built on

- **[PHANTOM](https://github.com/danieljprice/phantom)** by Daniel Price and its contributors. Daniel Price also wrote the first version of its discrete element module and of the solar system setup used here. The fork keeps PHANTOM's licence, author list and history. This repository includes PHANTOM input templates and a Makefile based on PHANTOM's.
- **Apophis radar shape model**, from the NASA PDS Small Bodies Node. See [its source](sobol/shapes/README.md).
- **JPL Horizons**, for the positions of the Sun, planets, Moon and Apophis in 2029.
- **[sarracen](https://github.com/ttricco/sarracen)**, which reads PHANTOM dumps, and **[Blender](https://www.blender.org)**, which draws them.
