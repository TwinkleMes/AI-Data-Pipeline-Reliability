
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / "architecture.png"

fig, ax = plt.subplots(figsize=(16, 10))
fig.patch.set_facecolor("#0b1118")
ax.set_facecolor("#111c27")

ax.set_xlim(0, 16)
ax.set_ylim(0, 10)
ax.axis("off")

TEXT = "#e8edf3"
BORDER = "#d9e2ec"
ARROW = "#d9e2ec"

def draw_box(x, y, w, h, title, lines):
    ax.add_patch(Rectangle(
        (x, y), w, h,
        linewidth=1.3,
        edgecolor=BORDER,
        facecolor="none"
    ))

    ax.text(
        x + w / 2, y + h - 0.25,
        title,
        ha="center", va="top",
        fontsize=11, fontweight="bold",
        color=TEXT, family="monospace"
    )

    ax.text(
        x + 0.16, y + h - 0.65,
        "\n".join(lines),
        ha="left", va="top",
        fontsize=9.5,
        color=TEXT,
        family="monospace",
        linespacing=1.55
    )

def arrow(start, end):
    ax.add_patch(FancyArrowPatch(
        start, end,
        arrowstyle="-|>",
        mutation_scale=15,
        linewidth=1.2,
        color=ARROW,
        connectionstyle="arc3,rad=0"
    ))

# Main heading
ax.text(
    8, 9.55,
    "NORTHSTAR - AI DATA PIPELINE RELIABILITY",
    ha="center", va="center",
    fontsize=19, fontweight="bold",
    color=TEXT, family="monospace"
)

ax.text(
    8, 9.15,
    "DAY 06 : PIPELINE OBSERVABILITY, INCIDENT ANALYSIS & RECOVERY",
    ha="center", va="center",
    fontsize=10, color=TEXT, family="monospace"
)

# Top row: sources -> ingestion -> detection
draw_box(0.35, 6.9, 3.1, 1.65, "SOURCE DATASETS", [
    "orders_batch.csv",
    "orders_target.csv",
    "payments_batch.csv",
    "inventory_snapshot.csv",
    "pipeline metadata + JSON"
])

draw_box(4.35, 6.9, 3.2, 1.65, "PYTHON DATA INGESTION", [
    "run_ingestion()",
    "* CSV / JSON loading",
    "* Dataset profiling",
    "* Schema inspection",
    "* Row count validation"
])

draw_box(8.55, 6.9, 3.2, 1.65, "INCIDENT DETECTION", [
    "detect_incidents()",
    "* Partial pipeline load",
    "* Duplicate records",
    "* Payment mismatch",
    "* Schema / quality issues",
    "* Late-arriving data"
])

draw_box(12.75, 6.9, 2.9, 1.65, "INCIDENT REPORT", [
    "incident_report.json",
    "* Incident ID",
    "* Severity",
    "* Evidence",
    "* Recommended action"
])

arrow((3.45, 7.72), (4.35, 7.72))
arrow((7.55, 7.72), (8.55, 7.72))
arrow((11.75, 7.72), (12.75, 7.72))

# Middle row: diagnosis -> approval -> recovery
draw_box(0.7, 4.15, 3.7, 1.75, "AI DIAGNOSIS", [
    "ai_diagnosis.py",
    "* Root-cause analysis",
    "* Evidence-based diagnosis",
    "* Structured JSON output",
    "* Deterministic fallback",
    "* Recovery recommendations"
])

draw_box(6.1, 4.15, 3.7, 1.75, "HUMAN APPROVAL", [
    "Approval workflow",
    "* Review diagnosis",
    "* Approve / reject action",
    "* Record approval status",
    "* Maintain audit history"
])

draw_box(11.5, 4.15, 3.7, 1.75, "RECOVERY OPERATIONS", [
    "recovery.py",
    "* Target deduplication",
    "* Invalid order quarantine",
    "* Separate output files",
    "* Before / after metrics",
    "* Recovery audit log"
])

# Connect incident report to diagnosis, then approval and recovery
arrow((14.2, 6.9), (2.55, 5.9))
arrow((4.4, 5.02), (6.1, 5.02))
arrow((9.8, 5.02), (11.5, 5.02))

# Bottom row: verification and dashboard
draw_box(1.0, 1.45, 5.3, 1.65, "POST-RECOVERY VERIFICATION", [
    "verification.py",
    "* Duplicate verification",
    "* Valid / quarantine row reconciliation",
    "* Before / after comparison",
    "* verification_report.json"
])

draw_box(9.7, 1.45, 5.3, 1.65, "STREAMLIT DASHBOARD", [
    "app.py",
    "* Executive overview",
    "* Pipeline monitoring",
    "* Incident management",
    "* AI diagnosis and reconciliation",
    "* Recovery and verification center"
])

# Recovery -> verification -> dashboard
arrow((13.35, 4.15), (3.65, 3.1))
arrow((6.3, 2.25), (9.7, 2.25))

# Output footer
ax.text(
    8, 0.65,
    "OUTPUTS : JSON REPORTS | CSV EXCEPTIONS | AUDIT LOGS | TEST RESULTS | SCREENSHOTS",
    ha="center", va="center",
    fontsize=9, color=TEXT, family="monospace"
)

plt.savefig(
    OUTPUT,
    dpi=220,
    bbox_inches="tight",
    facecolor=fig.get_facecolor()
)

plt.close(fig)

print(f"Detailed architecture saved: {OUTPUT}")
