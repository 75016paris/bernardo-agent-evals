# Synthetic fixture database

The evaluation uses a deterministic SQLite baseline containing fictional users, restaurants, schedules, constraints, leave requests, closures, and replacement states. No production data is included.

## Coverage

The fixture contains two isolated restaurant tenants and representative:

- administrator, manager, kitchen, and floor roles;
- services, contracts, preferences, restrictions, and leave states;
- pending, accepted, rejected, and cancelled replacement requests;
- planning and compliance scenarios used by the evaluation contract.

Names are memorable fictional test labels; some borrow public-figure names without affiliation or claims about those people.

## Reproducibility

Every case runs against an isolated clone of the baseline, preventing state leakage between mutation tests. Rebuild validation checks:

- fixture identity and foreign keys;
- tenant isolation;
- scheduling and replacement-state consistency;
- stable logical fingerprints;
- safe reset and clone targets.

A failed rebuild preserves the previous valid baseline.

## Frozen business time

```text
Evaluation time: 2029-06-11T09:00:00+02:00
Timezone: Europe/Paris
```

The override drives prompts, date helpers, and planning tools. Real time remains responsible for latency, timeout, and token-expiry measurements.

The complete 100-case public contract is in [`evaluation/cases.json`](../evaluation/cases.json).
