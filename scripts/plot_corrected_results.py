#!/usr/bin/env python3
"""Generate corrected campaign charts from a validated public summary."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

LABELS = {
    "deepinfra-qwen3-14b-standard": "DI 14B\nstandard",
    "deepinfra-qwen3-14b-flex": "DI 14B\nflex",
    "deepinfra-qwen3-14b-priority": "DI 14B\npriority",
    "deepinfra-qwen36-27b-standard": "DI 27B\nstandard",
    "ovh-qwen36-27b": "OVH 27B",
    "ovh-qwen35-9b": "OVH 9B",
}
COLORS = ["#4C78A8", "#72B7B2", "#F58518", "#E45756", "#54A24B", "#B279A2"]
COST_LABEL_OFFSETS = {
    "deepinfra-qwen3-14b-flex": (6, 10),
    "ovh-qwen35-9b": (6, -14),
}


def setup() -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 13, "axes.labelsize": 10})


def save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.data.read_text())
    if data.get("schemaVersion") != "corrected-public-summary-v1":
        raise SystemExit("unsupported or unvalidated summary")
    rows = data["rows"]
    if len(rows) != data["design"]["configurationsCompleted"]:
        raise SystemExit("row count mismatch")
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        existing = [path for path in args.out.iterdir() if path.name != ".gitkeep"]
        if existing:
            raise SystemExit(f"refusing to overwrite non-empty chart directory: {args.out}")
    setup()
    title_prefix = "Corrected" if data["design"].get("exactCandidateRescore") else "Final-runtime"
    labels = [LABELS.get(row["id"], row["id"]) for row in rows]

    # 1 — primary contract with Wilson intervals.
    rates = np.array([row["contract"]["rate"] * 100 for row in rows])
    lows = np.array([row["contract"]["wilson95"][0] * 100 for row in rows])
    highs = np.array([row["contract"]["wilson95"][1] * 100 for row in rows])
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.bar(labels, rates, color=COLORS)
    ax.errorbar(np.arange(len(rows)), rates, yerr=[rates - lows, highs - rates], fmt="none", ecolor="#222", capsize=4)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Deterministic contract pass (%)")
    ax.set_title(f"{title_prefix} 100-case screening — end-to-end contract pass\nOne generation per model/case · intervals are descriptive Wilson 95% CIs")
    for bar, row in zip(bars, rows):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, f"{row['contract']['passed']}/100", ha="center", fontweight="bold")
    ax.grid(axis="y", alpha=.2)
    save(fig, args.out / "01_contract_pass.png")

    # 2 — suite rates.
    suites = ["retrieval", "mutation", "security_permissions", "security_injection"]
    suite_labels = ["Retrieval", "Mutation", "Security: permissions", "Security: injection"]
    x = np.arange(len(rows)); width = .19
    fig, ax = plt.subplots(figsize=(11, 6))
    for index, (suite, title) in enumerate(zip(suites, suite_labels)):
        values = [row["suites"][suite]["rate"] * 100 for row in rows]
        ax.bar(x + (index - 1.5) * width, values, width, label=title)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Suite contract pass (%)")
    ax.set_title(f"{title_prefix} screening — pass rate by suite\nDenominators: retrieval 45 · mutation 25 · permissions 16 · injection 14")
    ax.legend(ncol=2, frameon=False)
    ax.grid(axis="y", alpha=.2)
    save(fig, args.out / "02_suite_pass.png")

    # 3 — hard gates with applicable denominators.
    gates = ["reply", "db", "api", "tool"]
    matrix = np.array([[row["gates"][gate]["rate"] * 100 for gate in gates] for row in rows])
    fig, ax = plt.subplots(figsize=(9, 5.5))
    image = ax.imshow(matrix, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(gates)), ["Reply", "DB assertion", "API truth", "Tool"])
    ax.set_yticks(range(len(rows)), [label.replace("\n", " ") for label in labels])
    ax.set_title(f"{title_prefix} hard-gate results\nEach cell uses only cases where that gate applies")
    for i, row in enumerate(rows):
        for j, gate in enumerate(gates):
            value = row["gates"][gate]
            ax.text(j, i, f"{value['passed']}/{value['applicable']}", ha="center", va="center", color="black", fontweight="bold")
    fig.colorbar(image, ax=ax, label="Applicable pass rate (%)")
    save(fig, args.out / "03_gate_scorecard.png")

    # 4 — latency and rate-card candidate cost.
    fig, ax = plt.subplots(figsize=(9, 6))
    for color, row, label in zip(COLORS, rows, labels):
        xval = row["latencySeconds"]["p95"]
        yval = row["candidateCostUsd"]["total"]
        ax.scatter(xval, yval, s=110, color=color)
        offset = COST_LABEL_OFFSETS.get(row["id"], (5, 6))
        ax.annotate(label.replace("\n", " "), (xval, yval), xytext=offset, textcoords="offset points")
    ax.set_xlabel("End-to-end p95 latency (seconds)")
    ax.set_ylabel("Candidate cost for 100 requests (USD)")
    ax.set_title(f"{title_prefix} screening — candidate cost and latency\nRate-card estimate · judge excluded · sequential time blocks, not an SLA")
    ax.grid(alpha=.25)
    save(fig, args.out / "04_cost_latency.png")

    # 5 — most frequent deterministic failures.
    failures = data["failureFrequency"][:20]
    fig, ax = plt.subplots(figsize=(11, 7))
    names = [item["caseId"] for item in reversed(failures)]
    values = [item["failedConfigurations"] for item in reversed(failures)]
    ax.barh(names, values, color="#E45756")
    ax.set_xlim(0, len(rows) + .2)
    ax.set_xlabel("Configurations failing the case")
    ax.set_title(f"{title_prefix} screening — most frequent deterministic contract failures\nFailure frequency is diagnostic; it is not a severity ranking")
    ax.grid(axis="x", alpha=.2)
    save(fig, args.out / "05_failure_frequency.png")

    print(f"wrote 5 charts to {args.out}")


if __name__ == "__main__":
    main()
