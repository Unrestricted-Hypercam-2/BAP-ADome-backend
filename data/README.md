# data

Real data that was not generated. Each subfolder has its own README with the format and the origin.

- `old_dome/`: two frames from the previous dome, a WR28 waveguide and a BBox array.
- `subgroup1/`: the CAD export of the new dome's slots.

Load with `python scripts/import_mat.py data/old_dome/*.mat`, then `python scripts/hub.py sessions`.
