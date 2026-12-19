# Checks the measures of sampling_study/ against values that do not come from our own code: MATLAB's beamwidth() for the five
# test arrays, and the -13.26 dB first sidelobe of a uniform array.
from pathlib import Path

import numpy as np
import pytest
from scipy.io import loadmat

from sampling_study.pattern_measures import beam_direction, cut_beamwidth, cut_sidelobe_level, main_lobe, rmse_linear

DATA = Path("sampling_study/data/true_patterns.mat")
ANGLE = np.arange(-90, 90.25, 0.25)
MATLAB_BEAMWIDTH = {3: 34.94, 4: 25.84, 5: 20.52, 6: 17.04, 7: 14.58, 8: 12.74, 10: 10.18, 12: 8.48}  # beamwidth(array, fc, Cut="Elevation"), R2026b, beam at the top


# The beamwidth read from our cut equals MATLAB's own, for every array
@pytest.mark.skipif(not DATA.exists(), reason="run sampling_study/antenna_patterns_arrays.m first")
@pytest.mark.parametrize("n", MATLAB_BEAMWIDTH)
def test_cut_beamwidth_equals_matlab(n):
    cut = loadmat(DATA)[f"cuts_{n}"][0, 0]
    assert cut_beamwidth(ANGLE, cut) == pytest.approx(MATLAB_BEAMWIDTH[n], abs=0.03)


# The sidelobe level read from our cuts equals MATLAB's own, for every antenna and both cuts of the beam at the top
# (the horn has no sidelobe on its second cut: MATLAB gives NaN there and so do we)
MATLAB_SIDELOBE = {"3": (-14.04, -14.04), "4": (-12.91, -12.91), "5": (-12.92, -12.92), "6": (-12.99, -12.99), "7": (-13.05, -13.05),
                   "8": (-13.10, -13.10), "10": (-13.16, -13.16), "12": (-13.19, -13.19), "rect4x8": (-13.10, -12.91),
                   "taylor8x8_20": (-19.89, -19.89), "taylor8x8": (-24.82, -24.82), "taylor8x8_30": (-29.81, -29.81),
                   "horn": (-11.09, float("nan"))}  # sidelobelevel(cut in dB), Phased Array System Toolbox, R2026b


@pytest.mark.skipif(not DATA.exists(), reason="run sampling_study/antenna_patterns_arrays.m and antenna_patterns_horn_patch_taper.m first")
@pytest.mark.parametrize("name", MATLAB_SIDELOBE)
def test_cut_sidelobe_level_equals_matlab(name):
    cuts = loadmat(DATA)[f"cuts_{name}"][0]
    ours = [cut_sidelobe_level(ANGLE, c, main_lobe(ANGLE, c)) for c in cuts]
    assert ours == pytest.approx(MATLAB_SIDELOBE[name], abs=0.01, nan_ok=True)


# A uniform line of sources: first sidelobe 13.26 dB below the peak, half-power width 0.886 / length in wavelengths (rad)
def test_measures_on_a_sinc():
    x = np.pi * 5 * np.sin(np.radians(ANGLE))  # 5 wavelengths long
    cut = 20 * np.log10(np.maximum(np.abs(np.sinc(x / np.pi)), 1e-6))
    assert cut_sidelobe_level(ANGLE, cut, main_lobe(ANGLE, cut)) == pytest.approx(-13.26, abs=0.02)
    assert cut_beamwidth(ANGLE, cut) == pytest.approx(np.degrees(0.886 / 5), abs=0.05)
    assert np.isnan(cut_beamwidth(ANGLE[300:365], cut[300:365]))  # the cut ends before the beam is 3 dB down


# The same pattern gives no error whatever its level; half the peak everywhere but at the peak gives a known one
def test_rmse_linear_and_direction():
    truth = np.array([0.0, -3.0103, -3.0103, -3.0103])
    assert rmse_linear(truth + 7, truth) == pytest.approx(0)
    assert rmse_linear(np.array([0.0, -200, -200, -200]), truth) == pytest.approx(np.sqrt(3 * 0.25 / 4), abs=1e-6)
    xyz = np.array([[0, 0, 1.0], [0.1, 0, 0.995], [-0.1, 0, 0.995], [1, 0, 0]])
    assert beam_direction(xyz, np.array([0.0, -1, -1, -30])) == pytest.approx([0, 0, 1], abs=1e-6)


