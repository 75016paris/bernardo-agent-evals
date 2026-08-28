# Bernardo v3 synthetic fixture database

`bernardo_eval_fixture_v3` is the deterministic SQLite baseline for benchmark users, tenants, schedules, constraints, and replacement states. It contains no production data; records are fictional and versioned.

Controlled source artifacts—the database, manifest, generator/validator, and procedure—live under `packages/api/bernardo-eval` in the product workspace. Generation uses the product schema and migrations and aligns with the corrected [`agent-mvp@7` public contract](../04-appendix/agent-mvp-v7.json).

## Coverage and isolation

The fixture covers two isolated tenants and representative:

- administrator, manager, kitchen, and floor roles;
- shift, contract, preference, restriction, leave, and closure states;
- replacement requests across pending, accepted, rejected, and cancelled states.

Rebuilds produce stable identifiers and business facts. Each case runs against an isolated baseline clone so parallel execution and cleanup cannot leak state between observations.

## Frozen business clock

```text
BERNARDO_EVAL_NOW=2029-06-11T09:00:00+02:00
TZ=Europe/Paris
```

The reference week is Monday 11 June through Sunday 17 June 2029. The following compliance week, 18–24 June, contains four services and zero alerts; it is not an empty schedule. The override drives prompts, date helpers, and planning tools, making relative dates and cross-run comparisons reproducible. The real clock still measures latency, timeouts, and token expiry; normal runtime uses the actual date when the override is absent.

## Fixture guarantees

The validator checks:

- fixture identity, foreign keys, and tenant isolation;
- scheduling, contract, leave, closure, and replacement-state consistency;
- deterministic logical fingerprints across rebuilds;
- safe reset targets and per-case clone integrity.

Reset and clone operations reject unsafe targets, replace only validated baselines atomically, and run canaries on rollback clones. A failed rebuild preserves the previous valid baseline.

## Controlled verification

From `app/comptoir`:

```sh
bun run --cwd packages/api eval:bernardo:reset
bun run --cwd packages/api eval:bernardo:validate
bun run --cwd packages/api eval:bernardo:test
bun run --cwd packages/api eval:bernardo:canary
```

The detailed operator procedure remains with the controlled fixture source.
