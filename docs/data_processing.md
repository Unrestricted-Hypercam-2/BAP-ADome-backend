# Data processing: from node readings to the radiation pattern

This document follows one measurement through the software, step by step. Each step has what it does, the formula,
a worked number, a figure, and the file where the code lives. All figures come from one script, so they can be
drawn again: `python scripts/explain_processing.py`.

## The chain in one table

| Step | In | Out | Code |
|---|---|---|---|
| 1. Receive | Messages from the nodes | Two ADC readings per node | `scripts/mqtt_measure.py` |
| 2. Convert | ADC counts | Power in dBm, per antenna | `backend/detector.py` |
| 3. Combine | Two powers per node | One total power per node | `backend/detector.py` |
| 4. Calibrate | Total power per node | The same, with each node's own error removed | `backend/calibration.py` |
| 5. Locate | Node number | Its direction on the dome (theta, phi) | `backend/positions.py` |
| 6. Interpolate | 36 values at 36 directions | A value for every direction | `backend/interpolation/rbf.py` |
| 7. Read out | The pattern | Beam direction, beamwidth, cut, pictures | `backend/metrics.py`, `backend/plot.py` |

Before step 2 the raw readings are stored in the database (`backend/storage.py`). Everything after that can be
done again later from the stored readings, with a better calibration or another interpolation method.
`backend/pipeline.py` runs steps 2 to 6 in this order.

## The example

A simulated antenna with a 30 degree beam, pointing 25 degrees from the top of the dome in the direction phi = 60
degrees. The 36 node positions are those of the previous dome. Every node gets its own gain error (2 dB spread),
a smaller error per antenna (0.5 dB) and noise on every reading (0.3 dB), as a real node would have. Because the
antenna is simulated, the true pattern is known, and the result can be checked against it.

One node is followed through all steps: **the node at position 34**, which sits close to the beam, 19.1 degrees
from the top at phi = 74.4 degrees.

## Step 1. Receive: what the nodes send

Each node has two small antennas at right angles, one per polarisation, and behind each a power detector. The
detector turns the radio signal into a voltage, and the node's ADC turns that voltage into a whole number between
0 and 4095, the **count**. The node averages a number of samples (10 by default) and sends the two averages.

So one measurement, a **frame**, is 36 pairs of numbers. Nothing in it is a power yet.

*Example.* Node 34 sends 2097 for antenna 1 and 1905 for antenna 2.

![Step 1](figures/processing_1_counts.png)

The pattern is already visible in the raw counts: nodes 20, 21, 22 and 34, which are near the beam, read highest.

## Step 2. Convert: counts to power

The detector (an LTC5596) is built so that its output voltage rises in a straight line with the input power in dB.
Two numbers describe that line: the slope in volts per dB, and the voltage at 0 dBm.

```
voltage = counts / 4095 x 3.3 V
power   = (voltage - 2.0 V) / 0.029 V per dB        in dBm
```

*Example, antenna 1 of node 34.* 2097 / 4095 x 3.3 = 1.690 V. Then (1.690 - 2.0) / 0.029 = **-10.7 dBm**.
Antenna 2: 1905 counts gives 1.535 V and **-16.0 dBm**.

dBm is power on a logarithmic scale: 0 dBm is 1 milliwatt, every 10 dB less is ten times less power.

**Good to know.** The four constants (4095, 3.3 V, 2.0 V, 0.029 V per dB) are placeholders until subgroup 2
measures the real detector line. While they are placeholders, the *shape* of the pattern is right as long as the
real detector is also a straight line in dB, but the absolute level is not. The hub prints a warning, and the
plots label the power as "detector curve not yet measured".

## Step 3. Combine: the two antennas of a node

An antenna only picks up the part of the wave that is polarised its way. Rotate the antenna under test by 90
degrees and one antenna of the node sees almost nothing while the other sees everything. The sum of the two does
not change, so the sum is what describes the pattern.

Powers are added in milliwatts, not in dB:

```
total = 10 x log10( 10^(power1 / 10) + 10^(power2 / 10) )        in dBm
```

*Example.* -10.7 dBm is 0.085 mW and -16.0 dBm is 0.025 mW. Together 0.110 mW, which is **-9.6 dBm**.

![Step 2 and 3](figures/processing_2_power.png)

Left: every reading lies on the detector line, because the line is how counts become power. Right: the total
(green) is always a little above the stronger of the two antennas.

## Step 4. Calibrate: remove each node's own error

No two nodes are identical. One detector reads a little high, another a little low. That difference would show up
in the pattern as if the antenna under test radiated more towards one node.

The cure is one measurement of a **reference antenna whose pattern is known**. For every node:

```
offset = what the node measured - what it should have measured        in dB
```

