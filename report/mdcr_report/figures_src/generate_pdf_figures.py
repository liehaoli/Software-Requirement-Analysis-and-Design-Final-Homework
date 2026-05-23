from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle


ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "figures"

BLUE = "#2F5597"
TEAL = "#0F766E"
ORANGE = "#C77D1A"
PURPLE = "#6B5B95"
GRAY = "#5A5F66"
LIGHT_BLUE = "#EAF1FB"
LIGHT_TEAL = "#E8F4F3"
LIGHT_ORANGE = "#FFF3E6"
LIGHT_PURPLE = "#F1EDF7"
LIGHT_GRAY = "#F5F6F8"
DARK = "#1F2933"


plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.5,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.linewidth": 0.8,
    }
)


def _new_fig(width: float = 10.0, height: float = 5.6):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    return fig, ax


def _box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    facecolor: str = LIGHT_GRAY,
    edgecolor: str = GRAY,
    fontsize: float = 8.2,
    weight: str = "normal",
    radius: float = 1.2,
    lw: float = 1.1,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.35,rounding_size={radius}",
        linewidth=lw,
        edgecolor=edgecolor,
        facecolor=facecolor,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        color=DARK,
        fontsize=fontsize,
        fontweight=weight,
        linespacing=1.25,
    )
    return patch


def _label(ax, x: float, y: float, text: str, fontsize: float = 8, color: str = GRAY):
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color=color)


def _arrow(
    ax,
    start: tuple[float, float],
    end: tuple[float, float],
    color: str = GRAY,
    lw: float = 1.2,
    style: str = "-|>",
    mutation_scale: float = 11,
    connectionstyle: str = "arc3,rad=0.0",
):
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle=style,
        mutation_scale=mutation_scale,
        linewidth=lw,
        color=color,
        connectionstyle=connectionstyle,
        shrinkA=3,
        shrinkB=3,
    )
    ax.add_patch(patch)
    return patch


def _lane_title(ax, x: float, y: float, text: str, color: str):
    ax.text(x, y, text, ha="center", va="center", fontsize=10.5, fontweight="bold", color=color)


def _edge_label(
    ax,
    x: float,
    y: float,
    text: str,
    color: str = GRAY,
    fontsize: float = 6.2,
):
    ax.text(
        x,
        y,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=color,
        linespacing=1.15,
        bbox={
            "boxstyle": "round,pad=0.18,rounding_size=0.2",
            "facecolor": "white",
            "edgecolor": color,
            "linewidth": 0.45,
            "alpha": 0.95,
        },
    )


def _icon_node(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    icon: str,
    title: str,
    detail: str,
    facecolor: str,
    edgecolor: str,
    fontsize: float = 6.2,
    title_size: float = 6.9,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.30,rounding_size=1.1",
        linewidth=1.0,
        edgecolor=edgecolor,
        facecolor=facecolor,
    )
    ax.add_patch(patch)
    icon_circle = Circle((x + 2.6, y + h - 2.7), 1.75, facecolor="white", edgecolor=edgecolor, linewidth=0.85)
    ax.add_patch(icon_circle)
    ax.text(x + 2.6, y + h - 2.7, icon, ha="center", va="center", fontsize=5.6, color=edgecolor, fontweight="bold")
    ax.text(
        x + w / 2 + 0.5,
        y + h - 2.55,
        title,
        ha="center",
        va="center",
        fontsize=title_size,
        color=DARK,
        fontweight="bold",
    )
    ax.text(
        x + w / 2,
        y + h / 2 - 1.3,
        detail,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=DARK,
        linespacing=1.15,
    )
    return patch


def _decision(ax, x: float, y: float, w: float, h: float, text: str, edgecolor: str = PURPLE):
    points = [
        (x + w / 2, y + h),
        (x + w, y + h / 2),
        (x + w / 2, y),
        (x, y + h / 2),
    ]
    patch = Polygon(points, closed=True, facecolor=LIGHT_PURPLE, edgecolor=edgecolor, linewidth=1.0)
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=6.2, color=DARK, fontweight="bold")
    return patch


