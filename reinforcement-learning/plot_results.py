"""Plots reward-vs-episode curves for all methods and writes summary stats."""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

SEEDS = [1, 2, 3, 5, 8]
METHODS = [("reinforce", "REINFORCE", "#2a78d6"),
           ("baseline", "REINFORCE + baseline V(s)", "#eb6834"),
           ("a3c", "A3C", "#1baf7a")]
WIN = 50          # moving-average window (episodes)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "lines.linewidth": 1.6, "legend.frameon": False,
    "figure.facecolor": "white", "axes.facecolor": "#fcfcfb",
})


def smooth(x, w=WIN):
    c = np.cumsum(np.insert(x, 0, 0.0))
    out = np.empty_like(x, dtype=float)
    for i in range(len(x)):
        lo = max(0, i - w + 1)
        out[i] = (c[i + 1] - c[lo]) / (i + 1 - lo)
    return out


def load(method):
    return np.stack([np.load(os.path.join(RES, method, f"seed_{s}.npy")) for s in SEEDS])


def runtime(method, seed):
    with open(os.path.join(RES, method, f"seed_{seed}.log")) as f:
        m = re.search(r"done in (\d+)s", f.read())
    return int(m.group(1)) if m else float("nan")


data = {m: load(m) for m, _, _ in METHODS}
ep = np.arange(1, 5001)

# ---- Figure 1: per-method panels, one thin line per seed + mean -----------
fig, axes = plt.subplots(1, 3, figsize=(10, 3.0), sharey=True)
for ax, (m, name, col) in zip(axes, METHODS):
    sm = np.stack([smooth(r) for r in data[m]])
    for s, row in zip(SEEDS, sm):
        ax.plot(ep, row, color=col, alpha=0.35, lw=0.9)
        ax.annotate(f"s{s}", (5000, row[-1]), xytext=(2, 0), textcoords="offset points",
                    fontsize=6.5, color=INK2, va="center")
    ax.plot(ep, sm.mean(0), color=col, lw=2.0, label="mean of 5 seeds")
    ax.set_title(name, fontsize=10, color=INK)
    ax.set_xlabel("Episode")
    ax.set_xlim(0, 5000); ax.set_ylim(0, 1050)
axes[0].set_ylabel(f"Episode reward ({WIN}-ep moving avg)")
axes[0].legend(loc="upper left", fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "per_method_seeds.png"), dpi=200)
plt.close(fig)

# ---- Figure 2: comparison of means with +/- 1 std band across seeds -------
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for m, name, col in METHODS:
    sm = np.stack([smooth(r) for r in data[m]])
    mu, sd = sm.mean(0), sm.std(0)
    ax.fill_between(ep, np.clip(mu - sd, 0, None), np.clip(mu + sd, None, 1000),
                    color=col, alpha=0.15, lw=0)
    ax.plot(ep, mu, color=col, label=name)
ax.set_xlabel("Episode")
ax.set_ylabel(f"Episode reward ({WIN}-ep moving avg)")
ax.set_xlim(0, 5000); ax.set_ylim(0, 1050)
ax.set_title("InvertedPendulum-v4: mean over seeds {1,2,3,5,8}, band = ±1 std",
             fontsize=10, color=INK)
ax.legend(loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "comparison.png"), dpi=200)
plt.close(fig)

# ---- Summary statistics -----------------------------------------------------
summary = {}
for m, name, _ in METHODS:
    raw = data[m]
    sm = np.stack([smooth(r) for r in raw])
    first = []
    for row in sm:
        idx = np.where(row >= 500)[0]
        first.append(int(idx[0]) + 1 if len(idx) else None)
    summary[m] = {
        "name": name,
        "last500_mean_per_seed": [float(x) for x in raw[:, -500:].mean(1)],
        "last500_mean": float(raw[:, -500:].mean()),
        "last500_std_across_seeds": float(raw[:, -500:].mean(1).std()),
        "auc_mean": float(raw.mean()),
        "episodes_to_avg500": first,
        "frac_last500_at_1000": float((raw[:, -500:] >= 1000).mean()),
        "total_env_steps_per_seed": [int(x) for x in raw.sum(1)],
        "runtime_s": [runtime(m, s) for s in SEEDS],
    }
with open(os.path.join(FIG, "summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary, indent=2))
