# Architecture—the LLM/API/database boundary

## Principle

The model is **not** the system of record, and product intelligence is not reduced to an LLM call.

| Layer | Responsibility |
|---|---|
| **Channel**—WhatsApp text or voice note through STT | Accessible human interface |
| **LLM** | Understand intent, select a tool, extract arguments, formulate a short reply |
| **Deterministic services**—identity, AuthZ, dates, SQL, confirmations, ranking, solver | Replayable and auditable business decisions under constraints |

The LLM is the flexible communication interface. Structured decisions—who may replace whom and under which rules—remain in code and solvers rather than a stochastic completion.

---

## Message path

```text
WhatsApp number
  → bounded input-security preflight: explicit encoded authority/control attempts
  → identity service: userId, restaurantId, role
  → bounded context assembly
  → LLM completion → tool call?
       → yes: tool calls an authenticated internal API
               API applies authorization, business logic, and scoped SQL
               structured result returns to the model
       → short final WhatsApp reply
```

| Layer | Owns |
|---|---|
| **Channel / STT** | Voice-to-text and channel adaptation; the rest of the pipeline remains textual |
| **LLM** | Routing, argument formulation, phrasing |
| **Bot tools** | Structured contract, authenticated HTTP client, channel formatting |
| **Internal API** | Authentication, permissions, dates, queries, candidate ranking, solver |
| **Database** | Persistent truth |

---

## Mutations

Free-form protected mutations use a stored pending action and explicit confirmation:

```text
LLM proposes a mutation
  → API validates the request
  → code stores pending action and verified arguments
  → user receives explicit confirmation
  → deterministic confirmation handler executes or cancels
```

Direct responses to a specific proposal—replacement accept/reject and open-shift claim/decline—treat the user’s response as the decision and execute through the authenticated API. Language may be stochastic; side effects cannot be.

---

## Multi-actor replacement flow

A critical business journey starts when a worker reports unavailability. Free-form worker and manager decisions use pending confirmation; a candidate’s accept/reject response to a specific proposal executes directly through the API.

```mermaid
sequenceDiagram
  autonumber
  actor A as Worker A
  participant Bot as WhatsApp agent
  participant Code as Confirmation handler
  participant API as Business API
  actor M as Manager
  actor B as Candidate B

  A->>Bot: Report unavailability
  Bot->>API: report_unavailable (prepare)
  Bot->>Code: Store pending action
  Bot-->>A: Explicit yes/no confirmation
  A->>Code: yes
  Code->>API: Create pending replacement
  API-->>M: Notify with ranked candidates

  M->>Bot: pick | broadcast | refuse
  Bot->>API: Validate decision
  Bot->>Code: Store pending manager action
  Bot-->>M: Explicit yes/no confirmation
  M->>Code: yes
  Code->>API: Execute review decision

  alt pick or broadcast
    API-->>B: Replacement proposal
    B->>Bot: accept or reject
    Bot->>API: respond_replacement
    API-->>A: Outcome
    API-->>M: Outcome
  else refuse
    API-->>A: Request closed
  end
```

| Step | Decision-maker | DB side effect |
|---|---|---|
| Report unavailability | Worker intent; LLM routes tool | Code after explicit confirmation |
| Pick, broadcast, or refuse | Manager | Code after manager confirmation |
| Candidate acceptance | Candidate | API through `respond_replacement` |
| Candidate eligibility and tenant scope | Deterministic rules | API/ranker, never the LLM |

---

## Replacement candidates: hard filters, soft scores, and CP-SAT

The system does not ask the LLM who the best replacement is. The API produces an ordered candidate list; the manager chooses pick, broadcast, or refuse.

### Two classes of rules

| Rule type | Effect | Examples |
|---|---|---|
| **Hard constraint** | Excludes a candidate | Wrong role; overlapping service; approved/pending holiday; hour cap exceeded; unavailable shift; expired contract; unauthorized cross-restaurant assignment |
| **Soft objective** | Orders eligible candidates | Exact sub-role; staffing priority; contract-hour deficit; lunch/dinner preference; split-shift or overtime preference |

```text
Worker pool
  → hard eligibility filters
  → eligible candidates
  → deterministic score or solver objective
  → ordered top-N with reasons
  → manager chooses pick/broadcast/refuse
  → code confirms and executes through API
```

### CP-SAT and deterministic fallback

When available, the same hard-constraint set can feed an iterative CP-SAT solver rather than an additive score. If the sidecar is unavailable or returns no candidates, the API uses the same hard filters plus the explainable soft-score fallback. The LLM computes neither path.

| Engine | Role |
|---|---|
| **CP-SAT / OR-Tools sidecar** | Primary constrained planning/autostaff engine and iterative replacement ranking when available |
| **Deterministic ranker** | Same hard filters plus explainable soft score, used directly or as fallback |
| **LLM** | No eligibility or candidate-order calculation |

For global planning, CP-SAT also encodes hard legal limits and soft penalties such as target-hour deviations and team preferences: feasible first, then optimize.

---

## Read/write boundary

The agent process has no direct database access. Reads use model-selected, role-authorized tools backed by authenticated APIs; typed outcomes distinguish answered, authorization-denied, execution-failed, and not-attempted states. Missing evidence, denial, or execution failure can trigger a safe fallback. Protected free-form writes use deterministic confirmation, while direct proposal responses execute through authenticated API handlers. Lexical relevance is telemetry, not a routing gate.

---

## Relationship to business risk

| If the model did everything | Bernardo boundary |
|---|---|
| Invented SQL or injection | No DB access in the agent process |
| Silent incorrect write | Confirmation enforced for protected free-form writes; direct proposal responses use authenticated handlers |
| Cross-restaurant disclosure | Identity token and API tenant filters |
| Invented replacement candidate | Hard filters plus deterministic ranking/CP-SAT |
| Plausible but false answer | Tool-evidence and DB truth gates |

Trace contract: [`03-evidence/observability.md`](../03-evidence/observability.md).
