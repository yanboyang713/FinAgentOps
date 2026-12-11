"""Draw a one-shot information-value schematic without empirical values."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).with_name("voi_decision_diagram.pdf")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(10, 2.5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 2.7)
ax.axis("off")

INK = "#17324D"
BLUE = "#2471A3"
LIGHT = "#EAF2F8"
GREEN = "#4B8060"


def box(x, y, width, label, edge=BLUE, fill="white", fontsize=10.5):
    ax.add_patch(FancyBboxPatch(
        (x, y), width, .42, boxstyle="round,pad=0.025,rounding_size=0.05",
        linewidth=1.0, edgecolor=edge, facecolor=fill))
    ax.text(x + width / 2, y + .21, label, ha="center", va="center",
            fontsize=fontsize, color=INK)


def arrow(x0, x1, y):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>",
                                 mutation_scale=10, linewidth=1.0, color="#536878"))


ax.text(.15, 2.38, "No signal", ha="left", va="center", weight="bold",
        fontsize=10.5, color=INK)
box(.15, 1.78, 1.55, r"Prior $b(z)$", fill=LIGHT)
box(3.55, 1.78, 2.15, r"Choose action $a$", fill=LIGHT)
box(7.55, 1.78, 2.15, r"Expected cost $C_0$", fill=LIGHT)
arrow(1.73, 3.5, 1.99)
arrow(5.73, 7.5, 1.99)

ax.text(.15, 1.42, "Buy one signal", ha="left", va="center", weight="bold",
        fontsize=10.5, color=INK)
box(.15, .83, 1.55, r"Prior $b(z)$", fill=LIGHT)
box(2.05, .83, 1.72, r"Inspect; pay $d$", edge=GREEN, fill="#F1F7F2", fontsize=9.7)
box(4.10, .83, 1.76, r"Observe $y$; update $b^y$", edge=GREEN, fill="#F1F7F2", fontsize=8.8)
box(6.20, .83, 1.38, r"Choose $a(y)$", fill=LIGHT, fontsize=9.8)
box(7.92, .83, 1.78, r"Operating cost $C_s$", fill=LIGHT, fontsize=9.2)
arrow(1.73, 2.00, 1.04)
arrow(3.80, 4.05, 1.04)
arrow(5.89, 6.15, 1.04)
arrow(7.61, 7.87, 1.04)

ax.text(5, .28, r"Gross VOI $= C_0-C_s$     ·     Net VOI $= C_0-C_s-d$",
        ha="center", va="center", fontsize=11, weight="bold", color=INK)

fig.tight_layout(pad=.15)
fig.savefig(OUT, bbox_inches="tight")
print(OUT)
