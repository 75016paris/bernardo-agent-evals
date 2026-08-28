# Final-runtime full matrix v1 — screening release

**Status:** released.

- Candidate execution: `2026-08-27T14-47-03-415Z-61427` plus the zero-error DeepInfra 27B retry `2026-08-28T06-59-07-716Z-56803`
- Runtime and scoring snapshot: `agent-mvp@7`
- Contract: `hard-gates-v2`
- Campaign scope: six configurations × 100 cases = 600 candidate observations
- Qualitative judges: disabled for this deterministic remediation screen
- Candidate infrastructure errors in released rows: zero
- Public contents: sanitized aggregate, provenance, manifest, checksums, report, and charts

Files: [`report`](./report.md) · [`aggregate`](./data/final-runtime-full-matrix-v1.summary.json) · [`provenance`](./provenance.json) · [`manifest`](./manifest.json) · [`checksums`](./MANIFEST.sha256) · [`charts`](./charts/)

This release measures the remediated runtime on one generation per model/case. It supports shortlisting and remediation priorities, not stable ranking or production selection.
