# Teaching figures for docs/data_processing.md: one simulated measurement followed through every processing step,
# from the raw ADC counts of the nodes to the pattern and its beamwidth. python scripts/explain_processing.py [folder]
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from backend.calibration import offsets_from_frame
from backend.detector import ADC_MAX, counts_to_dbm, dbm_to_counts, total_power_db
from backend.interpolation import METHODS, rbf
from backend.metrics import hemisphere_grid, peak_error, rms_error_db
from backend.plot import plot_dome
from backend.positions import load_positions, locate
from backend.synthetic import beam_db, draw_node_errors, synthetic_frame

out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/figures")
T0, P0, N, PEAK = 25, 60, 20, -10          # antenna under test: 30 degree beam at theta 25, phi 60, peak -10 dBm at the nodes
INK, A1, A2, SUM = "#222222", "#2a78d6", "#eda100", "#1baf7a"

# The measurement: 36 nodes, each with its own gain error, and a calibration frame of a wide reference antenna
pos = load_positions("config/slots_old36.csv")
node_err, chan_err = draw_node_errors(pos, node_db=2.0, channel_db=0.5, seed=3)
antenna = lambda t, p: np.maximum(beam_db(t, p, T0, P0, N), -28)  # 28 dB below the peak everywhere else, so every reading stays in the detector's range
reference = lambda t, p: beam_db(t, p, 0, 0, 2)
frame = synthetic_frame(pos, peak_dbm=PEAK, seed=1, pattern=antenna, node_offsets=node_err, channel_offsets=chan_err)
cal_frame = synthetic_frame(pos, peak_dbm=PEAK, seed=2, pattern=reference, node_offsets=node_err, channel_offsets=chan_err, pol_split=0.5)

# The processing, the same calls as backend/pipeline.py
ids = sorted(frame)
c1 = np.array([frame[p]["antenna_1_avg"] for p in ids]); c2 = np.array([frame[p]["antenna_2_avg"] for p in ids])  # step 1: raw counts
d1, d2 = counts_to_dbm(c1), counts_to_dbm(c2)                                                                 # step 2: counts to dBm
located, _ = locate(frame, pos)
by_id = {r["pogo_ID"]: i for i, r in enumerate(located)}
total = total_power_db(located)[[by_id[p] for p in ids]]                                                       # step 3: the two antennas summed
offsets = offsets_from_frame(cal_frame, {p: PEAK + float(reference(*pos[p])) for p in pos})                    # step 4: calibration
off = np.array([offsets[p] for p in ids]); cal = total - off
th = np.array([pos[p][0] for p in ids]); ph = np.array([pos[p][1] for p in ids])                               # step 5: positions
gt, gp = hemisphere_grid(1)
est_raw, est = rbf(th, ph, total, gt, gp), rbf(th, ph, cal, gt, gp)                                            # step 6: interpolation
truth = PEAK + antenna(gt, gp)

# Step 1: what the nodes send
fig, ax = plt.subplots(figsize=(11, 3.8), layout="constrained")
x = np.arange(len(ids))
ax.bar(x - 0.2, c1, 0.4, color=A1, label="Antenna 1"); ax.bar(x + 0.2, c2, 0.4, color=A2, label="Antenna 2")
ax.set_xticks(x); ax.set_xticklabels(ids, fontsize=8); ax.set_xlabel("Node position (pogo ID)"); ax.set_ylabel("ADC reading (counts, 0 to 4095)")
ax.set_ylim(0, ADC_MAX * 0.75); ax.grid(axis="y", alpha=0.25); ax.legend(frameon=False, ncol=2)
ax.set_title("Step 1. What the hub receives: two ADC readings from each of the 36 nodes")
fig.savefig(out / "processing_1_counts.png", dpi=130); plt.close(fig)

