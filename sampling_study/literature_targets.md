# What others use as "accurate"

Looked up on 6 Dec 2026, for the three targets of the analysis (beamwidth 10 %, peak level 0.5 dB, sidelobe level
1.5 dB). For each source: what it says, where, and whether the passage itself was read.

## What was found

| Source | What it says | Read? |
|---|---|---|
| Musters, MSc thesis TU Delft 2019 (the first dome), section 3.2 | A plain error over the pattern "does not give an useful figure of merit ... as the number by itself is not related to any design parameter of the antenna". The reconstruction is graded on: main beam power (dB), main beam angle, half-power beamwidth, first sidelobe power (dB) and angle, first-null beamwidth. No tolerance is given: the number of sensors is read off where the errors stop falling ("a clear convergence point"), 15 to 20 over 180° for a 5x5 array. | yes |
| same, section 3.2 | The sample points are tried at several offsets, "because the detector array could incidentally align on a less convenient position to reconstruct the pattern". | yes |
| same, chapter 4 (link budget) | "For this project, a measurable sidelobe level of 30 dB is set." | yes |
| Musters et al., "The Antenna Dome", ARFTG 2021 (the paper of the first dome) | The number of sampling points is found by a MATLAB simulation in which a pattern is sampled with a varying number of points and graded on the antenna parameters (half-power beamwidth, main beam and sidelobe pointing angle). No tolerance is given. | yes |
| 3GPP TR 38.903 v16.5.0 (ETSI TR 138 903), Annex B, tables B.3.1-2 and B.3.2-2 | In the test of a 5G handset's peak radiated power around 28 GHz, the "systematic error related to beam peak search", which "depends on the number of measurement grid points", is budgeted at **0.5 dB**. | yes |
| same, table B.3-1 | The whole uncertainty of that peak power measurement (95 %) is 4.89 dB for 23.45 to 32.125 GHz. | yes |
| same, B.2.1.24 | For the total radiated power, a grid of constant density ("the charged particle or the golden spiral implementation") needs no correction for the grid; a grid of constant step does. | yes |
| NISTIR 3991, "A certification plan for a planar near-field range used for high-performance phased-array testing" (NIST), section 3 and tables 1 and 2 | Required of a top-level range: gain to **0.2 dB**, and sidelobes at -55 dB to **5 dB**. The error budgets come to 0.18 dB and 4.4 dB. | yes |
| IEEE Std 149-2021, Recommended Practice for Antenna Measurements | Has a chapter on evaluating uncertainty. | no: not freely available; only its table of contents was seen |

## What it means for our three targets

- **Peak level, 0.5 dB.** Now has a reference: 3GPP budgets 0.5 dB for the error a finite grid makes in the beam
  peak, which is the same error ours is. It lies between the best laboratory range (0.2 dB for gain, NIST) and the
  whole uncertainty of an industrial test at 28 GHz (4.9 dB).
- **Sidelobe level, 1.5 dB.** No source gives a tolerance for sidelobes at -13 dB. NIST allows 5 dB at -55 dB, so
  the allowed error grows as the sidelobe gets lower. That agrees with our result that the tapered array (-25 dB) is
  harder than the evenly fed ones. 1.5 dB stays our own choice.
- **Beamwidth, 10 %.** No source gives a tolerance. It stays our own choice.
- **Not judging sidelobes more than 30 dB below the peak.** Agrees with the first dome, which was designed to measure
  sidelobes down to 30 dB.
- **Judging by antenna measures and not by one error over the pattern.** This is what the first dome's thesis and
  paper do, with the reason quoted above.
- **Trying several turns of the antenna.** The first dome's thesis did the same with offsets of the sensors, for the
  same reason.

## Still open

- No published tolerance for the beamwidth or for a -13 dB sidelobe was found. The honest statement is that the
  first dome used no fixed tolerance at all, only the point where the errors stop falling.
- IEEE Std 149-2021 was not read.
