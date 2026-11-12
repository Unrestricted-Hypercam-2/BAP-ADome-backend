# What we chose, and why

Every choice in the data processing, in the order a measurement meets them. Each has the choice, the reason, the
evidence, and what would make us change it. The step-by-step description is in `data_processing.md`; the numbers
are in `Advisor.md`.

## 1. Store the raw readings before anything else

**Choice.** The hub writes the nodes' ADC counts to the database as they arrive, with the node positions and the
calibration valid at that moment. All processing reads from there.

**Why.** Every later step depends on something that will still change: the detector curve, the calibration, the
interpolation method, the plots. With the raw counts stored, an old measurement can be processed again with the
new version.

**Would change if.** Nothing we can think of. Keeping the original measurements is also one of our requirements.

## 2. Work in dB from the detector onwards

**Choice.** Counts become dBm with the detector's straight line, and everything after that, averaging and
interpolation included, is done in dB.

**Why.** The detector is linear in dB, so its noise is roughly the same number of dB at every level. A pattern is
also smoother in dB than in milliwatts: a beam that falls 30 dB is a gentle slope in dB and a cliff in milliwatts.
We tried interpolating in milliwatts and in field amplitude. Milliwatts was worse on every beam; amplitude was
better only on antennas with sidelobes, which the dome does not resolve anyway (`Advisor.md`, variants table).

**Would change if.** The detector turned out not to be linear in dB over the range we use.

## 3. Add the two polarisations of a node

**Choice.** One value per node: the powers of its two antennas added in milliwatts.

**Why.** Each antenna sees only the part of the wave polarised its way; the sum does not depend on how the antenna
under test is turned. Interpolating each polarisation separately is not possible with our hardware, because the
nodes do not share an orientation: "antenna 1" of one node and of its neighbour point in different directions.

**Would change if.** The nodes reported their orientation. Then the two polarisations could be reconstructed
separately, which is a different, larger project.

## 4. Keep calibration to one number per node

**Choice.** One measurement of a reference antenna with a known pattern gives one correction per node. Nodes where
the reference is more than 20 dB below its strongest reading get none.

**Why.** The supervisors asked for exactly this: one relative gain per node, measured in place. In simulation it is
worth about 1 dB: without it the error in the main beam stays near 1.6 dB however many nodes there are, with it
0.3 to 0.6 dB. The 20 dB rule is there because a reading that weak says more about the detector's floor than about
the node, and a wrong correction is worse than none.

**Would change if.** A later project takes calibration further. The previous dome's software computed a correction
table and never applied it, so applying one at all is already a step.

## 5. Interpolate with RBF

**Choice.** A thin-plate-spline radial basis function fit, on the nodes as points on the sphere, on the values in
dB, with no smoothing. ("Thin plate" is the building block of the fit; it gives the surface that bends least.)

**Why.** Of the five methods we compared it is the one that assumes least and still needs the fewest nodes on
every smooth antenna. The comparison and the reasoning are in `data_processing.md` under step 6. In short: the
previous dome's method needs up to six times more nodes; the methods built on spherical waves need two to
ten times more, because we measure a cap and not a sphere; the method that fits a beam model first is better only
when the antenna really is one clean beam.

**Would change if.** The dome were only ever used for single-beam antennas. Then "beam model plus RBF" needs fewer
nodes, about 10 against 30 for a 30 degree beam, and would be the better default.

## 6. Judge a reconstruction by the error in the main beam, with 1 dB as the target

**Choice.** The score is the RMS difference in dB between the reconstructed and the true pattern, over the
directions where the true pattern is within 20 dB of its peak. The target is 1 dB.

**Why the main beam.** Over the whole dome the score is dominated by the deep parts of the pattern, where a miss
of 10 dB means nothing to the user. The main beam is what the antenna is for.

**Why 1 dB.** It is of the same size as what the hardware leaves after calibration (about 0.5 dB per node), so
asking the interpolation for much better is pointless. It also happens to separate the cases cleanly: calibrated
and enough nodes ends below it, uncalibrated never does.

**What we are less sure of.** Both numbers, 20 dB and 1 dB, are ours. The 2021 paper on the previous dome grades on
beamwidth and beam direction in degrees instead. We compute those as well, and the advisor reports them, so the
result can be restated either way. We have asked the supervisors which they want.

## 7. Test on simulated antennas

**Choice.** All numbers come from simulated antennas with a known pattern, measured by simulated nodes with gain
errors and noise.

**Why.** Only a simulated antenna has a known true pattern to compare with, and the supervisors want the method to
hold for different kinds of antenna, not for the one that happens to be on the bench. Seven kinds are used, from a
dipole to an array with sidelobes.

**What this cannot show.** Reflections, a detector that is not a straight line at low power, nodes that drift.
Those need hardware. The two frames we have from the previous dome reconstruct sensibly, but there is no true
pattern to score them against.

## 8. Say "about" with every number of nodes

**Choice.** The number of nodes for an antenna is where the mean error curve crosses 1 dB, interpolated between
the tested node counts, and is quoted as "about".

