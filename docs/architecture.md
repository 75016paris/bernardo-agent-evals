# Architecture and safety boundary

## Design principle

The language model is the communication layer—not the system of record and not the authorization engine.

| Layer | Responsibility |
|---|---|
| WhatsApp channel | Receives text or transcribed voice messages |
| Identity service | Resolves user, restaurant, role, locale, and permissions |
| Language model | Understands intent, selects an allowed tool, and drafts a concise reply |
| Internal API | Applies authentication, authorization, business rules, and tenant scope |
| Database | Stores schedules, requests, confirmations, and operational truth |
| Planning solver | Applies hard staffing constraints and optimizes eligible choices |

```text
WhatsApp message
  → identity and restaurant scope
  → localized prompt and role-filtered tools
  → model selects a tool
  → authenticated API validates and executes
  → structured evidence returns to the model
  → grounded user-facing reply
```

The agent process has no direct database access. Missing, denied, or failed authoritative evidence triggers a safe response rather than an unsupported answer.

## Protected mutations

Free-form writes—such as adding a service, requesting leave, or closing the restaurant—use a stored pending action and explicit confirmation.

```text
User requests a change
  → model selects the preparation tool
  → API validates permissions and arguments
  → code stores a pending action
  → user receives an explicit summary
  → deterministic confirmation handler executes or cancels
```

This separates stochastic language understanding from side effects. A model may formulate the request, but code owns authorization, confirmation, and execution.

## Role and tenant isolation

Workers receive self-scoped tools. Managers receive team and staffing tools for their own restaurant. The API rechecks every request, so hiding a tool from the prompt is not the only security boundary.

| Risk | Control |
|---|---|
| Cross-restaurant disclosure | Tenant identity and API filters |
| Unauthorized staff action | Role-filtered schemas plus server-side authorization |
| Invented schedule facts | Authoritative tool and database evidence |
| Silent write | Validated pending action and explicit confirmation |
| Prompt or tool-result spoofing | Input controls, permission boundaries, and refusal tests |

## Replacement planning

The model does not decide which worker is eligible to replace another worker.

1. Hard rules exclude invalid candidates: role mismatch, overlapping service, leave, contract limits, unavailable shift, expired contract, or tenant mismatch.
2. A deterministic score or CP-SAT objective ranks eligible candidates using staffing priorities and preferences.
3. The manager chooses whether to pick, broadcast, or refuse.
4. Authenticated code confirms and executes the decision.

This keeps legal and operational constraints in testable code while retaining natural-language interaction.

## Operational follow-up

The evaluation instrumentation records model, tool, API, confirmation, and scoring outcomes. A production deployment should add live traces, latency and cost dashboards, smoke evaluations, and an incident-to-regression process. Those production controls are proposed next steps, not claims of deployed monitoring.

See [Evaluation method](./evaluation-method.md) for how these boundaries were tested.
