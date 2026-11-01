# Why one interpolation method beats another

How the four reconstruction methods in `backend/reconstruct.py` are compared, what each number means, and what
each method does wrong. All scripts run on fake data from `backend/fake.py` on the old 36 slots unless told otherwise.

## Scripts

| Script | Question it answers |
|---|---|
| `scripts/compare_methods.py` | One measurement, every method: patterns, error maps, a cut through the peak, one table |
| `scripts/sweep_methods.py` | Averages over 33 beam directions and several noise seeds, per beam shape, with and without the horizon ring; paired row against the best method |
| `scripts/sweep_curves.py` | Error against one condition that varies: noise, missing nodes, beam elevation, beam width. Where the curves cross is the argument |
| `scripts/tune_methods.py` | Picks each method's own knobs on held-out directions so no method is handicapped |

## Metrics (`backend/evaluate.py`)

- **RMS dB <=60 / <=90**: area-weighted RMS of estimate minus truth in dB, clipped at -40 dB, over the part of the dome
  with slots (theta <= 60) or the whole dome. The headline number.
- **RMS lin**: same in linear power with the peak at 1. Weighs the main lobe, ignores the nulls.
- **peak off deg, |peak dB|**: how far and how much the reconstructed maximum misses the true one.
- **HPBW err deg**: half-power beamwidth, estimate minus truth. Catches a method that smears or sharpens the beam
  while keeping the RMS low. Measured as the solid angle within 3 dB of the peak, turned into an equivalent cone.
- **sidelobe dB**: highest level outside the true main lobe, estimate minus truth. Positive means invented sidelobes
  or ringing. The main lobe ends at the first grid cell 20 dB below the true peak.
- **LOO dB**: leave-one-out. Each node is predicted from the other 35 and compared with what it measured, both
  clipped at -40 dB like the RMS dB metrics. Needs no
  true pattern, so it is the one number that can be computed on real measurements. It favours smooth methods
  slightly where nodes are far apart, so report it next to the truth-based numbers, never instead of them.
- **paired row** (sweep_methods): same truth and same noise for every method in each case, so the difference
  per case is meaningful. Mean and spread of (method minus best method), and the share of cases the method wins.
  A difference smaller than its spread means the two methods are equal at that noise level.

## What each method does wrong

- **Old cubic** (MATLAB port, `griddata` after rotating the pole away): outside the triangulated hull it falls back to
  nearest neighbour, so the horizon is flat steps. LOO shows this as 2 to 3 dB misses at the hull nodes.
- **Stripy cubic** (C1 cubic on a spherical triangulation): Renka's gradient estimate swings by hundreds of dB on the
  sliver triangles between the dense horizon ring and the few slots, which is why the gradient is capped.
  Needs the horizon ring, otherwise it extrapolates wildly past the last slot ring.
- **RBF** (thin-plate spline on the unit sphere): exact through the samples, so noise goes straight into the pattern.
  Extrapolates smoothly, so it is the one method that works without the horizon ring.
- **SH fit** (regularised spherical harmonics, degree 6): the smoothest and the slowest (about 70 ms per frame
  against 2 to 6 ms for the others). Rings near the horizon without the pad, and widens sharp beams because
  degree 6 cannot represent them.

## Fair tuning

`tune_methods.py` searches each method's knobs on beam directions offset 22 degrees in azimuth from the ones the
sweeps evaluate on, with the score averaged over the five test shapes. Run it once, copy the winners into the
defaults in `reconstruct.py`, then run the sweeps. Do not tune on the evaluation directions.
