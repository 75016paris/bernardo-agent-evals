#!/usr/bin/env python3
"""Validate the compact public portfolio evidence package."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_PATH = ROOT / "evidence" / "results.json"
CASES_PATH = ROOT / "evaluation" / "cases.json"
EXAMPLES_PATH = ROOT / "evidence" / "examples.md"
HASH_RE = re.compile(r"sha256:[0-9a-f]{64}")


def fail(message: str) -> None:
    raise SystemExit(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    results = json.loads(RESULTS_PATH.read_text())
    cases = json.loads(CASES_PATH.read_text())

    if results.get("schemaVersion") != "portfolio-results-v1":
        fail("unsupported results schema")

    campaign = results.get("campaign", {})
    rows = results.get("rows", [])
    if len(rows) != campaign.get("configurations") or len({row.get("id") for row in rows}) != len(rows):
        fail("configuration count or identity mismatch")
    if campaign.get("candidateObservations") != campaign.get("configurations") * campaign.get("casesPerConfiguration"):
        fail("candidate observation count mismatch")

    expected_suites = results.get("contract", {}).get("suiteCaseCounts", {})
    if sum(expected_suites.values()) != campaign.get("casesPerConfiguration"):
        fail("suite case counts do not total the contract size")

    total_passed = 0
    for row in rows:
        contract = row.get("contract", {})
        suites = row.get("suites", {})
        if contract.get("total") != campaign.get("casesPerConfiguration"):
            fail(f"contract denominator mismatch for {row.get('id')}")
        if set(suites) != set(expected_suites):
            fail(f"suite set mismatch for {row.get('id')}")
        suite_passed = 0
        for name, expected_total in expected_suites.items():
            block = suites[name]
            if block.get("total") != expected_total or not 0 <= block.get("passed", -1) <= expected_total:
                fail(f"invalid suite result for {row.get('id')}/{name}")
            suite_passed += block["passed"]
        if suite_passed != contract.get("passed"):
            fail(f"contract/suite arithmetic mismatch for {row.get('id')}")
        if not isinstance(row.get("p95LatencySeconds"), (int, float)) or row["p95LatencySeconds"] < 0:
            fail(f"invalid latency for {row.get('id')}")
        if not isinstance(row.get("candidateCostUsd"), (int, float)) or row["candidateCostUsd"] < 0:
            fail(f"invalid cost for {row.get('id')}")
        total_passed += contract["passed"]

    failure_analysis = results.get("failureAnalysis", {})
    expected_failures = campaign["candidateObservations"] - total_passed
    if failure_analysis.get("failedObservations") != expected_failures:
        fail("failure total does not match row results")
    if sum(failure_analysis.get("categories", {}).values()) != expected_failures:
        fail("failure categories do not sum to the failure total")

    case_rows = cases.get("cases", [])
    case_ids = [case.get("id") for case in case_rows]
    if len(case_rows) != campaign.get("casesPerConfiguration") or len(set(case_ids)) != len(case_ids):
        fail("evaluation case count or identity mismatch")
    if Counter(case.get("suite") for case in case_rows) != Counter(expected_suites):
        fail("evaluation case suite distribution mismatch")
    full_profile = cases.get("profiles", {}).get("full", [])
    if len(full_profile) != len(set(full_profile)) or set(full_profile) != set(case_ids):
        fail("full profile does not match the published cases")

    for relative, expected_hash in results.get("artifactSha256", {}).items():
        path = ROOT / relative
        if not path.is_file() or sha256(path) != expected_hash:
            fail(f"artifact checksum mismatch: {relative}")

    expected_examples = set(results.get("exampleCandidateHashes", []))
    documented_examples = set(HASH_RE.findall(EXAMPLES_PATH.read_text()))
    if documented_examples != expected_examples or len(expected_examples) != 3:
        fail("walkthrough candidate hashes do not match results.json")

    for path in [RESULTS_PATH, CASES_PATH, EXAMPLES_PATH]:
        text = path.read_text()
        if "/Users/" in text or "OPENAI_API_KEY" in text or "JUDGE_API_KEY" in text:
            fail(f"sensitive or local value in {path.relative_to(ROOT)}")

    print("compact evidence validation passed")


if __name__ == "__main__":
    main()
