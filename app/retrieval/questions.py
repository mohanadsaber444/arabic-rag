import re

_SPLIT = re.compile(r"(?<=[?؟])")
_WORDS = re.compile(r"[\W_]+")


def split_questions(text: str, max_parts: int = 4) -> list[str]:
    """Split a message into separate questions at '?' or '؟'; one question stays whole."""
    parts: list[str] = []
    for piece in (p.strip() for p in _SPLIT.split(text)):
        if not piece:
            continue
        if parts and len(_WORDS.sub("", piece)) < 4:  # stray marks such as '؟؟'
            parts[-1] += " " + piece
        else:
            parts.append(piece)
    if len(parts) <= 1:
        return [text.strip()]
    if len(parts) > max_parts:
        parts = parts[: max_parts - 1] + [" ".join(parts[max_parts - 1 :])]
    return parts
