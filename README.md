# Apophis DEM: simulate and render rubble-pile flybys with PHANTOM

![A rubble pile breaking up after a close pass by Earth](docs/images/demo.png)

Asteroid Apophis passes Earth on 13 April 2029. These tools simulate it as a pile of loose grains, held together by gravity, and turn the result into a video. [PHANTOM](https://github.com/TOADSILIKETHEM/phantom/tree/honours-dem) does the physics with a discrete element method (DEM), Python runs it and measures the outcome, and Blender draws it.

This is a **proof of concept** from a 2026 honours project at Monash University. For production rubble-pile science, dedicated codes such as pkdgrav are more mature.

| You want to | You need |
|---|---|
| Render the example | Step 1, step 2 |
| Simulate a flyby | Step 1, step 3 |
| Render your own dumps | Step 1, step 4 |

## 1. Install

You need Linux, or Windows with [WSL](https://learn.microsoft.com/windows/wsl/install) (Ubuntu 24.04 is the tested version), and:

- **Python 3.12**, git, a Fortran compiler and make:

  ```bash
  sudo apt update
  sudo apt install git python3-venv build-essential gfortran
  ```

- **[Blender](https://www.blender.org/download/) 5.2 or newer.** 5.3.0 is the tested version. On WSL, install the ordinary Windows version. On Linux, unpack the official archive in your home folder; a minimal system also needs [a few libraries](docs/troubleshooting.md#installing). A graphics card makes rendering much faster.

Then:

```bash
git clone https://github.com/TOADSILIKETHEM/apophis-dem.git
cd apophis-dem
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python sobol/setup_paths.py --check
```

The last command shows what was found. **Blender is found automatically.** If it picks the wrong one, or none, choose it yourself:

```bash
python sobol/setup_paths.py                  # lists what it found and asks
python sobol/setup_paths.py --blender <path>
```

Rows marked `warn` are optional: the textures, which are not included, and the PHANTOM programs, which step 3 builds.

In a new terminal, return to this folder and run `. .venv/bin/activate` again.

## 2. Render the example

[`example/flyby`](example/flyby/README.md) is a finished simulation: 391 grains pass 30,000 km from Earth's centre and stay together. A quick test first:

```bash
python sobol/render_dumps.py example/flyby --name example --samples 32 --max-frames 10 --resolution 960x540
```

Ten frames appear in `data/DEMCSVs/example/run_0001_render_instance_grains/`. The last lines say `instance_grains: ok, 10 frame(s)`, warn about the missing textures and end with `RENDER_DONE`. This took 19 seconds on an RTX 4050 laptop graphics card.

Now the whole flyby as a video, 97 frames at full size:

```bash
python sobol/render_dumps.py example/flyby --name example_full --video
```

This took under 3 minutes on the same computer and writes `animation.mp4` beside the frames.

No graphics card? Run `python sobol/setup_paths.py --device cpu` first and expect a long wait at full size.

## 3. Simulate your own flyby

**Get PHANTOM.** The fork with the DEM goes beside this folder:

```bash
git clone --branch honours-v1.0 https://github.com/TOADSILIKETHEM/phantom.git ../phantom
```

**Build it.** This makes six programs and copies them into `sobol/`. It took about a minute. Do not add `-j`.

```bash
cd sobol
make SYSTEM=gfortran
make SYSTEM=gfortran setup
make SYSTEM=gfortran demtools
cd ..
```

**Run a flyby.** About 600 grains (the 500 you ask for is a target) settle into a rubble pile, then pass 7,800 km from Earth's centre, 1,400 km above the ground:

```bash
OMP_NUM_THREADS=1 python sobol/run_mass_sobol_phantom.py \
  --base-dir sobol --prefix sobol --phantom-dir sobol --ephemeris-cache-dir sobol \
  --use-dem-fixed true --np-apophis 500 --body-source settled --encounter hyperbola \
  --flyby-rp-km 7800 --flyby-vinf-kms 5.9 --tmax-hours 40 --dtmax-hours 0.5 \
  --num-samples 1 --jobs 1 --no-cleanup --output-root runs
```

It took 66 seconds on a laptop (Intel i7-12650H, one core). The body breaks up. Look in `runs/<batch>/sobol_mass_outputs.csv`, where `<batch>` is the folder in `runs/` whose name starts with `sobol_` and the date. Ours gave:

| Column | Value | Meaning |
|---|---|---|
| `status` | `ok` | |
| `size_ratio` | 31.8 | The cloud of grains grew to 32 times its first size |
| `unbound_fraction` | 0.41 | At worst, 41% of the mass had left the main fragment |
| `f_unbound_energy` | 0.11 | 11% of the mass was moving too fast to return at the end |
| `closest_approach_km` | 8,183 | An estimate that [reads high](docs/metrics.md#closest-approach) for a pass this close |

Your numbers may differ, since a breakup depends on small details of the contacts.

**Render it:**

```bash
python sobol/render_dumps.py runs/<batch>/run_0001 --name demo --video
```

Prefer a form to flags? `python sobol/tui.py` does all of this in one window.

## 4. Render your own dumps

`render_dumps.py` also reads PHANTOM DEM runs made without these tools. See [Your own dumps](docs/rendering.md#your-own-dumps). For another code, write the files described in [data-formats.md](docs/data-formats.md).

## Guides

- [Simulating](docs/simulating.md): sweeps, the 2029 encounter, spin, boulders
- [Settings](docs/settings.md): friction, cohesion, bonds
- [Results](docs/metrics.md): what each column means
- [Rendering](docs/rendering.md): cameras, slow motion, textures, a second computer
- [Interface](docs/interface.md)
- [Data formats](docs/data-formats.md)
- [Troubleshooting](docs/troubleshooting.md)

## Limits

- The demo is a small, frictionless body for a first try. Its numbers are not a prediction for Apophis, whose real pass is about 38,000 km from Earth's centre.
- The contact model has been tested only within this project. Validate it before relying on it.
- Tested on Ubuntu 24.04 under WSL, with the versions above. Blender for Windows did the full videos. Blender for Linux was tried on a few frames, without a graphics card. macOS was not tested.
- The videos lack the textures used in the project's own renders.

## Citing

Use GitHub's "Cite this repository" button for this code, and please also cite PHANTOM: Price et al. 2018, *PASA* 35, e031, [doi:10.1017/pasa.2018.25](https://doi.org/10.1017/pasa.2018.25).

## Licence and credits

GPL-3.0-or-later: see [LICENSE](LICENSE). PHANTOM keeps its own licence, and the shape model belongs to [its authors](sobol/shapes/README.md). Written by Max Boyle and Mia Eng; [AUTHORS.md](AUTHORS.md) says who did what and what it builds on.
