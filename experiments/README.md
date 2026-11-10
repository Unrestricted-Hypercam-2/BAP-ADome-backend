# experiments

Scripts that answer questions, not operate the dome. Run from the repo root; they use synthetic patterns unless stated.

| File | Answers |
|---|---|
| `compare_methods.py` | One measurement, every method: patterns, error maps, a cut, a table |
| `sweep_methods.py` | Averaged error per method over many beam directions and noise seeds, with a paired comparison |
| `sweep_curves.py` | Error against noise, missing nodes, beam elevation or beam width |
| `sweep_layouts.py` | Error against node count for uniform and beam-centred layouts |
| `tune_methods.py` | Each method's knobs searched on held-out directions, so the comparison is fair |
| `import_mat.py` | Loads the old-dome `.mat` frames into the database |
| `expected_levels.py` | Writes the expected level per slot for a reference antenna, for `hub.py calibrate --expected` |
| `demo_fake.py`, `plot_slots.py` | One synthetic frame plotted; the slot positions in 3D |

Every script prints a table or saves a figure; none of them touches the measurement database except `import_mat.py`.