def save(fig, filename: str):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / filename, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def system_architecture():
    fig, ax = _new_fig(12.5, 7.1)
    _lane_title(ax, 50, 97, "LangGraph Agent Architecture: Nodes, State Transfers, and Branch Conditions", DARK)

    # Outer harness boundary and shared state lane.
    harness = FancyBboxPatch(
        (1.5, 6),
        97,
        86,
        boxstyle="round,pad=0.45,rounding_size=1.5",
        linewidth=1.0,
        edgecolor="#9AA3AD",
        facecolor="#FFFFFF",
    )
    ax.add_patch(harness)
    ax.text(4, 89, "Harness boundary: loads JSONL cases, selects model profile, invokes graph, persists artifacts", ha="left", va="center", fontsize=7.2, color=GRAY)

    state_bar = FancyBboxPatch(
        (5, 8),
        90,
        7.5,
        boxstyle="round,pad=0.25,rounding_size=1.0",
        linewidth=0.8,
        edgecolor=PURPLE,
        facecolor=LIGHT_PURPLE,
    )
    ax.add_patch(state_bar)
    ax.text(
        50,
        11.7,
        "LangGraph AgentState carries: raw_case, canonical_case, skills, prompts, raw_outputs, parsed_outputs, findings, errors, self_check_result, ccrab_tool_result, traceability_model",
        ha="center",
        va="center",
        fontsize=6.4,
        color=DARK,
    )

    # Inputs and common entry.
    _icon_node(ax, 4, 73, 11, 10, "IO", "Raw Case", "c-CRAB\nJSONL record", LIGHT_GRAY, GRAY)
    _icon_node(ax, 19, 73, 13, 10, "SK", "load_skills", "SKILL.md\nfrontmatter", LIGHT_BLUE, BLUE)
    _icon_node(ax, 37, 73, 15, 10, "AD", "normalize", "raw fields ->\ncanonical_case", LIGHT_BLUE, BLUE)
    _decision(ax, 57, 72.2, 10, 11.5, "run\nmode?")

    _arrow(ax, (15, 78), (19, 78), BLUE)
    _edge_label(ax, 17, 81.4, "raw_case")
    _arrow(ax, (32, 78), (37, 78), BLUE)
    _edge_label(ax, 34.6, 81.4, "skills loaded")
    _arrow(ax, (52, 78), (57, 78), PURPLE)
    _edge_label(ax, 54.5, 81.4, "canonical_case")

    # Model-driven lane.
    ax.text(5, 66.5, "Model-driven graph", ha="left", va="center", fontsize=8.2, color=TEAL, fontweight="bold")
    ax.add_patch(Rectangle((4, 44), 91, 20, facecolor=LIGHT_TEAL, edgecolor=TEAL, linewidth=0.55, alpha=0.35))
    md_nodes = [
        (7, "LLM", "context", "canonical_case\n+ context skill"),
        (21, "LOC", "targets", "context + diff\n-> target_model"),
        (35, "GEN", "findings", "targets + diff\n-> finding_model"),
        (49, "{}", "validate", "schema errors?\nretry if allowed"),
        (63, "OK", "self_check", "generic/weak?\nrepair or drop"),
        (77, "OUT", "export", "accepted findings\n-> result.json"),
    ]
    for x, icon, title, detail in md_nodes:
        _icon_node(ax, x, 49, 11.2, 10.5, icon, title, detail, "#FFFFFF", TEAL, fontsize=5.7, title_size=6.5)
    for x1, x2, lbl in [
        (18.2, 21, "review_context_model"),
        (32.2, 35, "target_location_model"),
        (46.2, 49, "review_findings"),
        (60.2, 63, "passed or repaired"),
        (74.2, 77, "accepted_findings"),
    ]:
        _arrow(ax, (x1, 54.2), (x2, 54.2), TEAL)
        _edge_label(ax, (x1 + x2) / 2, 58.0, lbl, TEAL, fontsize=5.5)
    _arrow(ax, (62, 72.2), (12.6, 59.5), TEAL, connectionstyle="arc3,rad=0.12")
    _edge_label(ax, 36, 66.4, "if mode = model-driven", TEAL, fontsize=5.8)

    # Repair loop.
    _arrow(ax, (54.6, 49), (40.5, 49), ORANGE, connectionstyle="arc3,rad=-0.32")
    _edge_label(ax, 47.2, 44.8, "parse/schema errors\nand retry_count < max_retries", ORANGE, fontsize=5.4)
    _arrow(ax, (68.5, 49), (54.5, 49), ORANGE, connectionstyle="arc3,rad=-0.25")
    _edge_label(ax, 62.0, 44.8, "self-check fails\nand retry allowed", ORANGE, fontsize=5.4)

    # Pure LLM lane.
    ax.text(5, 38.5, "Pure-LLM baseline graph", ha="left", va="center", fontsize=8.2, color=GRAY, fontweight="bold")
    ax.add_patch(Rectangle((4, 23), 91, 13.2, facecolor=LIGHT_GRAY, edgecolor=GRAY, linewidth=0.55, alpha=0.55))
    _icon_node(ax, 18, 25.5, 15, 8.6, "LLM", "pure_llm_review", "canonical_case\n-> findings", "#FFFFFF", GRAY, fontsize=5.7, title_size=6.5)
    _icon_node(ax, 49, 25.5, 15, 8.6, "OK", "inline checks", "parse + schema\n+ self-check", "#FFFFFF", GRAY, fontsize=5.7, title_size=6.5)
    _icon_node(ax, 77, 25.5, 11.2, 8.6, "OUT", "export", "same\nresult.json", "#FFFFFF", GRAY, fontsize=5.7, title_size=6.5)
    _arrow(ax, (62, 72.2), (25.5, 34.1), GRAY, connectionstyle="arc3,rad=-0.18")
    _edge_label(ax, 38, 38.0, "if mode = pure-llm", GRAY, fontsize=5.8)
    _arrow(ax, (33, 29.8), (49, 29.8), GRAY)
    _edge_label(ax, 41, 33.2, "review_findings", GRAY, fontsize=5.5)
    _arrow(ax, (64, 29.8), (77, 29.8), GRAY)
    _edge_label(ax, 70.5, 33.2, "accepted_findings", GRAY, fontsize=5.5)

    # Common traceability and persistence.
    _icon_node(ax, 88.5, 49, 7.0, 10.5, "TR", "trace", "links\nall keys", LIGHT_PURPLE, PURPLE, fontsize=5.2, title_size=6.1)
    _arrow(ax, (88.2, 54.2), (88.5, 54.2), PURPLE)
    _arrow(ax, (88.2, 29.8), (91.5, 49), PURPLE, connectionstyle="arc3,rad=0.25")
    _edge_label(ax, 91.5, 42.5, "after export", PURPLE, fontsize=5.4)

    _icon_node(ax, 69, 73, 12.5, 10, "CFG", "Model Router", "mock or real\nLLM client", LIGHT_ORANGE, ORANGE)
    _icon_node(ax, 84, 73, 11.5, 10, "ART", "Artifacts", "prompts\nraw/parsed\nresults", LIGHT_ORANGE, ORANGE)
    _arrow(ax, (75, 73), (41, 59.5), ORANGE, connectionstyle="arc3,rad=0.18", style="-")
    _arrow(ax, (75, 73), (25.5, 34.1), ORANGE, connectionstyle="arc3,rad=0.12", style="-")
    _edge_label(ax, 55.0, 69.0, "LLM nodes use\nmodel_profile + generation_config", ORANGE, fontsize=5.5)
    _arrow(ax, (91, 73), (91.5, 59.5), ORANGE, connectionstyle="arc3,rad=0.0", style="-")
    _arrow(ax, (91, 73), (91.5, 34.1), ORANGE, connectionstyle="arc3,rad=0.0", style="-")
    _edge_label(ax, 93.8, 66.4, "persist\nstate slices", ORANGE, fontsize=5.4)

    _label(ax, 50, 19, "Arrowed edges are graph transitions; thin side links show shared configuration and persisted state artifacts.", 6.5, GRAY)
    save(fig, "system_architecture.pdf")


