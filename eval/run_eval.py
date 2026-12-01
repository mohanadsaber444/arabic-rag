import argparse
import csv
import hashlib
import json
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

from app.application.answer_question import AnswerQuestion
from app.config import get_settings
from app.container import get_container
from app.domain.errors import DuplicateDocumentError
from app.generation.generator import AnswerGenerator
from app.ingestion.normalize import normalize_for_embedding

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}
CACHE_VERSION = "t0-seed42"  # bump this when the generation settings change


class CachedLLM:
    """Reuses an answer when model, settings and prompt are identical."""

    def __init__(self, llm, path: Path, namespace: str, enabled: bool = True):
        self._llm, self._path, self._ns, self._enabled = llm, path, namespace, enabled
        self._data = (
            json.loads(path.read_text(encoding="utf-8")) if enabled and path.exists() else {}
        )
        self.hits = self.misses = 0

    def generate(self, system: str, prompt: str) -> str:
        key = hashlib.sha256(f"{self._ns}\n{system}\n{prompt}".encode()).hexdigest()
        if self._enabled and key in self._data:
            self.hits += 1
            return self._data[key]
        self.misses += 1
        text = self._llm.generate(system, prompt)
        if self._enabled:
            self._data[key] = text
            self._path.write_text(json.dumps(self._data, ensure_ascii=False), encoding="utf-8")
        return text


def norm(text: str) -> str:
    return normalize_for_embedding(text).replace(",", "").lower()


def pct(flags: list[bool]) -> float:
    return 100 * sum(flags) / max(len(flags), 1)


def answer_ok(row: dict, text: str) -> bool:
    t = norm(text)
    if any(norm(n) in t for n in row.get("must_not_contain", [])):
        return False
    if any(norm(n) not in t for n in row.get("contains", [])):
        return False
    any_of = row.get("contains_any")
    return not any_of or any(norm(n) in t for n in any_of)


def source_rank(row: dict, hits: list) -> int | None:
    wanted = {(f, p) for f, pages in row["sources"] for p in pages}
    for i, h in enumerate(hits, 1):
        if (h.chunk.filename, h.chunk.page) in wanted:
            return i
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default="eval/ofoq/golden_set.jsonl")
    ap.add_argument("--collection", default="ofoq")
    ap.add_argument("--docs", default="eval/ofoq/docs")
    ap.add_argument("--only", help="comma-separated question ids, e.g. q09,q13")
    ap.add_argument("--no-llm", action="store_true", help="retrieval metrics only (seconds)")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()

    c = get_container()
    s = get_settings()
    for f in sorted(Path(args.docs).iterdir()):
        if f.suffix.lower() not in SUPPORTED:
            continue
        print(f"ingesting {f.name} ...", flush=True)
        try:
            c.ingest.execute(args.collection, f.name, f.read_bytes())
        except DuplicateDocumentError:
            pass
    rows = [
        json.loads(x)
        for x in Path(args.golden).read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    partial = bool(args.only)
    if args.only:
        wanted_ids = set(args.only.split(","))
        rows = [r for r in rows if r["id"] in wanted_ids]
    llm = CachedLLM(
        c.llm,
        Path("eval/.llm_cache.json"),
        f"{s.llm_model}|{CACHE_VERSION}",
        enabled=not args.no_cache,
    )
    answerer = AnswerQuestion(c.retriever, AnswerGenerator(llm))

    started = time.time()
    hit_flags, ranks, correct, refused = [], [], [], []
    by_type: dict[str, list[bool]] = defaultdict(list)
    failures, not_first = [], []
    for n, row in enumerate(rows, 1):
        print(f"[{n}/{len(rows)}] {row['question']}", flush=True)
        hits = c.retriever.retrieve(args.collection, row["question"])
        answer = None if args.no_llm else answerer.execute(args.collection, row["question"])
        if row.get("answerable") is False:
            if answer is None:
                continue
            ok = not answer.grounded and answer_ok(row, answer.text)
            refused.append(ok)
            by_type[row["type"]].append(ok)
            if not ok:
                failures.append(f"FAIL {row['id']} should refuse -> {answer.text[:90]}")
            continue
        rank = source_rank(row, hits)
        hit_flags.append(rank is not None)
        if rank and rank > 1:
            not_first.append(f"{row['id']}:{rank}")
        ranks.append(1 / rank if rank else 0.0)
        if answer is None:
            continue
        ok = answer.grounded and answer_ok(row, answer.text)
        correct.append(ok)
        by_type[row["type"]].append(ok)
        if not ok or rank is None:
            top = ", ".join(
                f"{h.chunk.filename[:2]}:p{h.chunk.page}:{h.score:.2f}" for h in hits[:3]
            )
            why = "retrieval miss" if rank is None else "wrong answer"
            failures.append(f"FAIL {row['id']} {why} | top3 {top} | {answer.text[:300]!r}")

    mrr = sum(ranks) / max(len(ranks), 1)
    print(f"\nQuestions: {len(rows)} ({len(hit_flags)} answerable)")
    print(f"Retrieval hit rate  : {pct(hit_flags):.0f}%")
    print(f"Mean reciprocal rank: {mrr:.2f}")
    if not args.no_llm:
        print(f"Answer accuracy     : {pct(correct):.0f}%")
        print(f"Correct refusals    : {pct(refused):.0f}%")
        print(
            "By type: "
            + ", ".join(f"{t} {pct(v):.0f}% ({len(v)})" for t, v in sorted(by_type.items()))
        )
    if not_first:
        print("Correct source not ranked first: " + ", ".join(not_first))
    for line in failures:
        print(line)
    print(f"Time {time.time() - started:.0f}s, LLM calls: {llm.misses} new, {llm.hits} cached")
    if partial or args.no_llm:
        print("(partial or retrieval-only run: results.csv not updated)")
        return
    results = Path(args.golden).parent / "results.csv"
    new = not results.exists()
    with results.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(
                [
                    "date",
                    "questions",
                    "hit_rate",
                    "mrr",
                    "answer_accuracy",
                    "refusal_rate",
                    "chunk_size",
                    "chunk_overlap",
                    "top_k",
                    "embedding_model",
                    "llm_model",
                ]
            )
        w.writerow(
            [
                date.today(),
                len(rows),
                f"{pct(hit_flags):.0f}",
                f"{mrr:.2f}",
                f"{pct(correct):.0f}",
                f"{pct(refused):.0f}",
                s.chunk_size,
                s.chunk_overlap,
                s.top_k,
                s.embedding_model,
                s.llm_model,
            ]
        )


if __name__ == "__main__":
    main()
