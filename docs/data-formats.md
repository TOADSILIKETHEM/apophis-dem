# Data formats

```
PHANTOM dumps ── Code/viz/viz_preprocess_dump.py ──► bodies CSV + grain files + manifest.json ──► Blender
```

`render_dumps.py` runs both steps. The files between them are described here for anyone adding a reader for another DEM code: write these and the Blender scripts will draw them.

## Units

- PHANTOM's code units here are 1 km for length and 1 solar mass for mass, with G = 1. The velocity unit that follows, about 3.64 × 10⁵ km/s, is larger than the speed of light. That is a result of the choice of units and no sign of bad data.
- Names ending in `_km`, `_au` and `_s` say their unit. Names ending in `_vis` are in Blender units: kilometres from the body's centre × 50.

## Output folders

Under `<data_dir>/DEMCSVs/<name>/`:

| Folder | Contents |
|---|---|
| `run_0001_bodies_output/` | One CSV per dump: Sun, planets, Moon and the body as a whole |
| `run_0001_viz_instance/` | Grains (`points/`) and `manifest.json` for the `instance_grains` view |
| `run_0001_viz/` | Surfaces, loose grains and `manifest.json` for the `composite` view |
| `run_0001_render_<view>/` | `frame_0001.png` onwards, `render.log`, and `animation.mp4` with `--video` |

`run_0001` becomes the run folder's own name if that is `run_` and a number.

## Bodies CSV

One row per body. In runs with the solar system the order is Sun, Mercury, Venus, Earth, Moon, Mars, Jupiter, Saturn, Uranus, Neptune, Apophis. Hyperbolic runs hold Earth and Apophis.

| Column | Meaning |
|---|---|
| `name` | Body name |
| `time_s` | Time of the dump in seconds |
| `x_au`, `y_au`, `z_au` | Position in astronomical units |
| `x_km`, `y_km`, `z_km` | The same position in kilometres |
| `h`, `Reff` | Radius in kilometres; the two are equal. For Apophis it is the radius of one grain |
| `m` | Mass in solar masses |

The Apophis row is made by the reader: it is the mass-weighted centre of all grains.

## Grain files of the `instance_grains` view

NumPy `.npz`, one per dump. Every array has one entry per grain, in the same grain order in every file.

| Array | Meaning |
|---|---|
| `pos` | Position relative to the body's centre, Blender units |
| `radius` | Grain radius, Blender units |
| `rot` | A fixed random rotation per grain, for looks |
| `handle` | Curve handles that make motion smooth between dumps |
| `grain_id` | Grain number |
| `present` | Whether the grain exists in this dump |

`manifest.json` lists the frames and says where the grain files and bodies CSVs are. It has `"viz_mode": "instance"`, and the composite view has `"composite"`. The Blender scripts refuse a manifest for the other view.

## Converted grain tables

`Analysis/run_demtocsv_batch.py` converts dumps to files that need no PHANTOM reader, for your own analysis:

```bash
python sobol/Analysis/run_demtocsv_batch.py runs/<batch>/run_0001
```

It writes the bodies CSVs and, per dump, an `.npz` in `run_0001_grains_output/`:

| Array | Unit | Meaning |
|---|---|---|
| `grain_id` | | 0 to n − 1 |
| `time_s` | s | Time of the dump, a single number |
| `x_au`, `y_au`, `z_au`; `x_km`, `y_km`, `z_km` | AU; km | Position |
| `x_rel_km`, `y_rel_km`, `z_rel_km` | km | Position relative to the body's centre of mass |
| `Reff_km`, `h_km` | km | Grain radius; smoothing length |
| `x_vis`, `y_vis`, `z_vis`, `Reff_vis` | Blender units | Relative position and radius × 50 |
| `m` | solar masses | Grain mass |
| `vx`, `vy`, `vz` | code units | Velocity |
| `spinx`, `spiny`, `spinz` | code units | Spin, or NaN if the dump has none |

Use the relative positions to study the body. Absolute positions are far larger than the gaps between grains and lose them in single precision.
