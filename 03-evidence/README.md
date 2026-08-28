# Published evidence

- [Active final-runtime screening report](./releases/final-runtime-full-matrix-v1-20260828/report.md)
- [Active release artifacts](./releases/final-runtime-full-matrix-v1-20260828/)
- [Remaining-failure analysis](./final-runtime-failure-analysis.md)
- [Historical corrected pre-remediation release](./releases/corrected-full-matrix-v5-rescored-20260827/)
- [Trace and privacy policy](./observability.md)
- [Three sanitized case walkthroughs](./examples/README.md)

The active release contains 600 candidate observations executed and scored under `agent-mvp@7` and `hard-gates-v2`. Five rows completed on 27 August 2026; a later zero-error DeepInfra 27B retry completed on 28 August after transient provider `429` failures. Qualitative judges were disabled to isolate deterministic candidate behavior. The release supports shortlisting and remediation priorities—not stable ranking or production selection.

## Validate and regenerate charts

Run from the repository root:

```bash
python3 scripts/validate_corrected_release.py \
  03-evidence/releases/final-runtime-full-matrix-v1-20260828
uv run --python 3.11 --with-requirements scripts/requirements.txt \
  python scripts/plot_corrected_results.py \
  --data 03-evidence/releases/final-runtime-full-matrix-v1-20260828/data/final-runtime-full-matrix-v1.summary.json \
  --out /tmp/bernardo-final-runtime-charts
```

Charts regenerate from the published aggregate. In the controlled maintainer workspace, the validator also rebuilds and byte-compares the aggregate and all five charts:

```bash
python3 bernardo-agent-evals/scripts/validate_corrected_release.py \
  bernardo-agent-evals/03-evidence/releases/final-runtime-full-matrix-v1-20260828 \
  --matrix runs/final-runtime-full-matrix-v1-20260828.json \
  --chart-python /path/to/pinned-python
```

Rebuilding the aggregate requires controlled candidate artifacts. Source, aggregate, builder, plotter, and validator fingerprints are recorded in public provenance; release-file checksums are in `MANIFEST.sha256`. Three selectively sanitized walkthroughs expose the end-to-end scoring path for representative retrieval, mutation, and security observations. Credentials, exact prompts, complete raw replies, raw tool arguments, API bodies, the remaining candidate artifacts, and failed campaign artifacts remain controlled.