From then on the offset is subtracted from every reading of that node. The offsets are stored with the session.

*Example.* In the reference measurement node 34 read 0.7 dB too high, so its offset is +0.7 dB. Its reading of the
antenna under test becomes -9.6 - 0.7 = **-10.3 dBm**. The true level at that node is -10.8 dBm.

![Step 4](figures/processing_3_calibration.png)

The bars are the offsets the software found; the dots are the gain errors the simulation gave the nodes. They
agree to 0.5 dB on average. They do not agree exactly, because the reference antenna is polarised differently from
the antenna under test, so the smaller per-antenna error is only partly removed. The supervisors confirmed that a
remaining imbalance of about 0.5 dB is by design.

**Good to know.** A node where the reference antenna is more than 20 dB weaker than at the strongest node gets no
offset: its reading there is too weak to trust, and a wrong offset would do more harm than none. The hub names
these nodes. Calibration is kept this simple on purpose; a full calibration procedure is outside this project.

## Step 5. Locate: where each value belongs

A node reports the number of the position it is plugged into, its **pogo ID**. A table gives the direction of
every position as two angles:

- **theta**: the angle from straight up. 0 is the top of the dome, 90 is the horizon.
- **phi**: the direction around, 0 to 360 degrees.

The table for the previous dome is `config/slots_old36.csv`. The software also checks the frame here: which
positions that should have a node did not answer, and which answers came from a position that should be empty.

*Example.* Position 34 is at theta = 19.1 degrees, phi = 74.4 degrees.

## Step 6. Interpolate: fill in between the nodes

There are now 36 values at 36 directions. The pattern is wanted in every direction. Interpolation fills the gaps.

The method is **radial basis functions (RBF)**. In plain words: find the smoothest surface over the dome that
passes through all 36 values. "Smoothest" means bending as little as possible, like a thin sheet of metal pushed
through 36 fixed points. The method does not need to know what kind of antenna is measured, which is why it was
chosen; `docs/guide.md` explains it and the four methods it was compared with.

Two details matter:

- It works on the values **in dB**, because a pattern is smoother in dB than in milliwatts.
- It treats the nodes as **points on a sphere** (x, y, z), not as a flat (theta, phi) map, so nothing odd happens
  at the top of the dome where all phi directions meet.

![Step 5 and 6](figures/processing_4_pattern.png)

Left: the 36 calibrated values at their positions. Middle: the interpolated pattern, with the nodes as white dots.
Right: the true pattern. The beam is in the right place and has the right size. Outside the outermost ring of
nodes, the middle picture differs from the right one: there the method has nothing to hold on to and guesses.

### The five methods we compared, and why RBF

RBF was not the only candidate. Five methods were given the same measurements and scored the same way.

| Method | The idea | What it assumes about the antenna | What the study found |
|---|---|---|---|
| Method of the previous dome | Draw triangles between the nodes on a flat (theta, phi) map and fit a cubic surface on each | Nothing radiates below the horizon | Needs up to six times more nodes than RBF; never reaches 1 dB on a very wide pattern |
| **RBF** | The smoothest surface through all values, on the sphere | Only that the pattern is smooth | Fewest nodes of the methods that assume nothing: about 10 to 53 |
| Spherical-harmonic fit | Add up the standard wave shapes of a sphere, fitted by least squares | The pattern is made of a limited number of such waves | Needs more nodes than RBF; the waves live on a whole sphere and we only measure a cap |
| Slepian fit | The same waves, recombined so they live on the measured cap | As above, on the cap | About 70 to 160 nodes where RBF needs 17 to 53 |
| Beam model plus RBF | Fit one beam (direction, width, level), then RBF on what is left | The antenna has one clean beam | Best when that is true, about 10 nodes for a horn; no gain otherwise |

![Five methods on the same values](figures/processing_6_methods.png)

In this one example the methods land within about 1 dB of each other, and "beam model plus RBF" wins clearly,
because the simulated antenna is exactly the single beam it assumes. One easy example cannot separate the methods;
the study over many antennas and node counts does (see the table further down).

**Why we use RBF.**

1. *It assumes the least.* The dome has to measure whatever antenna is put in it. A method that assumes a single
   beam gives the best numbers on a horn and the wrong picture on anything else.
2. *It needs the fewest nodes among the methods that assume nothing*, on every smooth antenna we tried.
3. *It passes through the measured values.* What a node measured is what the picture shows at that node.
4. *It is simple.* The fit is one library call (`scipy.interpolate.RBFInterpolator`), takes a few milliseconds per
   frame, and has no settings to tune. We tried smoothing and other settings; none needed fewer nodes.