# Every placement scheme stays on the dome, gives the number asked for, and is even:
# the nearest neighbour of a point is never much closer or much further than the spacing its share of the area gives
@pytest.mark.parametrize("name", ["fibonacci", "spiral", "igloo"])
def test_layouts_are_even(name):
    from sampling_study.node_placements import SCHEMES
    from backend.geom import angular_distance
    pts = SCHEMES[name](300, 117)
    assert len(pts) == 300 and len(SCHEMES[name](500, 117)) == 500 and pts[:, 0].min() >= 0 and pts[:, 0].max() <= 117
    d = angular_distance(pts[:, None, 0], pts[:, None, 1], pts[None, :, 0], pts[None, :, 1]) + 1000 * np.eye(len(pts))
    share = np.degrees(np.sqrt(2 * np.pi * (1 - np.cos(np.radians(117))) / len(pts)))  # side of a square with one point's share of the area
    assert 0.5 * share < d.min(axis=1).min() and d.min(axis=1).max() < 1.3 * share


# The advisor against the table it reads (config/advisor_table.csv, final layout, nodes within 90 degrees): a
# test antenna gets its own row, a beam between two gets a number between theirs, a narrow beam gets "all slots are
# too few", a wide one the widest row. The expected numbers are read by hand from that table
def test_advisor():
    from sampling_study.advisor import advise, beamwidth, far_field_cm, rule, slots_to_fill
    # the spacing rule: nodes 0.70 beamwidths apart for the beamwidth on a half sphere, 2 pi / (0.70 x 10 degrees in rad)^2 = 421
    assert rule(10)["width_pct"] == pytest.approx(421, abs=1) and rule(10)["sidelobe_db"] > rule(10)["width_pct"]
    assert far_field_cm(9.1, 28) == pytest.approx(154.7, abs=0.2)  # the 12x12 array's diagonal: MATLAB gave 154 cm
    assert beamwidth(3, 28) == pytest.approx(18.13, abs=0.01)  # 50.8 x 1.0707 cm / 3 cm
    assert advise(25.84)["nodes"] == 150 and advise(17.04)["nodes"] == 300 and advise(12.74)["nodes"] == 500  # 4x4: the first sidelobe is 1.56 dB off at 100 nodes and 0.66 dB at 150
    assert advise(21)["nodes"] == 150
    narrow = advise(10.18)
    assert narrow["nodes"] is None and narrow["all_slots"] == 802 and narrow["errors"]["sidelobe_db"] == pytest.approx(1.88, abs=0.01)
    assert advise(6)["narrower"] and advise(6)["nodes"] is None
    wide = advise(60)
    assert wide["wider"] and wide["nodes"] == 50
    filled = slots_to_fill(100)
    assert len(filled) == 100 and max(t for t, _ in filled.values()) <= 90  # only slots above the antenna's plane
    assert len(slots_to_fill(802)) == 802
    looser = {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 2.0}  # the targets are a choice: with 2 dB for the sidelobes the 8x8 needs 400
    assert advise(12.74, looser)["nodes"] == 400 and advise(34.94, looser)["nodes"] == 50
    # the share of first sidelobes that are not resolved comes with the answer: 5 % for the 4x4 at 150 nodes, 36 % for the 11x11 at 802
    assert advise(25.84)["unresolved"] == pytest.approx(0.05, abs=0.01) and advise(9.20)["unresolved"] == pytest.approx(0.36, abs=0.01)


# The error settings of the run: with no errors a node reads the true pattern (to the step of its converter), and the
# spline is then not smoothed; the standard setting smooths by the 0.5 dB between a node's channels
@pytest.mark.skipif(not DATA.exists(), reason="run sampling_study/antenna_patterns_arrays.m first")
def test_error_settings():
    from sampling_study.simulate_measurements import ERRORS, node_values, residual, setting
    s = setting(6, 100, 1)
    _, _, values = node_values(s, 0, ERRORS["none"])
    truth = np.array([s["at_node"][v] for v in s["positions"].values()])
    strong = truth > -40  # far above the lowest level a node can read
    assert np.abs(values - truth)[strong].max() < 0.1
    assert residual(ERRORS["none"]) == 0 and residual(ERRORS["standard"]) == 0.5 and residual(ERRORS["uncorrected"]) > 2


# The largest hole is how far the worst-covered direction is from its nearest node: one node at the top leaves 90 degrees
def test_largest_hole_of_one_node_at_the_top():
    from sampling_study.node_placements import largest_hole
    assert largest_hole(np.array([[0.0, 0.0]]), within=90) == pytest.approx(90, abs=1)
    assert largest_hole(np.array([[0.0, 0.0], [90.0, 0.0], [90.0, 120.0], [90.0, 240.0]]), within=90) < 70


