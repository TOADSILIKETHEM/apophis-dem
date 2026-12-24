# Bundled Apophis shape

`apophis_v233s7.obj` is the JPL radar shape model of Apophis. Source:
[NASA PDS Small Bodies Node](https://sbnarchive.psi.edu/pds4/non_mission/gbo.ast-apophis.jpl.radar.shape_model/),
bundle `gbo.ast-apophis.jpl.radar.shape_model_v1.0`.

SHA-256 of the file here: `226c330bafda3a773533779228a01cf2a009e8d611f209329e872433fc00e266`.
It has not been compared with a fresh download, because the archive refused
automated retrieval.

`apophis.shape` holds the line `mesh apophis_v233s7.obj 0.170`. PHANTOM rescales
the mesh so that its longest side is twice that number, in kilometres: 0.340 km.
The full-size campaign of the 2026 honours project used a different mesh and size.

The shape data belongs to its original authors. The licence of this repository
does not cover it.
