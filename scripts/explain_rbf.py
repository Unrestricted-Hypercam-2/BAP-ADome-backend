# Teaching figure for docs/guide.md: 36 measured values of a 20 degree beam, and what the old cubic and RBF draw
# between them along a cut through the beam. python scripts/explain_rbf.py [output.png]
import sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from backend.detector import total_power_db
from backend.interpolation import cubic_old, rbf
from backend.positions import load_positions, locate
from backend.synthetic import beam_db, synthetic_frame

N = 45  # cos^45, a 20 degree beam
pos = load_positions("config/slots_old36.csv")
located, _ = locate(synthetic_frame(pos, 30, 45, N, noise_db=0.0), pos)
th = np.array([r["theta_deg"] for r in located]); ph = np.array([r["phi_deg"] for r in located])
vals = total_power_db(located)

s = np.linspace(-80, 80, 321)                       # angle along the cut: negative = the far side of the top
ct, cp = np.abs(s), np.where(s >= 0, 45.0, 225.0)   # the cut runs through the top and through the beam at phi 45
truth = beam_db(ct, cp, 30, 45, N)
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.3), layout="constrained")
a.scatter(th * np.cos(np.radians(ph)), th * np.sin(np.radians(ph)), c=vals, cmap="viridis", s=70, vmin=-30, vmax=0)
a.plot([-80 * np.cos(np.radians(45)), 80 * np.cos(np.radians(45))], [-80 * np.sin(np.radians(45)), 80 * np.sin(np.radians(45))], "k--", lw=1)
a.set_title("What the dome measures: 36 nodes, seen from above\n(colour = received power, dashed = the cut on the right)", fontsize=10)
a.set_aspect("equal"); a.set_xlabel("degrees from the top, x direction"); a.set_ylabel("degrees from the top, y direction")
b.plot(s, truth, color="black", lw=2, label="True pattern")
near = np.abs(((ph - 45 + 90) % 180) - 90) < 12  # nodes close to the cut line
b.scatter(np.where(np.cos(np.radians(ph[near] - 45)) > 0, th[near], -th[near]), np.maximum(vals[near], -40), color="black", zorder=5, s=30, label="Nodes near the cut")
b.plot(s, np.maximum(cubic_old(th, ph, vals, ct, cp), -40), color="#2a78d6", lw=1.8, label="Old cubic")
b.plot(s, np.maximum(rbf(th, ph, vals, ct, cp), -40), color="#1baf7a", lw=1.8, label="RBF")
b.set_ylim(-40, 3); b.set_xlabel("Angle along the cut (degrees, 0 = top of the dome)"); b.set_ylabel("Power relative to the peak (dB)")
b.set_title("The pattern along the cut: what each method draws between the nodes", fontsize=10); b.grid(alpha=0.25); b.legend(frameon=False)
out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/figures/rbf_explained.png")
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=120)
print(f"wrote {out}; open it to see the figure")