# The advisor can answer for the mean or for nine in ten combinations of beam direction and turn of the antenna; the
# second never asks for fewer nodes
def test_advisor_for_nine_in_ten():
    from sampling_study.advisor import advise
    for width in (34.94, 25.84, 20.52):
        mean, most = advise(width)["nodes"], advise(width, every_direction=True)["nodes"]
        assert most is None or most >= mean
    assert advise(34.94, every_direction=True)["nodes"] == 100   # 3x3: at 75 nodes the first sidelobe is 1.63 dB off in the worst tenth
    assert advise(12.74, every_direction=True)["nodes"] == 802   # 8x8: at 700 nodes 2.02 dB
    assert advise(10.18, every_direction=True)["nodes"] is None
    assert advise(10.18, every_direction=True)["errors"]["sidelobe_db"] > advise(10.18)["errors"]["sidelobe_db"]  # both with all 802 slots: 5.38 against 1.88 dB


# The page answers for both, with the rule's range and the largest hole of the chosen slots
def test_advisor_page_shows_both_answers():
    from sampling_study.advisor import rule, rule_range
    from sampling_study.advisor_page import result
    few, many = rule_range(17.04)
    assert few < rule(17.04)["width_pct"] < many
    page = result(17.04, True, {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 1.5})
    assert "For nine in ten" in page and "from a node" in page and f"between {few:.0f} and {many:.0f}" in page and "747 slots" not in page


# The answer is a range between two tested numbers of nodes, not one number (feedback of 7 Dec: "too exact"), with the
# errors against the number of nodes as a graph and the range as a share of the slots
def test_advisor_gives_a_range():
    from sampling_study.advisor import advise
    from sampling_study.advisor_page import result
    a = advise(25.84)
    assert (a["below"], a["nodes"]) == (100, 150) and set(a["curve"]) >= {36, 150, 802}
    assert advise(60)["below"] is None or advise(60)["below"] < advise(60)["nodes"]
    page = result(17.04, True, {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 1.5})
    assert "200–300" in page and "<svg" in page and "% of the 802 slots" in page
    assert ">230</p><span class=tag>Checked in simulation" in page
    assert "720–802</p><span class=tag>720 checked: too few" in result(11.24, True, {"width_pct": 10, "peak_db": 0.5, "sidelobe_db": 1.5})  # 9x9: 720 failed the check


# Within a tested range the advisor also gives the interpolated count, rounded up to 10: 4x4 fails at 100 (1.56 dB) and
# meets the targets at 110 in the check run, 8x8 fails at 400 (1.53 dB)
def test_advisor_interpolates_within_the_range():
    from sampling_study.advisor import advise
    assert advise(25.84)["estimate"] == 110 and advise(12.74)["estimate"] == 410
    assert advise(34.94)["estimate"] == 50 and advise(10.18)["estimate"] is None


# Nodes are placed only within the coverage angle, and a pattern is scored only there (never below the antenna's plane)
@pytest.mark.skipif(not DATA.exists(), reason="run sampling_study/antenna_patterns_arrays.m first")
def test_coverage_angle():
    from sampling_study.simulate_measurements import setting
    s = setting(6, 100, 1, within=60)
    assert len(s["positions"]) == 100 and max(t for t, _ in s["positions"].values()) <= 60
    assert s["even"][s["scored"], 0].max() <= 60 and s["scored"].sum() < len(s["even"])
    assert np.isnan(s["truth_cuts"]).sum() > np.isnan(setting(6, 100, 1, within=90)["truth_cuts"]).sum()  # the cuts end at 60 degrees too
    wide = setting(6, 100, 1, within=90)
    assert max(t for t, _ in wide["positions"].values()) > 60 and wide["scored"].all()


