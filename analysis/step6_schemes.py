# Step 6: the dome's own slots against three ways of placing the nodes freely (Fibonacci, spiral, igloo), and how many
# nodes a denser dome would need for the antennas that 747 slots are too few for. From the three files of step 4.
#   python -m analysis.step6_schemes
# Writes to analysis/figures: schemes.png, table_schemes.md, table_denser.md, table_old_new.md
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis.step5_figures import NAME, TARGET

OUT = Path("analysis/figures")
LABEL = {"slots": "slots of the panels (ours)", "fibonacci": "Fibonacci", "spiral": "spiral", "igloo": "igloo"}
STYLE = {"slots": ("k", "o-"), "fibonacci": ("#0072B2", "s--"), "spiral": ("#E69F00", "^--"), "igloo": ("#009E73", "D--")}
KEYS = ["rmse_pct", "width_pct", "sidelobe_db", "peak_db"]
DOME_SR = 2 * np.pi * (1 - np.cos(np.radians(116.75)))  # the part of the sphere the dome covers, steradians


# Mean errors of every (scheme, size, nodes) in the three files of step 4; a file without a scheme column is the slots
def means():
    cases = {}
    for name in ("cases.csv", "cases_schemes.csv", "cases_denser.csv"):
        for r in csv.DictReader(open(f"analysis/data/{name}")):
            width = np.nanmean([float(r["width_along_pct"]), float(r["width_across_pct"])])
            cases.setdefault((r.get("scheme", "slots"), int(float(r["size"])), int(float(r["nodes"]))), []).append(
                [float(r["rmse_pct"]), width, float(r["sidelobe_db"]), abs(float(r["peak_db"]))])
    return {k: dict(zip(KEYS, np.nanmean(v, axis=0))) for k, v in cases.items()}


# Fewest nodes from which all three targets are met, at that number and every larger one of the scheme; None if never
def needed(m, scheme, size):
    nodes = sorted(n for s, z, n in m if s == scheme and z == size)
    ok = [all(m[(scheme, size, n)][k] <= TARGET[k] for k in TARGET) for n in nodes]
    return next((nodes[i] for i in range(len(nodes)) if all(ok[i:])), None), nodes[-1]


if __name__ == "__main__":
    m = means()
    sizes = sorted({z for k, z, _ in m if k == "fibonacci"})  # the arrays the free placements were run for

    lines = ["| Antenna | " + " | ".join(LABEL.values()) + " |", "|---|" + "---|" * len(LABEL)]
    for size in sizes:
        cells = []
        for scheme in LABEL:
            first, last = needed({k: v for k, v in m.items() if k[2] <= 747}, scheme, size)
            cells.append(str(first) if first else f"more than {last}")
        lines.append(f"| {size}x{size} | " + " | ".join(cells) + " |")
    (OUT / "table_schemes.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines), "\n")

    lines = ["| Antenna | Nodes needed, Fibonacci placement | Distance between nodes | Fails at 747 |", "|---|---|---|---|"]
    for size in sizes:
        first, last = needed(m, "fibonacci", size)
        fails = ", ".join(NAME[k] for k in TARGET if m[("fibonacci", size, 747)][k] > TARGET[k]) or "nothing"
        lines.append(f"| {size}x{size} | {first or f'more than {last}'} | {f'{np.degrees(np.sqrt(DOME_SR / first)):.1f}°' if first else ''} | {fails} |")
    (OUT / "table_denser.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines))

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200, "savefig.bbox": "tight"})
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True)
    for col, size in enumerate((6, 8, 10)):
        for row, (key, label) in enumerate((("width_pct", "Beamwidth error (%)"), ("sidelobe_db", "Sidelobe level error (dB)"))):
            ax = axes[row, col]
            for scheme, (colour, mark) in STYLE.items():
                nodes = sorted(n for s, z, n in m if s == scheme and z == size and 100 <= n <= 747)
                ax.plot(nodes, [m[(scheme, size, n)][key] for n in nodes], mark, color=colour, label=LABEL[scheme], ms=4, lw=2 if scheme == "slots" else 1.2)
            ax.axhline(TARGET[key], color="0.4", ls=":", lw=1)
            ax.set_ylim(bottom=0); ax.set_xticks([100, 300, 500, 747])
            if row == 0:
                ax.set_title(f"{size}x{size} array")
            else:
                ax.set_xlabel("Number of nodes")
            if col == 0:
                ax.set_ylabel(label)
    axes[0, 2].legend(frameon=False, fontsize=9)
    fig.suptitle("The slots of the panels against three free placements", y=0.98)
    fig.savefig(OUT / "schemes.png"); plt.close(fig)

    # the previous dome against the new one with the same 36 nodes and the same interpolation (asked by a supervisor)
    rows = list(csv.DictReader(open("analysis/data/cases_old_new.csv")))
    kinds = {"old": "previous dome, 36 positions", "newtop": "new dome, 36 slots within the same reach", "new": "new dome, 36 slots over the whole dome"}
    value = lambda r, k: np.nanmean([float(r["width_along_pct"]), float(r["width_across_pct"])]) if k == "width_pct" else abs(float(r[k]))
    lines = ["| Antenna | Measure | " + " | ".join(kinds.values()) + " |", "|---|---|---|---|---|"]
    for size in sorted({r["size"] for r in rows}, key=int):
        for k, unit in (("width_pct", "%"), ("sidelobe_db", "dB"), ("peak_db", "dB"), ("rmse_pct", "%")):
            lines.append(f"| {size}x{size} | {k.split('_')[0]} | " + " | ".join(f"{np.nanmean([value(r, k) for r in rows if r['scheme'] == s and r['size'] == size]):.2f} {unit}" for s in kinds) + " |")
    (OUT / "table_old_new.md").write_text("\n".join(lines) + "\n"); print("\n" + "\n".join(lines))
