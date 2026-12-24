# Simulating a flyby

All commands run from the repository folder with the virtual environment active and the PHANTOM programs built (see the [front page](../README.md)). `python sobol/run_mass_sobol_phantom.py --help` lists every flag, and `-i` asks for each setting in turn.

## What a run does

The runner makes one folder per run, prepares it, starts PHANTOM, reads the results and writes one table for the whole batch.

```
runs/<prefix>_<date>_<time>_<settings>/
  sobol_mass_samples.csv     what each run was given
  sobol_mass_outputs.csv     what each run gave (see metrics.md)
  run_0001/                  PHANTOM's own files: dumps, sobol.setup, sobol.in, logs
runs/settled_bodies/         rubble piles kept for reuse
```

The dumps, `.ev` files and `phantom.log` are **deleted** once the results are extracted, because a batch can fill a disk. Pass `--no-cleanup` to keep them. You need them for rendering.

## Two choices: the body and the encounter

| Flag | Value | Meaning |
|---|---|---|
| `--body-source` | `lattice` (default) | Grains on a regular lattice. **A sphere**, unless you add `--use-shape-crop-fixed true` to cut it to the Apophis shape |
| | `settled` | A loose cloud settles under its own gravity, is cropped to the Apophis shape and relaxes |
| `--encounter` | `ephemeris` (default) | The real 2029 flyby, with the Sun, planets and Moon from JPL Horizons tables |
| | `hyperbola` | A hyperbolic pass by Earth alone, at a distance and speed you choose. Needs `settled` |

Both need `--use-dem-fixed true` and a grain count, `--np-apophis`. The grain count is a target: the demo asks for 500 and keeps 592. The number kept is `np_kept` in the results.

### Settled body

`settled_body.py` builds each body in four stages, each run by PHANTOM:

1. `phantomsetup` makes a loose cloud of grains.
2. `phantom` lets it settle, for `--settle-tdyn` dynamical times (default 5).
3. `phantommoddump` crops it to the shape.
4. `phantom` relaxes the cropped body, for `--relax-tdyn` dynamical times (default 0.5).

The result is stored in `<output-root>/settled_bodies` and reused by every run that asks for the same body. Changing the grain count, density, shape file or PHANTOM build makes a new one. Bodies settle without friction unless you pass `--settle-with-friction`.

### Hyperbolic encounter

