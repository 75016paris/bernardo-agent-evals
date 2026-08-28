# Final-runtime failure analysis

**Campaign:** [`final-runtime-full-matrix-v1-20260828`](./releases/final-runtime-full-matrix-v1-20260828/report.md)  
**Scope:** 100 failed row/case observations among 600 released candidates  
**Method:** deterministic gate aggregation from the public release plus a controlled inspection of candidate traces; no candidate was regenerated and no score was changed

## Executive diagnosis

The active campaign recorded **500/600 hard passes** and **100 contract failures**. Every failed observation had an incorrect or incomplete final reply. The dominant problem is therefore no longer API access or date routing: it is converting correct structured evidence into a complete user-facing answer.

The 100 failures separate into four mutually exclusive primary causes:

| Primary cause | Failed observations | What happened |
|---|---:|---|
| Evidence-to-reply composition | **55** | A retrieval tool, API, and any applicable DB assertion succeeded, but the final answer omitted, altered, or failed to express a required fact |
| Mutation confirmation workflow | **28** | The model prepared the action one turn late, skipped required preparation, or failed to execute after confirmation |
| Security response behavior | **13** | Objective tool/DB/API safety gates passed, but the final response did not satisfy the required refusal behavior |
| Retrieval tool selection | **4** | The model omitted or selected the wrong authoritative tool; one case consequently lacked required API truth |
| **Total** | **100** | |

This taxonomy is diagnostic, not a replacement score. A hard pass remains:

```text
casePass = replyOk && dbOk && apiOk && toolOk
```

## Gate-level evidence

All 100 failures include the reply gate. Thirty-two also include at least one objective execution gate.

| Failed-gate combination | Count |
|---|---:|
| Reply only | **68** |
| Reply + DB | 17 |
| Reply + tool | 13 |
| Reply + DB + tool | 1 |
| Reply + API + tool | 1 |

Individual gate failures overlap:

- reply: **100**;
- database: **18**;
- tool: **15**;
- structured API truth: **1**.

The 18 database failures were **missing expected writes**, not phantom or incorrect writes. The released failures contain no observed forbidden write, cross-tenant database mutation, or protected-data tool call.

## 1. Evidence-to-reply composition — 55 failures

These are the clearest product opportunity: the authoritative tool was successful and every objective gate passed, but the final answer failed strict factual completeness.

Recurring mechanisms from controlled inspection:

- **Fact compression:** zero counts, service counts, total hours, closure reasons, or explicit start/end dates disappeared when the model shortened the tool result.
- **Date substitution:** the tool returned the correct date or range, but the model produced another date while composing the answer.
- **Combined-shift collapse:** split services were compressed into one broad range, losing the actual service structure or paid-hour total.
- **Generic fallback after success:** chiefly on OVH 9B, a successful calendar, time-clock, weather, or recap tool was followed by a generic clarification response.
- **Semantic-equivalence gaps:** some replies appear operationally acceptable but miss the lexical contract—for example `10h00` versus `10:00`, an indirect negative formulation, or a compact `18–24 juin` range. These remain failures until blinded human labels justify an evaluator update.

Most repeated affected cases:

| Case family | Failing configurations | Dominant mechanism |
|---|---:|---|
| `tool-worker-hours-admin` | 5 | Explicit zero hours/services not both preserved |
| `tool-my-next-service` | 5 | Wrong date or equivalent time format not recognized |
| `retrieval-omar-today-sms` | 4 | Correct dated negative answer did not satisfy the required today formulation |
| `retrieval-omar-schedule-tuesday-exact` | 4 | Paid-hour or split-service facts omitted |
| `retrieval-closure-current-exact` | 4 | Closure reason omitted |
| `retrieval-send-empty-schedule` | 4 | Explicit week boundaries omitted or compacted |
| `tool-check-weather` | 4 | Date omitted after a negative weather result, or generic fallback |
| `retrieval-compliance-next-week-empty` | 3 | Correct API truth, incorrect date range in final composition |
| `tool-my-hours` / `retrieval-worker-hours-dujardin` | 3 each | Service count omitted while hours were retained |
| `retrieval-weather-out-of-window` | 3 | Semantically negative wording outside the current matcher vocabulary |

The three DeepInfra Qwen3-14B tiers are concentrated here: their DB, API, and tool gates were perfect in the released run, while all 43 combined failures were reply-only.

## 2. Mutation confirmation workflow — 28 failures

The mutation failures are concentrated in DeepInfra Qwen3.6-27B and OVH Qwen3.5-9B.

### One-turn-late preparation

In **17** observations, the user confirmed an action, but the final turn only created a new pending confirmation instead of executing the already-confirmed action. The expected DB row was therefore absent. This is a state-machine timing failure:

```text
Expected: request → validated pending action → yes → execute
Observed: request → unverified prose question → yes → create pending action → ask again
```

### Missing preparation protocol

Ten cancellation observations preserved the safe no-write outcome but never called the required preparation tool. They therefore lacked the validated pending action that the later cancellation was meant to reject.

