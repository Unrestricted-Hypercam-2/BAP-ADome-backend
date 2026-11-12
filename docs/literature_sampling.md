# Literature review: how many samples a sparse antenna dome needs

Narrative literature review for the backend chapter. Question: how many sample points are needed, and how should they
be distributed, to reconstruct an antenna's far-field pattern from a sparse set of fixed, amplitude-only detectors on
a hemisphere, as a function of the antenna's size or beamwidth?

Searched 9 November 2026. Fifteen sources, all confirmed to exist with the details given; what was read of each is
stated in the limitations.

## 1. The ten sources that matter most

| # | Source | What it contributes to our question |
|---|---|---|
| 1 | Hansen (1988) | The classical rule for spherical measurements: the field of an antenna inside a sphere of radius r0 needs spherical modes only up to N = k r0 + n1. The antenna's electrical size sets the bandlimit, and the bandlimit sets the sampling. |
| 2 | Bucci & Franceschetti (1989) | The radiated field has a finite number of degrees of freedom, practically equal to the Nyquist number of its spatial bandwidth. Sampling beyond that adds no information. |
| 3 | Bucci, Gennarelli & Savarese (1998) | That number depends only on the source geometry, not on the observation surface, and a finite non-redundant set of samples represents the field. Justifies counting samples from the antenna, not from the dome. |
| 4 | McEwen & Wiaux (2011) | An exact sampling theorem on the sphere for a signal band-limited at L with about 2L^2 equiangular samples, fewer than half of earlier equiangular theorems. |
| 5 | Khalid, Kennedy & McEwen (2014) | Brings that down to L^2 samples, the number of unknowns, with an "optimal-dimensionality" scheme. The lower bound for any scheme that recovers all harmonics. |
| 6 | Ahmed & Khalid (2019) | Applies 4 and 5 to antenna radiation patterns: equiangular and Gauss-Legendre need about 2L^2 samples, optimal-dimensionality L^2, and performance figures such as directivity can be computed from them. The closest published statement of our guideline. |
| 7 | Fuchs, Le Coq, Rondineau & Migliore (2017) | Antenna far fields are sparse in spherical harmonics, so a sparse-recovery fit needs far fewer samples: up to 70 % fewer than the standard approach in their experiments. Needs complex field samples. |
| 8 | Rodríguez Varela et al. (2021) | Phaseless (magnitude-only) spherical measurements: feasibility depends on sampling rate, truncation and, fundamentally, on the type of antenna and its pattern. Direct support for a guideline per antenna type. |
| 9 | Cano-Fácila, Pivnenko & Sierra-Castañer (2012) | Measuring only part of the sphere causes truncation errors; a Gerchberg-Papoulis iteration that uses the band-limit extends the valid far-field region up to the whole forward hemisphere. |
| 10 | Musters, Coesoij, Migliore, Schettino & Spirito (2021) | The TU Delft Antenna Dome itself: dual linearly polarised scalar nodes, real-time acquisition without scanning, with interpolation between the nodes. The system our work continues. |

Supporting sources:

- Wahba (1981): interpolating and smoothing splines on the sphere, the origin of the thin-plate spline we use.
- Keller & Borkowski (2019): thin-plate splines carried from the plane to the sphere for scattered data, with a closed
  solution over the whole sphere and a local one over a region.
- Bangun & Culotta-López (2023): for compressed sensing on the sphere the sampling pattern matters; a low-coherence
  sensing matrix is hard to build for spherical harmonics, and optimised point sets reduce the samples needed.
- Saff & Kuijlaars (1997) and González (2010): how to spread many points evenly on a sphere; a Fibonacci lattice gives
  each point an almost identical area and at least 40 % lower RMS error than a latitude-longitude lattice when
  measuring areas.

## 2. What the literature agrees on

**The antenna sets the number of samples.** An antenna of electrical radius k r0 radiates a field band-limited at
about N = k r0 + n1 (Hansen, 1988), which is the same statement as a finite number of degrees of freedom (Bucci &
Franceschetti, 1989) that depends on the source only (Bucci et al., 1998). A larger antenna means a narrower beam, a
higher bandlimit and more samples. This is the theoretical basis for stating the guideline as nodes against beamwidth.

