import re

from app.ingestion.normalize import normalize_for_embedding

_SPLIT = re.compile(r"(?<=[.!?؟؛])\s+|\n+")
_WORD = re.compile(r"\w+")


def _tokens(text: str) -> set[str]:
    words = _WORD.findall(normalize_for_embedding(text).casefold())
    return {w for w in words if len(w) >= 3 or w.isdigit()}


def _clip(text: str, max_chars: int) -> str:
    return text if len(text) <= max_chars else text[:max_chars].rstrip() + "…"


def best_excerpt(text: str, claim: str, max_chars: int = 300) -> str:
    """Return the part of `text` that best supports `claim` (best sentence + neighbors)."""
    parts = [p.strip() for p in _SPLIT.split(text) if p.strip()]
    if not parts:
        return ""
    wanted = _tokens(claim)

    def score(part: str) -> int:
        return sum(2 if w.isdigit() else 1 for w in _tokens(part) & wanted)

    scores = [score(p) for p in parts]
    best = max(range(len(parts)), key=lambda i: scores[i])
    if scores[best] == 0:
        return _clip(text.strip(), max_chars)
    lo = hi = best
    size = len(parts[best])
    while True:
        if hi + 1 < len(parts) and size + 1 + len(parts[hi + 1]) <= max_chars:
            hi += 1
            size += 1 + len(parts[hi])
        elif lo > 0 and size + 1 + len(parts[lo - 1]) <= max_chars:
            lo -= 1
            size += 1 + len(parts[lo])
        else:
            break
    body = _clip(" ".join(parts[lo : hi + 1]), max_chars)
    return ("… " if lo > 0 else "") + body + (" …" if hi < len(parts) - 1 else "")
