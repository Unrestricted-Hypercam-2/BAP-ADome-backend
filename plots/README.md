# Plots

The plots of the sampling study, drawn by `python -m sampling_study.make_plots`. The same plots as PDF are in `pdf/`.

| Plot | What it shows |
|---|---|
| `nodes_on_the_panels.png` | the slots of the panels and the ones that get a node, for 100 and 300 nodes |
| `beamwidth_and_sidelobe_definition.png` | how the beamwidth and the first sidelobes are read from a cut |
| `test_antenna_cuts.png` | cuts through the beams of the test antennas |
| `test_antenna_patterns.png` | the patterns of four test antennas seen from above |
| `beam_directions_and_cuts.png` | the nine beam directions, and the two cuts through a beam |
| `reconstruction_example.png` | a true pattern, its reconstruction from 200 nodes, and the difference |
| `true_vs_reconstructed_cut.png` | a true cut against its reconstructions for 200, 400 and 802 nodes |
| `errors_vs_number_of_nodes.png` | the errors against the number of nodes, per array |
| `node_spacing_rule.png` | the same errors against node spacing over beamwidth: all arrays on one curve |
| `effect_of_node_errors.png` | the errors without node errors, with the assumed ones, and with them doubled |
| `panels_vs_free_placement.png` | the slots of the panels against a free placement of as many nodes |
| `placement_schemes.png` | 100 nodes on the panels, and as a Fibonacci, spiral and igloo placement |
| `effect_of_panel_layout.png` | the ring without slots around the top panel, and the sidelobe error per beam direction |
| `coverage_60_vs_90_degrees.png` | nodes within 60 degrees of the top against nodes within 90 degrees |
| `uv_plane.png` | a steered beam on the uv plane (drawn by MATLAB) |
