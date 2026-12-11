"""Draw a source-audited workflow and placement-space figure; no performance data."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).with_name("finagentops_scope.pdf")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(10, 4.7))
ax.set_xlim(0, 10)
ax.set_ylim(0, 4.8)
ax.axis("off")

INK = "#17324D"
BLUE = "#2471A3"
LIGHT = "#EAF2F8"
GREEN = "#4B8060"


def node(x, y, width, label, color=BLUE, fontsize=9.6):
    ax.add_patch(FancyBboxPatch(
        (x, y), width, .38, boxstyle="round,pad=0.025,rounding_size=0.05",
        linewidth=.9, edgecolor=color, facecolor="white"))
    ax.text(x + width / 2, y + .19, label, ha="center", va="center",
            fontsize=fontsize, color=INK)


def arrow(start, end, color="#536878", linewidth=1.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=9,
                                 linewidth=linewidth, color=color,
                                 connectionstyle="arc3,rad=0"))


def panel(x, title):
    ax.add_patch(FancyBboxPatch(
        (x, 1.15), 3.04, 2.5, boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.0, edgecolor="#B8C7D3", facecolor="#FBFCFD"))
    ax.text(x + 1.52, 3.39, title, ha="center", va="center",
            fontsize=11.3, weight="bold", color=INK)


ax.text(5, 4.48, "Trace-derived workflows and placement space", ha="center",
        va="center", fontsize=13, weight="bold", color=INK)
ax.text(5, 4.12,
        "403 conformant runs from a generated 500-run benchmark; traces are synthetic, not production",
        ha="center", va="center", fontsize=9.5, color="#4C5B67")

# Sequential workflow: research -> analyze -> summarize (3 audited tasks).
panel(.2, "Sequential · n = 170")
seq_x = [.43, 1.34, 2.25]
for xx, label in zip(seq_x, ("Research", "Analyze", "Summarize")):
    node(xx, 2.28, .70, label, fontsize=8.8)
arrow((1.14, 2.47), (1.31, 2.47))
arrow((2.05, 2.47), (2.22, 2.47))
ax.text(1.72, 1.62, "3-task chain", ha="center", va="center", fontsize=9.5, color="#394B59")

# Supervisor workflow: plan -> research -> code -> review -> aggregate (5 tasks).
panel(3.48, "Supervisor · n = 113")
sup_x = [3.65, 4.22, 4.79, 5.36, 5.93]
for xx, label in zip(sup_x, ("Plan", "Res.", "Code", "Rev.", "Agg.")):
    node(xx, 2.28, .46, label, fontsize=8.4)
for left, right in zip(sup_x[:-1], sup_x[1:]):
    arrow((left + .46, 2.47), (right - .02, 2.47))
ax.text(5, 1.62, "5-task chain", ha="center", va="center", fontsize=9.5, color="#394B59")

# Parallel workflow: split -> three workers -> merge (5 audited tasks).
panel(6.76, "Parallel · n = 120")
node(6.96, 2.30, .62, "Split", color=BLUE, fontsize=8.8)
for yy, label in ((2.85, "Worker A"), (2.30, "Worker B"), (1.75, "Worker C")):
    node(8.02, yy, .75, label, color=GREEN, fontsize=8.2)
node(9.05, 2.30, .62, "Merge", color=BLUE, fontsize=8.8)
for yy in (3.04, 2.49, 1.94):
    arrow((7.58, 2.49), (8.00, yy))
    arrow((8.78, yy), (9.03, 2.49))
ax.text(8.28, 1.62, "5-task split / merge", ha="center", va="center", fontsize=9.5, color="#394B59")

# The count is a raw assignment bound before any feasibility restrictions.
ax.add_patch(FancyBboxPatch(
    (.2, .28), 9.6, .70, boxstyle="round,pad=0.04,rounding_size=0.06",
    linewidth=.9, edgecolor=BLUE, facecolor=LIGHT))
ax.text(5, .70, r"$N$ tasks across $M$ sites give $M^N$ unconstrained task-to-site assignments",
        ha="center", va="center", fontsize=10.3, weight="bold", color=INK)
ax.text(5, .43, r"Site-count evaluation: $M\in\{3,5,8,10,15,20,50\}$; $M=3$ is the historical reference",
        ha="center", va="center", fontsize=9.2, color="#394B59")

fig.tight_layout(pad=.2)
fig.savefig(OUT, bbox_inches="tight")
print(OUT)
