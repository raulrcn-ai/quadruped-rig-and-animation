"""Graph of dump_motion.py: joint angles, their speed, and the path of the toe, with the marks as dots.  python motion_graph.py <motion.json> <ref.json> <out.png>"""
import json, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R, ref = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); f = np.array([r["f"] for r in R]); fig, ax = plt.subplots(3, 2, figsize=(16, 12))
for c, t in enumerate(("front", "hind")):
    for k in [k for k in R[0][t] if not isinstance(R[0][t][k], list)]:
        v = np.array([r[t][k] for r in R]); ax[0, c].plot(f, v, label=k); ax[1, c].plot(f, np.gradient(v, f), label=k)
    for n in ("tip", "fet", "j2", "j1", "root"): p = np.array([r[t][n] for r in R]); ax[2, c].plot(p[:, 0], p[:, 1], ".-", ms=3, label=n)
    for n in ("tip", "fet", "hock"): p = np.array([ref[t][str(i)][n] for i in range(1, len(ref[t]) + 1)]); ax[2, c].plot(p[:, 0], p[:, 1], "kx", ms=4)
    ax[0, c].set_title(t + " angles"); ax[1, c].set_title("deg / frame"); ax[2, c].set_aspect("equal")
    for a in ax[:2, c]: a.grid(alpha=.4); a.legend(fontsize=7); a.set_xticks(range(1, 20))
plt.tight_layout(); plt.savefig(sys.argv[3], dpi=70)
