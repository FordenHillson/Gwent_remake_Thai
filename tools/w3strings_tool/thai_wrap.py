"""Insert invisible line-break hints (U+200B) at Thai word boundaries.

Why this exists
---------------
Thai is written without spaces between words. The Gwent Remake UI is a
Flash/Scaleform TextField: when `wordWrap` is on, it only knows how to
break at spaces (and similar characters). Without any break opportunity
inside a Thai phrase it sees the whole phrase as one very long "word"
and, when that does not fit the box, cuts it at the exact pixel edge —
i.e. mid-word, often between a base letter and its vowel/tone mark.

The standard fix for this (Unicode UAX #14, class SA) is to mark the
word boundaries explicitly. U+200B ZERO WIDTH SPACE is invisible and is
exactly such a break opportunity. So: segment each Thai string with a
Thai word tokenizer (PyThaiNLP) at pack time and insert U+200B between
consecutive tokens. The visible text is unchanged; only where the UI
may wrap changes:

    before:  เงื่อนไขความสามารถที่กำหนดให้มีการ์ด...  (cut anywhere)
    after:   เงื่อนไข​ความสามารถ​ที่​กำหนดให้​มี​การ์ด... (breaks between words)

(ZWSP characters are present in the second line but render as nothing.)

Safety rules
------------
* Only Thai runs are segmented. Everything else — ``{placeholder}`` tokens,
  ``<keyword>``/``<br>`` tags, Latin words, numbers, punctuation — is copied
  through byte-for-byte, so validation/tag handling is unaffected.
* A break hint is never placed before a combining mark (Thai vowel/tone
  marks, U+0E31, U+0E34–U+0E3A, U+0E47–U+0E4E, or any Mn/Me character), so a
  wrap can never separate a base letter from its marks.
* Existing U+200B characters are kept as-is (idempotent: re-packing an
  already-processed string changes nothing).
* If PyThaiNLP is not installed, or tokenizing a run fails, the string is
  returned unchanged — pack/release keep working, they just lose the hints.
  Install with ``pip install pythainlp`` (no internet needed at pack time
  afterwards; PyThaiNLP ships its dictionary).

This runs at pack time only. The CSVs in ``translations/`` stay clean, so
translators never see invisible characters while editing.
"""

from __future__ import annotations

import re
import unicodedata

ZWSP = "\u200b"

# Carve-outs that must never be altered or segmented: {placeholders} and
# <keyword>/<br> tags (the only tags the validator allows).
_PROTECTED_RE = re.compile(r"\{[^}]+\}|<[^>]+>")

# A Thai run: Thai-block characters plus any combining marks that follow.
# Latin/digits/punctuation break a run, which is what we want — the engine
# can already wrap at spaces around those.
_THAI_RUN_RE = re.compile(r"[\u0e00-\u0e7f]+")

_THAI_COMBINING = {0x0E31} | set(range(0x0E34, 0x0E3B)) | set(range(0x0E47, 0x0E4F))


def has_thai(text: str) -> bool:
    return any("\u0e00" <= ch <= "\u0e7f" for ch in text)


def _is_combining(ch: str) -> bool:
    code = ord(ch)
    if code in _THAI_COMBINING:
        return True
    return unicodedata.category(ch) in ("Mn", "Me")


def _tokenize_thai(run: str) -> list[str] | None:
    """Segment one Thai run; None means 'leave unchanged'."""
    try:
        from pythainlp import word_tokenize
    except Exception:
        return None
    try:
        tokens = [t for t in word_tokenize(run) if t.strip()]
    except Exception:
        return None
    if not tokens or "".join(tokens) != run:
        return None
    return tokens


def _hint_run(run: str) -> str:
    tokens = _tokenize_thai(run)
    if tokens is None or len(tokens) < 2:
        return run
    out = tokens[0]
    for tok in tokens[1:]:
        if tok and _is_combining(tok[0]):
            out += tok  # never split a base letter from its marks
        else:
            out += ZWSP + tok
    return out


def add_thai_break_hints(text: str) -> str:
    """Return `text` with U+200B inserted at Thai word boundaries.

    Protected spans ({...} and <...>) and non-Thai text pass through
    unchanged. Already-present U+200B characters are preserved, and a
    second run over the output is a no-op in practice (existing hints
    are stripped before re-segmenting each run).
    """
    if not text or not has_thai(text):
        return text

    parts: list[str] = []
    pos = 0
    for m in _PROTECTED_RE.finditer(text):
        if m.start() > pos:
            parts.append(_hint_plain(text[pos : m.start()]))
        parts.append(m.group(0))
        pos = m.end()
    parts.append(_hint_plain(text[pos:]))
    return "".join(parts)


def _hint_plain(segment: str) -> str:
    out: list[str] = []
    pos = 0
    for m in _THAI_RUN_RE.finditer(segment):
        out.append(segment[pos : m.start()])
        # Re-derive hints from scratch so the function stays idempotent
        # even if a translator (or a previous pack) left stray ZWSPs.
        clean = m.group(0).replace(ZWSP, "")
        out.append(_hint_run(clean))
        pos = m.end()
    out.append(segment[pos:])
    return "".join(out)


def strip_thai_break_hints(text: str) -> str:
    """Remove U+200B hints (e.g. when inspecting packed Thai text)."""
    return text.replace(ZWSP, "")