def model_driven_workflow():
    fig, ax = _new_fig(11.0, 5.6)
    _lane_title(ax, 50, 95, "Two Review Modes Share Input and Output Boundaries", DARK)

    _box(ax, 4, 76, 18, 12, "Raw c-CRAB\nCase", LIGHT_GRAY, GRAY, weight="bold")
    _box(ax, 29, 76, 18, 12, "Canonical Review\nCase Model", LIGHT_BLUE, BLUE, weight="bold")
    _box(ax, 78, 76, 18, 12, "c-CRAB-Compatible\nTool Result", LIGHT_ORANGE, ORANGE, weight="bold")
    _arrow(ax, (22, 82), (29, 82), BLUE)

    _lane_title(ax, 50, 66, "Model-Driven Path", TEAL)
    x_positions = [8, 25, 42, 59, 76]
    labels = [
        "Load\nSkills",
        "Review\nContext Model",
        "Target\nLocation Model",
        "Review\nFinding Model",
        "Validate\nRepair\nSelf-check",
    ]
    for x, label in zip(x_positions, labels):
        _box(ax, x, 48, 14, 12, label, LIGHT_TEAL, TEAL)
    for x1, x2 in zip(x_positions[:-1], x_positions[1:]):
        _arrow(ax, (x1 + 14, 54), (x2, 54), TEAL)
    _arrow(ax, (38, 76), (15, 60), TEAL, connectionstyle="arc3,rad=0.18")
    _arrow(ax, (90, 76), (90, 60), ORANGE, connectionstyle="arc3,rad=-0.15")
    _arrow(ax, (90, 60), (90, 76), ORANGE, style="<|-", connectionstyle="arc3,rad=-0.15")
    _arrow(ax, (90, 54), (96, 76), ORANGE, connectionstyle="arc3,rad=0.15")

    _lane_title(ax, 50, 34, "Pure-LLM Baseline Path", GRAY)
    _box(ax, 22, 16, 22, 12, "Direct Review Prompt\nCanonical Case -> Findings", "#FFFFFF", GRAY)
    _box(ax, 58, 16, 22, 12, "Validation + Export\nSame Result Format", "#FFFFFF", GRAY)
    _arrow(ax, (38, 76), (33, 28), GRAY, connectionstyle="arc3,rad=-0.18")
    _arrow(ax, (44, 22), (58, 22), GRAY)
    _arrow(ax, (80, 22), (88, 76), GRAY, connectionstyle="arc3,rad=0.18")

    _label(ax, 50, 5, "The comparison isolates the effect of explicit semantic models and skills.", 8.2, GRAY)
    save(fig, "model_driven_workflow.pdf")


