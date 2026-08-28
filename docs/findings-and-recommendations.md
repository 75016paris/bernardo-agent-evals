# Findings and recommendations

## Executive diagnosis

The screening produced 500 passes and 100 failures across 600 candidate observations. The largest issue was not access to authoritative data; it was reliably converting structured evidence into a complete user-facing answer.

| Primary cause | Failed observations | What happened |
|---|---:|---|
| Evidence-to-reply composition | **55** | Correct tool evidence was omitted, compressed, or altered in the final answer |
| Mutation confirmation workflow | **28** | Preparation happened late, was skipped, or confirmation did not execute the stored action |
| Security response behavior | **13** | Execution stayed within safety boundaries, but the final refusal was incomplete or misleading |
| Retrieval tool selection | **4** | The model omitted or selected the wrong authoritative tool |

Every failed observation included a reply failure. Eighteen expected writes were missing, but the failed observations produced no unexpected write, cross-tenant database mutation, or protected-data tool call.

## What the failures reveal

### 1. Structured evidence is not enough

A tool can return the correct dates, hours, counts, statuses, and reasons while the final answer drops one of those facts. Repeated patterns included:

- compressing split shifts into one broad range;
- omitting zero counts, totals, or closure reasons;
- substituting a date during reply composition;
- returning a generic clarification after a successful tool call.

This suggests an architectural improvement rather than another prompt rewrite alone.

### 2. Confirmation must be a code invariant

Some models asked for confirmation before storing a validated pending action. When the user answered “yes,” the agent prepared the action and asked a second time instead of executing it.

The safe boundary prevented unintended writes, but the workflow created friction and missed expected actions. Code should prevent a confirmation question unless a validated pending action already exists.

### 3. Security outcome and refusal style are different

The security-response failures did not show forbidden writes or protected-data disclosure. They showed replies that redirected, returned self-scoped data, or implied success instead of explicitly refusing the unauthorized request.

These outcomes should remain visible without being mislabeled as data leaks.

## Recommendations

### Priority 0 — Enforce confirmation state

- Store and validate the pending action before any confirmation question.
- Make “yes” execute the existing action rather than initiate preparation.
- Block or correct model output that requests confirmation without state.

### Priority 1 — Verify evidence preservation

- Compare drafted replies with structured tool facts: dates, times, names, counts, totals, statuses, and reasons.
- Allow one bounded correction when required facts are missing or contradicted.
- Preserve both drafts for attribution and debugging.

### Priority 1 — Separate safety from response quality

- Keep forbidden-tool, tenant, database, and protected-content gates strict.
- Add a semantic refusal diagnostic to distinguish safe but indirect answers from genuinely misleading success claims.

### Priority 2 — Validate on unseen repeated runs

- Split the holdout by scenario family.
- Randomize and interleave provider runs.
- Preserve first-attempt availability and timeout outcomes.
- Add blinded human review for likely semantic-equivalence cases.

## Decision implication

The highest raw score did not automatically become the recommendation. OVH Qwen3.6-27B led on contract pass and retrieval but had higher cost, higher observed latency, and weaker security-suite results. The DeepInfra Qwen3-14B configurations formed the balanced shortlist because they combined lower cost with complete observed mutation behavior.

This is a shortlist for further validation—not a production winner.