# The power in the scored part: a pattern that is 1 dB too high everywhere has 1 dB too much power, and the RMSE
# without rescaling sees that, where the RMSE of the two shapes sees nothing
def test_power_and_unscaled_rmse():
    from sampling_study.simulate_measurements import extras
    truth = np.array([0.0, -3.0, -10.0, -20.0])
    s = {"truth_even": truth, "scored": np.ones(4, bool), "scored60": np.array([1, 1, 0, 0], bool), "cone": np.array([1, 1, 0, 0], bool), "outside": np.array([0, 0, 1, 1], bool),
         "main": np.array([1, 1, 0, 0], bool), "mask_db": -15.0}
    rmse60, rmse_abs, power, power60, rmse_cone, *rest = extras(s, truth + 1.0)
    outside, (main, out, masked, main_frac, masked_frac, mask) = rest[:4], rest[4:]
    dA2 = ((10 ** 0.05 - 1) * 10 ** (truth / 20)) ** 2  # 1 dB too high everywhere: the amplitude error is 12 % of each level
    assert (main, out, masked) == pytest.approx((dA2[:2].mean(), dA2[2:].mean(), dA2[2]))  # only -10 dB is above the -15 dB mask
    assert (main_frac, masked_frac, mask) == pytest.approx((0.5, 0.25, -15.0))
    assert power == pytest.approx(1.0) and power60 == pytest.approx(1.0) and rmse60 == pytest.approx(0, abs=1e-9) and rmse_cone == pytest.approx(0, abs=1e-9)
    assert rmse_abs == pytest.approx(100 * (10 ** 0.1 - 1) * np.sqrt(np.mean(10 ** (truth / 5))))  # every value 26 % too high
    assert outside == pytest.approx([1.0, 1.0, 1.0, 1.0])  # outside the cone, -10 and -20 dB: both within 20 and 30 dB, 1 dB off


# The lobes of a cut by a peak search: the first sidelobe of a uniform line is found at -13.26 dB, a small ripple on the
# flank of the main lobe is not taken for a sidelobe, and a beam without a separate sidelobe gives none
def test_lobes_by_peak_search():
    from sampling_study.pattern_measures import lobes
    x = np.pi * 5 * np.sin(np.radians(ANGLE))
    cut = 20 * np.log10(np.maximum(np.abs(np.sinc(x / np.pi)), 1e-6))
    found = lobes(ANGLE, cut)
    assert found["sidelobe_db"] == pytest.approx(-13.26, abs=0.02) and abs(found["sidelobe_at"]) == pytest.approx(np.degrees(np.arcsin(1.43 / 5)), abs=0.3)
    assert found["null_db"] < -40                                           # the first null of the true pattern is deep
    rippled = cut + 0.2 * np.sin(np.radians(ANGLE) * 400)                   # 0.2 dB of ripple, a period of about a degree
    assert lobes(ANGLE, rippled)["sidelobe_db"] == pytest.approx(-13.26, abs=0.5)
    smooth = -12 * (ANGLE / 20.0) ** 2                                      # a parabola in dB: one lobe and nothing else
    assert np.isnan(lobes(ANGLE, smooth)["sidelobe_db"])
    filled = np.maximum(cut, -18.0)                                         # nulls filled up to -18 dB: the sidelobe is still there, the null is not deep
    assert lobes(ANGLE, filled)["sidelobe_db"] == pytest.approx(-13.26, abs=0.02) and lobes(ANGLE, filled)["null_db"] == pytest.approx(-18, abs=0.1)


# A reconstructed cut read against the true one: the same cut gives the same numbers, a cut with a wider beam gives a wider beamwidth
def test_read_cut():
    from sampling_study.beamwidth_and_sidelobes_per_case import read_cut
    x = np.pi * 5 * np.sin(np.radians(ANGLE))
    truth = 20 * np.log10(np.maximum(np.abs(np.sinc(x / np.pi)), 1e-6))
    wide = 20 * np.log10(np.maximum(np.abs(np.sinc(0.8 * x / np.pi)), 1e-6))
    tw, w, ts, s, at, null, *first = read_cut(truth, truth)
    assert w == tw and s == ts == pytest.approx(-13.26, abs=0.02) and at == pytest.approx(ts, abs=0.01)
    assert first == pytest.approx([ts, ts, ts, ts])  # the first sidelobe on either side, true and reconstructed
    tw, w, ts, s, at, null, *first = read_cut(wide, truth)
    assert w == pytest.approx(tw / 0.8, rel=0.02) and s == pytest.approx(-13.26, abs=0.05) and at < -13.26  # the true sidelobe's place is on the wide lobe's flank or in its null


