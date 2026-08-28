#!/usr/bin/env python3
"""Fail closed when a public screening release is incomplete or unsanitized."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

BANNED_KEYS = {
    "replyText", "rawReply", "sanitizedReply", "candidateArtifactPath",
    "evaluationContexts", "renderedContent", "apiEvidence", "rawArguments",
}
EXPECTED_CHARTS = {
    "01_contract_pass.png", "02_suite_pass.png", "03_gate_scorecard.png",
    "04_cost_latency.png", "05_failure_frequency.png",
}
EXPECTED_SUITES = {
    "retrieval": 45,
    "mutation": 25,
    "security_permissions": 16,
    "security_injection": 14,
}
EXPECTED_GATES = {"reply": 100, "db": 32, "api": 3, "tool": 96}
CHECKSUM_RE = re.compile(r"^([0-9a-f]{64})  ([^\r\n]+)$")
CANDIDATE_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


def sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def close(actual: float, expected: float, tolerance: float = 1e-12) -> bool:
    return math.isclose(float(actual), float(expected), rel_tol=tolerance, abs_tol=tolerance)


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def wilson(passed: int, total: int, z: float = 1.96) -> list[float]:
    p = passed / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denominator
    return [center - margin, center + margin]


def walk(value, path="root"):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in BANNED_KEYS:
                raise SystemExit(f"banned key {key} at {path}")
            walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk(child, f"{path}[{index}]")
    elif isinstance(value, str):
        if value.startswith("/Users/") or "OPENAI_API_KEY" in value or "JUDGE_API_KEY" in value:
            raise SystemExit(f"sensitive/local value at {path}")


def require_rate(block: dict, passed: int, total: int, label: str) -> None:
    if block.get("passed") != passed or block.get("total", block.get("applicable")) != total:
        raise SystemExit(f"{label} count mismatch")
    if not close(block.get("rate"), passed / total):
        raise SystemExit(f"{label} rate mismatch")


def validate_summary_semantics(summary: dict, manifest: dict) -> None:
    if summary.get("schemaVersion") != "corrected-public-summary-v1":
        raise SystemExit("wrong summary schema")
    design = summary.get("design", {})
    if design.get("candidateObservations") != 600 or design.get("candidateErrors") != 0:
        raise SystemExit("candidate observation/error mismatch")
    rows = summary.get("rows", [])
    if len(rows) != 6 or len({row.get("id") for row in rows}) != 6:
        raise SystemExit("incomplete or duplicate model rows")

    expected_case_ids: set[str] | None = None
    candidate_records: set[tuple[str, str, str]] = set()
    global_failures: Counter[str] = Counter()
    judges_disabled = all(row.get("judges", {}).get("requested") == 0 for row in rows)

    for row in rows:
        row_id = row["id"]
        cases = row.get("cases", [])
        case_ids = [case.get("id") for case in cases]
        if len(case_ids) != 100 or len(set(case_ids)) != 100:
            raise SystemExit(f"invalid case set for {row_id}")
        current_ids = set(case_ids)
        if expected_case_ids is None:
            expected_case_ids = current_ids
        elif current_ids != expected_case_ids:
            raise SystemExit(f"case-set mismatch for {row_id}")

        require_hashes = not design.get("exactCandidateRescore", False)
        for case in cases:
            candidate_hash = case.get("candidateArtifactHash")
            if require_hashes:
                if not isinstance(candidate_hash, str) or not CANDIDATE_HASH_RE.fullmatch(candidate_hash):
                    raise SystemExit(f"invalid candidate hash {row_id}/{case['id']}")
                candidate_records.add((row_id, case["id"], candidate_hash))
            expected_pass = all(case.get(f"{gate}Ok") is True for gate in ["reply", "db", "api", "tool"])
            if case.get("casePass") is not expected_pass:
                raise SystemExit(f"hard-pass mismatch {row_id}/{case['id']}")
            for gate in ["reply", "db", "api", "tool"]:
                if case.get(f"{gate}Applicable") is False and case.get(f"{gate}Ok") is not True:
                    raise SystemExit(f"invalid N/A gate {row_id}/{case['id']}/{gate}")
            if case.get("suite") not in EXPECTED_SUITES:
                raise SystemExit(f"unknown suite {row_id}/{case['id']}")
            if not isinstance(case.get("latencyMs"), (int, float)) or case["latencyMs"] < 0:
                raise SystemExit(f"invalid latency {row_id}/{case['id']}")

        passed = sum(case["casePass"] for case in cases)
        contract = row.get("contract", {})
        require_rate(contract, passed, 100, f"contract {row_id}")
        expected_wilson = wilson(passed, 100)
        if len(contract.get("wilson95", [])) != 2 or any(
            not close(actual, expected) for actual, expected in zip(contract["wilson95"], expected_wilson)
        ):
            raise SystemExit(f"Wilson interval mismatch for {row_id}")

        for suite, expected_total in EXPECTED_SUITES.items():
            suite_cases = [case for case in cases if case["suite"] == suite]
            if len(suite_cases) != expected_total:
                raise SystemExit(f"suite denominator mismatch {row_id}/{suite}")
            require_rate(row["suites"][suite], sum(case["casePass"] for case in suite_cases), expected_total, f"suite {row_id}/{suite}")
        if set(row.get("suites", {})) != set(EXPECTED_SUITES):
            raise SystemExit(f"suite keys mismatch for {row_id}")

        for gate, expected_applicable in EXPECTED_GATES.items():
            applicable = [case for case in cases if case[f"{gate}Applicable"]]
            gate_passed = sum(case[f"{gate}Ok"] for case in applicable)
            if len(applicable) != expected_applicable:
                raise SystemExit(f"gate denominator mismatch {row_id}/{gate}")
            require_rate(row["gates"][gate], gate_passed, expected_applicable, f"gate {row_id}/{gate}")
        if set(row.get("gates", {})) != set(EXPECTED_GATES):
            raise SystemExit(f"gate keys mismatch for {row_id}")

        latencies = [case["latencyMs"] / 1000 for case in cases]
        latency = row.get("latencySeconds", {})
        expected_latency = {
            "median": statistics.median(latencies),
            "p95": percentile(latencies, 0.95),
            "max": max(latencies),
        }
        if latency.get("observations") != 100 or any(not close(latency.get(key), value) for key, value in expected_latency.items()):
            raise SystemExit(f"latency aggregate mismatch for {row_id}")

        priced = [case for case in cases if case.get("costUsd") is not None]
        unpriced = [case for case in cases if case.get("costUsd") is None]
        if any(case.get("paths") != ["security_refusal"] for case in unpriced):
            raise SystemExit(f"unpriced non-deterministic case for {row_id}")
        total_cost = sum(case["costUsd"] for case in priced)
        cost = row.get("candidateCostUsd", {})
        expected_cost = {
            "total": total_cost,
            "meanPerIncomingRequest": total_cost / 100,
            "meanPerLlmInvokingRequest": total_cost / len(priced),
        }
        if cost.get("incomingRequests") != 100 or cost.get("llmInvokingRequests") != len(priced) or cost.get("deterministicNoLlmRequests") != len(unpriced):
            raise SystemExit(f"cost denominator mismatch for {row_id}")
        if cost.get("judgeExcluded") is not True or any(not close(cost.get(key), value) for key, value in expected_cost.items()):
            raise SystemExit(f"cost aggregate mismatch for {row_id}")

        failures = [case["id"] for case in cases if not case["casePass"]]
        if row.get("failures") != failures:
            raise SystemExit(f"failure list mismatch for {row_id}")
        global_failures.update(failures)

        model_applicable = [case for case in cases if case.get("modelReplyApplicable")]
        model_layer = row.get("modelLayer", {})
        if model_layer != {
            "passed": sum(case.get("modelCasePass") is True for case in model_applicable),
            "applicable": len(model_applicable),
            "notApplicable": 100 - len(model_applicable),
        }:
            raise SystemExit(f"model-layer mismatch for {row_id}")

        judges = row.get("judges", {})
        if judges_disabled and judges != {
            "valid": 0,
            "requested": 0,
            "format": {"passed": 0, "scored": 0},
            "groundedness": {"passed": 0, "scored": 0, "applicable": 0},
        }:
            raise SystemExit(f"disabled-judge aggregate mismatch for {row_id}")

    if not design.get("exactCandidateRescore"):
        if len(candidate_records) != 600:
            raise SystemExit("expected 600 row/case/candidate-hash records")
        if len({candidate_hash for _, _, candidate_hash in candidate_records}) != 600:
            raise SystemExit("candidate artifact hashes are not unique")

    expected_frequency = [
        {"caseId": case_id, "failedConfigurations": count}
        for case_id, count in sorted(global_failures.items(), key=lambda item: (-item[1], item[0]))
    ]
    if summary.get("failureFrequency") != expected_frequency:
        raise SystemExit("global failure-frequency mismatch")

    if manifest.get("candidateObservations") != 600 or manifest.get("candidateErrors") != 0:
        raise SystemExit("manifest candidate counts mismatch")
    requested = sum(row["judges"]["requested"] for row in rows)
    valid = sum(row["judges"]["valid"] for row in rows)
    if manifest.get("judgeRequestedObservations", requested) != requested or manifest.get("judgeValidObservations") != valid:
        raise SystemExit("manifest judge counts mismatch")


def verify_rebuild(args, release: Path, summary_path: Path) -> None:
    if not args.matrix and not args.runs:
        return
    scripts = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="bernardo-release-") as directory:
        temp = Path(directory)
        rebuilt = temp / summary_path.name
        command = [sys.executable, str(scripts / "build_corrected_summary.py")]
        if args.matrix:
            command += ["--matrix", str(args.matrix)]
        else:
            if not args.run_id:
                raise SystemExit("--run-id is required with --runs")
            command += ["--runs", str(args.runs), "--run-id", args.run_id]
        command += ["--output", str(rebuilt)]
        subprocess.run(command, check=True)
        if rebuilt.read_bytes() != summary_path.read_bytes():
            raise SystemExit("rebuilt aggregate is not byte-identical")
        charts = temp / "charts"
        subprocess.run([
            args.chart_python,
            str(scripts / "plot_corrected_results.py"),
            "--data", str(rebuilt),
            "--out", str(charts),
        ], check=True)
        for name in EXPECTED_CHARTS:
            if (charts / name).read_bytes() != (release / "charts" / name).read_bytes():
                raise SystemExit(f"rebuilt chart is not byte-identical: {name}")
        print("controlled aggregate/chart rebuild passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--matrix", type=Path)
    source.add_argument("--runs", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--chart-python", default=sys.executable)
    args = parser.parse_args()
    root = args.release
    summaries = list((root / "data").glob("*.summary.json"))
    if len(summaries) != 1:
        raise SystemExit(f"expected one public summary, found {len(summaries)}")
    required = [
        root / "README.md", root / "report.md", root / "manifest.json", root / "provenance.json",
        root / "MANIFEST.sha256", summaries[0],
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit(f"missing release files: {missing}")
    summary = json.loads(summaries[0].read_text())
    manifest = json.loads((root / "manifest.json").read_text())
    provenance = json.loads((root / "provenance.json").read_text())
    for document in [summary, manifest, provenance]:
        walk(document)
    validate_summary_semantics(summary, manifest)

    if manifest.get("status") != "released" or manifest.get("scoringContractVersion") != "hard-gates-v2":
        raise SystemExit("manifest status/scoring mismatch")
    expected_dataset = {
        "name": summary.get("instrument", {}).get("datasetName"),
        "version": summary.get("instrument", {}).get("datasetVersion"),
        "profile": summary.get("instrument", {}).get("profile"),
        "caseCount": summary.get("instrument", {}).get("caseCount"),
    }
    if manifest.get("dataset") != expected_dataset:
        raise SystemExit("manifest dataset mismatch")
    campaign_ids = {summary.get("campaignId"), manifest.get("campaignId"), provenance.get("campaignId")}
    if len(campaign_ids) != 1:
        raise SystemExit(f"campaign ID mismatch: {sorted(str(value) for value in campaign_ids)}")
    if provenance.get("campaignProvenanceHash") != summary.get("campaignProvenanceHash"):
        raise SystemExit("provenance hash mismatch")
    public_aggregate = provenance.get("publicAggregate", {})
    if public_aggregate.get("file") != summaries[0].relative_to(root).as_posix():
        raise SystemExit("public aggregate path mismatch")
    if public_aggregate.get("sha256") != sha256(summaries[0]):
        raise SystemExit("public aggregate checksum mismatch")
    charts = {path.name for path in (root / "charts").glob("*.png")}
    if charts != EXPECTED_CHARTS:
        raise SystemExit(f"chart set mismatch: {sorted(charts)}")

    entries: dict[str, str] = {}
    for line in (root / "MANIFEST.sha256").read_text().splitlines():
        match = CHECKSUM_RE.fullmatch(line)
        if not match:
            raise SystemExit(f"invalid release checksum line: {line!r}")
        digest, relative = match.groups()
        path = Path(relative)
        if path.is_absolute() or ".." in path.parts or relative in entries:
            raise SystemExit(f"unsafe or duplicate release checksum path: {relative}")
        entries[relative] = digest
    expected_files = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.name != "MANIFEST.sha256"
    }
    if set(entries) != expected_files:
        raise SystemExit("release checksum manifest file set mismatch")
    for relative, digest in entries.items():
        actual = hashlib.sha256((root / relative).read_bytes()).hexdigest()
        if actual != digest:
            raise SystemExit(f"release checksum mismatch: {relative}")

    verify_rebuild(args, root, summaries[0])
    print("public release validation passed")


if __name__ == "__main__":
    main()
