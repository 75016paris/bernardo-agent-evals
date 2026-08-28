# Limitations

- This is a screening campaign, not a production selection or stable leaderboard.
- The active release generated and scored fresh candidates under `agent-mvp@7`; because 19 cases had previously been inspected, it is not an untouched holdout.
- One generation per model/case does not establish stable ranking or causal effects. The final-runtime aggregate improved by 1.8 percentage points over historical v5 candidates, but this is not a paired causal estimate.
- Hosted latency reflects provider load and sequential execution, not a controlled SLA estimate.
- DeepInfra Qwen3.6-27B required a later complete row after repeated transient `429 Model busy` failures. Failed campaign attempts and retry costs remain controlled and are excluded from released quality, latency, and cost aggregates.
- Zero observed write or security failures would not establish zero production risk.
- Structured API assertions cover 3/100 cases per configuration and require expansion.
- Qualitative judges were disabled in the active deterministic screen. Prior judge results are secondary and still require blinded human-label validation for high-stakes use.
- Candidate prices are timestamped rate-card estimates excluding judge cost, retries, engineering, and infrastructure.
- Unreachable or timed-out configurations receive no inferred quality score; only complete zero-error rows enter the active aggregate.
- Full prompts, candidate replies, tool arguments, API bodies, per-candidate artifacts, and failed campaign attempts remain controlled.
- Provenance includes relevant source hashes and a dirty-worktree fingerprint because the encompassing product worktree contained pre-existing changes.
- Production selection requires the unseen, repeated, randomized/interleaved validation described in the [active release report](../03-evidence/releases/final-runtime-full-matrix-v1-20260828/report.md#required-next-validation).
