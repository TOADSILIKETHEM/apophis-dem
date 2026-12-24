# Rendering

```bash
python sobol/render_dumps.py <run folder> --name <output name> --video
```

This reads PHANTOM's dumps, prepares the scene and runs Blender without opening its window. Frames go to `data/DEMCSVs/<name>/run_0001_render_<view>/`, with the video beside them.

## Blender

Blender 5.2 or newer is needed; 5.3.0 is the tested version. It is found automatically. A suitable Blender on `PATH` is used first; otherwise the newest one in the usual install folders on Linux, macOS, Windows, or Windows drives seen from WSL.

To choose one yourself:

```bash
python sobol/setup_paths.py                      # lists what it found; type a number or a path
python sobol/setup_paths.py --blender <path>     # sets it directly
python sobol/setup_paths.py --blender auto       # back to automatic
python sobol/setup_paths.py --check              # shows what is in use
```

A path you set is never replaced silently. If it stops existing, for example after an upgrade, the tools say so and list the alternatives.

Blender needs no extra Python packages.

## Settings

| Flag | Default | Meaning |
|---|---|---|
| `--samples` | 124 | Rays per pixel. Lower is faster and noisier |
| `--resolution` | `1920x1080` | Frame size |
| `--max-frames` | all | Stop after this many frames |
| `--video`, `--fps` | off, 24 | Also write an mp4, at this rate |
| `--camera-mode` | `auto` | One or more cameras, below |
| `--camera-fov` | 70 | Field of view in degrees across the long side |
| `--slowmo N` | 1 | N frames per dump, giving a video N times longer. The frames between dumps are interpolated, not simulated |
| `--resume` | off | Keep finished frames and render the rest |
| `--no-sun-glare` | glare on | Leave out the Sun's bloom and lens ghosts |

### Views

- `--paths instance_grains` (default) shows every grain.
- `--paths composite` shows each fragment as a surface, with loose grains around it. Use it when there are too many grains to read. Give both names to render both.

### Cameras

| Name | View |
|---|---|
| `auto` | Follows the body, with Earth passing behind |
| `grain_only` | Follows the body alone |
| `top_down` | Looks down on the orbit plane and zooms out as the body spreads |
| `earth_chase` | From behind the body, aimed at Earth. A field of view of 20 to 30 makes Earth larger |
| `earth_fixed` | Still, relative to Earth. The body is a few pixels wide |

The last two need Earth in the dumps.

## Your own dumps

A folder made by the runner needs nothing extra. Any other PHANTOM DEM run needs a description:

```bash
python sobol/render_dumps.py <run folder> --prefix body --dem-model particle \
  --np-apophis 32530 --apophis-only --name my_run
```

- `--prefix`: the part of the dump names before `_00000`.
- `--dem-model`: `particle` if the grains are PHANTOM particles, `sink` if they are sink particles. The tool will not guess, because the wrong choice fails quietly.
- `--np-apophis`: the number of grains. Dumps with far fewer are skipped as incomplete.
- `--apophis-only`: there is no Earth, Moon or Sun in the dumps.
- `--encounter hyperbola`: the only sink is Earth, as `phantomflyby` writes it.

Your dumps are not changed. The tool makes a temporary folder of links beside them; use `--stage-dir` if that folder is read-only.

## Where things are kept

`setup_paths.py` writes `Code/local_paths.json`, which Git ignores. Without that file the defaults apply. An environment variable overrides both.

| Setting | Variable | Default |
|---|---|---|
| `data_dir` | `HONOURS_DATA_DIR` | `data/` in the repository |
| `assets_dir` | `HONOURS_BLENDER_ASSETS_DIR` | `<data_dir>/BlenderConvert` |
| `blender_exe` | `HONOURS_BLENDER_EXE` | found automatically |
| `preprocess_python` | `HONOURS_PREPROCESS_PYTHON` | the Python that started the tool |
| `cycles_device` | `HONOURS_CYCLES_DEVICE` | `gpu` |

`HONOURS_PATHS_FILE` names a different settings file.

On WSL, give paths as WSL sees them (`/mnt/c/...`, `/home/...`), even for a Windows Blender. The tools convert them.

**No graphics card:** `python sobol/setup_paths.py --device cpu`. It is much slower, so lower `--samples`.

## Rock, Earth and stars

The repository has no textures or materials. Without them the grains are plain grey, Earth is a plain blue ball and the sky is black, and the last line of a render lists what was missing. To use your own, put these in the assets folder:

| File | Contents |
|---|---|
| `Blenders/11.blend` | A material named `Procedural rock` |
| `TheEarth1.blend` | Objects named `Surface`, `Atmosphere` and `Clouds`, modelled at 0.2 Blender units per kilometre |
| the path `_HDRI_RELATIVE` in `Code/BlenderConvert/DEMHeadlessRender.py` | A star map (`.exr`) |

## What is real in the picture

- Grains, Earth, Moon and camera share one scale, 50 Blender units per kilometre, so sizes and directions are true.
- For runs on a hyperbola, which contain only Earth, the Sun and the Moon are placed where they were at the real 2029 closest approach. Runs with fewer than three dumps get a fixed Sun direction.
- Grain colours and the fill light on the dark side are for legibility.

## Rendering on a second computer

A computer that shares the data folder, for example through OneDrive, can do the rendering. It needs this repository, Blender and any Python 3.9 or newer. PHANTOM and the packages in `requirements.txt` are not needed there.

1. On the first computer, set `data_dir` to the shared folder. Add `--queue` to the usual render command: the scene is prepared and a job is written to `DEMCSVs/_render_queue/`.
2. On the second, set `data_dir` to the same folder with `setup_paths.py`, then:

   ```bash
   python Code/render_queue.py --list                # shows the queue
   python Code/render_queue.py --max-frames 2        # test; the job stays queued
   python Code/render_queue.py --watch 10            # renders, then looks again every 10 minutes
   ```

Finished jobs move to `done/`. Failed ones move to `failed/`; move them back to try again. A render that was stopped continues from its last frame. Keep both copies of the repository at the same version, or the frames will not match.

## Inside Blender's window

The scripts in `Code/BlenderConvert/` also run from Blender's Scripting tab. Prepare a run with `render_dumps.py` first, set `VIZ_MANIFEST` at the top of `DEMBulkInstanceBlender.py` (or `DEMBulkVizBlender.py` for the composite view) to the `manifest.json` it wrote, and press Run Script. If Blender was not started from this repository, set `HONOURS_CODE_DIR` to the `Code` folder first. The animation runs through a script, so a saved file must be run again after reopening.