Required: `--flyby-rp-km` (pericentre distance from Earth's centre), `--flyby-vinf-kms` (speed at infinity), `--tmax-hours` and `--dtmax-hours` (time between dumps). The body starts 400,000 km away unless you set `--flyby-start-sep-km`. The runner refuses a pericentre inside Earth, and a run too short to pass pericentre and leave again.

There is no Sun, Moon or spin in this mode.

### The 2029 encounter

The tables for the 2029 flyby (`earth.txt`, `apophis.txt` and others) are in `sobol/`. Pass `--ephemeris-cache-dir sobol` so that PHANTOM uses them; without it, PHANTOM tries to download them. Leave `--tmax-hours` unset: the template runs for 4.5 days from 10 April 2029, and a much shorter run ends before closest approach.

Spin applies in this mode. **The body turns once in 30 hours unless you say otherwise**, because the template `sobol/sobol.setup` says so. Change it with `--spin-period-fixed <hours>`, or a range with `--spin-period-min` and `--spin-period-max`; for no spin, set `apophis_spin_period` to 0 in the template. The axis is explained in [metrics.md](metrics.md#spin-axis).

## Examples

One flyby, with the dumps kept:

```bash
OMP_NUM_THREADS=1 python sobol/run_mass_sobol_phantom.py \
  --base-dir sobol --prefix sobol --phantom-dir sobol --ephemeris-cache-dir sobol \
  --use-dem-fixed true --np-apophis 500 --body-source settled --encounter hyperbola \
  --flyby-rp-km 7800 --flyby-vinf-kms 5.9 --tmax-hours 40 --dtmax-hours 0.5 \
  --num-samples 1 --jobs 1 --no-cleanup --output-root runs
```

A sweep over pericentre distance, 16 runs, two at a time:

```bash
OMP_NUM_THREADS=1 python sobol/run_mass_sobol_phantom.py \
  --base-dir sobol --prefix sobol --phantom-dir sobol --ephemeris-cache-dir sobol \
  --use-dem-fixed true --np-apophis 500 --body-source settled --encounter hyperbola \
  --flyby-rp-km-min 7000 --flyby-rp-km-max 30000 --flyby-vinf-kms 5.9 \
  --tmax-hours 40 --dtmax-hours 0.5 --num-samples 16 --jobs 2 --output-root runs
```

Any setting with a `-min` and `-max` pair can be swept, several at once. Values come from a scrambled Sobol sequence, which covers the space evenly; `--seed` (default 42) fixes it. `--np-apophis-list 250 500 1000` runs one simulation per grain count instead.

Add `--dry-run` to prepare the folders without starting PHANTOM.

## Boulders

`--boulders` glues groups of grains together with breakable bonds. It needs a settled body and a bond strength:

```bash
  --boulders --bond-sigma-pa 1e5 --f-boulder 0.3 --boulder-shape round
```

| Flag | Default | Meaning |
|---|---|---|
| `--bond-sigma-pa` | none, required | Bond tensile strength in Pa. 0 means bonds break only when stretched past `--bond-reach` |
| `--bond-tau-ratio` | 1 | Shear strength as a multiple of the tensile strength |
| `--f-boulder` | 0.3 | Fraction of the body put into random boulders |
| `--rb-min`, `--rb-max` | 1.5, 4 | Smallest and largest boulder radius, in grain radii |
| `--boulder-q` | 3.5 | Slope of the boulder size distribution, dN/dR ∝ R^-q |
| `--boulder-shape` | `round` | `round`, `ellipsoid` or `grown` |
| `--boulder-placed` | `none` | `binary` makes two bonded lobes; `file` reads positions from `--boulder-file` |

`--f-boulder` and `--rb-max` can be swept. Each run records what was made in `boulders.json` and `clumps.log`.

## Contact physics

Friction, cohesion, stiffness and restitution are described in [settings.md](settings.md). The runner sets sliding friction to **zero** unless you pass `--mu-s`. PHANTOM's own default is 0.5, so a run folder made by hand behaves differently.

## Shape

The bundled shape, `sobol/shapes/apophis.shape`, is the radar model scaled to a long axis of 0.340 km. Settled bodies always use a shape; lattice bodies use one only with `--use-shape-crop-fixed true`. Pass your own with `--shape-file`. A shape file holds one line, `mesh <file>.obj <half long axis in km>`; the mesh is rescaled to that size whatever its own units.

## Using more than one processor

`--jobs N` runs N simulations at once. PHANTOM also uses several threads for one simulation, set by `OMP_NUM_THREADS`. Keep jobs × threads below the number of processor cores: `OMP_NUM_THREADS=1` with several jobs suits a sweep, and `--jobs 1` with 4 threads suits one long run.

## Continuing a stopped batch

Repeat the original flags and name the batch:

```bash
python sobol/resume_batch.py --batch-dir runs/<batch> <the original flags>
```

Finished runs are kept. Take care with the flags: for boulder batches the tool refuses boulder flags that differ from the recorded ones, but otherwise it checks only the particle model. A different `--seed` or range would mix two samples in one table.

## Looking at a sweep

```bash
python sobol/Analysis/Analysis.py --csv runs/<batch>/sobol_mass_outputs.csv --response size_ratio
python sobol/Analysis/plot_breakup_clumps.py --run-dir runs/<batch>/run_0001
```

The first ranks the swept settings by their effect on one result. The second plots the number and mass of fragments through one run, and needs its dumps. The pericentre it marks comes from Earth's gravity alone, so it is approximate for the 2029 encounter. For variance-based Sobol indices, run the sweep with `--saltelli-n N` and use `--method saltelli`.

## Settings of the 2026 full-size campaign

The defaults above are for quick trials. The full-size campaign in Max Boyle and Mia Eng's 2026 honours project used:

```
--mu-s 1 --mu-r 1.05 --mu-t 1.3 --settle-tdyn 6 --relax-tdyn 3 --flyby-start-sep-km 50000
--boulders --rb-min 2 --rb-max 5 --boulder-q 4 --boulder-shape grown --boulder-jagged 0.3
--boulder-nmin 2 --bond-sigma-pa 1e5
```

with a restitution coefficient of 0.55 and a normal spring constant of 2e8. This runner cannot set the spring constant for settled bodies, and the campaign's mesh is not included, so these flags alone do not reproduce it.
