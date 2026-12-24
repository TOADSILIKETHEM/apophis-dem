# Troubleshooting

Start here:

```bash
python sobol/setup_paths.py --check
```

It lists Blender, the Python packages, the folders and the PHANTOM programs, and says what is missing. After that, read the log of the step that failed: `preprocess.log` and `render.log` beside the rendered output, or `setup.log`, `flyby.log` and `phantom.log` in the run folder. Rerun with `--no-cleanup` if the runner deleted them.

## Installing

| Symptom | Fix |
|---|---|
| `ensurepip is not available` when making the virtual environment | `sudo apt install python3-venv` |
| `pip` refuses with `externally-managed-environment` | Activate the virtual environment first |
| `libSM.so.6: cannot open shared object file` from a Linux Blender | `sudo apt install libsm6 libice6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libgl1` |

## Rendering

| Symptom | Fix |
|---|---|
| Blender not found, or too old | Install 5.2 or newer, or set a path: [rendering.md](rendering.md#blender) |
| `No GPU found for Cycles` | Install the graphics driver, or `python sobol/setup_paths.py --device cpu` |
| `has no sobol.setup ... pass --dem-model` | Describe the run: [rendering.md](rendering.md#your-own-dumps) |
| Grey grains, plain Earth, black sky, `missing assets` in the last line | Expected: the repository has no textures. [How to add yours](rendering.md#rock-earth-and-stars) |
| `System is out of GPU and shared host memory`, or a CUDA error part-way | Close other heavy programs and repeat the command with `--resume` |

## Building PHANTOM

| Symptom | Fix |
|---|---|
| `PHANTOM not found at ...` | Clone it beside this repository, or `make PHANTOMDIR=<path>/` |
| Errors about missing `.mod` files | Build without `-j`: PHANTOM's parallel build is unreliable here |
| `Different shape for array assignment` in `force.F90` | Old object files. `make -C sobol SYSTEM=gfortran clean`, then build again |

## Running

| Symptom | Cause and fix |
|---|---|
| `closest_approach_km` differs from `--flyby-rp-km` | Usually the time between dumps: [metrics.md](metrics.md#closest-approach) |
| `closest_approach_km` near 1.8 million km in an ephemeris run | The run ended before Earth. Leave out `--tmax-hours` |
| `settle did not converge` | The cloud had not collapsed. Raise `--settle-tdyn` |
| `ipart > maxp` in `setup.log` | The lattice needs more room. Use the runner, or `phantomsetup <prefix> --maxp=4000` by hand |
| `packing_file not found` when running `phantomsetup` by hand | It has added the key to the `.setup` file. Run it again |
| `DEM friction (mu_s > 0) needs global timesteps` | Rebuild with `sobol/Makefile`, which uses them |
| `set only one DEM cohesion model` | `cohesion_pa` and `kt_cgs` are both above 0. Choose one |
| Grains slide less in a run folder made by hand | PHANTOM's default `mu_s` is 0.5; the runner writes 0 |
| No dumps in the run folder | They are deleted after the results are read. Add `--no-cleanup` |
| Spin has no effect | Hyperbolic runs have no spin. In others, rebuild PHANTOM from the `honours-dem` branch |

## Speed on a laptop

- For a sweep, use `OMP_NUM_THREADS=1` with two jobs. More jobs made our test laptop throttle.
- For one long run, use `--jobs 1` with `OMP_NUM_THREADS=4`.
- On WSL, keep run folders in the Linux file system (`/home/...`). `/mnt/c` is much slower.
