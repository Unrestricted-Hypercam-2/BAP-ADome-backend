# Checks the path of one frame: stored raw, checked against the active set, converted, reconstructed, and reconstructed again later.
import matplotlib
import numpy as np
import pytest

from backend.synthetic import beam_db, synthetic_frame
from backend.pipeline import process_frame, reconstruct_frame, reprocess_frame
from backend.plot import plot_dome
from backend.positions import load_positions
from backend.metrics import cubic_old, peak_error
from backend.storage import Storage

matplotlib.use("Agg")


@pytest.fixture(scope="module")
def positions():
    return load_positions("config/slots_old36.csv")


# A frame with two silent nodes: they are reported missing, the raw data is stored, the beam comes out where it was
def test_process_frame(positions, tmp_path):
    active = set(positions)
    data = synthetic_frame(positions, 30, 45, 20, missing=[3, 17])
    store = Storage(tmp_path / "t.db")
    session = store.new_session(positions, active)
    out = process_frame(data, positions, active, store, session, frame_id=1)
    assert out["missing"] == [3, 17]
    assert out["unexpected"] == [] and out["unknown"] == [] and out["off_slot"] == []
    assert len(out["received"]) == 34
    assert store.load_frame(session, 1) == data
    assert out["pattern"].shape == out["theta"].shape
    angle, _ = peak_error(out["pattern"], beam_db(out["theta"], out["phi"], 30, 45, 20), out["theta"], out["phi"])
    assert angle < 5


# Re-running a stored frame gives the same result as the live run, and can use another method
def test_reprocess_frame(positions, tmp_path):
    store = Storage(tmp_path / "t.db")
    session = store.new_session(positions, set(positions))
    live = process_frame(synthetic_frame(positions, 30, 45, 20), positions, set(positions), store, session, 7)
    again = reprocess_frame(store, session, 7)
    assert np.array_equal(again["pattern"], live["pattern"])
    other = reprocess_frame(store, session, 7, method=cubic_old)
    assert not np.array_equal(other["pattern"], live["pattern"])


# Nothing arrived: no pattern, everything missing, nothing crashes
def test_reconstruct_frame_empty(positions):
    out = reconstruct_frame({}, positions, set(positions))
    assert out["pattern"] is None
    assert out["missing"] == sorted(positions)


# Dome plot draws without error and returns the mesh for a colorbar
def test_plot_dome(positions):
    import matplotlib.pyplot as plt
    out = reconstruct_frame(synthetic_frame(positions, 30, 45, 20), positions, set(positions))
    ax = plt.figure().add_subplot(projection="polar")
    mesh = plot_dome(ax, out["theta"], out["phi"], out["pattern"], points=(out["point_theta"], out["point_phi"]))
    assert mesh is not None
    plt.close("all")


# Mean of 8 noisy frames: closer to the noise-free frame than any single one, spread per node about the noise,
# a node that skipped one frame is averaged over the other seven
def test_average_frames(positions):
    from backend.detector import total_power_db
    from backend.pipeline import average_frames
    frames = [synthetic_frame(positions, 30, 45, 20, noise_db=0.5, seed=s, missing=[3] if s == 0 else []) for s in range(8)]
    clean = synthetic_frame(positions, 30, 45, 20, noise_db=0)
    mean, spread = average_frames(frames)
    assert set(mean) == set(clean) and set(spread) == set(clean)
    truth = total_power_db([clean[p] for p in clean])
    err_mean = np.abs(total_power_db([mean[p] for p in clean]) - truth)
    err_one = np.abs(total_power_db([frames[1][p] for p in clean]) - truth)
    assert err_mean.mean() < err_one.mean() / 2
    assert 0.2 < np.median(list(spread.values())) < 0.8  # std of the summed power with 0.5 dB noise per antenna
    assert mean[3]["antenna_1_avg"] == pytest.approx(np.mean([f[3]["antenna_1_avg"] for f in frames[1:]]))


