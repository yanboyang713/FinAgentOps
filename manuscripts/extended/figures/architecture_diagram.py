"""Draw the FinAgentOps scope and placement-space schematic; no measurements are plotted."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).with_name("finagentops_scope.pdf")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(10, 4.7))
ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")

colors = {"implemented": "#EAF2F8", "future": "#F7F7F7", "ink": "#17324D", "accent": "#2471A3"}
def box(x, y, w, h, title, body, future=False):
    patch = FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.2,edgecolor=colors["accent"] if not future else "#777777",
        facecolor=colors["implemented"] if not future else colors["future"],
        linestyle="--" if future else "-")
    ax.add_patch(patch)
    ax.text(x+w/2,y+h-.24,title,ha="center",va="top",weight="bold",color=colors["ink"],fontsize=10.5)
    ax.text(x+.13,y+h-.56,body,ha="left",va="top",color="#222222",fontsize=9.2,linespacing=1.25)

def arrow(a,b, dashed=False):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=11,linewidth=1.1,
        color="#536878",linestyle="--" if dashed else "-",connectionstyle="arc3,rad=0"))

def placement_box():
    x, y, w, h = .2, 2.65, 2.2, 1.55
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.2,edgecolor=colors["accent"],facecolor=colors["implemented"]))
    ax.text(x+w/2,y+h-.24,"Placement search",ha="center",va="top",
        weight="bold",color=colors["ink"],fontsize=10.5)
    task_x = [x+.20, x+.66, x+1.12, x+1.58]
    task_labels = ["T₁", "T₂", "⋯", "Tₙ"]
    for xx, label in zip(task_x, task_labels):
        ax.add_patch(FancyBboxPatch((xx,y+.83),.32,.24,boxstyle="round,pad=0.02",
            linewidth=.8,edgecolor=colors["accent"],facecolor="white"))
        ax.text(xx+.16,y+.95,label,ha="center",va="center",fontsize=9,color=colors["ink"])
    for left, right in zip(task_x[:-1], task_x[1:]):
        arrow((left+.33,y+.95),(right-.02,y+.95))
    site_x = [x+.20, x+.66, x+1.12, x+1.58]
    site_labels = ["1", "2", "⋯", "M"]
    for xx, label in zip(site_x, site_labels):
        ax.add_patch(FancyBboxPatch((xx,y+.38),.32,.22,boxstyle="round,pad=0.02",
            linewidth=.8,edgecolor="#6B8E73",facecolor="white"))
        ax.text(xx+.16,y+.49,label,ha="center",va="center",fontsize=9,color="#315B3A")
    ax.text(x+w/2,y+.10,r"Raw maps: $M^N$",ha="center",va="bottom",
        fontsize=9,color="#222222")

placement_box()
box(3.05,2.65,2.35,1.55,"Decision model",
    "Placement and endpoint choices\nOperating cost and SLO risk\nPriced inspection signals")
box(6.15,2.65,1.7,1.55,"Finite oracles",
    "Expected-cost VOI\nShared-chance policies\nExact small cases")
box(8.45,2.65,1.35,1.55,"Evidence",
    "Network EVPI\nSynthetic VOI\nScoped findings")
arrow((2.42,3.42),(3.02,3.42)); arrow((5.42,3.42),(6.12,3.42)); arrow((7.87,3.42),(8.42,3.42))
box(.8,.35,2.5,1.35,"Proposed model",
    "Shared compute/network state\nRecurring tasks and expiry\nCapacity, queueing, provisioning",future=True)
box(3.75,.35,2.5,1.35,"Candidate algorithm",
    "Non-myopic inspection\nDecision-aware sensor screening\nRisk-budgeted placement",future=True)
box(6.7,.35,2.5,1.35,"Validation",
    "Quality-matched profiles\nEqual-budget baselines\nHeld-out cost and SLO gains",future=True)
arrow((3.25,1.72),(4.05,2.62),True); arrow((4.25,1.72),(4.25,2.62),True); arrow((5.35,1.0),(6.65,1.0),True)
ax.text(5,.03,"Solid: implemented and evaluated finite components     Dashed: proposed, not yet validated",ha="center",va="bottom",fontsize=9.5,color="#444444")
fig.tight_layout(pad=.2)
fig.savefig(OUT,bbox_inches="tight")
print(OUT)