# Step 2 and 3: counts to power, and the two antennas added
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2), layout="constrained", width_ratios=[1, 1.5])
line = np.linspace(-45, 0, 50)
a.plot(line, dbm_to_counts(line), color=INK, lw=1.5, label="Detector model (a straight line)")
a.scatter(d1, c1, color=A1, s=22, zorder=3, label="Antenna 1 readings"); a.scatter(d2, c2, color=A2, s=22, zorder=3, label="Antenna 2 readings")
a.set_xlabel("Power at the detector (dBm)"); a.set_ylabel("ADC reading (counts)"); a.grid(alpha=0.25); a.legend(frameon=False, fontsize=9)
a.set_title("Step 2. The detector line turns counts into power", fontsize=10)
b.plot(x, d1, "o", color=A1, ms=4, label="Antenna 1"); b.plot(x, d2, "o", color=A2, ms=4, label="Antenna 2")
b.plot(x, total, "s", color=SUM, ms=5, label="Total: the two powers added")
b.set_xticks(x); b.set_xticklabels(ids, fontsize=7); b.set_xlabel("Node position (pogo ID)"); b.set_ylabel("Power (dBm)"); b.grid(alpha=0.25)
b.legend(frameon=False, fontsize=9, ncol=3); b.set_title("Step 3. Power per antenna, and the total per node", fontsize=10)
fig.savefig(out / "processing_2_power.png", dpi=130); plt.close(fig)

# Step 4: calibration
fig, ax = plt.subplots(figsize=(11, 3.8), layout="constrained")
ax.bar(x, off, 0.6, color=SUM, label="Offset found by the calibration measurement")
ax.plot(x, [node_err[p] for p in ids], "o", color=INK, ms=5, label="Gain error the simulation gave this node")
ax.axhline(0, color=INK, lw=0.8); ax.set_xticks(x); ax.set_xticklabels(ids, fontsize=8)
ax.set_xlabel("Node position (pogo ID)"); ax.set_ylabel("Correction (dB)"); ax.grid(axis="y", alpha=0.25); ax.legend(frameon=False)
ax.set_title("Step 4. Calibration: one correction per node, measured with a known reference antenna")
fig.savefig(out / "processing_3_calibration.png", dpi=130); plt.close(fig)

# Step 5 and 6: positions, then interpolation, next to the true pattern
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.8), subplot_kw={"projection": "polar"}, layout="constrained")
lim = {"vmin": PEAK - 40, "vmax": PEAK}
plot_dome(axes[0], gt, gp, np.full(gt.shape, np.nan), title="Step 5. The 36 values at their positions", **lim)
axes[0].scatter(np.radians(ph), th, c=cal, cmap="viridis", s=70, edgecolor="black", linewidth=0.6, zorder=3, **lim)
plot_dome(axes[1], gt, gp, np.maximum(est, PEAK - 40), points=(th, ph), title="Step 6. Interpolated between the nodes (RBF)", **lim)
mesh = plot_dome(axes[2], gt, gp, np.maximum(truth, PEAK - 40), title="For comparison: the true pattern", **lim)
fig.supxlabel("The dome seen from above. Centre: straight up. Rings: 30, 60 and 90 degrees from the top (theta). Around the rim: the direction (phi, degrees)", fontsize=9)
fig.colorbar(mesh, ax=axes, label="Received power (dBm)", shrink=0.8, pad=0.02)
fig.savefig(out / "processing_4_pattern.png", dpi=130); plt.close(fig)

# Step 7: what is read from the pattern, on the cut through the peak
i, j = np.unravel_index(np.argmax(est), est.shape)
t_pk, p_pk = gt[i, j], gp[i, j]
s = np.linspace(-90, 90, 721); ct, cp = np.abs(s), np.where(s >= 0, p_pk, (p_pk + 180) % 360)
cut, cut_raw, cut_true = rbf(th, ph, cal, ct, cp), rbf(th, ph, total, ct, cp), PEAK + antenna(ct, cp)
inside = np.abs(s) <= th.max()                               # beyond the outermost node the curve is a guess
top = cut[inside].max(); above = s[inside & (cut >= top - 3)]
fig, ax = plt.subplots(figsize=(10, 4.4), layout="constrained")
ax.plot(s, cut_true, color=INK, lw=2, label="True pattern")
ax.plot(s[inside], cut_raw[inside], "--", color=A2, lw=1.5, label="Reconstructed without calibration")
ax.plot(s[inside], cut[inside], color=SUM, lw=2, label="Reconstructed with calibration")
ax.axhline(top - 3, color="gray", lw=0.8); ax.text(-88, top - 2.7, "3 dB below the peak", fontsize=9, color="gray")
ax.annotate("", (above[0], top - 3), (above[-1], top - 3), arrowprops={"arrowstyle": "<->", "color": INK})
ax.text((above[0] + above[-1]) / 2, top - 5.2, f"beamwidth {above[-1] - above[0]:.0f} degrees", ha="center", fontsize=10)
ax.axvline(t_pk, color="gray", lw=0.8, ls=":"); ax.text(t_pk + 1, PEAK - 38, f"peak at {t_pk:.0f} degrees", fontsize=9, color="gray")
ax.set_xlim(-90, 90); ax.set_ylim(PEAK - 40, PEAK + 4); ax.grid(alpha=0.25); ax.legend(frameon=False, loc="lower left")
ax.set_xlabel(f"Angle from the top along the cut (degrees); positive towards phi = {p_pk:.0f}, negative towards phi = {(p_pk + 180) % 360:.0f}")
ax.set_ylabel("Received power (dBm)"); ax.set_title("Step 7. Reading the result: the cut through the peak gives the beam direction and the beamwidth")
fig.savefig(out / "processing_5_cut.png", dpi=130); plt.close(fig)

