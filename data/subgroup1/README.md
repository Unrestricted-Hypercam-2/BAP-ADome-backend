# subgroup1

`dome_points_spherical_def.csv`: subgroup 1's CAD export of the new dome, received 23 November 2026, marked temporary.
Every place on the panels where a node can be mounted: 747 points on 21 panels (15 hexagons with 37, 6 pentagons with 32).

Columns: `occurrence` (the panel), `point` (the place on it), `dx_mm`, `dy_mm`, `dz_mm` (position from the centre of
the dome), `r_mm`, `theta_deg`, `phi_deg`.

The `theta_deg` and `phi_deg` in this file are measured from the CAD's z axis. The top of the dome is the CAD's +y
axis, so they are not our dome angles. `python scripts/import_slots.py data/subgroup1/dome_points_spherical_def.csv`
converts the positions and writes `config/slots_dome.csv`.
