# config

Which pogo id sits at which angle, which slots hold a node, and the true patterns of the test antennas.

- `slots_old36.csv`: the 36 positions of the previous dome, `pogo_id, theta_deg, phi_deg`. The default everywhere.
- `slots_test200.csv`: a synthetic 200-slot grid for the node-count sweeps.
- `active_example.csv`: an example active set, one `pogo_id` per line.
- `dome_reference_patterns.mat`: the patterns of the sixteen test antennas at 28 GHz, computed by MATLAB with
  `scripts/reference_patterns.m` and read by `reference_patterns()` in `backend/synthetic.py`. In dB on a 2 degree
  grid of azimuth and elevation; an array has one pattern per beam direction of the study.
- `mosquitto.conf`: settings of the MQTT broker, see `docs/network_setup.md`.

The real slot table from subgroup 1 goes here in the same format when it exists.

Angles: `theta_deg` from the top of the dome (0 = zenith, 90 = horizon), `phi_deg` azimuth, 0 to 360.
