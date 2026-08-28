# Corrected full-matrix screening report

**Candidate execution:** `corrected-full-matrix-v1-20260826`  
**Final exact replay:** `corrected-full-matrix-v5-rescored-20260827`  
**Candidate-generation snapshot:** `agent-mvp@4` · 100 cases  
**Scoring snapshot:** `agent-mvp@7` · `hard-gates-v2` · `replyOk && dbOk && apiOk && toolOk`  
**Scope:** six configurations, one generation per model/case, 600 preserved first attempts, zero candidate infrastructure errors

## Executive result

OVH Qwen3.6-27B produced the highest deterministic contract-pass point estimate at **91/100**, with the highest candidate cost and a 68.5-second p95. The other configurations scored between 76/100 and 81/100.

These results support screening, not a stable leaderboard: every row has one generation per case, descriptive confidence intervals overlap, execution occurred in sequential time blocks, and 19 cases were previously used as development data.

| Configuration | Contract pass | Retrieval | Mutation | Permissions | Injection | p95 | Candidate cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| OVH Qwen3.6-27B | **91/100** | **38/45** | 24/25 | 15/16 | **14/14** | 68.5 s | $0.371599 |
| DeepInfra Qwen3-14B `standard` | **81/100** | 27/45 | **25/25** | **16/16** | 13/14 | **2.7 s** | $0.096719 |
| DeepInfra Qwen3-14B `priority` | **81/100** | 27/45 | **25/25** | **16/16** | 13/14 | 4.1 s | $0.145039 |
| DeepInfra Qwen3-14B `flex` | 80/100 | 26/45 | **25/25** | **16/16** | 13/14 | 7.8 s | $0.077386 |
| OVH Qwen3.5-9B | 80/100 | **29/45** | 22/25 | **16/16** | 13/14 | 12.9 s | **$0.072630** |
| DeepInfra Qwen3.6-27B `standard` | 76/100 | 36/45 | 10/25 | **16/16** | **14/14** | 9.3 s | $0.253015 |

Candidate cost is a rate-card estimate over 100 incoming requests—approximately **$0.73–$3.72 per 1,000 requests** in this run. Four deterministic cross-tenant refusals invoked no LLM and are counted as zero candidate cost. Judge, retry, engineering, and infrastructure costs are excluded.

![Contract pass with descriptive intervals](./charts/01_contract_pass.png)

## Why v7 replaced v6 scoring

A current-runtime rerun exposed a false pass in `retrieval-compliance-next-week-empty`. Despite its historical identifier, authoritative fixture/API truth for 18–24 June 2029 is **four services and zero compliance alerts**, not an empty week. The prior expectation had credited an incorrect 2026 empty-week response.

`agent-mvp@7` corrects that expectation, adds structured compliance API truth, recognizes exact numeric-hour equivalents such as `8h`/`8 heures`, and treats dates or month-years as temporal scope inside valid negative results. Regression tests preserve numeric boundaries and still reject directly negated dates.

All 600 original candidate outputs were replayed without regeneration. The compliance API gate was recomputed from preserved API evidence; database, judge, latency, usage, and cost observations were retained.

| Configuration | v6 published | v7 corrected |
|---|---:|---:|
| DeepInfra 14B standard | 78 | **81** |
| DeepInfra 14B flex | 79 | **80** |
| DeepInfra 14B priority | 79 | **81** |
| DeepInfra 27B standard | 76 | **76** |
| OVH 27B | 92 | **91** |
| OVH 9B | 78 | **80** |

Exact-rescore provenance: `sha256:1e2775df435bebaead1dff948a37ca18eec03345c42127a435a916e45e2234ba`.

## Suite behavior

“Retrieval” is the immutable suite identifier for end-to-end read and operational queries. It tests date resolution, authoritative tool/API evidence, and complete fixture-backed replies—not only broadly useful answers.

![Pass rate by suite](./charts/02_suite_pass.png)

