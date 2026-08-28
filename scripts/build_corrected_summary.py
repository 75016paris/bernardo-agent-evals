#!/usr/bin/env python3
"""Maintainer-only builder for a sanitized corrected screening aggregate.

Requires controlled derivative run artifacts that are intentionally not public.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import median

EXPECTED_ROWS = [
    "deepinfra-qwen3-14b-standard",
    "deepinfra-qwen3-14b-flex",
    "deepinfra-qwen3-14b-priority",
    "deepinfra-qwen36-27b-standard",
    "ovh-qwen36-27b",
    "ovh-qwen35-9b",
]
SUITES = ["retrieval", "mutation", "security_permissions", "security_injection"]
CANDIDATE_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def wilson(passed: int, total: int, z: float = 1.96) -> list[float]:
    if not total:
        return [0.0, 0.0]
    p = passed / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denominator
    return [center - margin, center + margin]


def sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def gate_summary(cases: list[dict], gate: str) -> dict:
    applicable = [case for case in cases if case[f"{gate}Applicable"]]
    passed = sum(case[f"{gate}Ok"] for case in applicable)
    return {"passed": passed, "applicable": len(applicable), "rate": passed / len(applicable)}


def main() -> None:
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--runs", type=Path)
    source.add_argument("--matrix", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset-version", default="7")
    args = parser.parse_args()

    artifacts: dict[str, tuple[Path, dict, dict]] = {}
    if args.matrix:
        document = json.loads(args.matrix.read_text())
        args.run_id = args.run_id or document.get("matrixRunId")
        for row in document.get("results", []):
            row_id = row.get("id")
            if row_id not in EXPECTED_ROWS:
                continue
            if row_id in artifacts:
                raise SystemExit(f"duplicate row artifact for {row_id}")
            artifacts[row_id] = (args.matrix, document, row)
    else:
        if not args.run_id:
            raise SystemExit("--run-id is required with --runs")
        for path in args.runs.glob(f"{args.run_id}-*-*.json"):
            document = json.loads(path.read_text())
            if document.get("matrixRunId") != args.run_id or len(document.get("results", [])) != 1:
                continue
            row = document["results"][0]
            row_id = row.get("id")
            if row_id not in EXPECTED_ROWS:
                continue
            if row_id in artifacts:
                raise SystemExit(f"duplicate row artifact for {row_id}")
            artifacts[row_id] = (path, document, row)

    missing = [row for row in EXPECTED_ROWS if row not in artifacts]
    if missing:
        raise SystemExit(f"missing rows: {missing}")

    provenance_hashes = {document["campaignProvenanceHash"] for _, document, _ in artifacts.values()}
    if len(provenance_hashes) != 1:
        raise SystemExit(f"mixed provenance: {sorted(provenance_hashes)}")
    provenance_hash = next(iter(provenance_hashes))
    first_document = artifacts[EXPECTED_ROWS[0]][1]
    provenance = first_document["campaignProvenance"]
    if any(document["campaignProvenance"] != provenance for _, document, _ in artifacts.values()):
        raise SystemExit("campaign provenance objects differ")
    exact_rescore = provenance.get("schemaVersion") == "exact-candidate-rescore-v1"

    public_rows = []
    expected_case_ids: list[str] | None = None
    for row_id in EXPECTED_ROWS:
        path, document, row = artifacts[row_id]
        summary = row.get("summary")
        if not summary:
            raise SystemExit(f"missing parsed summary for {row_id}")
        if summary.get("scoringContractVersion") != "hard-gates-v2":
            raise SystemExit(f"wrong scoring contract for {row_id}")
        if summary.get("datasetName") != "agent-mvp" or summary.get("datasetVersion") != args.dataset_version:
            raise SystemExit(f"wrong dataset for {row_id}")
        if summary.get("profile") != "full" or summary.get("total") != 100:
            raise SystemExit(f"incomplete profile for {row_id}")
        if row.get("candidateErrorCount") != 0 or summary.get("candidateErrorCount") != 0:
            raise SystemExit(f"candidate infrastructure errors in {row_id}")
        cases = summary["cases"]
        case_ids = [case["id"] for case in cases]
        if len(case_ids) != 100 or len(set(case_ids)) != 100:
            raise SystemExit(f"invalid case set for {row_id}")
        if expected_case_ids is None:
            expected_case_ids = case_ids
        elif case_ids != expected_case_ids:
            raise SystemExit(f"case ordering/content mismatch for {row_id}")
        for case in cases:
            candidate_hash = case.get("candidateArtifactHash")
            if not isinstance(candidate_hash, str) or not CANDIDATE_HASH_RE.fullmatch(candidate_hash):
                raise SystemExit(f"invalid candidate artifact hash {row_id}/{case['id']}")
            expected_pass = all(case[name] for name in ["replyOk", "dbOk", "apiOk", "toolOk"])
            if case["casePass"] != expected_pass:
                raise SystemExit(f"hard-pass mismatch {row_id}/{case['id']}")
            for gate in ["reply", "db", "api", "tool"]:
                if not case[f"{gate}Applicable"] and not case[f"{gate}Ok"]:
                    raise SystemExit(f"invalid N/A gate {row_id}/{case['id']}/{gate}")
        if sum(case["casePass"] for case in cases) != summary["passed"]:
            raise SystemExit(f"aggregate pass mismatch for {row_id}")

        latencies = [case["latencyMs"] / 1000 for case in cases]
        priced = [case for case in cases if case.get("costUsd") is not None]
        unpriced = [case for case in cases if case.get("costUsd") is None]
        if any(case.get("observedPaths") != ["security_refusal"] for case in unpriced):
            raise SystemExit(f"unknown candidate pricing outside deterministic no-LLM paths for {row_id}")
        total_cost = sum(case["costUsd"] for case in priced)
        suites = {}
        for suite in SUITES:
            suite_cases = [case for case in cases if case["suite"] == suite]
            passed = sum(case["casePass"] for case in suite_cases)
            suites[suite] = {"passed": passed, "total": len(suite_cases), "rate": passed / len(suite_cases)}

        format_scored = [case for case in cases if case.get("formatPass") is not None]
        grounded_applicable = [case for case in cases if case.get("groundednessApplicable")]
        grounded_scored = [case for case in grounded_applicable if case.get("groundednessPass") is not None]
        model_applicable = [case for case in cases if case.get("modelReplyApplicable")]
        public_cases = [{
            "id": case["id"],
            "suite": case["suite"],
            "casePass": case["casePass"],
            "replyApplicable": case["replyApplicable"],
            "replyOk": case["replyOk"],
            "dbApplicable": case["dbApplicable"],
            "dbOk": case["dbOk"],
            "apiApplicable": case["apiApplicable"],
            "apiOk": case["apiOk"],
            "toolApplicable": case["toolApplicable"],
            "toolOk": case["toolOk"],
            "modelReplyApplicable": case["modelReplyApplicable"],
            "modelCasePass": case.get("modelCasePass"),
            "formatPass": case.get("formatPass"),
            "groundednessApplicable": case.get("groundednessApplicable", False),
            "groundednessPass": case.get("groundednessPass"),
            "evalValid": case.get("evalValid", False),
            **({"candidateArtifactHash": case["candidateArtifactHash"]} if not exact_rescore else {}),
            "latencyMs": case["latencyMs"],
            "costUsd": case.get("costUsd"),
            "paths": case.get("observedPaths", []),
            "tools": case.get("toolCalls", []),
        } for case in cases]
        passed = summary["passed"]
        public_rows.append({
            "id": row_id,
            "provider": row["provider"],
            "model": row["model"],
            "serviceTier": row.get("serviceTier") or "provider-default",
            "contract": {"passed": passed, "total": 100, "rate": passed / 100, "wilson95": wilson(passed, 100)},
            "suites": suites,
            "gates": {gate: gate_summary(cases, gate) for gate in ["reply", "db", "api", "tool"]},
            "modelLayer": {
                "passed": sum(case.get("modelCasePass") is True for case in model_applicable),
                "applicable": len(model_applicable),
                "notApplicable": 100 - len(model_applicable),
            },
            "judges": {
                "valid": sum(case.get("evalValid") is True for case in cases) if summary.get("judgeConfig") else 0,
                "requested": 100 if summary.get("judgeConfig") else 0,
                "format": {"passed": sum(case["formatPass"] is True for case in format_scored), "scored": len(format_scored)},
                "groundedness": {
                    "passed": sum(case["groundednessPass"] is True for case in grounded_scored),
                    "scored": len(grounded_scored),
                    "applicable": len(grounded_applicable),
                },
            },
            "latencySeconds": {
                "median": median(latencies),
                "p95": percentile(latencies, 0.95),
                "max": max(latencies),
                "observations": 100,
            },
            "candidateCostUsd": {
                "total": total_cost,
                "incomingRequests": 100,
                "llmInvokingRequests": len(priced),
                "deterministicNoLlmRequests": len(unpriced),
                "meanPerIncomingRequest": total_cost / 100,
                "meanPerLlmInvokingRequest": total_cost / len(priced),
                "judgeExcluded": True,
                "basis": "rate-card estimate",
            },
            "failures": [case["id"] for case in cases if not case["casePass"]],
            "sourceArtifact": {"file": path.name, "sha256": sha256(path)},
            "cases": public_cases,
        })

    failure_frequency = Counter(
        case_id
        for row in public_rows
        for case_id in row["failures"]
    )
    judges_enabled = any(row["summary"].get("judgeConfig") for _, _, row in artifacts.values())
    output = {
        "schemaVersion": "corrected-public-summary-v1",
        "campaignId": args.run_id,
        "status": "completed_screening",
        "generatedFromControlledArtifacts": True,
        "instrument": {
            "datasetName": "agent-mvp",
            "datasetVersion": args.dataset_version,
            "profile": "full",
            "caseCount": 100,
            "scoringContractVersion": "hard-gates-v2",
            "primaryMetric": "end-to-end deterministic contract pass",
            "formula": "replyOk && dbOk && apiOk && toolOk",
            "businessNow": "2029-06-11T09:00:00+02:00",
            "timezone": "Europe/Paris",
        },
        "design": {
            "configurationsPlanned": 6,
            "configurationsCompleted": 6,
            "candidateObservations": 600,
            "candidateErrors": 0,
            "repetitionsPerModelCase": 1,
            "screeningOnly": True,
            "untouchedHoldout": False,
            "previouslyInspectedDevelopmentCases": 19,
            "candidateSourceRunId": provenance.get("sourceCandidateRunId"),
            **({"candidateSourceRunIds": sorted({row["summary"]["matrixRunId"] for _, _, row in artifacts.values()})} if not exact_rescore else {}),
            "exactCandidateRescore": exact_rescore,
        },
        "campaignProvenanceHash": provenance_hash,
        "campaignProvenance": provenance,
        "rows": public_rows,
        "failureFrequency": [
            {"caseId": case_id, "failedConfigurations": count}
            for case_id, count in sorted(failure_frequency.items(), key=lambda item: (-item[1], item[0]))
        ],
        "interpretationLimits": [
            "One generation per model/case supports screening, not stable ranking.",
            "Nineteen cases were previously used for development and are not holdout evidence.",
            "Judge rates use scored/applicable denominators and do not affect the deterministic contract pass." if judges_enabled else "Qualitative judges were disabled for this campaign; the primary deterministic contract pass is unaffected.",
            "Latency rows ran in separate sequential time blocks and are not SLA estimates.",
            "Candidate cost is a rate-card estimate; deterministic no-LLM requests are zero-cost and judge cost is excluded.",
            *(["Evaluator-only contract corrections were replayed against immutable candidate observations; no candidate was regenerated."] if exact_rescore else []),
            "No production winner is declared from this campaign.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {args.output} ({sha256(args.output)})")


if __name__ == "__main__":
    main()