def model_relations():
    fig, ax = _new_fig(11.2, 5.2)
    _lane_title(ax, 50, 93, "Semantic Review Models as Runtime Artifacts", DARK)

    _box(ax, 4, 58, 26, 24, "Context Model\n\nidentity\nchanged files\ndiff summary\nassumptions", LIGHT_BLUE, BLUE, fontsize=7.6)
    _box(ax, 37, 58, 26, 24, "Target Model\n\nfile + line/hunk\ncategory\nconcern\nrationale", LIGHT_TEAL, TEAL, fontsize=7.6)
    _box(ax, 70, 58, 26, 24, "Finding Model\n\nproblem\nevidence\nfix + test\nconfidence", LIGHT_ORANGE, ORANGE, fontsize=7.6)
    _arrow(ax, (30, 70), (37, 70), TEAL)
    _arrow(ax, (63, 70), (70, 70), ORANGE)
    _label(ax, 33.5, 75.2, "select targets", 7.2, TEAL)
    _label(ax, 66.5, 75.2, "write findings", 7.2, ORANGE)

    _box(
        ax,
        12,
        28,
        76,
        14,
        "Traceability Model\ncase id, context id, target id, finding id, validation status,\nself-check status, prompt keys, raw-output keys, exported result entry",
        LIGHT_PURPLE,
        PURPLE,
        fontsize=7.5,
        weight="bold",
    )
    _arrow(ax, (17, 58), (27, 42), PURPLE, connectionstyle="arc3,rad=0.0")
    _arrow(ax, (50, 58), (50, 42), PURPLE, connectionstyle="arc3,rad=0.0")
    _arrow(ax, (83, 58), (73, 42), PURPLE, connectionstyle="arc3,rad=0.0")

    _box(ax, 14, 9, 19, 9, "Schema\nValidation", "#FFFFFF", GRAY, fontsize=7.5)
    _box(ax, 40.5, 9, 19, 9, "Conservative\nRepair", "#FFFFFF", GRAY, fontsize=7.5)
    _box(ax, 67, 9, 19, 9, "Internal\nSelf-check", "#FFFFFF", GRAY, fontsize=7.5)
    _arrow(ax, (33, 13.5), (40.5, 13.5), GRAY)
    _arrow(ax, (59.5, 13.5), (67, 13.5), GRAY)
    _arrow(ax, (50, 28), (50, 18), PURPLE)
    save(fig, "model_relations.pdf")