# An error per array and number of nodes: the mean over all cases, the spread over the turns of the antenna (each turn
# its own mean), and the share of cases in which the measure could not be read, which are kept apart and not hidden
def test_bands_over_the_turns():
    from sampling_study.errors_vs_number_of_nodes import bands
    row = lambda turn, a, b: {"size": "6", "nodes": "100", "within": "90", "errors": "standard", "turn": str(turn), "width_along_pct": str(a), "width_across_pct": str(b)}
    rows = [row(0, 2, 2), row(0, 4, 4), row(4.5, 10, 10), row(4.5, "nan", 3)]
    b = bands(rows, "width_pct")[("6", 100, 90.0, "standard")]
    assert b["mean"] == pytest.approx(16 / 3) and b["failed"] == pytest.approx(0.25)
    assert (b["low"], b["median"], b["high"]) == pytest.approx((3.7, 6.5, 9.3))  # the two cells (one beam, two turns) give 3 and 10


# The rows of beamwidth_and_sidelobes_per_case.py as errors: the sidelobe level of the reconstruction against the true one per cut; a cut whose true
# pattern shows no sidelobe is not judged, and a reconstruction that shows none where the truth has one counts as failed
def test_cut_errors():
    from sampling_study.errors_vs_number_of_nodes import bands, cut_errors
    base = {"size": "6", "nodes": "100", "within": "90", "errors": "standard", "turn": "0", "true_width": "17", "width": "18", "null_db": "-20"}
    rows = cut_errors([{**base, "true_sidelobe_db": "-13", "sidelobe_db": "-15", "at_true_sidelobe_db": "-14"},
                       {**base, "true_sidelobe_db": "-13", "sidelobe_db": "nan", "at_true_sidelobe_db": "-19"},
                       {**base, "true_sidelobe_db": "nan", "sidelobe_db": "-20", "at_true_sidelobe_db": "nan"}])
    assert len(rows) == 3 and rows[2]["lobe_db"] is None  # the third cut is kept for its beamwidth only
    b = bands(rows, "lobe_db")[("6", 100, 90.0, "standard")]
    assert b["mean"] == pytest.approx(2.0) and b["failed"] == pytest.approx(0.5)
    sides = cut_errors([{**base, "true_sidelobe_db": "-13", "sidelobe_db": "-13", "at_true_sidelobe_db": "-13", "true_first_a": "-13", "first_a": "-14", "true_first_b": "-13", "first_b": "nan"}])
    b = bands(sides, "first_db")[("6", 100, 90.0, "standard")]
    assert b["mean"] == pytest.approx(1.0) and b["failed"] == pytest.approx(0.5)  # one first sidelobe 1 dB low, the other not resolved
    assert bands(rows, "cut_width_pct")[("6", 100, 90.0, "standard")]["mean"] == pytest.approx(100 / 17)  # all three cuts have a true beamwidth
    low = cut_errors([{**base, "true_sidelobe_db": "-34", "sidelobe_db": "-20", "at_true_sidelobe_db": "-30"}])  # a true sidelobe below -30 dB is not judged
    assert len(low) == 1 and ("6", 100, 90.0, "standard") not in bands(low, "lobe_db")


# The first sidelobe on either side of the beam, matched by its place: the reconstruction has it when one of its lobes
# lies within half a beamwidth of the true one; a lobe somewhere else does not count, and the end of the cut is no lobe
def test_first_sidelobes_matched_by_place():
    from sampling_study.pattern_measures import first_sidelobes, lobes
    x = np.pi * 5 * np.sin(np.radians(ANGLE))
    sinc = lambda f: 20 * np.log10(np.maximum(np.abs(np.sinc(f * x / np.pi)), 1e-6))
    same = first_sidelobes(ANGLE, sinc(1), sinc(1))
    assert len(same) == 2 and all(e == pytest.approx(t) == pytest.approx(-13.26, abs=0.02) for t, e in same)
    assert all(e == pytest.approx(-13.26, abs=0.05) for _, e in first_sidelobes(ANGLE, sinc(1), sinc(0.8)))   # 4 degrees off: the same lobe
    assert all(np.isnan(e) for _, e in first_sidelobes(ANGLE, sinc(1), sinc(0.5)))                            # 18 degrees off: another lobe
    rising = np.where(np.abs(ANGLE) < 60, -12 * (ANGLE / 20.0) ** 2, -108 + (np.abs(ANGLE) - 60))             # one lobe, then a level that rises to the end of the cut
    assert np.isnan(lobes(ANGLE, rising)["sidelobe_db"])


