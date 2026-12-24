# Example flyby

A finished PHANTOM run, ready to render. It needs no PHANTOM build:

```bash
python sobol/render_dumps.py example/flyby --name example --video
```

| Property | Value |
|---|---|
| Body | 391 grains, settled under gravity and cropped to the Apophis radar shape |
| Encounter | hyperbolic Earth flyby, pericentre 30,000 km from Earth's centre, v_inf 6 km/s |
| Start separation | 400,000 km |
| Output | 97 dumps, `sobol_00000` to `sobol_00096` |

`sobol.setup` tells the reader which particle model the dumps hold, and
`encounter.json` tells it that the single sink particle is Earth.