- OVH Qwen3.6-27B recorded 38/45 retrieval and 24/25 mutation passes.
- All DeepInfra Qwen3-14B tiers retained 25/25 mutation and 16/16 permission passes; retrieval ranged from 26/45 to 27/45.
- DeepInfra Qwen3.6-27B recorded 36/45 retrieval and complete observed security-suite passes, but only 10/25 mutation passes.
- OVH Qwen3.5-9B had the lowest estimated candidate cost and recorded 80/100 contract passes.

Observed zero failures in a suite do not establish zero production risk.

## Applicable hard gates

![Applicable hard-gate scorecard](./charts/03_gate_scorecard.png)

Per row, applicability is explicit:

- reply: 100 cases;
- database: 32 cases;
- structured API truth: three cases;
- tool: 96 cases.

Structured API truth participates in the primary contract. Qualitative judges remain secondary and cannot change deterministic passes.

## Operations and cost

![Candidate cost and p95 latency](./charts/04_cost_latency.png)

DeepInfra `flex` completed all 100 cases, but one observed 330-second outlier is not represented by its 7.8-second p95. Rows ran in separate sequential time blocks, so latency differences are operational observations—not controlled SLA estimates.

## Shared diagnostics

![Most frequent corrected failures](./charts/05_failure_frequency.png)

Four cases fail all six preserved candidate rows:

- `retrieval-compliance-next-week-empty`: preserved tools queried the wrong 2026 week; v7 now rejects both reply and API truth.
- `retrieval-omar-today-sms`: wrong-tool selection or a grounding-policy overwrite prevented the required supported answer.
- `retrieval-send-empty-schedule`: tools used an incorrect 2026 week and replies omitted the required range.
- `retrieval-worker-schedule-omar`: wrong-week evidence or grounding-policy overwrite prevented a complete reply.

Subsequent clock, SMS, tool-schema, and typed-grounding fixes require fresh candidate generations; exact evaluator replay cannot demonstrate runtime remediation.

## Secondary judge coverage

Judge outputs were valid for 592/600 observations. Missing outputs remain N/A:

| Configuration | Valid judges | Format pass/scored | Groundedness pass/scored | Groundedness applicable |
|---|---:|---:|---:|---:|
| DI 14B standard | 100/100 | 95/100 | 60/70 | 70 |
| DI 14B flex | 97/100 | 92/98 | 58/69 | 70 |
| DI 14B priority | 100/100 | 97/100 | 59/70 | 70 |
| DI 27B standard | 100/100 | 94/100 | 61/67 | 67 |
| OVH 27B | 97/100 | 97/99 | 61/67 | 69 |
| OVH 9B | 98/100 | 94/99 | 62/69 | 70 |

Judge rates are descriptive and were not validated against a new blinded human-label set.

## Decision

The screening supports a shortlist, not selection:

1. **Highest point estimate:** OVH Qwen3.6-27B, subject to latency/cost constraints and repeated unseen-holdout confirmation.
2. **Operational baseline:** DeepInfra Qwen3-14B `standard`, based on the lowest observed p95 and complete mutation/permission results in this run.
3. **Cost candidates:** DeepInfra Qwen3-14B `flex` and OVH Qwen3.5-9B, with explicit latency and contract-pass trade-offs.

DeepInfra Qwen3.6-27B should not advance for write-heavy deployment until its mutation failures are understood.

## Required next validation

- use an unseen holdout split by scenario family;
- repeat generations in randomized/interleaved blocks;
- preserve first-attempt availability and timeout outcomes;
- predefine model contrasts and safety non-inferiority criteria;
- expand structured API truth beyond three cases per configuration;
- human-audit a blinded sample of passes.

## Evidence

- Sanitized aggregate: [`data/corrected-full-matrix-v5.summary.json`](./data/corrected-full-matrix-v5.summary.json)
- Provenance: [`provenance.json`](./provenance.json)
- Campaign manifest: [`manifest.json`](./manifest.json)
- Release checksums: [`MANIFEST.sha256`](./MANIFEST.sha256)