# The 3D view: the pattern as a solid shape whose distance from the origin is the power over 40 dB below the peak.
# It reaches out furthest in the beam direction, and stops at the outermost node
def test_lobe_surface(positions):
    from backend.plot import lobe_surface
    out = reconstruct_frame(synthetic_frame(positions, 30, 45, 20, noise_db=0), positions, set(positions))
    x, y, z, r = lobe_surface(out["theta"], out["phi"], out["pattern"], theta_max=out["point_theta"].max())
    assert r.min() >= 0 and r.max() == pytest.approx(1)
    i = np.unravel_index(np.argmax(r), r.shape)
    tip = np.array([x[i], y[i], z[i]])                                   # unit vector, since r is 1 there
    beam = np.array([np.sin(np.radians(30)) * np.cos(np.radians(45)), np.sin(np.radians(30)) * np.sin(np.radians(45)), np.cos(np.radians(30))])
    assert np.degrees(np.arccos(tip @ beam)) <= 4
    assert np.degrees(np.arccos(np.clip(z / np.maximum(np.sqrt(x**2 + y**2 + z**2), 1e-12), -1, 1)))[r > 0].max() <= out["point_theta"].max() + 1e-6


# The line under every pattern title: test frequency and what the power is, as requirement 18 asks
def test_frame_caption():
    from backend.plot import frame_caption
    assert frame_caption(28) == "28 GHz, total power of both polarisations"
    assert frame_caption(26.5) == "26.5 GHz, total power of both polarisations"
    assert frame_caption(None) == "frequency not recorded, total power of both polarisations"


# Cut through the peak: the RBF curve along phi = 45 peaks at theta +30 for a beam pointing at (30, 45),
# and the measured points near that plane are drawn
def test_plot_cut(positions):
    import matplotlib.pyplot as plt
    from backend.plot import plot_cut
    from backend.metrics import rbf
    out = reconstruct_frame(synthetic_frame(positions, 30, 45, 20, noise_db=0), positions, set(positions))
    th, ph, v = out["point_theta"], out["point_phi"], out["values_db"]
    fig, ax = plt.subplots(subplot_kw={"projection": "polar"})  # polar line plot: angle is theta along the cut, radius is dB
    plot_cut(ax, {"RBF": lambda qt, qp: rbf(th, ph, v, qt, qp)}, th, ph, v, phi0=45)
    x, y = ax.lines[0].get_xdata(), ax.lines[0].get_ydata()
    assert abs(np.degrees(x[np.nanargmax(y)]) - 30) <= 3
    assert np.isnan(y[np.abs(np.degrees(x)) > th.max() + 1]).all()  # no curve beyond the outermost node: that would be a guess
    assert ax.get_rmax() - ax.get_rmin() == 40 and ax.get_rmax() == 0  # the 0.1 dB overshoot of the fit does not add a ring
    assert len(ax.collections[0].get_offsets()) >= 3  # some nodes lie within 10 degrees of the cut plane
    plt.close(fig)


# The same cut on ordinary axes is a graph: angle from the top across in degrees, power up over the same 40 dB range
def test_plot_cut_as_graph(positions):
    import matplotlib.pyplot as plt
    from backend.plot import plot_cut
    from backend.metrics import rbf
    out = reconstruct_frame(synthetic_frame(positions, 30, 45, 20, noise_db=0), positions, set(positions))
    th, ph, v = out["point_theta"], out["point_phi"], out["values_db"]
    fig, ax = plt.subplots()
    plot_cut(ax, {"RBF": lambda qt, qp: rbf(th, ph, v, qt, qp)}, th, ph, v, phi0=45, truth=lambda qt, qp: rbf(th, ph, v, qt, qp))
    x, y = ax.lines[1].get_xdata(), ax.lines[1].get_ydata()   # line 0 is the true pattern
    assert abs(x[np.nanargmax(y)] - 30) <= 3 and x.min() == -90 and x.max() == 90   # degrees, not radians
    assert ax.get_ylim() == (-40, 0) and "degrees" in ax.get_xlabel() and "dB" in ax.get_ylabel()
    assert len(ax.collections[0].get_offsets()) >= 3
    plt.close(fig)

