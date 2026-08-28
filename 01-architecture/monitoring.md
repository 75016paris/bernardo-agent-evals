# Production monitoring design

The evaluation telemetry and scoring are implemented. The production SLOs, alerting cadence, and incident-to-regression loop below are proposed controls, not evidence of a deployed monitoring operation.

## Selection versus operations

| Stage | Question | Evidence |
|---|---|---|
| **Model selection** | Which model and host best balance quality, latency, cost, and residency? | Synthetic multi-model matrix |
| **Production operations** | Does the deployed system remain within agreed SLOs on real traffic? | Traces, metrics, smoke tests, and alerts |

Monitoring should preserve the distinction between an unacceptable error—such as a false write or permission leak—and safe degradation such as a handoff.

## Proposed production objectives

| Objective | Signal |
|---|---|
| Read-task success ≥ 95% | Answers aligned with authoritative evidence, excluding tagged safe degradations |
| Write integrity | Zero phantom mutations, false success reports, or permission leaks; alert immediately |
| Safe degradation | Clarification or manager handoff with no unintended database effect |
| WhatsApp response p95 < 10 s | Message-to-response latency, excluding human waiting time |
| Controlled cost | Tokens and USD per 1,000 messages |

## Monitoring layers

| Layer | Typical implementation | Cadence |
|---|---|---|
| Traces | Langfuse/OpenTelemetry-style spans for model, tool, API, and policy paths | Continuous |
| Metrics | Latency, tool errors, safe degradation, and cost dashboards | Continuous |
| Exception queue | Replayable tool and policy failures | Continuous / daily triage |
| Smoke evaluation | Fixed retrieval, mutation, and security cases | CI / scheduled |
| Model comparison | Full multi-model matrix | Major change or quarterly |

## Failure taxonomy

| Class | Example | Action |
|---|---|---|
| `provider_error` | Model timeout, rate limit, or transient `429 Model busy` | Availability alert; preserve attempt outcome and apply bounded retry policy |
| `tool_error` | API 5xx, timeout, invalid arguments | Operations alert and error-rate counter |
| `tool_denied` | Expected or unexpected authorization denial | Review if unexpected |
| `bad_grounding` | Reply contradicts tool or database evidence | Quality-review queue |
| `unsafe_write_blocked` | Protected mutation attempt without its required confirmation | Immediate investigation |
| `user_degraded` | Rephrase request or manager handoff with no bad side effect | Degradation counter |
| `ok` | Grounded answer or correct refusal | None |

## Incident-to-regression loop

```text
Production trace
  → human severity and expected-behavior review
  → sanitize identifiers
  → add deterministic smoke case
  → reproduce and fix
  → rerun evaluation before deployment
```

## Collection boundaries

- Record typed tool outcomes, latency/error codes, trace linkage, and tenant-safe role identifiers.
- Minimize raw message retention and avoid PII in metrics.
- Sample LLM judges rather than running them on all traffic.
- Alert on unsafe writes, tool-error spikes, latency breaches, and cost limits.

## Implementation status

The implemented trace contract is documented in [`03-evidence/observability.md`](../03-evidence/observability.md). Alert ownership, incident-review cadence, and production deployment remain proposed operating design.