**Why.** We first reported the first tested count below 1 dB. When the study was repeated with more random draws
the curves moved by 0.03 dB at most, yet two entries of the table jumped, from 10 to 15 and from 30 to 40, because
their curves sit right on 1 dB. The crossing gives the same answer for both runs. The charts show the spread as a
band, and it is not small near the target: 1.00 dB with a spread of 0.14 dB for the 30 degree horn at 30 nodes.

## 9. Spread the nodes evenly by default

**Choice.** The guideline assumes nodes spread evenly over the dome. Clustering them around the beam is an option
for narrow beams only.

**Why.** For beams of 30 degrees and wider, clustering makes the main beam worse, not better, and the rest of the
dome much worse. For a 20 degree beam it halves the nodes needed, from about 53 to about 28, but only if the beam
direction is known before measuring (`Advisor.md`, "Where to put the nodes").

**Would change if.** The dome were used mostly for narrow, fixed beams. Then a two-step procedure, find the beam
with an even layout and then move nodes towards it, is worth building into the hub.

## 10. Ask for node positions known to about 1 degree

**Choice.** We state a requirement on the position table: about one twentieth of the beamwidth, so about 1 degree,
or 9 mm on a dome of 53 cm radius.

**Why.** A reading placed at the wrong position bends the reconstructed beam. For a 30 degree beam with 40 nodes,
a 2 degree error uses the whole 1 dB budget, and more nodes do not help (`Advisor.md`, "How accurately must the
node positions be known"). The 2021 paper lists position error among its error sources; this puts a number on it.

**Would change if.** The real panels report their positions more accurately than this, in which case it is simply
met, or less, in which case the dome's accuracy on narrow beams is limited by mechanics and not by our software.

## 11. Three pictures of a result

**Choice.** A map of the dome seen from above, a cut through the peak drawn as a polar line plot, and a 3D view.

**Why.** Each answers a different question. The map shows the whole pattern with nothing hidden and shows where
the nodes are, so measured and interpolated values can be told apart. The cut is the form antenna engineers know
from datasheets, and beamwidth is read from it. The 3D view is the quickest way to see that there is a beam and
which way it leans. Every picture states the frequency, that the power is both polarisations added, and the unit.
The cut and the 3D view stop at the outermost node, because beyond it the curve would be a guess.

## 12. A small advisor page

**Choice.** One page with three inputs: antenna size, frequency, acceptable error. It answers with a number of
nodes, three lines of context and one chart. The distance to the nodes and the interpolation method are under
"More options".

**Why.** The question an antenna engineer brings is "how many nodes do I need for this antenna?". Everything that
is not part of that answer was removed, the logo included. The two folded inputs have sensible defaults and are
rarely changed.

## What the literature says about these choices

We searched the literature ourselves and then had every reference checked again against its publisher or arXiv
record (12 November 2026). All 34 references in our three reviews exist. One had a wrong title and a few statements
went further than the abstracts support; those are corrected in the reviews. For most papers we read the abstract,
not the full text, so what follows is as strong as an abstract allows.

- **The method (choice 5).** Splines on the sphere go back to Wahba (1981). The closest study to ours is from
  acoustics: Ackermann et al. (2021) interpolate magnitude-only directivity from 32 fixed points on a sphere and
  find the thin-plate spline has the smallest error on average, ahead of spherical harmonics and triangular
  interpolation. That is the ranking we find. Their simplest spline did best; we tested that idea and for our
  patterns it does not hold: a linear kernel needs 46 nodes where the thin plate needs 30 for a 30 degree beam, and
  94 against 54 for a 20 degree beam. A cubic kernel is about equal. So the thin plate stays.
- **The layout (choice 9).** We found no study that compares a fixed even layout with a fixed clustered one for
  power-only samples on a hemisphere. The large savings in the literature, up to 77 % fewer points (Sukpreecha et
  al., 2026), come from measuring one point at a time with a movable probe and deciding the next point from the
  last, which a fixed dome cannot do. A 2026 preprint on power-only sampling (Chen et al.) reports that even and
  optimised layouts perform almost the same when a regular layout is possible. Our own experiment fills the gap for
  our case and agrees: spread evenly, unless the beam is narrow and its direction is known.
- **The position accuracy (choice 10).** The rules in the literature are for measurements with phase, where a
  position error acts through the phase and is stated in fractions of a wavelength. We found no rule for
  power-only sampling. The 2023 calibration paper on the previous dome (Coesoij et al.) names node position
  deviations as a systematic error, without a tolerance. Our 1 degree comes from our simulation. A simple check
  supports its size: a beam of width W falls about 12 / W dB per degree at its half-power point, so 0.4 dB per
  degree for a 30 degree beam. In the simulation the first degree adds about 0.4 dB for that beam (80 nodes, counted as
  an independent error on top of the 0.37 dB without position error).
- **What we could not check.** The TU Delft repository refuses automated access, so the full texts of the two dome
  papers and the earlier theses were not read by us. Three statements in the reviews rest on abstracts or
  summaries and are marked there as needing the full text before they go into the thesis.

The reviews are `literature_interpolation.md`, `literature_sampling.md` and `literature_improvements.md`.
