# Experiments log

Set: `eval/ofoq` (30 questions: 24 answerable, 6 unanswerable). Local models on CPU:
`qwen2.5:7b` (generation) and `qwen3-embedding:0.6b`. Chunks 800/120, top_k 5.

| # | Date | Change | Accuracy | Conflict | MRR | Refusals | Decision |
|---|------|--------|----------|----------|-----|----------|----------|
| 0 | 2026-11-27 | Baseline (temperature 0.1) | 92% | 83% | 0.81 | 100% | - |
| 1 | 2026-11-28 | Prompt rule 4: prefer the newest version | 88% | 83% | 0.81 | 100% | Rejected: q09 unchanged, q30 regressed |
| B1 | 2026-11-29 | Deterministic generation (temperature 0, seed 42), rule 4 restored | 92% | 83% | 0.81 | 100% | New baseline (matches #0) |
| B | 2026-11-29 | Numbers check ignores lines with "=" (computed values) | 96% | 83% | 0.81 | 100% | Kept: q13 fixed, no regressions |

Open problem: q09. The stale 14-day free trial from the FAQ beats the v2.0 update that cancelled it.
