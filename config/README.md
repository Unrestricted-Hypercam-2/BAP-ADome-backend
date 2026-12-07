# config

Which pogo id sits at which angle, which slots hold a node, and the true patterns of the test antennas.

- `slots_old36.csv`: the 36 positions of the previous dome, `pogo_id, theta_deg, phi_deg`. The default everywhere.
- `slots_dome.csv`: the 747 slots of the new dome, from subgroup 1's CAD export (`scripts/import_slots.py`), with the panel
  and the point each slot is. Temporary; phi = 0 is provisional. Use it with `--positions config/slots_dome.csv`.
- `slots_dome_1107.csv`: the 1107 slots of the final layout of 7 December 2026 (61 slots on a hexagonal panel), same columns
  and frame as `slots_dome.csv`.
- `active_dome60.csv`: 60 of those slots, evenly spread down to 75 degrees, written by `scripts/show_slots.py --nodes 60`.
- `active_example.csv`: an example active set, one `pogo_id` per line.
- `dome_reference_patterns.mat`: the patterns of the sixteen test antennas at 28 GHz, computed by MATLAB with
  `scripts/reference_patterns.m` and read by `reference_patterns()` in `backend/synthetic.py`. In dB on a 2 degree
  grid of azimuth and elevation; an array has one pattern per beam direction of the study.
- `mosquitto.conf`: settings of the MQTT broker, see `docs/network_setup.md`.

Angles: `theta_deg` from the top of the dome (0 = zenith, 90 = horizon), `phi_deg` azimuth, 0 to 360.