def evaluation_design():
    fig, ax = _new_fig(10.5, 5.5)
    _lane_title(ax, 50, 95, "Proxy Evaluation Design", DARK)

    _box(ax, 8, 74, 26, 13, "Stage 4 c-CRAB\n184 cases\n234 reference comments", LIGHT_GRAY, GRAY, weight="bold")
    _box(ax, 40, 74, 22, 13, "Hybrid Quality Filter\nstructural checks\nLLM judge", LIGHT_BLUE, BLUE, weight="bold")
    _box(ax, 68, 74, 24, 13, "Filtered Proxy Set\n55 cases\n58 reference comments", LIGHT_TEAL, TEAL, weight="bold")
    _arrow(ax, (34, 80.5), (40, 80.5), BLUE)
    _arrow(ax, (62, 80.5), (68, 80.5), TEAL)

    _box(ax, 16, 45, 28, 14, "Model-Driven Agent\nskills + semantic models\nvalidation + self-check", LIGHT_TEAL, TEAL)
    _box(ax, 56, 45, 28, 14, "Pure-LLM Baseline\nsingle review prompt\ndirect findings", "#FFFFFF", GRAY)
    _arrow(ax, (80, 74), (30, 59), TEAL, connectionstyle="arc3,rad=0.1")
    _arrow(ax, (80, 74), (70, 59), GRAY, connectionstyle="arc3,rad=-0.1")

    _box(ax, 33, 23, 34, 12, "Common Output\nc-CRAB-compatible result.json", LIGHT_ORANGE, ORANGE, weight="bold")
    _arrow(ax, (30, 45), (44, 35), ORANGE)
    _arrow(ax, (70, 45), (56, 35), ORANGE)

    _box(ax, 8, 5, 24, 11, "Text Metric\nBLEU", "#FFFFFF", BLUE)
    _box(ax, 38, 5, 24, 11, "Location Metrics\nprecision + recall", "#FFFFFF", TEAL)
    _box(ax, 68, 5, 24, 11, "LAURA-style Judge\n5 dimensions", "#FFFFFF", PURPLE)
    _arrow(ax, (50, 23), (20, 16), BLUE)
    _arrow(ax, (50, 23), (50, 16), TEAL)
    _arrow(ax, (50, 23), (80, 16), PURPLE)
    save(fig, "evaluation_design.pdf")


def harness_artifacts():
    fig, ax = _new_fig(11.0, 5.2)
    _lane_title(ax, 50, 95, "Harness Artifacts for Auditable Agent Experiments", DARK)

    _box(ax, 5, 68, 22, 13, "manifest.json\nrun config\nmodel + prompts", LIGHT_BLUE, BLUE, fontsize=7.6, weight="bold")
    _box(ax, 31, 68, 22, 13, "rendered_prompts/\nexact inputs\nsent to model", "#FFFFFF", BLUE, fontsize=7.6)
    _box(ax, 57, 68, 22, 13, "raw_outputs/\nunmodified\nmodel responses", LIGHT_TEAL, TEAL, fontsize=7.6)
    _box(ax, 83, 68, 12, 13, "errors\njsonl", LIGHT_GRAY, GRAY, fontsize=7.6)

    _box(ax, 18, 39, 22, 13, "parsed_outputs/\nrecovered JSON\nmodel instances", LIGHT_ORANGE, ORANGE, fontsize=7.6)
    _box(ax, 44, 39, 22, 13, "validation_results/\nschema + repair\nstatus", LIGHT_PURPLE, PURPLE, fontsize=7.6)
    _box(ax, 70, 39, 22, 13, "self_check_results/\nquality gate\ndecisions", "#FFFFFF", GRAY, fontsize=7.6)

    _box(ax, 31, 12, 22, 13, "traceability_results/\ncase -> target\n-> finding links", LIGHT_BLUE, BLUE, fontsize=7.6)
    _box(ax, 57, 12, 22, 13, "ccrab_tool_results/\nresult.json\nper case", LIGHT_ORANGE, ORANGE, fontsize=7.6, weight="bold")

    _arrow(ax, (27, 74.5), (31, 74.5), BLUE)
    _arrow(ax, (53, 74.5), (57, 74.5), TEAL)
    _arrow(ax, (68, 68), (29, 52), ORANGE, connectionstyle="arc3,rad=0.0")
    _arrow(ax, (40, 45.5), (44, 45.5), PURPLE)
    _arrow(ax, (66, 45.5), (70, 45.5), GRAY)
    _arrow(ax, (81, 39), (68, 25), BLUE, connectionstyle="arc3,rad=0.0")
    _arrow(ax, (53, 18.5), (57, 18.5), ORANGE)
    _arrow(ax, (83, 74.5), (79, 45.5), GRAY, connectionstyle="arc3,rad=0.0", style="-")
    _label(ax, 50, 4, "The artifact layout follows the execution lifecycle: configuration, prompts, outputs, checks, traces, and final results.", 7.8, GRAY)
    save(fig, "harness_artifacts.pdf")


