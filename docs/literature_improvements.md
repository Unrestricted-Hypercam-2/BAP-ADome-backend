# Literature review: four choices that could improve the interpolation

Companion to `literature_interpolation.md`, which covers which method families exist. Question here: for four
implementation choices, does the literature support, contradict, or not address them for our case (amplitude-only
nodes, scattered on a hemisphere, two polarisations per node, about 0.5 dB gain error per node)? Searched
11 November 2026. Only sources whose authors and venue could be confirmed are cited; the rest are listed as leads.

## Summary

| Choice | Literature says | Transfer to our case | Verdict |
|---|---|---|---|
| Smoothing matched to the known noise | Strongly supported, with error bounds on the sphere | Direct | Implement and test first |
| No horizon padding | Supported for harmonic fits; boundary error is inherent for RBF | Partial | Implement and test |
| Domain: dB, power or amplitude | No direct comparison found | Untested | Test; a result of our own |
| Per-polarisation interpolation | No direct comparison found; physics argues against | Untested | Synthetic test only, low priority |

## 1. Smoothing with a known noise level

The idea of not forcing a spline through noisy samples is the oldest in the field. Reinsch (1967) defines the
smoothing spline as the smoothest curve whose weighted squared residuals stay within a budget S; S = 0 gives the
interpolating spline, and with a known noise level the budget follows from it. Craven and Wahba (1978) introduced
generalised cross-validation for when the noise level is not known. Wahba (1981) carried spline interpolation and
smoothing to the sphere. Hesse, Sloan and Womersley (2017) treat a setting close to ours (their kernels are strictly positive definite and
their noise is deterministic, where the thin-plate spline is conditionally positive definite and our noise is random), noisy scattered data on the
sphere approximated by a regularised radial basis function, and compare Morozov's discrepancy principle (choose the
smoothing so the residual equals the known noise) with a-priori choices; they prove an L2 error bound for each and
the discrepancy principle gives marginally the best one.

Transfer: direct. Scalar values, scattered points, sphere, known noise size. It also explains our earlier negative
result: the smoothing we tried was chosen by leave-one-out error, a cross-validation estimate, which is unreliable
with a few dozen points. Setting it from the known 0.5 dB is the discrepancy principle and is the better-founded
choice. One caution: the theory assumes the noise is the same size at every point, which holds in dB and not in
linear power.

Recommendation: implement as a smoothing value on the RBF derived from the node error, and sweep it.

## 2. Padding at the horizon

For harmonic methods the evidence is clear. Wittmann, Stubenrauch and Francis (2012) report that setting the
unmeasured hemisphere to zero causes ringing that degrades accuracy in the measured hemisphere, and that a
constrained least-squares fit to the measured part alone reduces the truncation error. Kim (2011) reaches the same
goal with Slepian sequences, functions orthogonal over the truncated surface, and reports a significant reduction
of far-field error against the classical transform. Both say: do not invent data outside the measured region, use a
method restricted to it.

For radial basis functions there is no equivalent study with padding. Fornberg, Driscoll, Wright and Charles (2002)
show that RBF approximations are inherently less accurate near boundaries, and discuss remedies such as denser
points near the edge; the error is confined to a layer near the boundary.

Transfer: partial. The sources use complex near-field data, and their padding is zero field, not a -46 dB floor on
an interpolant. The principle transfers; the size of the effect does not.

Recommendation: test each method without the ring and report only inside the cap the nodes cover. Expect the gain
to be largest for wide patterns (dipole) and for the harmonic fits.

## 3. Interpolating in dB, linear power or amplitude

No study was found that compares the domains for antenna pattern interpolation. What exists is indirect. Gil,
Claro, Ferreira, Pardelinha and Correia (2001) reconstruct 3-D patterns from two cuts and report an average error
of 1.6 dB for a dipole with a maximum of 12 dB "in directions of very low radiation": dB errors concentrate in
nulls, whatever the method. From statistics, a value smoothed in the log domain and converted back is biased low
relative to the mean in the original domain (Duan, 1983), which matters once smoothing from section 1 is switched
on.

