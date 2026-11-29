"""Plot the saved decisions for the first transfer batch at IEEE spanning width."""
from hashlib import sha256
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

MANUSCRIPT = Path(__file__).resolve().parents[1]
SOURCE = MANUSCRIPT / "reviews/2026-11-29/capture_replay/results.json"
OUTPUT = MANUSCRIPT / "article_figures"
PARTIAL = "one_ca_row_missing"
METHODS = ("reference", "guarded_sql", "strong_sql")
STYLES = {
    "correct": ("o", "#16746c", "white", "Correct candidate"),
    "alternative": ("x", "#944a24", "none", "Incorrect candidate"),
    "resolved": ("s", "#284665", "#284665", "Correct definite link"),
}


def load_panels():
    data = json.loads(SOURCE.read_bytes())
    rows = [r for r in data["decisions"] if r["batch"] == "r01"]
    def index(condition, method):
        selected = [r for r in rows if r["condition"] == condition and r["method"] == method]
        indexed = {r["auth_id"]: (r["truth"], r["status"], r["chosen"], tuple(sorted(r["candidates"])))
                   for r in selected}
        if len(indexed) != len(selected) or len(indexed) != 4:
            raise ValueError(f"Expected four distinct authentication decisions in {condition}/{method}")
        return indexed

    full = index("full", "reference")
    if any(index("full", method) != full for method in METHODS):
        raise ValueError("Methods disagree with complete evidence")
    guarded = index(PARTIAL, "reference")
    if index(PARTIAL, "guarded_sql") != guarded:
        raise ValueError("Guarded implementations disagree")
    strong = index(PARTIAL, "strong_sql")
    missing_auth, = [auth for auth, (_, _, _, candidates) in strong.items() if not candidates]
    auths = [missing_auth] + sorted(set(full) - {missing_auth})
    issuances = [full[auth][0] for auth in auths]
    if len(set(issuances)) != 4:
        raise ValueError("Expected four distinct verified issuances")
    panels = []
    for panel in (guarded, strong, full):
        marks = []
        for y, auth in enumerate(auths):
            truth, status, chosen, candidates = panel[auth]
            if truth != issuances[y] or (status == "resolved" and (chosen != truth or candidates != (truth,))):
                raise ValueError("Verified assignment differs from the figure legend")
            for candidate in candidates:
                kind = "resolved" if status == "resolved" else "correct" if candidate == truth else "alternative"
                marks.append((issuances.index(candidate), y, kind))
        panels.append(marks)
    return panels


def marker(kind):
    shape, edge, face, _ = STYLES[kind]
    return dict(marker=shape, markeredgecolor=edge, markerfacecolor=face, markersize=7.5,
                markeredgewidth=1.6, linestyle="none")


def main():
    panels = load_panels()
    mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5,
                         "svg.fonttype": "none", "pdf.fonttype": 42,
                         "svg.hashsalt": "certgraph-transfer-r01"})
    fig, axes = plt.subplots(1, 3, figsize=(6.85, 2.48))
    fig.subplots_adjust(left=.087, right=.99, wspace=.36, bottom=.27, top=.78)
    titles = ("(a) Guarded linkage", "(b) Strong SQL join", "(c) All three methods")
    subtitles = ("One CA row withheld", "One CA row withheld", "Complete CA rows")
    for i, (ax, marks) in enumerate(zip(axes, panels)):
        ax.set(xlim=(-.5, 3.5), ylim=(3.5, -.5), aspect="equal")
        ax.set_title(titles[i], fontsize=9.6, weight="bold", pad=21)
        ax.text(.5, 1.055, subtitles[i], transform=ax.transAxes, ha="center", fontsize=8.3)
        ax.set_xticks(range(4), [f"I{n}" for n in range(1, 5)])
        ax.set_yticks(range(4), [f"K{n}" for n in range(1, 5)])
        ax.tick_params(length=0, pad=3)
        for boundary in (.5, 1.5, 2.5):
            ax.axhline(boundary, color="#b8c2c8", linewidth=.55)
            ax.axvline(boundary, color="#b8c2c8", linewidth=.55)
        for spine in ax.spines.values():
            spine.set_color("#829099")
            spine.set_linewidth(.65)
        for x, y, kind in marks:
            ax.plot(x, y, **marker(kind))
    axes[0].set_ylabel("Authentication", labelpad=4)
    fig.text(.532, .13, "Issuance", ha="center", va="center")
    handles = [Line2D([], [], label=style[3], **marker(kind)) for kind, style in STYLES.items()]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, handlelength=1,
               handletextpad=.55, columnspacing=2.25, borderpad=.1)
    provenance = " ".join(f"{p.name} sha256={sha256(p.read_bytes()).hexdigest()}" for p in (SOURCE, Path(__file__)))
    OUTPUT.mkdir(exist_ok=True)
    for ext, metadata in (("pdf", {"Subject": provenance, "CreationDate": None, "ModDate": None}),
                          ("svg", {"Description": provenance, "Date": None}),
                          ("png", {"Description": provenance})):
        fig.savefig(OUTPUT / f"transfer_replay.{ext}", metadata=metadata, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