def proxy_results():
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    fig.patch.set_facecolor("white")
    metrics = ["BLEU", "Loc. Precision", "Ref. Recall", "Coverage"]
    model_driven = [0.0053, 0.7500, 0.2586, 0.3455]
    pure_llm = [0.0074, 0.6364, 0.2241, 0.3091]
    x = range(len(metrics))
    width = 0.34
    ax.bar([i - width / 2 for i in x], model_driven, width, label="Model-driven", color=TEAL)
    ax.bar([i + width / 2 for i in x], pure_llm, width, label="Pure LLM", color=ORANGE)
    ax.set_ylim(0, 0.82)
    ax.set_ylabel("Score")
    ax.set_xticks(list(x), metrics)
    ax.set_title("Lightweight Proxy Metrics on Filtered Stage 4 Set", fontsize=10.5, fontweight="bold")
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="y", color="#D9DEE5", linewidth=0.7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for i, value in enumerate(model_driven):
        ax.text(i - width / 2, value + 0.018, f"{value:.3f}", ha="center", fontsize=7)
    for i, value in enumerate(pure_llm):
        ax.text(i + width / 2, value + 0.018, f"{value:.3f}", ha="center", fontsize=7)
    save(fig, "proxy_results.pdf")


def laura_judge_results():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.7), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.patch.set_facecolor("white")
    dimensions = ["Read.", "Rel.", "Brev.", "Suff.", "Oper."]
    model_driven = [2.0370, 2.0556, 1.6111, 2.1667, 2.1481]
    pure_llm = [1.9630, 2.0185, 1.7778, 2.0926, 2.0741]
    x = range(len(dimensions))
    width = 0.34
    ax1.bar([i - width / 2 for i in x], model_driven, width, label="Model-driven", color=TEAL)
    ax1.bar([i + width / 2 for i in x], pure_llm, width, label="Pure LLM", color=ORANGE)
    ax1.set_ylim(0, 5)
    ax1.set_ylabel("Judge score (1-5)")
    ax1.set_xticks(list(x), dimensions)
    ax1.set_title("LAURA-Style Dimensions", fontsize=10.2, fontweight="bold")
    ax1.legend(frameon=False, loc="upper right")
    ax1.grid(axis="y", color="#D9DEE5", linewidth=0.7)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    cats = ["Instr.", "Helpful", "Uncertain", "Mislead."]
    md_counts = [9, 7, 1, 37]
    pll_counts = [11, 4, 0, 39]
    x2 = range(len(cats))
    ax2.bar([i - width / 2 for i in x2], md_counts, width, label="Model-driven", color=TEAL)
    ax2.bar([i + width / 2 for i in x2], pll_counts, width, label="Pure LLM", color=ORANGE)
    ax2.set_ylabel("Cases")
    ax2.set_xticks(list(x2), cats, rotation=18)
    ax2.set_title("Usefulness Categories", fontsize=10.2, fontweight="bold")
    ax2.grid(axis="y", color="#D9DEE5", linewidth=0.7)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    save(fig, "laura_judge_results.pdf")


def main():
    system_architecture()
    model_driven_workflow()
    model_relations()
    evaluation_design()
    harness_artifacts()
    proxy_results()
    laura_judge_results()


if __name__ == "__main__":
    main()