**What RBF does not do.** It knows no physics. Outside the outermost ring of nodes it guesses, and when no node
sits on the peak it can over- or undershoot it by a few tenths of a dB. More nodes fix both; another method does
not.

## Step 7. Read out: what the pattern says

Two numbers summarise a beam, the same two the 2021 paper on the previous dome uses:

- **Beam direction**: the direction of the strongest point of the pattern.
- **Beamwidth**: the width of the beam at 3 dB below the peak, that is, at half the peak power.

Both are read from a **cut**: a slice through the pattern along a line that passes through the top of the dome and
through the peak.

![Step 7](figures/processing_5_cut.png)

*Example.* The software finds the peak at theta = 25, phi = 58 degrees; the truth is 25 and 60. The beamwidth on
the cut is 29 degrees; the truth is 30. The curve stops at the outermost node, about 64 degrees from the top,
because beyond it the curve would be a guess.

The dashed line is the same reconstruction without step 4. Over the main beam the error is:

| | Error in the main beam (RMS) | Beam direction off by |
|---|---|---|
| Without calibration | 1.5 dB | 3.0 degrees |
| With calibration | 0.9 dB | 0.8 degrees |

The "error in the main beam" is how this project scores a reconstruction: the difference between the
reconstructed and the true pattern in dB, at every direction where the true pattern is within 20 dB of its peak,
combined as a root-mean-square. Directions near the top of the dome count less, in proportion to the area they
cover on the sphere.

The hub draws three pictures of a result: the map seen from above, the cut, and a 3D view.
`python scripts/hub.py reprocess --session 1 --frame 1 --cut --3d` draws all three for a stored measurement.

## How well does it work in general?

One example proves little. The sampling study (`scripts/sweep_nodes.py`, results in `docs/Advisor.md`) repeats the
experiment above for seven kinds of antenna, ten numbers of nodes from 10 to 200, six beam directions and several
random draws of the node errors. Its main results:

Number of evenly spread nodes needed for an error of 1 dB in the main beam, with calibration:

| Antenna | Beamwidth | Our method (RBF) | Method of the previous dome |
|---|---|---|---|
| Dipole, short and half-wave | very wide | about 10 | not reached with 200 |
| Patch | 60 degrees | about 17 | about 108 |
| Horn | 30 degrees | about 30 | about 40 |
| Narrow horn | 20 degrees | about 53 | about 62 |
| Array or fan beam with sidelobes | 13 degrees | not reached with 200 | not reached with 200 |

- **The narrower the beam, the more nodes it needs.** A narrow beam changes faster from one direction to the next,
  so more of it falls between the nodes.
- **Calibration is necessary.** Without step 4 the error stays near 1.6 dB however many nodes there are: the node
  errors, not the interpolation, are then the limit.
- **The numbers are "about".** Each point of the study is the mean of 30 cases (six beam directions, five random
  draws). At 30 nodes the horn's error is 1.00 dB with a spread of 0.14 dB, so 30 nodes is on the edge, not safely
  inside. The shaded band in the figure shows this spread.
- **Antennas with sidelobes are not resolved** to 1 dB by any method. Their beam direction is still found.

- **Spread the nodes evenly, unless the beam is narrow and you know where it points.** Clustering 60 % of the
  nodes around a 20 degree beam halves the number needed, from about 53 to about 28. For beams of 30 degrees and
  wider it makes the result worse.
- **The node positions must be known to about 1 degree** for beams of 20 to 30 degrees. That is 9 mm on a dome
  of 53 cm radius. Wide beams tolerate 3 degrees or more.

The last two points come from `scripts/sweep_placement.py`; the figures and numbers are in `docs/Advisor.md`.

![The study for the 30 degree horn](figures/nodes_horn.png)

Left: the error in the main beam against the number of nodes, one line per method; the shaded band is the spread
of RBF, the dashed line is RBF without calibration. Right: how far off the beam direction is. The Dome Advisor
(`python scripts/advise_page.py`) turns these curves into an answer for a given antenna size and frequency.

## Limits to keep in mind

- **Simulated, not measured.** Every number here comes from simulated nodes. The simulation includes gain errors
  and noise, but not reflections, nodes mounted slightly off position, or a detector that stops being a straight
  line at very low power.
- **Half a sphere.** The dome sees the upper hemisphere, in the example out to 64 degrees from the top. Nothing
  can be said about directions where there are no nodes.
- **Relative, not absolute.** The result is the shape of the pattern. Gain in dBi needs the total radiated power
  over the whole sphere, which a hemisphere cannot give.
- **Smooth beams only.** A pattern with sidelobes changes faster between nodes than a few dozen nodes can follow.
  The beam direction is still found.
- **Detector constants are placeholders** until the measured curve is in (step 2).
