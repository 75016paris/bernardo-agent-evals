# Observability evidence policy

The active final-runtime campaign publishes 600 candidate observations from six complete, zero-infrastructure-error rows. The public [release report](./releases/final-runtime-full-matrix-v1-20260828/report.md) contains sanitized aggregates and charts, and three [selectively sanitized case walkthroughs](./examples/README.md) show the scoring path. Complete per-candidate artifacts, failed provider-attempt campaigns, and raw trace content remain controlled.

The evaluation harness records a trace per case with:

1. identity and deterministic business-clock context;
2. assembled prompt metadata and prompt hash;
3. offered tool schemas;
4. tool calls and structured API evidence;
5. confirmation and policy paths;
6. reply, DB, API-truth, and tool gate outcomes with applicability;
7. independent judge identity, rubric, validity, and applicability when qualitative judges are enabled;
8. candidate latency, token usage, and rate-card cost attribution;
9. campaign, model-row, dataset, scoring-contract, and provenance fingerprints.

For controlled evaluation runs, each candidate observation is written to an immutable local artifact before secondary judges execute. This permits judge retry or audit without regenerating the candidate response. Qualitative judges were disabled in the active deterministic remediation screen; candidate and system-layer attribution remains recorded. Except for the bounded fictional details reproduced in the three walkthroughs, raw replies, full prompts, tool arguments, API bodies, and incomplete provider-attempt campaigns remain controlled and are excluded from public aggregates.