# Step 6 in more depth: the same 36 values given to each of the five methods, next to the true pattern
PLAIN = {"Old cubic": "Method of the previous dome (cubic)", "RBF": "RBF, the method we use", "SH fit": "Spherical-harmonic fit",
         "Slepian": "Slepian fit", "Lobe+RBF": "Beam model plus RBF"}
fig, axes = plt.subplots(2, 3, figsize=(12.5, 8.4), subplot_kw={"projection": "polar"}, layout="constrained")
mesh = plot_dome(axes[0, 0], gt, gp, np.maximum(truth, PEAK - 40), title="The true pattern", **lim)
method_err = {}
for ax, (name, f) in zip(axes.flat[1:], METHODS.items()):
    e = f(th, ph, cal, gt, gp)
    method_err[name] = rms_error_db(e, truth, gt, floor=PEAK - 40, theta_max=th.max(), above_db=20)
    plot_dome(ax, gt, gp, np.clip(e, PEAK - 40, PEAK), points=(th, ph), title=f"{PLAIN[name]}\nerror in the main beam {method_err[name]:.1f} dB", **lim)
for ax in axes.flat:
    ax.title.set_fontsize(10)
fig.colorbar(mesh, ax=axes, label="Received power (dBm)", shrink=0.6, pad=0.02)
fig.get_layout_engine().set(h_pad=0.2)
fig.suptitle("Five ways to fill in between the same 36 measured values", fontsize=13)
fig.supxlabel("The dome seen from above. White dots: the nodes. Rings: 30, 60 and 90 degrees from the top", fontsize=9)
fig.savefig(out / "processing_6_methods.png", dpi=130); plt.close(fig)

# The numbers the document quotes: one node near the beam followed through every step, and the end result
k = int(np.argmax(cal)); p = ids[k]
print(f"node at pogo {p}: theta {th[k]:.1f}, phi {ph[k]:.1f}")
print(f"  counts {c1[k]} and {c2[k]} -> {d1[k]:.2f} and {d2[k]:.2f} dBm -> total {total[k]:.2f} dBm")
print(f"  offset {off[k]:+.2f} dB (true gain error {node_err[p]:+.2f}) -> calibrated {cal[k]:.2f} dBm, true level {PEAK + float(antenna(th[k], ph[k])):.2f} dBm")
print(f"offsets: RMS difference from the true node errors {np.sqrt(np.mean((off - [node_err[q] for q in ids]) ** 2)):.2f} dB")
for name, e in (("without calibration", est_raw), ("with calibration", est)):
    print(f"{name}: main-lobe RMS error {rms_error_db(e, truth, gt, floor=PEAK - 40, theta_max=th.max(), above_db=20):.2f} dB, "
          f"beam direction off by {peak_error(e, truth, gt, gp)[0]:.1f} degrees")
print(f"peak found at theta {t_pk:.0f}, phi {p_pk:.0f} (true {T0}, {P0}); beamwidth on the cut {above[-1] - above[0]:.0f} degrees")
print("error in the main beam per method: " + ", ".join(f"{n} {e:.2f} dB" for n, e in method_err.items()))
