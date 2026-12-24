# Contact and bond settings

These keys sit in each run's `sobol.in`. The runner writes them from its flags. The defaults are those of the PHANTOM build, except `mu_s`, which the runner sets to 0.

## Contacts

| Key | Runner flag | Default | Meaning |
|---|---|---|---|
| `kn_cgs` | `--kn-min`, `--kn-max` | 1e7 | Normal spring constant (g/s² per cm of overlap). Stiffer grains overlap less and need shorter time steps |
| `epsilon_n_dem` | `--eps-n-min`, `--eps-n-max` | 0.5 | Normal restitution: 0 is fully inelastic, 1 is elastic |
| `mu_s` | `--mu-s` | 0 from the runner, 0.5 in PHANTOM | Sliding friction. 0 is frictionless |
| `ks_cgs` | none | 0 | Tangential spring constant (g/s²). 0 means (2/7) `kn_cgs` |
| `epsilon_t_dem` | `--eps-t` | 0.5 | Tangential restitution, above 0 and up to 1 |
| `mu_r` | `--mu-r` | 0 | Rolling friction. 1.05 is the pkdgrav gravel value. Needs `mu_s` above 0 |
| `mu_t` | `--mu-t` | 0 | Twisting friction. 1.3 is the pkdgrav gravel value. Needs `mu_s` above 0 |

`--mu-s`, `--mu-r`, `--mu-t` and `--eps-t` also have `-min` and `-max` forms for sweeps. To fix `kn_cgs` or `epsilon_n_dem` for every run, give the same value as `-min` and `-max`. The `kn_cgs` flags are refused with `--body-source settled`, because each value would need its own settled body; those runs use the default.

Friction works only with the particle model (`--dem-model particle`, the default). The older sink model has none.

## Cohesion

Use one of the two models. PHANTOM stops if both are above zero.

| Key | Runner flag | Default | Meaning |
|---|---|---|---|
| `kt_cgs` | `--kt-fixed`, or `--kt-min` and `--kt-max` | 0 | Tensile spring between nearby grains (g/s² per cm of gap). 0 turns it off |
| `coh_gap_max_cgs` | `--coh-gap-max-cgs` | see below | Largest gap that spring acts across (cm) |
| `cohesion_pa` | `--coh-pa-min`, `--coh-pa-max` | 0 | Granular-bridge cohesion as in pkdgrav (Pa) |
| `beta_dem` | none | 0.5 | Contact radius factor for `cohesion_pa` |

With `kt_cgs` above 0, the runner sets the gap from the grain size: `coh_gap_max_cgs = 0.1 × 2 × R_grain`. Change the 0.1 with `--dn-cohes-factor`.

The strength of a body with a fixed `kt_cgs` depends on its grain size. To compare grain counts at similar bulk strength, add `--kt-scale-ref-np N`, which scales the constant as (N / np)^(1/3).

## Bonds between grains of one boulder

| Key | Runner flag | Default | Meaning |
|---|---|---|---|
| `kb_cgs` | `--kb-cgs` | `kn_cgs` with `--boulders`, otherwise 0 | Bond spring constant. Bonds act only between grains of the same boulder |
| `bond_reach` | `--bond-reach` | 0.1 | Largest bond gap, as a fraction of the two radii added together |
| `bond_lambda` | none | 1 | Bond radius over the smaller grain radius |
| `bond_sigma_pa` | `--bond-sigma-pa` | none, required | Tensile strength (Pa) |
| `bond_tau_pa` | `--bond-tau-ratio` × tensile strength | ratio 1 | Shear strength (Pa) |

A broken bond stays broken.

## Particle and sink models

- **Particle** (`--dem-model particle`, `use_dem = T`): grains are PHANTOM particles, and gravity uses the tree. This is the current model.
- **Sink** (`--dem-model sink`, `use_dem_as_sinks = T`): grains are sink particles and every pair is summed directly. It is slow, frictionless and kept for comparison with older results. The PHANTOM programs hold at most 3,000 sinks as built here.

The two dumps look different to a reader. Tools that read dumps take the model from `sobol.setup`, or ask for `--dem-model`.
