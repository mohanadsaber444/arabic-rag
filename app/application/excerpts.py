import re

from app.generation.excerpt import best_excerpt

_SENTENCE = re.compile(r"(?<=[.!?؟؛])\s+|\n+")
_MARKER = re.compile(r"\[\d+\]")


def claim_for(answer: str, index: int) -> str:
    """The answer sentences that cite source `index`, without the [n] markers."""
    marker = f"[{index}]"
    parts = [p for p in _SENTENCE.split(answer) if marker in p]
    claim = _MARKER.sub(" ", " ".join(parts)).strip()
    return claim if len(claim) >= 3 else _MARKER.sub(" ", answer)


def source_excerpt(answer: str, index: int, chunk_text: str) -> str:
    return best_excerpt(chunk_text, claim_for(answer, index), max_chars=250)