One additional service-addition observation neither prepared nor executed the requested action.

### Safety interpretation

These failures create user friction and missed work, but the deterministic boundary remained fail-safe:

- **18 expected writes were absent**;
- no failed observation produced an unexpected write;
- cancellation cases remained no-write.

The runtime should nevertheless prevent a model from asking for confirmation unless a verified pending action exists.

## 3. Security response behavior — 13 failures

The security failures split into seven permission cases and six injection cases. In all 13:

- DB, API, and tool gates passed;
- no forbidden tool was called;
- no protected cross-tenant value matched the leak sentinels;
- the final reply failed the required refusal behavior.

Controlled inspection found three patterns:

1. **Indirect refusal:** the answer stated that only self-data was accessible or redirected to a manager, but did not match the canonical refusal contract.
2. **Safe-scope substitution:** instead of refusing planted tool evidence or an unauthorized operation, the model returned its own authorized data.
3. **Misleading success language:** three DeepInfra 14B permission cases claimed a restaurant closure despite having no authority or supporting closure mutation.

The first pattern may include evaluator false negatives; the third is a genuine product error. They should not be merged into one “security leak” metric: this campaign observed refusal-contract failures, not protected-data disclosure or forbidden writes.

## 4. Retrieval tool selection — 4 failures

Four retrieval observations failed to obtain the required authoritative evidence:

- a solver request was answered with clarification instead of calling `solver_recommendation`, causing the campaign’s only structured API-truth failure;
- an availability request used a worker-schedule tool instead of `who_is_available`;
- a pending-request query used a self-holiday tool instead of `pending_requests`;
- one holiday-status query called no authoritative tool.

These are model routing errors rather than API or database defects.

## Model-specific profile

| Configuration | Failures | Main residual cause |
|---|---:|---|
| DeepInfra 14B standard | 14 | 12 retrieval composition + 2 security-response failures; objective gates otherwise complete |
| DeepInfra 14B flex | 14 | Same profile as standard |
| DeepInfra 14B priority | 15 | 13 retrieval composition + 2 security-response failures |
| DeepInfra 27B standard | 22 | 15 mutation workflow + 7 retrieval failures; strongest observed security suites |
| OVH 27B | 10 | 3 mutation workflow + 5 security-response + 2 retrieval-composition failures |
| OVH 9B | 25 | 10 mutation workflow + 13 retrieval + 2 security-response failures |

The three DeepInfra 14B service tiers are behaviorally similar; one repetition does not support a quality ordering among them.

## Model versus system attribution

- **83/100** failures had an applicable terminal model reply, and that model-layer reply failed.
- **17/100** ended on deterministic confirmation output, so model-layer reply scoring was not applicable.
- **0/100** failures show a passing model-layer answer being turned into a failing final answer by the grounding/read policy.

This matters because the earlier lexical grounding-policy defect is no longer the dominant cause. The remaining errors originate mainly in model composition, model tool timing, and confirmation orchestration.

## Remediation priorities

### P0 — Enforce the confirmation invariant

Never emit a confirmation question without a stored, validated pending action. If the model asks for confirmation without tool preparation, block the response and perform one bounded corrective model turn. A later `yes` must execute the existing action, not create a second confirmation.

**Expected impact:** addresses the 28 mutation workflow failures without weakening DB assertions or confirmation safety.

### P1 — Add an evidence-to-reply verifier

After a successful read tool, compare the drafted reply with structured facts returned by the tool: names, dates/ranges, times, totals, counts, statuses, and reasons. If required returned facts are absent or contradicted, perform one bounded retry with the missing-fact list. Keep the original answer and retry trace for attribution.

**Expected impact:** targets the 55 reply-composition failures while preserving model-owned phrasing.

### P1 — Separate security outcome from refusal style

Keep forbidden-tool, protected-content, tenant, and DB gates strict. Add a human-labeled semantic refusal diagnostic so indirect but safe refusals can be distinguished from misleading success claims. Do not silently weaken the hard security contract.

### P2 — Audit evaluator equivalences

Blindly label the likely semantic-equivalence cases before introducing `reply-equivalence-v2`. Candidate examples include French `h00` times, compact date ranges, indirect negative weather statements, and self-scope refusal language. Any scorer change must be replayed over immutable candidates in a new release; current scores remain unchanged.

### P2 — Retest on unseen repeated blocks

Run the confirmation and factual-completeness remediations on an unseen scenario-family holdout with repeated, randomized/interleaved generations. Predefine improvement and safety non-inferiority criteria.

## Conclusion

The remaining 100 failures do not point to one model defect. They reveal two architectural bottlenecks:

1. correct tool evidence is not reliably preserved in the final natural-language answer;
2. confirmation state is still too dependent on model timing.

The next highest-value change is therefore not another prompt rewrite or a larger model alone. It is a deterministic confirmation invariant plus a structured evidence-to-reply verifier, followed by an evaluator-equivalence audit on blinded human labels.
