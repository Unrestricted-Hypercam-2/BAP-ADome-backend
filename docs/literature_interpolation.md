# Literature review: interpolation methods for a sparse scalar dome

Companion to `literature_sampling.md`. Question: which interpolation methods are most relevant to reconstructing a
pattern from a few dozen fixed, amplitude-only nodes on a hemisphere; what is new; what else is worth trying; and
whether an own method is called for. Searched 10 November 2026. Only sources whose authors and venues could be
confirmed are cited; leads that could not be confirmed are listed separately.

## 1. Most relevant to this project, ranked

**1. Splines and radial basis functions on the sphere.** Our default method, the thin-plate-spline RBF, sits in a
mature line of work: spline interpolation and smoothing on the sphere (Wahba, 1981), thin-plate splines carried from
the plane to the sphere with a closed solution over the whole sphere and a local one over a region (Keller &
Borkowski, 2019), the general theory of spherical basis functions (Hubbert, Le Gia & Morton, 2015), and error
estimates for scattered-data interpolation on spheres with locally supported kernels (Narcowich & Ward, 2002). The
last one matters most for the guideline: error estimates of this kind are normally stated in terms of the largest
gap between sample points, which is "how far apart may the nodes be". We read only the abstract, which confirms the
error estimates but does not name that quantity, so this reading needs the full text before it goes into the thesis.

The closest study to ours comes from acoustics. Ackermann, Brinkmann, Zotter, Kob and Weinzierl (2021) take
magnitude-only directivity measured at 32 fixed points on a sphere and compare a thin-plate spline of Wahba's kind,
spherical harmonics and triangular interpolation against dense reference data. They report that "the smallest
global error on average occurs for thin plate pseudo-spline interpolation", and that the spherical-harmonic result
depends strongly on the sampling scheme and the order. That is the same ranking we find. Two differences: their
data are sound, not antennas, and their lowest spline order did best, where in our study the thin plate beats the
simpler linear kernel (see `Advisor.md`).

**2. Spherical harmonics with sparse recovery.** Expanding the far field in spherical harmonics and recovering few
coefficients from few samples (Fuchs, Le Coq, Rondineau & Migliore, 2017). The reference method in antenna
measurement, and the reason our harmonic fit is in the comparison. It assumes complex field samples; with amplitude
only and 36 points it lost in every sweep, which is consistent with the literature rather than a surprise.

**3. Band-limited functions on a restricted region: Slepian functions.** When the measurement covers only part of the
sphere, the natural basis is not the full set of spherical harmonics but the Slepian functions, the band-limited
functions most concentrated in the measured region. Valdez, Yuffa and Wakin (2022) build compressive sensing on
Slepian functions defined on a measurement sub-domain, with guarantees strongest when the signal is concentrated
there, and report accuracy at least as good as classical methods with fewer measurements. For a hemisphere this is
the principled replacement for the harmonic fit: the same idea, a basis adapted to the region we actually see.

**4. Model-based parameter estimation.** Fitting a low-order parametric model to few samples and reading the pattern
off the model (Werner & Allard, 2000, with a rational fitting model extended to spatial dependence, and later work
of the same authors with spherical-harmonic fitting functions). The ancestor of the "fit a beam, interpolate the
rest" idea.

**5. Gaussian processes for choosing where to sample.** Gaussian-process regression gives a prediction and an
uncertainty, and recent work uses the uncertainty to decide where to measure next in spherical near-field
measurements (Sukpreecha et al., 2026, who report up to 77 % fewer points than uniform sampling at over 99 %
pattern correlation), or to find the main features of a far-field pattern quickly (Lindemans et al., 2026). Both
measure one point at a time with a movable probe. Relevant to a dome with many candidate
slots, where it would say which slots to populate next; not to a fixed layout, which is why the GP method was dropped
from our comparison.

## 2. What is new, 2025 to 2026

- Kernel-based sparse parametric representations of antennas, SPARK (Bjorndahl, O'Hair, Zoghi & Camp, 2026,
  accepted at IEEE INFOCOM 2026): represent a pattern by a small set of kernels and their parameters. Close in spirit
  to a model-plus-residual approach.
- Hemispherical vehicular antenna tests with far-field similarity across frequencies and a Gerchberg-Papoulis
  step against truncation (Zheng, Peng, Wang, Huang & Chen, 2025): 66 % fewer spherical samples reported. Shows the
  hemisphere-only case is an active topic, though their data are complex near-field samples.
- Fibonacci-spiral sampling for spherical near-field measurement, reported in a conference paper to reach
  comparable accuracy with better sampling efficiency than an equiangular grid (Zhao et al., 2025).
- Phase retrieval from amplitude-only data keeps improving, including methods for truncated measurement surfaces
  (Rodríguez Varela et al., 2021, in `literature_sampling.md`), but all of it needs more data than a single surface of
  scalar detectors.
- Deep-learning reconstruction from undersampled spherical near-field data exists (leads below), but every such
  method is trained on a library of patterns and is as good as that library; with four synthetic antenna types and
  no measured library, it is not an option for this project.

## 3. Worth trying here, and what is not

Worth trying, in order of expected value for the effort:

1. **Slepian basis for the hemisphere** as a drop-in replacement for the spherical-harmonic fit. Same code shape,
   different basis, principled for a cap. Expected to narrow or close the gap to RBF at low node counts.
2. **Model plus residual.** Fit a parametric main lobe, direction, width, level, then interpolate only the residual
   with RBF. Gives the peak and beamwidth as fitted numbers and extrapolates sensibly past the last ring. The
   model-based-estimation literature is the precedent.
