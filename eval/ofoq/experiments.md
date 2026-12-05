# Experiments log

Set: `eval/ofoq` (30 questions: 24 answerable, 6 unanswerable). Local models on CPU:
`qwen2.5:7b` (generation) and `qwen3-embedding:0.6b`. Chunks 800/120, top_k 5.

| # | Date | Change | Accuracy | Conflict | MRR | Refusals | Decision |
|---|------|--------|----------|----------|-----|----------|----------|
| 0 | 2026-11-27 | Baseline (temperature 0.1) | 92% | 83% | 0.81 | 100% | - |
| 1 | 2026-11-28 | Prompt rule 4: prefer the newest version | 88% | 83% | 0.81 | 100% | Rejected: q09 unchanged, q30 regressed |
| B1 | 2026-11-29 | Deterministic generation (temperature 0, seed 42), rule 4 restored | 92% | 83% | 0.81 | 100% | New baseline (matches #0) |
| B | 2026-11-29 | Numbers check ignores lines with "=" (computed values) | 96% | 83% | 0.81 | 100% | Kept: q13 fixed, no regressions |

| A | 2026-11-29 | Context ordered by best score first (q09 only) | q09 still wrong | - | - | - | Rejected, reverted |
| A2 | 2026-11-29 | Reminder line in the user message: prefer the newest (q09 only) | q09 still wrong | - | - | - | Rejected, reverted |

Known limitation (q09): two stale sources (FAQ and catalog v1.0) agree on a 14-day trial and the 7B model ignores the v2.0 update that cancelled it, even when it is ranked first. Prompt rules, source order and a reminder line did not fix it. A structural fix is needed: extract the version or effective date of each document at ingestion and drop superseded documents or order sources by date.

## Experiment C: relative score cutoff (top_k=8)
Retrieval-only eval: top_k=5 off = hit 100%, MRR 0.81; cutoff 0.8 and 0.7 = hit 88%, MRR 0.76 (answers ranked 4th are lost). Verdict: REJECTED, kept off (rel_cutoff=0). Displayed sources are filtered to cited ones in the API instead.
