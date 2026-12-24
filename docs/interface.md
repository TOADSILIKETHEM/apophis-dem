# Terminal interface

```bash
python sobol/tui.py
```

One window with three tabs: **Simulate**, **Render** and **Jobs**. Everything it starts runs on its own, so closing the window or losing a remote connection stops nothing. Flags of `run_mass_sobol_phantom.py` given on the command line fill in the form.

Keys: `r` starts a run (Simulate) or a render (Render), `d` starts a dry run, `ctrl+l` also starts, `q` quits. Inside a text box, letters are typed instead.

To use it in a browser, `pip install textual-dev` and run `textual serve "python sobol/tui.py"`.

## Simulate

- **Single run or Sweep**, chosen in the bar above the form. A single run uses 4 threads; a sweep uses 1 thread per run. Both can be edited.
- **Sweepable settings** have a `sweep` box. Ticked, the row takes a minimum and maximum; unticked, one value.
- **Choosing a mode fills in blank settings that it needs** and says which. A value you typed is never replaced.

  | Choice | Fills |
  |---|---|
  | `body_source = settled` | DEM on, `np_apophis` 2000 |
  | `encounter = hyperbola` | settled body, pericentre 38,000 km, 5.9 km/s at infinity, dumps every 0.5 h, and a run length long enough to pass Earth and leave |
  | `boulders` | settled body, bond strength 1e5 Pa, boulder fraction 0.3 |

- **Validate** checks the form. **Show command** prints the matching shell command.
- **Render after** renders the chosen runs when the simulation ends. The dumps are kept until then. In Sweep mode they are deleted afterwards unless you tick `no_cleanup`.

Results go to `sobol_mass_runs/` in the repository unless you change `output_root`.

## Render

Choose a batch, then press Enter on each run to render. **Other run dir** takes any PHANTOM run folder. The settings match the flags described in [rendering.md](rendering.md). Deleting dumps after a render is off by default, since they may be your only copy.

If rendering cannot work on this computer, the tab says why.

## Jobs

Lists everything started, with its stage, frame count and last log line.

- **Cancel** stops the runner, PHANTOM and the render. A Windows Blender started from WSL may keep running.
- **Resume** continues a batch that stopped, with the same settings.
- **Show log** shows the end of the log.

Each job's files are in `<output_root>/_jobs/<job>/`.

## Older interfaces

`sobol/tui_run.py` (sweeps only) and `sobol/tui_sim_render.py` (one run, from settings to video, in the foreground) still work. The second is the only interface to the `instance_static` view.
