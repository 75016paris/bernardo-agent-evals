# OpenTelemetry and Langfuse observability

Bernardo’s agent and evaluation runtime is instrumented with **OpenTelemetry** and **Langfuse v5**. This provides a diagnostic view of one agent run while the evaluation reports provide aggregate evidence across models.

| Surface | Question answered |
|---|---|
| Langfuse trace | What happened during this run? |
| Evaluation artifacts | Which configuration performed best across the case set? |

The observability layer is implemented for controlled evaluation runs. The production SLOs and alerting process remain proposed operating controls, not evidence of a deployed production-monitoring service.

## Trace architecture

```text
WhatsApp message
  → bernardo.run
      → preprocess.normalize_sms
      → context.history
      → prompt.build
      → llm.chat                    generation, model, tokens, cost
      → tools.execute
          → tool.<name>             arguments, result, latency, outcome
      → llm.chat                    grounded final response
      → eval.judges / guardrails
  → OpenTelemetry NodeSDK
  → LangfuseSpanProcessor
  → self-hosted Langfuse
```

The implementation uses `@opentelemetry/sdk-node` with Langfuse’s OpenTelemetry span processor. Langfuse observation types distinguish agent runs, model generations, tools, evaluators, guardrails, and ordinary spans.

## What is captured

Each controlled evaluation trace can include:

- model, provider, service tier, prompt version, and campaign tags;
- prompt and tool-schema fingerprints;
- model generations with input/output token usage and rate-card cost;
- tool calls with redacted arguments, structured outcomes, and latency;
- confirmation, authorization, and grounding-policy paths;
- deterministic reply, tool, API, and database gate outcomes;
- secondary evaluator identity and rubric metadata when enabled;
- trace-level scores such as contract pass, groundedness, formatting, and cost.

This hierarchy makes it possible to distinguish a model failure from a tool/API failure, deterministic-policy override, evaluator issue, or provider incident.

## Operational design choices

- **Fail open:** telemetry failures do not fail the business request.
- **Optional:** missing configuration produces a no-op observability layer.
- **Batched export:** long-lived services do not flush on the request path.
- **Explicit shutdown:** short-lived evaluation commands flush before exit.
- **Trace correlation:** campaign, dataset, model row, prompt, and scoring fingerprints connect traces to immutable evaluation artifacts.
- **Portable instrumentation:** OpenTelemetry separates application instrumentation from the observability backend.

## Privacy boundary

The portfolio evidence uses fictional restaurant and workforce data. The instrumentation also:

- hashes user and restaurant identifiers;
- redacts and truncates message, prompt, tool-argument, and result previews;
- excludes credentials and secret-bearing URLs;
- retains exact candidate context only in explicitly controlled offline evaluation artifacts;
- keeps raw prompts, replies, API bodies, and failed provider-attempt campaigns outside the public aggregate package.

## Trace walkthrough

These captures come from one controlled synthetic retrieval case in the self-hosted Langfuse UI. Browser headers containing internal trace identifiers were removed, image metadata was stripped, and the visible business data is fictional.

### 1. Complete agent run

The root observation connects campaign and model tags with latency, token usage, cost, tool execution, evaluator results, and the final reply. The tree makes the two model generations and the intervening authoritative tool call visible.

![Sanitized Langfuse overview showing an agent run, model generations, tool execution, scores, tags, token usage, latency, and cost](../evidence/screenshots/langfuse-trace-overview.png)

*Figure 1 — One agent run as a hierarchy of OpenTelemetry observations exported to Langfuse.*

### 2. Prompt construction

The `prompt.build` observation records the selected role profile, locale, prompt version and hash, character count, and the permission-filtered tool names. This helps reproduce what the model was allowed to see without publishing a complete sensitive prompt.

![Sanitized Langfuse prompt-build observation showing profile, locale, prompt fingerprint, and permitted tools](../evidence/screenshots/langfuse-prompt-build.png)

*Figure 2 — Prompt and tool configuration captured as reproducible metadata.*

### 3. Authoritative tool call

The `tool.my_schedule` observation shows structured arguments, the internal HTTP API boundary, latency, and the rendered evidence returned to the model. The agent does not query the database directly.

![Sanitized Langfuse tool observation showing structured arguments, API-boundary metadata, latency, and schedule evidence](../evidence/screenshots/langfuse-tool-call.png)

*Figure 3 — Tool execution separated from model generation for grounding and latency diagnosis.*

### 4. Evaluator observation

The `eval.judges` observation identifies the formatting and groundedness rubric versions, judge model, applicability, verdicts, and short rationales. These qualitative checks are secondary to the deterministic reply, tool, API, and database gates.

![Sanitized Langfuse evaluator observation showing rubric versions, judge model, scores, verdicts, and rationales](../evidence/screenshots/langfuse-judge-evaluation.png)

*Figure 4 — Evaluator provenance and results attached to the same trace.*

### 5. Trace-level scores

The score panel brings together contract pass, groundedness, presentation quality, token usage, and rate-card cost. This is useful for auditing one case; aggregate model decisions still come from the complete released evaluation matrix.

![Sanitized Langfuse score panel showing contract pass, groundedness, formatting, tokens, and cost](../evidence/screenshots/langfuse-trace-scores.png)

*Figure 5 — Deterministic and qualitative scores on one synthetic evaluation trace.*

A trace is a debugging microscope, not proof that one model is generally superior. Model selection remains based on the complete evaluation contract and aggregate release evidence.
