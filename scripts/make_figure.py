import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.join(os.path.dirname(__file__), "..")
S = json.load(open(os.path.join(ROOT, "results/summary.json")))
bp = S["by_pipeline"]
labels = list(bp.keys())
vals = [bp[k]["mismatch_pct"] for k in labels]
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.bar(labels, vals, color=["#c0392b" if v else "#7f8c8d" for v in vals])
for i, v in enumerate(vals):
    ax.text(i, v + 0.2, f"{v:.2f}%", ha="center", fontsize=9)
ax.set_ylabel("assets with grid mismatch (%)")
ax.set_ylim(0, max(vals) * 1.25 + 1)
plt.setp(ax.get_xticklabels(), rotation=12, ha="right", fontsize=9)
fig.tight_layout()
os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
fig.savefig(os.path.join(ROOT, "figures/fig1_by_pipeline.pdf"))
fig.savefig(os.path.join(ROOT, "figures/fig1_by_pipeline.png"), dpi=150)
print("figure done")
