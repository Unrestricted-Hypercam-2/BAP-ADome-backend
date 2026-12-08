# The analysis pipeline

How the files in this folder work together. The order is: directions, true patterns (MATLAB), simulation (Python),
reading the results, tables, figures and the advisor.

```
directions.py ──> data/points.mat ──> true_patterns.m ──────┐
                                      true_patterns_other.m ─┼─> data/true_patterns.mat
                                      near_field.m ──> data/near_field.mat
                                                             │
simulate.py  <───────────────────────────────────────────────┘
   │  one row per simulated measurement: data/cases_*.csv
   │  the reconstructed cuts of every case: data/cuts*/
   v
read_cuts.py ──> data/cuts*.csv
   v
error_bands.py ──> figures/table_bands.csv ──> spacing_rule.py ──> figures/table_rule_final.md
   │                        │
   │                        └──> advisor.py ──> advisor_page.py
   v
comparisons.py ──> figures/table_comparisons.csv
   v
thesis_figures.py ──> figures/thesis/*.pdf
```

## The files

| File | Needs | Gives |
|---|---|---|
| `directions.py` | the slot table `config/slots_dome_1107.csv` | `data/points.mat`, `data/layouts.npz`: the slots for every turn of the antenna, the free placements, 20 000 even directions, two cuts per beam |
| `true_patterns.m` | `points.mat` | `data/true_patterns.mat`: the square arrays 3x3 to 12x12 in those directions |
| `true_patterns_other.m` | `points.mat` | adds six more antennas and the reference antenna to `true_patterns.mat` |
| `near_field.m` | `points.mat` | `data/near_field.mat`: the same arrays at the dome's radius |
| `near_field_table.py` | both `.mat` files | `figures/table_near_field.md` |
| `simulate.py` | `points.mat`, `true_patterns.mat`, the backend | `data/cases_*.csv` and the kept cuts |
| `compare_methods.py` | the same | the same for other interpolation methods on the same readings |
| `read_cuts.py` | a folder of kept cuts | a `cuts*.csv`: beamwidth, first sidelobes, first null per case |
| `error_bands.py` | the case files and `cuts.csv` | `figures/table_bands.csv`, `figures/bands.png` |
| `spacing_rule.py` | `table_bands.csv` | `figures/table_rule_final.md` |
| `comparisons.py` | the case and cut files of every comparison | `figures/table_comparisons.csv` |
| `thesis_figures.py` | the two tables | `figures/thesis/*.pdf` |
| `advisor.py`, `advisor_page.py` | `table_bands.csv`, the slot table | the advisor and its page |
| `check_against_matlab.py`, `check_against_matlab.m` | a few cases | `figures/table_interpolation.md`: our interpolation against MATLAB's |
| `measures.py` | | RMSE, beamwidth and sidelobes of a pattern; used by `simulate.py` and `read_cuts.py` |
| `layouts.py` | | Fibonacci, spiral and igloo placements, and the largest hole of a set of nodes |
| `uv_figure.m` | | a figure of a beam on the uv plane |

`data/` holds the raw results (several GB) and is not in git.

## To run everything again

From the repo root, about 4.5 hours on 8 cores.

```
python -m analysis.directions
matlab -batch "run('analysis/true_patterns.m')"
matlab -batch "run('analysis/true_patterns_other.m')"

# the main run: 16 antennas, 12 numbers of nodes, 9 beams, 16 turns, 8 draws, nodes within 90 degrees
ALL="3 4 5 6 7 8 9 10 11 12 rect4x8 taylor8x8 taylor8x8_20 taylor8x8_30 horn patch"
python -m analysis.simulate --sizes $ALL --cuts analysis/data/cuts --turns even --out analysis/data/cases_w90_even.csv
python -m analysis.simulate --sizes $ALL --cuts analysis/data/cuts --turns odd  --out analysis/data/cases_w90_odd.csv

# without node errors, with single error terms, with nodes within 60 degrees, with every slot
python -m analysis.simulate --sizes $ALL --cuts analysis/data/cuts --turns even --errors none --out analysis/data/cases_w90_none.csv
python -m analysis.simulate --sizes 4 6 8 --cuts analysis/data/cuts --turns even --errors noise channel floor35 --nodes 100 200 400 802 --out analysis/data/cases_w90_errors.csv
python -m analysis.simulate --sizes $ALL --cuts analysis/data/cuts --turns even --within 60 --nodes 36 50 75 100 150 200 300 392 --out analysis/data/cases_w60.csv
python -m analysis.simulate --sizes 4 8 12 --cuts analysis/data/cuts --turns even --within 180 --nodes 200 500 802 1107 --out analysis/data/cases_all.csv

python -m analysis.read_cuts
python -m analysis.error_bands
python -m analysis.spacing_rule

# the comparisons: free placements, the previous dome, other methods, doubled errors, a detector floor
for s in fibonacci spiral igloo; do python -m analysis.simulate --turns even --schemes $s --sizes 6 8 10 --nodes 100 200 400 802 --cuts analysis/data/cuts_$s --out analysis/data/cases_final_$s.csv; done
for s in old newtop; do python -m analysis.simulate --turns even --schemes $s --sizes 3 4 5 6 --nodes 36 --cuts analysis/data/cuts_$s --out analysis/data/cases_final_$s.csv; done
python -m analysis.compare_methods
python -m analysis.compare_methods harmonics_power
python -m analysis.simulate --turns even --sizes 4 6 8 --errors double --nodes 100 200 400 802 --cuts analysis/data/cuts_double --out analysis/data/cases_final_double.csv
python -m analysis.simulate --turns even --sizes 8 taylor8x8_20 taylor8x8 taylor8x8_30 --errors floor35 --nodes 200 400 802 --cuts analysis/data/cuts_floor35 --out analysis/data/cases_final_floor35.csv
for s in fibonacci spiral igloo old newtop rbf cubic harmonics harmonics_high harmonics_power double floor35; do python -m analysis.read_cuts analysis/data/cuts_$s analysis/data/cuts_$s.csv; done
python -m analysis.comparisons

matlab -batch "run('analysis/near_field.m')"
python -m analysis.near_field_table
python -m analysis.thesis_figures
python -m analysis.advisor_page          # the advisor, on http://localhost:8050
```