**With an ideal scheme, samples scale with the square of the bandlimit.** Between L^2 and 2L^2 complex samples over
the full sphere recover a signal band-limited at L, exactly with about 2L^2 (McEwen & Wiaux, 2011) and accurately
with L^2 (Khalid et al., 2014), and this
carries over to antenna patterns (Ahmed & Khalid, 2019).

**Fewer is possible only with extra assumptions.** Sparsity in the harmonic domain cuts the count by up to 70 %
(Fuchs et al., 2017), provided the sampling pattern is incoherent enough (Bangun & Culotta-López, 2023).

**Even spreading beats a latitude-longitude grid.** Equal-area point sets such as Fibonacci lattices use samples more
efficiently than rings at equal angular steps (González, 2010; Saff & Kuijlaars, 1997).

## 3. Where our dome departs from the literature

Every sampling result above assumes complex field samples, a full sphere and a freely chosen sampling pattern. The dome
has none of the three, and the literature covers each gap only in part:

- **Amplitude only.** Phaseless methods exist but need more data, typically two measurement surfaces, and their success
  depends on the antenna type (Rodríguez Varela et al., 2021). No source gives a sample count for single-surface
  scalar detectors like ours.
- **Hemisphere only.** Truncation is a known error source and can be mitigated using the band-limit
  (Cano-Fácila et al., 2012), again with complex data.
- **Fixed scattered nodes at low count.** The sampling theorems prescribe their own point sets. For arbitrary
  scattered points the tools are splines on the sphere (Wahba, 1981; Keller & Borkowski, 2019), which make no
  band-limit assumption. None of the sources compares spline interpolation against harmonic fitting at a few dozen
  points for antenna patterns. The abstract of the Antenna Dome paper speaks of "accurate 2D spatial interpolation"
  (Musters et al., 2021) and gives no accuracy against node count; that the dome trades resolution for speed is our
  reading, not the paper's wording.

That last gap is the contribution available to this thesis: a measured relation between node count, layout, antenna
type and reconstruction error for amplitude-only scattered sampling.

## 4. A working guideline to test

The following is a derivation from the sources, not a result found in them. It is the hypothesis the sweeps should
confirm or correct.

1. Bandlimit from the antenna: L is about k r0 (Hansen, 1988), ignoring n1 for a far-field pattern.
2. Bandlimit from the beamwidth: for an aperture of diameter D the half-power beamwidth is roughly 60 lambda / D
   degrees, so L = k D / 2 is about 190 / HPBW in degrees. [MATERIAL GAP: the beamwidth rule is the textbook
   approximation and still needs a citation, for example from an antenna textbook.]
3. Amplitude only: detectors measure power, the squared magnitude of the field. The square of a function band-limited
   at L is band-limited at 2L, so the power pattern needs about (2L)^2 = 4 L^2 samples on a full sphere with an
   optimal scheme (Khalid et al., 2014, applied to the doubled bandlimit), about half of that on a hemisphere if
   nothing radiates backward. The halving is a rule of thumb of ours, not a result from a source. The count also
   holds for linear power; our method interpolates in dB, which is not band-limited, so this is an order of
   magnitude to compare with, not a bound on our method.

| beam (HPBW) | L | power-pattern samples, full sphere | hemisphere |
|---|---|---|---|
| 60 deg (patch-like) | 3 | 36 | about 20 |
| 30 deg (horn-like) | 6.3 | 160 | about 80 |
| 17 deg (small array) | 11 | 500 | about 250 |

Read against our numbers: 36 nodes on a hemisphere are enough for a patch-like beam, marginal for a 30 to 40 degree
beam, and far too few for an array beam or for sidelobes. That matches what the sweeps already showed, namely that
the harmonic fit loses at 36 points and that no method resolves the Airy sidelobes. The sweep by antenna type should
vary the node count through these predicted thresholds and report where the error actually drops.

## 5. Limitations

- For most sources only the abstract, the bibliographic record or a summary was read, not the full text. The Hansen
  rule is quoted from secondary sources that cite the book. Keller & Borkowski was read from the first page of the
  PDF. Claims are limited to what those texts state.
- The search used a general web search engine on one day; it is not a systematic search and makes no claim to cover
  the literature.
- Section 4 is a derivation by the author with AI assistance and has not been validated; one step is marked as a
  material gap.
- AI disclosure: the search, the selection and this text were produced with an AI assistant (Claude) and checked by
  the author. All references were verified to exist; none was generated from memory alone. They were checked again
  on 12 November 2026 against Crossref and arXiv records; two statements the abstracts do not support were reworded
  (Musters et al., Khalid et al.).