Transfer: none directly. This is a gap.

Recommendation: test all three domains in the node-count sweep. Whatever comes out is a small original result.

## 4. Each polarisation separately, or total power

No study was found. Antenna measurement practice does treat co-polar and cross-polar patterns as separate fields,
but those are defined against one fixed reference axis for the whole sphere. Our nodes each have their own
orientation on the dome, and node orientation is not reported (the orientation pins are a nice-to-have that has not
been started). Channel 1 of one node and channel 1 of its neighbour are then not the same field component, so an
interpolant through "all channel 1 values" has no physical meaning. Total power is the one quantity that does not
depend on node orientation.

Recommendation: do not build this into the dome pipeline. A synthetic test with idealised, aligned nodes is cheap
and would show whether orientation sensing would be worth asking subgroup 1 for.

## Leads found but not confirmed

Not cited above because authors or venue could not be verified: "Knowledge-Based Antenna Pattern Interpolation"
(reports that conventional spline interpolation errs most in the sidelobes and first nulls, 2.13 dB sidelobe error
at broadside); "Analysis techniques for complex-field radiation pattern measurements" (arXiv 1809.08341, co- and
cross-polar axes); "Reduction of Truncation Errors in Spherical Near-Field Antenna Measurements Using
Gerchberg-Papoulis Algorithm" (Springer chapter, compares with zero padding); the RBF penalised least-squares
chapter and the local-data extension from the Hesse, Sloan and Womersley line of work.

## Limitations and disclosure

Abstracts, bibliographic records and search summaries were read, not full texts. Eighteen web searches on one day;
not a systematic search. "No study found" means not found by this search, not proven absent. Produced with an AI
assistant (Claude) and to be checked by the author. The references were checked on 12 November 2026 against their
Crossref records: all exist; the year of Craven and Wahba and the scope of Hesse et al. were corrected.

## References

Craven, P., & Wahba, G. (1978). Smoothing noisy data with spline functions: Estimating the correct degree of smoothing by the method of generalized cross-validation. *Numerische Mathematik, 31*(4), 377–403. https://doi.org/10.1007/BF01404567

Duan, N. (1983). Smearing estimate: A nonparametric retransformation method. *Journal of the American Statistical Association, 78*(383), 605–610.

Fornberg, B., Driscoll, T. A., Wright, G., & Charles, R. (2002). Observations on the behavior of radial basis function approximations near boundaries. *Computers & Mathematics with Applications, 43*(3–5), 473–490. https://doi.org/10.1016/S0898-1221(01)00299-1

Gil, F., Claro, A. R., Ferreira, J. M., Pardelinha, C., & Correia, L. M. (2001). A 3D interpolation method for base-station-antenna radiation patterns. *IEEE Antennas and Propagation Magazine, 43*(2), 132–137. https://doi.org/10.1109/74.924614

Hesse, K., Sloan, I. H., & Womersley, R. S. (2017). Radial basis function approximation of noisy scattered data on the sphere. *Numerische Mathematik*. https://doi.org/10.1007/s00211-017-0886-6

Kim, K. T. (2011). Truncation-error reduction in spherical near-field scanning using Slepian sequences: Formulation for scalar waves. *IEEE Transactions on Antennas and Propagation, 59*(8), 2813–2823. https://doi.org/10.1109/TAP.2011.2158968

Reinsch, C. H. (1967). Smoothing by spline functions. *Numerische Mathematik, 10*, 177–183. https://doi.org/10.1007/BF02162161

Wahba, G. (1981). Spline interpolation and smoothing on the sphere. *SIAM Journal on Scientific and Statistical Computing, 2*(1), 5–16. https://doi.org/10.1137/0902002

Wittmann, R. C., Stubenrauch, C. F., & Francis, M. H. (2012). Using truncated data sets in spherical-scanning antenna measurements. *International Journal of Antennas and Propagation, 2012*, 979846. https://doi.org/10.1155/2012/979846
