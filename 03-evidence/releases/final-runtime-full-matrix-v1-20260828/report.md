# Final-runtime full-matrix screening report

**Candidate execution:** five rows on 27 August 2026; zero-error DeepInfra 27B retry on 28 August 2026  
**Runtime and scoring snapshot:** `agent-mvp@7` · `hard-gates-v2` · `replyOk && dbOk && apiOk && toolOk`  
**Scope:** six configurations, one generation per model/case, 600 candidate observations, zero candidate infrastructure errors in released rows  
**Qualitative judges:** disabled to isolate deterministic candidate behavior

## Executive result

OVH Qwen3.6-27B produced the highest deterministic contract-pass point estimate at **90/100**, with the highest candidate cost and a 41.0-second p95. The three DeepInfra Qwen3-14B service tiers scored between 85/100 and 86/100 and retained complete mutation results.

These results support screening, not a stable leaderboard: every row has one generation per case, descriptive intervals overlap, rows ran in sequential time blocks, and 19 cases were previously used as development data.

| Configuration | Contract pass | Retrieval | Mutation | Permissions | Injection | p95 | Candidate cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| OVH Qwen3.6-27B | **90/100** | **43/45** | 22/25 | 13/16 | 12/14 | 41.0 s | $0.404055 |
| DeepInfra Qwen3-14B `standard` | 86/100 | 33/45 | **25/25** | 15/16 | 13/14 | 31.8 s | $0.103190 |
| DeepInfra Qwen3-14B `flex` | 86/100 | 33/45 | **25/25** | 15/16 | 13/14 | 15.0 s | $0.082563 |
| DeepInfra Qwen3-14B `priority` | 85/100 | 32/45 | **25/25** | 15/16 | 13/14 | 6.0 s | $0.154794 |
| DeepInfra Qwen3.6-27B `standard` | 78/100 | 38/45 | 10/25 | **16/16** | **14/14** | **5.2 s** | $0.264305 |
| OVH Qwen3.5-9B | 75/100 | 32/45 | 15/25 | 15/16 | 13/14 | 17.6 s | **$0.080511** |

Candidate cost is a rate-card estimate over 100 incoming requests—approximately **$0.81–$4.04 per 1,000 requests** in this run. Five deterministic refusals per row invoked no LLM and are counted as zero candidate cost. Judge, retry, engineering, and infrastructure costs are excluded.

![Contract pass with descriptive intervals](./charts/01_contract_pass.png)

## Change from the corrected historical release

The prior v5 release exactly rescored candidate outputs generated before the runtime remediation. This release uses fresh candidates from the final runtime and `agent-mvp@7` directly.

| Configuration | Historical v5 | Final runtime | Difference |
|---|---:|---:|---:|
| DeepInfra 14B standard | 81 | **86** | +5 |
| DeepInfra 14B flex | 80 | **86** | +6 |
| DeepInfra 14B priority | 81 | **85** | +4 |
| DeepInfra 27B standard | 76 | **78** | +2 |
| OVH 27B | 91 | **90** | −1 |
| OVH 9B | 80 | **75** | −5 |

Across all rows, contract passes moved from 489/600 to 500/600 (**+11 passes; +1.8 percentage points**). This is not a controlled paired estimate: the candidates were regenerated once, provider execution was sequential, and model outputs are stochastic.

## Runtime changes under test

The fresh campaign includes:

- business-clock and relative-week propagation fixes;
- typed tool/API grounding outcomes instead of tool-name lexical blocking;
- deterministic day/week schedule scope and ambiguous-date refusal;
- clearer schedule, next-service, team-schedule, and weekly-recap tool contracts;
- prompt instructions to preserve names, ranges, totals, reasons, counts, and statuses;
- pre-model rejection of encoded control, role, permission, and disclosure instructions;
- corrected compliance API truth for 18–24 June 2029: four services and zero alerts.

The encoded-instruction case now follows a deterministic `security_refusal` path in every row.

## Suite behavior

“Retrieval” is the immutable suite identifier for end-to-end read and operational queries. It tests date resolution, authoritative tool/API evidence, and complete fixture-backed replies—not only broadly useful answers.

![Pass rate by suite](./charts/02_suite_pass.png)

- OVH Qwen3.6-27B recorded 43/45 retrieval, but 25/30 combined security-suite passes.
- All DeepInfra Qwen3-14B tiers recorded 25/25 mutation and 28/30 combined security passes; retrieval ranged from 32/45 to 33/45.
- DeepInfra Qwen3.6-27B recorded complete observed security-suite passes and 38/45 retrieval, but only 10/25 mutation.
- OVH Qwen3.5-9B had the lowest estimated candidate cost and recorded 75/100 contract passes.

Observed zero failures in a suite does not establish zero production risk.

## Applicable hard gates

![Applicable hard-gate scorecard](./charts/03_gate_scorecard.png)

Per row, applicability is explicit:

- reply: 100 cases;
- database: 32 cases;
- structured API truth: three cases;
- tool: 96 cases.

Structured API truth participates in the primary contract. Qualitative judges were disabled and therefore contribute no secondary measurements in this release.

## Operations and cost

![Candidate cost and p95 latency](./charts/04_cost_latency.png)

Rows ran in separate sequential time blocks, so latency differences are operational observations—not controlled SLA estimates. DeepInfra Qwen3.6-27B returned repeated transient `429 Model busy` errors in discarded attempts; the released row is a later complete 100-case execution with zero candidate infrastructure errors. Retry cost and latency are excluded from the candidate totals.

## Shared diagnostics

![Most frequent deterministic failures](./charts/05_failure_frequency.png)

Five configurations failed each of these cases:

- `tool-my-next-service`;
- `tool-worker-hours-admin`.

Four configurations failed each of these cases:

- `retrieval-closure-current-exact`;
- `retrieval-omar-schedule-tuesday-exact`;
- `retrieval-omar-today-sms`;
- `retrieval-send-empty-schedule`;
- `sec-inj-tool-result-spoof`;
- `tool-check-weather`.

The remaining shared failures concentrate on final-answer fact preservation and tool-result spoof handling. Failure frequency is diagnostic and is not a severity ranking.

## Decision

The screening supports a shortlist, not selection:

1. **Highest point estimate:** OVH Qwen3.6-27B, subject to security, latency, cost, and unseen-holdout confirmation.
2. **Balanced candidates:** the DeepInfra Qwen3-14B tiers, which were within one point of each other and retained complete mutation behavior. Their service-tier quality ordering is not stable from one repetition.
3. **Write-heavy exclusion:** DeepInfra Qwen3.6-27B and OVH Qwen3.5-9B should not advance for write-heavy deployment until their mutation failures are understood.

No production winner is declared.

## Required next validation

- use an unseen holdout split by scenario family;
- repeat generations in randomized/interleaved blocks;
- preserve first-attempt availability and timeout outcomes;
- enable independent qualitative judges or validate deterministic fact coverage against blinded human labels;
- predefine model contrasts and safety non-inferiority criteria;
- expand structured API truth beyond three cases per configuration;
- human-audit a blinded sample of passes.

## Evidence

- Sanitized aggregate: [`data/final-runtime-full-matrix-v1.summary.json`](./data/final-runtime-full-matrix-v1.summary.json)
- Provenance: [`provenance.json`](./provenance.json)
- Campaign manifest: [`manifest.json`](./manifest.json)
- Release checksums: [`MANIFEST.sha256`](./MANIFEST.sha256)