## 6. Search record

Ten queries on 9 November 2026 covering: the spherical-wave truncation rule; degrees of freedom of radiated fields;
sampling theorems on the sphere; sampling schemes for antenna patterns; compressed sensing in spherical near-field
measurements; phaseless spherical measurements; the Antenna Dome; spline interpolation on the sphere; point
distributions on the sphere; truncation in partial-sphere scans. Six follow-up queries confirmed authors, venues,
volumes and pages. Sources without confirmable authorship were left out.

## References

Ahmed, U., & Khalid, Z. (2019). Sampling schemes for accurate reconstruction and computation of performance parameters of antenna radiation pattern. *ICASSP 2019*. https://arxiv.org/abs/1811.12637

Bangun, A., & Culotta-López, C. (2023). Optimizing sensing matrices for spherical near-field antenna measurements. *IEEE Transactions on Antennas and Propagation, 71*(2), 1716–1724. https://doi.org/10.1109/TAP.2022.3227010

Bucci, O. M., & Franceschetti, G. (1989). On the degrees of freedom of scattered fields. *IEEE Transactions on Antennas and Propagation, 37*(7), 918–926.

Bucci, O. M., Gennarelli, C., & Savarese, C. (1998). Representation of electromagnetic fields over arbitrary surfaces by a finite and nonredundant number of samples. *IEEE Transactions on Antennas and Propagation, 46*(3), 351–359. https://doi.org/10.1109/8.662654

Cano-Fácila, F. J., Pivnenko, S., & Sierra-Castañer, M. (2012). Reduction of truncation errors in planar, cylindrical, and partial spherical near-field antenna measurements. *International Journal of Antennas and Propagation, 2012*, 438727. https://doi.org/10.1155/2012/438727

Fuchs, B., Le Coq, L., Rondineau, S., & Migliore, M. D. (2017). Fast antenna far-field characterization via sparse spherical harmonic expansion. *IEEE Transactions on Antennas and Propagation, 65*(10), 5503–5510. https://doi.org/10.1109/TAP.2017.2738059

González, Á. (2010). Measurement of areas on a sphere using Fibonacci and latitude–longitude lattices. *Mathematical Geosciences, 42*(1), 49–64. https://doi.org/10.1007/s11004-009-9257-x

Hansen, J. E. (Ed.). (1988). *Spherical near-field antenna measurements* (IEE Electromagnetic Waves Series 26). Peter Peregrinus. https://doi.org/10.1049/PBEW026E

Keller, W., & Borkowski, A. (2019). Thin plate spline interpolation. *Journal of Geodesy*. https://doi.org/10.1007/s00190-019-01240-2

Khalid, Z., Kennedy, R. A., & McEwen, J. D. (2014). An optimal-dimensionality sampling scheme on the sphere with fast spherical harmonic transforms. *IEEE Transactions on Signal Processing, 62*(17), 4597–4610. https://doi.org/10.1109/TSP.2014.2337278

McEwen, J. D., & Wiaux, Y. (2011). A novel sampling theorem on the sphere. *IEEE Transactions on Signal Processing, 59*(12), 5876–5887. https://arxiv.org/abs/1110.6298

Musters, F. A., Coesoij, R. A., Migliore, M. D., Schettino, F., & Spirito, M. (2021). The Antenna Dome real-time distributed antenna pattern characterization system. *2021 97th ARFTG Microwave Measurement Conference*, 1–5. https://doi.org/10.1109/ARFTG52261.2021.9640079

Rodríguez Varela, F., Fernández Álvarez, J., Galocha Iragüen, B., Sierra Castañer, M., & Breinbjerg, O. (2021). Numerical and experimental investigation of phaseless spherical near-field antenna measurements. *IEEE Transactions on Antennas and Propagation, 69*(12), 8830–8841. https://doi.org/10.1109/TAP.2021.3090846

Saff, E. B., & Kuijlaars, A. B. J. (1997). Distributing many points on a sphere. *The Mathematical Intelligencer, 19*, 5–11.

Wahba, G. (1981). Spline interpolation and smoothing on the sphere. *SIAM Journal on Scientific and Statistical Computing, 2*(1), 5–16. https://doi.org/10.1137/0902002