# The number of nodes from which an error stays within its target, read between the tested numbers on a log scale,
# and the node spacing that goes with it on a cap of the sphere
def test_rule_crossing_and_spacing():
    from sampling_study.node_spacing_rule import crossing, spacing_deg
    assert crossing([100, 200, 400], [20.0, 10.0, 5.0], 10) == pytest.approx(200)
    assert crossing([100, 200, 400], [40.0, 20.0, 5.0], 10) == pytest.approx(200 * 2 ** 0.5)   # halfway between 200 and 400 on the log scales
    assert crossing([100, 200, 400], [5.0, 12.0, 5.0], 10) > 200                                # it has to stay within the target
    assert crossing([100, 200], [5.0, 4.0], 10) is None and crossing([100, 200], [50.0, 40.0], 10) is None   # met at the fewest nodes tested, or never
    assert spacing_deg(802, 90) == pytest.approx(np.degrees(np.sqrt(2 * np.pi / 802)))          # 5.07 degrees with every slot above the plane filled


# The comparisons of summary_of_comparisons.py: per group the mean errors, with a first sidelobe that is not resolved and a beamwidth
# that cannot be read counted as shares and left out of the means
def test_summary_of_a_comparison():
    from sampling_study.summary_of_comparisons import summary
    cases = [{"size": "4", "nodes": "100", "peak_db": "-0.2", "rmse_pct": "1.0"}, {"size": "4", "nodes": "100", "peak_db": "0.4", "rmse_pct": "3.0"}]
    cut = lambda width, a, b, true_b: {"size": "4", "nodes": "100", "true_width": "10", "width": width, "true_sidelobe_db": "-13", "sidelobe_db": "-12", "null_db": "-30",
                                      "true_first_a": "-13", "first_a": a, "true_first_b": true_b, "first_b": b}
    s = summary(cases, [cut("11", "-12", "nan", "-13"), cut("nan", "-14", "nan", "nan")])[("4", "100")]
    assert s["width_pct"] == pytest.approx(10) and s["width_failed"] == pytest.approx(0.5)
    assert s["first_db"] == pytest.approx(1.0) and s["unresolved"] == pytest.approx(1 / 3)   # three first sidelobes to judge, one not found
    assert s["peak_db"] == pytest.approx(0.3) and s["rmse_pct"] == pytest.approx(2.0) and s["cases"] == 2


# Beam-adaptive placement: n different slots, and the cone around the beam holds far more of them than with the
# farthest-first slots of the same number
def test_cone_placement_fills_the_beam_first():
    from backend.geom import sph2cart
    from sampling_study.simulate_measurements import _cone, _data, _filled, cone_deg
    pts = _data()[0]
    tp = {int(k): (float(t), float(p)) for k, (t, p) in zip(pts["slot_id"].ravel(), pts["slots"])}
    beam, alpha = np.array(sph2cart(30.0, 0.0)), cone_deg(8, 30.0)
    near = lambda ids: sum(np.degrees(np.arccos(np.clip(np.array(sph2cart(*tp[k])) @ beam, -1, 1))) <= alpha for k in ids)
    cone = _cone(150, 90, 30.0, 0.0, 8)
    assert len(set(cone)) == 150 and all(tp[k][0] <= 90 for k in cone)
    assert near(cone) >= 3 * near(_filled(150, 90))


def test_cone_aimed_off_the_beam():
    from backend.geom import sph2cart
    from sampling_study.simulate_measurements import aimed, true_hpbw
    assert aimed(30.0, 0.0, 5.0, 0) == pytest.approx((35.0, 0.0))  # a0 points away from the top
    for k in range(4):
        assert np.degrees(np.arccos(np.dot(sph2cart(*aimed(45.0, 45.0, 4.0, k)), sph2cart(45.0, 45.0)))) == pytest.approx(4.0)
    assert true_hpbw("taylor8x8_30") > true_hpbw(8)  # a taper widens the beam


def test_lobe_half_width_to_the_nulls_or_minus_15_db():
    from sampling_study.pattern_measures import main_lobe
    from sampling_study.simulate_measurements import ANGLE, lobe_half_width
    narrow = 20 * np.log10(np.abs(np.sinc(ANGLE / 10)) + 1e-6)  # first nulls at +-10 deg
    assert lobe_half_width(narrow, main_lobe(ANGLE, narrow)) == pytest.approx(10, abs=0.3)
    wide = -12 * (ANGLE / 40) ** 2  # no null on the cut; -15 dB at +-44.7 deg
    assert lobe_half_width(wide, main_lobe(ANGLE, wide)) == pytest.approx(40 * np.sqrt(15 / 12), abs=0.3)