3. **The fill-distance bound as the guideline's theory.** Not a method but the link between node spacing and
   interpolation error that the thesis can cite next to the band-limit argument.

Not worth it: compressed sensing on spherical harmonics (needs phase), deep learning (needs a training library),
more RBF kernels (the thin-plate spline is the standard choice and the comparison showed the method family, not the
kernel, is what matters at 36 points).

## 4. Do we invent our own method?

No new interpolation method is needed, and inventing one would be hard to defend against a literature this mature.
What this project adds is the combination nobody has published: amplitude-only data, a hemisphere, fixed scattered
nodes at a few dozen, per-node gain errors, and a node-count guideline per antenna type derived from it. That is a
genuine result for a bachelor thesis.

If an "own method" is still wanted, the defensible one is model plus residual: a parametric beam from the
model-based-estimation tradition with a spherical thin-plate-spline residual. It is an adaptation of two known
pieces to our case, and it should be presented as that, with the sweeps showing where it beats plain RBF.

## 5. Leads found but not confirmed

Titles seen in search results whose authors or venues could not be verified, so they are not cited above:
"Deep Learning Accelerated Antenna Radiation Pattern Prediction for Undersampled Near-Field to Far-Field
Transformation"; "An Efficient Spherical Near-Field Sparse Sampling Method Based on Neural Network for Antenna
Far-Field Prediction" (IEEE Transactions on Instrumentation and Measurement, 2025); "Joint Low-Dimensional Modeling
and Sampling Design for Sparse On-Orbit Antenna Pattern Reconstruction" (arXiv 2607.29107, 2026), which works from
normalised directional power samples and is the closest in data type to our case.

## 6. Limitations and disclosure

Abstracts and bibliographic records were read, not full texts. Seven searches plus seven verification searches on
one day with a general web search engine; not a systematic search. Produced with an AI assistant (Claude) and
checked by the author. On 12 November 2026 every reference was checked again against its Crossref or arXiv record:
all exist. That check corrected one title (Valdez et al.), added three missing entries and softened two claims that
the abstracts do not support. Claims attached to a reference were checked against abstracts only.

## References

Bjorndahl, W., O'Hair, M., Zoghi, B., & Camp, J. (2026). *SPARK: Sparse parametric antenna representation using kernels*. arXiv:2601.05440. Accepted at IEEE INFOCOM 2026.

Fuchs, B., Le Coq, L., Rondineau, S., & Migliore, M. D. (2017). Fast antenna far-field characterization via sparse spherical harmonic expansion. *IEEE Transactions on Antennas and Propagation, 65*(10), 5503–5510. https://doi.org/10.1109/TAP.2017.2738059

Hubbert, S., Le Gia, Q. T., & Morton, T. M. (2015). *Spherical radial basis functions, theory and applications*. Springer.

Keller, W., & Borkowski, A. (2019). Thin plate spline interpolation. *Journal of Geodesy*. https://doi.org/10.1007/s00190-019-01240-2

Narcowich, F. J., & Ward, J. D. (2002). Scattered data interpolation on spheres: Error estimates and locally supported basis functions. *SIAM Journal on Mathematical Analysis, 33*(6), 1393–1410.

Valdez, M. E., Yuffa, A. J., & Wakin, M. B. (2022). Compressive sensing with Wigner D-functions on subsets of the sphere. *IEEE Transactions on Signal Processing, 70*, 5652–5667. https://doi.org/10.1109/TSP.2022.3223848

Wahba, G. (1981). Spline interpolation and smoothing on the sphere. *SIAM Journal on Scientific and Statistical Computing, 2*(1), 5–16. https://doi.org/10.1137/0902002

Werner, D. H., & Allard, R. J. (2000). The simultaneous interpolation of antenna radiation patterns in both the spatial and frequency domains using model-based parameter estimation. *IEEE Transactions on Antennas and Propagation, 48*(3), 383–392. https://doi.org/10.1109/8.841899

Zheng, J., Peng, F., Wang, Z., Huang, G. L., & Chen, X. (2025). Far-field similarity-based pattern reconstruction method for hemispherical vehicular antenna tests. *IEEE Antennas and Wireless Propagation Letters, 24*(5), 1124–1128. https://doi.org/10.1109/LAWP.2025.3527059

Sukpreecha, K., Phaebua, K., Lertwiriyaprapa, T., Torrungrueng, D., & Chou, H.-T. (2026). Adaptive sampling for spherical near-field antenna measurements via uncertainty-driven Gaussian process regression. *IEEE Open Journal of Antennas and Propagation, 7*(2), 483–497. https://doi.org/10.1109/OJAP.2026.3652580

Ackermann, D., Brinkmann, F., Zotter, F., Kob, M., & Weinzierl, S. (2021). Comparative evaluation of interpolation methods for the directivity of musical instruments. *EURASIP Journal on Audio, Speech, and Music Processing, 2021*, 36. https://doi.org/10.1186/s13636-021-00223-6

Lindemans, R., Claeys, T., Pissoort, D., Couckuyt, I., & Dhaene, T. (2026). Gaussian process kernels for efficient sequential sampling of electromagnetic radiation on spherical surfaces. *IEEE Transactions on Antennas and Propagation, 74*(3), 2640–2651. https://doi.org/10.1109/TAP.2025.3645598

Zhao, Liu, Liu, Zhang, & Chen (2025). On spherical near-field antenna measurement using Fibonacci sampling scheme. *ACES-China 2025*. https://doi.org/10.23919/ACES-China66523.2025.11332791
