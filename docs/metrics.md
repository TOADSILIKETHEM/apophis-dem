# Results and their meaning

`sobol_mass_outputs.csv` has one row per run. `status` is `ok`, or the run failed and `error` says why. Swept settings have their own columns. Results that do not apply are blank.

## Closest approach

`closest_approach_km` and `closest_approach_au` give the smallest distance between Earth's centre and the body's centre of mass.

**This is an estimate from the dumps.** The grains are stored only at dump times, so the runner fits a parabola through the three dumps around the minimum. When the body crosses a large part of its path between dumps, the fit reads too high. In the demo flyby, with a pericentre of 7,800 km and a dump every 30 minutes, the column reads 8,183 km. The orbit itself, calculated from the positions and velocities in the dumps, has its pericentre between 7,801 and 7,804 km. For wide passes the error is small: a test run at 38,000 km with dumps every 2 hours reads 38,003 km.

For hyperbolic runs, use `rp_km` in the run's `encounter.json` as the pericentre, or shorten `--dtmax-hours`.

## Breakup

| Column | Meaning |
|---|---|
| `size_ratio` | Largest radius of gyration during the run, divided by the first. About 1 is intact; far above 1 means the grains flew apart |
| `unbound_fraction` | Largest fraction of the mass, at any dump, that is not part of the main fragment. It counts grains outside the largest cluster and grains inside it that move faster than its escape speed |
| `f_unbound_energy` | Unbound mass fraction in the **last** dump, from an energy test alone (`phantomanalysis`) |

`unbound_fraction` and `f_unbound_energy` answer different questions, so they differ. The first is a peak over the run and treats separate clusters as lost. The second is a final value and counts grains by energy only.

Clusters are found with a friends-of-friends search, used once the radius of gyration has grown by 15%. Below that, every grain counts as part of the body.

Older tables call `size_ratio` `dispersion_ratio`. The analysis tools read both.

## Shape and packing

From the last dump, for particle runs, when `phantomanalysis` is built:

| Column | Meaning |
|---|---|
| `shape_b_on_a`, `shape_c_on_a` | Intermediate and short principal axes of the grain cloud, over the long axis |
| `packing_phi` | Fraction of the enclosed volume filled by grains |

After a breakup these describe the whole debris cloud, so very small values are normal.

## Spin

Periods in hours, calculated from the positions and velocities of the grains in the main fragment.

| Column | Time window |
|---|---|
| `intrinsic_spin_period_hr` | The first 6 hours at most, while the body is intact and before the last 24 hours before closest approach |
| `approach_spin_period_hr` | The 24 hours before closest approach |
| `post_flyby_spin_period_hr` | From closest approach onwards |

- Without Earth (`--apophis-only-fixed true`), only the first is given.
- If the body is already breaking up in the first 6 hours, the first is blank, since there is no settled spin to measure.
- The first can differ from the period you asked for. Grains rearrange, the moment of inertia changes and the period follows.
- Hyperbolic runs start without spin, so their approach value is a very long period that means "not spinning".

## Bodies and boulders

| Column | Meaning |
|---|---|
| `np_kept` | Grains left after a settled body is cropped |
| `f_boulder`, `rb_max` | The boulder fraction and largest boulder radius asked for |
| `f_boulder_actual`, `n_boulders` | The boulder fraction and number of boulders made |
| `boulder_placed`, `bond_sigma_pa` | As given on the command line |

## Spin axis

`--spin-torque-align-min` and `-max` set the angle between the spin axis and the normal of the flyby orbit, **r** × **v**. The axis is turned about the line from Earth to Apophis.

- 0° puts the spin along the orbit normal; 180° points it the opposite way.
- At either end the axis is at right angles to the line to Earth, so "aligned" here does not mean along the tidal pull.
- For the 2029 encounter the orbit normal points close to ecliptic south. An angle near 180° is therefore *prograde* as Richardson et al. (1998, *Icarus* 134, 47) use the word, which refers to the ecliptic.

Without these flags the axis is the vector `apophis_spin_axis_x/y/z` in `sobol/sobol.setup`. The angle needs Earth: with `apophis_only` it is ignored and the vector is used.

## Checking or recalculating

Both need the run's dumps and `.ev` files, so keep them with `--no-cleanup`.

```bash
python sobol/verify_metric_extraction.py --run-dir runs/<batch>/run_0001
python sobol/reextract_spin_metrics.py --batch-dir runs/<batch>
```

The first compares two ways of calculating the results. The second rewrites the spin columns in the table. For hyperbolic runs, add `--earth-sink-id 1` to both: Earth is the only sink there, and number 4 with the solar system.
