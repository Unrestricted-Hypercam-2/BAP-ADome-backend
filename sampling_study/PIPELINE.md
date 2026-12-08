# The pipeline of the sampling study

How the files in this folder work together. The order is: directions, true patterns (MATLAB), simulation (Python),
reading the results, tables, figures and the advisor.

```
evaluation_directions.py ──> data/points.mat
        │
        ├──> antenna_patterns_arrays.m ─────────────┐
        ├──> antenna_patterns_horn_patch_taper.m ───┴──> data/true_patterns.mat
        └──> pattern_at_dome_radius.m ──> data/near_field.mat ──> near_vs_far_field_table.py

simulate_measurements.py          (reads points.mat and true_patterns.mat, uses backend/)
        │   one row per simulated measurement: data/cases_*.csv
        │   the reconstructed cuts of every case: data/cuts*/
        v
beamwidth_and_sidelobes_per_case.py ──> data/cuts*.csv
        v
errors_vs_number_of_nodes.py ──> config/advisor_table.csv
        │                                   ├──> node_spacing_rule.py ──> results/node_spacing_rule.md
        │                                   └──> advisor.py ──> advisor_page.py
        v
summary_of_comparisons.py ──> results/summary_of_comparisons.csv
        v
make_plots.py ──> plots/
```

## The files

| File | Needs | Gives |
|---|---|---|
| `evaluation_directions.py` | the slot table `config/slots_dome_1107.csv` | `data/points.mat`, `data/layouts.npz`: the slots for every turn of the antenna, the free placements, 20 000 even directions, two cuts per beam |
| `antenna_patterns_arrays.m` | `points.mat` | `data/true_patterns.mat`: the square arrays 3x3 to 12x12 in those directions |
| `antenna_patterns_horn_patch_taper.m` | `points.mat` | adds six more antennas and the reference antenna to `true_patterns.mat` |
| `pattern_at_dome_radius.m` | `points.mat` | `data/near_field.mat`: the same arrays at the dome's radius |
| `near_vs_far_field_table.py` | both `.mat` files | `results/near_vs_far_field.md` |
| `simulate_measurements.py` | `points.mat`, `true_patterns.mat`, the backend | `data/cases_*.csv` and the kept cuts |
| `compare_interpolation_methods.py` | the same | the same for other interpolation methods on the same readings |
| `beamwidth_and_sidelobes_per_case.py` | a folder of kept cuts | a `cuts*.csv`: beamwidth, first sidelobes, first null per case |
| `errors_vs_number_of_nodes.py` | the case files and `cuts.csv` | `config/advisor_table.csv`: the errors per antenna and number of nodes, which the advisor reads |
| `node_spacing_rule.py` | `config/advisor_table.csv` | `results/node_spacing_rule.md` |
| `summary_of_comparisons.py` | the case and cut files of every comparison | `results/summary_of_comparisons.csv` |
| `make_plots.py` | the two tables | `plots/*.png`, and `plots/pdf/*.pdf` for the report |
| `advisor.py`, `advisor_page.py` | `config/advisor_table.csv`, the slot table | the advisor and its page |
| `check_interpolation_against_matlab.py`, `check_interpolation_against_matlab.m` | a few cases | `results/interpolation_against_matlab.md`: our interpolation against MATLAB's |
| `pattern_measures.py` | | RMSE, beamwidth and sidelobes of a pattern; used by `simulate_measurements.py` and `beamwidth_and_sidelobes_per_case.py` |
| `node_placements.py` | | Fibonacci, spiral and igloo placements, and the largest hole of a set of nodes |
| `uv_plane_figure.m` | | a figure of a beam on the uv plane |

`data/` (the raw results, several GB), `results/` and `plots/` are written when the study is run and are not kept in git. The one table that is kept is `config/advisor_table.csv`, because the advisor needs it.

## To run everything again

From the repo root, about 4.5 hours on 8 cores. The three `.m` files need MATLAB with the Phased Array System Toolbox,
the Antenna Toolbox and the Signal Processing Toolbox. The output folders are not in git, so make them first:

```
mkdir -p sampling_study/data sampling_study/results plots
```

```
python -m sampling_study.evaluation_directions
matlab -batch "run('sampling_study/antenna_patterns_arrays.m')"
matlab -batch "run('sampling_study/antenna_patterns_horn_patch_taper.m')"

# the main run: 16 antennas, 12 numbers of nodes, 9 beams, 16 turns, 8 draws, nodes within 90 degrees
ALL="3 4 5 6 7 8 9 10 11 12 rect4x8 taylor8x8 taylor8x8_20 taylor8x8_30 horn patch"
python -m sampling_study.simulate_measurements --sizes $ALL --cuts sampling_study/data/cuts --turns even --out sampling_study/data/cases_w90_even.csv
python -m sampling_study.simulate_measurements --sizes $ALL --cuts sampling_study/data/cuts --turns odd  --out sampling_study/data/cases_w90_odd.csv

# without node errors, with single error terms, with nodes within 60 degrees, with every slot
python -m sampling_study.simulate_measurements --sizes $ALL --cuts sampling_study/data/cuts --turns even --errors none --out sampling_study/data/cases_w90_none.csv
python -m sampling_study.simulate_measurements --sizes 4 6 8 --cuts sampling_study/data/cuts --turns even --errors noise channel floor35 --nodes 100 200 400 802 --out sampling_study/data/cases_w90_errors.csv
python -m sampling_study.simulate_measurements --sizes $ALL --cuts sampling_study/data/cuts --turns even --within 60 --nodes 36 50 75 100 150 200 300 392 --out sampling_study/data/cases_w60.csv
python -m sampling_study.simulate_measurements --sizes 4 8 12 --cuts sampling_study/data/cuts --turns even --within 180 --nodes 200 500 802 1107 --out sampling_study/data/cases_all.csv

python -m sampling_study.beamwidth_and_sidelobes_per_case
python -m sampling_study.errors_vs_number_of_nodes
python -m sampling_study.node_spacing_rule

# the comparisons: free placements, the previous dome, other methods, doubled errors, a detector floor
for s in fibonacci spiral igloo; do python -m sampling_study.simulate_measurements --turns even --schemes $s --sizes 6 8 10 --nodes 100 200 400 802 --cuts sampling_study/data/cuts_$s --out sampling_study/data/cases_final_$s.csv; done
for s in old newtop; do python -m sampling_study.simulate_measurements --turns even --schemes $s --sizes 3 4 5 6 --nodes 36 --cuts sampling_study/data/cuts_$s --out sampling_study/data/cases_final_$s.csv; done
python -m sampling_study.compare_interpolation_methods
python -m sampling_study.compare_interpolation_methods harmonics_power
python -m sampling_study.simulate_measurements --turns even --sizes 4 6 8 --errors double --nodes 100 200 400 802 --cuts sampling_study/data/cuts_double --out sampling_study/data/cases_final_double.csv
python -m sampling_study.simulate_measurements --turns even --sizes 8 taylor8x8_20 taylor8x8 taylor8x8_30 --errors floor35 --nodes 200 400 802 --cuts sampling_study/data/cuts_floor35 --out sampling_study/data/cases_final_floor35.csv
for s in fibonacci spiral igloo old newtop rbf cubic harmonics harmonics_high harmonics_power double floor35; do python -m sampling_study.beamwidth_and_sidelobes_per_case sampling_study/data/cuts_$s sampling_study/data/cuts_$s.csv; done
python -m sampling_study.summary_of_comparisons

matlab -batch "run('sampling_study/pattern_at_dome_radius.m')"
python -m sampling_study.near_vs_far_field_table
python -m sampling_study.make_plots

# the check of our interpolation against MATLAB's griddata (v4), and the uv-plane figure
python -m sampling_study.check_interpolation_against_matlab export
matlab -batch "run('sampling_study/check_interpolation_against_matlab.m')"
python -m sampling_study.check_interpolation_against_matlab
matlab -batch "run('sampling_study/uv_plane_figure.m')"
python -m sampling_study.advisor_page          # the advisor, on http://localhost:8050
```
