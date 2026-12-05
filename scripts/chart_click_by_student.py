"""Per-student phishing click rate (v3.1 corpus, 32-student B.Tech CS cohort), grouped by year,
plus the 8am->4pm change.
Read-only: data/simulation_results_v3.csv  ->  charts/v3_click_by_student.png

    .venv/Scripts/python.exe scripts/chart_click_by_employee.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.scenarios import YEAR_GROUPS  # noqa: E402

DEPTS = list(YEAR_GROUPS.keys())
COLORS = ["#2563eb", "#0d9488", "#d97706", "#db2777"]

r = pd.read_csv(ROOT / "data" / "simulation_results_v3.csv",
                usecols=["agent_id", "actual_class", "workday_hour", "decision"])
ph = r[r.actual_class == 1].assign(c=lambda d: (d.decision == "clicked").astype(float))
overall = ph.groupby("agent_id").c.mean() * 100
by_hour = ph.groupby(["agent_id", "workday_hour"]).c.mean().unstack() * 100
delta = by_hour[by_hour.columns.max()] - by_hour[by_hour.columns.min()]
mean_all = ph.c.mean() * 100

# agent_id "stu_<year 1-4><student 1-8>" (src/scenarios.py build_student_agents)
ids = sorted(overall.index, key=lambda a: (int(a[4]), int(a[5])))
dept_of = {a: int(a[4]) - 1 for a in ids}

# y positions with a gap between departments, top to bottom
ys, y, prev = {}, 0.0, None
for a in ids:
    if prev is not None and dept_of[a] != prev:
        y += 0.9
    ys[a] = -y
    y += 1
    prev = dept_of[a]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 10), sharey=True,
                              gridspec_kw={"width_ratios": [3.2, 1.3], "wspace": 0.06})
for a in ids:
    col = COLORS[dept_of[a]]
    ax.barh(ys[a], overall[a], color=col, height=0.78)
    ax.text(overall[a] + 0.6, ys[a], f"{overall[a]:.1f}%", va="center", fontsize=9.5, color="#333")
    ax2.barh(ys[a], delta[a], color=col, height=0.78, alpha=0.85)
    ax2.text(delta[a] + (0.15 if delta[a] >= 0 else -0.15), ys[a], f"{delta[a]:+.1f}",
             va="center", ha="left" if delta[a] >= 0 else "right", fontsize=9, color="#333")

ax.axvline(mean_all, color="#111", ls="--", lw=1.2)
ax.text(mean_all, max(ys.values()) + 1.3, f"all students {mean_all:.1f}%", ha="center", fontsize=10)
ax.set_yticks([ys[a] for a in ids])
ax.set_yticklabels([f"Student {int(a[5])}" for a in ids], fontsize=9)
ax.set_xlim(0, 100)
ax.set_xlabel("Phishing click rate across the day, 8am–4pm (%)")
ax.set_title("Phishing click rate per simulated student", loc="left", fontsize=13, fontweight="bold")
ax2.axvline(0, color="#111", lw=0.8)
ax2.set_xlabel("Change, 8am → 4pm (pts)")
ax2.set_title("Change across the day", loc="left", fontsize=13, fontweight="bold")
lim = max(1.0, delta.abs().max()) * 1.6
ax2.set_xlim(min(-0.5, delta.min() * 1.6), lim)
for a_ in (ax, ax2):
    a_.spines[["top", "right"]].set_visible(False)
    a_.grid(axis="x", color="#e5e7eb", lw=0.8)
    a_.set_axisbelow(True)

# department labels on the left of each group
for d, name in enumerate(DEPTS):
    g = [ys[a] for a in ids if dept_of[a] == d]
    ax.text(-0.15, (max(g) + min(g)) / 2, name.replace(" (", "\n("), transform=ax.get_yaxis_transform(),
            ha="right", va="center", fontsize=10.5, fontweight="bold", color=COLORS[d])

fig.suptitle("v3.1 corpus · 798 phishing emails × 5 hours per student · 32 simulated B.Tech CS students, 4 years × 8",
             x=0.5, y=0.995, fontsize=10.5, color="#555")
fig.text(0.5, 0.005, "Starting suspicion threshold is the same for all 32 (four noticed cues to report); years differ in year-of-study cue penalty, "
         "perceived vulnerability, self-efficacy, sleep and course load (priors, docs/STUDENT_COHORT.md; not yet calibrated to human data).",
         ha="center", fontsize=9, color="#555")
out = ROOT / "charts" / "v3_click_by_student.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
print("wrote", out)
print(pd.DataFrame({"dept": [DEPTS[dept_of[a]] for a in ids], "click": overall[ids].round(1).values,
                    "delta": delta[ids].round(1).values}, index=ids).groupby("dept", sort=False)
      .agg(click=("click", "mean"), lo=("click", "min"), hi=("click", "max"), delta=("delta", "mean")).round(1).to_string())
