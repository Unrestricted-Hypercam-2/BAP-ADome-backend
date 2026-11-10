# slot_tables

Which pogo id sits at which angle, and which slots hold a node.

- `slots_old36.csv`: the 36 positions of the previous dome, `pogo_id, theta_deg, phi_deg`. The default everywhere.
- `slots_test200.csv`: a synthetic 200-slot grid for the node-count sweeps.
- `active_example.csv`: an example active set, one `pogo_id` per line.

The real slot table from subgroup 1 goes here in the same format when it exists.

Angles: `theta_deg` from the top of the dome (0 = zenith, 90 = horizon), `phi_deg` azimuth, 0 to 360.
