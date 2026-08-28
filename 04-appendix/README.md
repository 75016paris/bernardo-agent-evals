# Dataset notes

[`agent-mvp-v7.json`](./agent-mvp-v7.json) is the sanitized 100-case generation and scoring snapshot bound to the active final-runtime release. It includes corrected compliance API truth, temporal-scope matching, and numeric-hour equivalence.

The historical v5 release remains reproducible from candidates generated under v4 and exactly rescored under v7. The active final-runtime release instead generated fresh candidates with v7 directly.

The frozen 19-case profile name `shared-failures-current-v1` is a historical development-panel identifier, not the active release’s current shared-failure set. Renaming it would invalidate the dataset fingerprint.
