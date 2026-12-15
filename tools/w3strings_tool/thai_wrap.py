"""Thai word-boundary hints for Scaleform GFx UI wrapping.

Why this exists
---------------
Thai is written without spaces between words. The Gwent Remake UI uses
Flash/Scaleform TextFields: when ``wordWrap`` is enabled, Scaleform only
breaks lines at space characters (such as U+0020 or U+200A), NOT at
U+200B (Zero Width Space).

Furthermore, third-party Witcher 3 Thai font mods (outside ``ThaiW3Setup``)
do NOT include a glyph for U+200A or U+200B in their ``fonts_en.redswf`` —
inserting either character into a universal ``.w3strings`` would render
missing-glyph squares (``□``) between Thai words on those font mods.

Therefore this module provides two explicit modes:

* ``"none"`` (default / Universal): Strips any stray U+200A/U+200B hints and
  packs clean Thai UTF-8 text. Guaranteed 0 squares on **every** Thai font mod
  (``ThaiW3Setup`` and third-party font mods alike).
* ``"hair"`` (``ThaiW3Setup`` word-wrap): Segments Thai runs with PyThaiNLP
  and inserts **U+200A (Hair Space)** between words (matching ``ThaiW3Setup``,
  which embeds a zero-width glyph for U+200A in ``fonts_en.redswf``), plus
  **U+00A0 (No-Break Space)** before ``ๆ`` (ไม้ยมก) so ``ๆ`` never wraps onto
  a new line on its own.

Safety rules (``"hair"`` mode)
------------------------------
* Only Thai runs are segmented. ``{placeholder}`` tokens, ``<keyword>`` /
  ``<br>`` tags, Latin words, numbers, and punctuation pass through untouched.
* Never breaks before trailing vowels, tone marks, combining marks, or ``ๆ``/``ฯ``
  (U+0E2F–U+0E3A, U+0E45–U+0E4E, and any ``Mn``/``Me`` character).
* Never breaks after leading vowels ``เ แ โ ไ ใ`` (U+0E40–U+0E44).
* Idempotent: running ``add_thai_break_hints`` twice produces identical output.
* CSV sources in ``translations/`` stay clean at all times.
"""

from __future__ import annotations

import re
import unicodedata

HAIR_SPACE = "\u200a"
NBSP = "\u00a0"
_LEGACY_ZWSP = "\u200b"

VALID_WRAP_MODES = ("none", "hair")

# Carve-outs that must never be altered or segmented: {placeholders} and
# <keyword>/<br> tags (the only tags the validator allows).
_PROTECTED_RE = re.compile(r"\{[^}]+\}|<[^>]+>")

# A Thai run: Thai-block characters.
_THAI_RUN_RE = re.compile(r"[\u0e00-\u0e7f]+")

# Keep ไม้ยมก attached to the preceding word (matches ThaiW3Setup).
_YAMOK_SPACE_RE = re.compile(r"[ \u200a]+\u0e46")

_NO_BREAK_BEFORE = (
    {0x0E2F, 0x0E30, 0x0E31, 0x0E32, 0x0E33}
    | set(range(0x0E34, 0x0E3B))
    | set(range(0x0E45, 0x0E4F))
)
_NO_BREAK_AFTER = {0x0E40, 0x0E41, 0x0E42, 0x0E43, 0x0E44}  # เ แ โ ไ ใ


def has_thai(text: str) -> bool:
    return any("\u0e00" <= ch <= "\u0e7f" for ch in text)


def _is_no_break_before(ch: str) -> bool:
    code = ord(ch)
    if code in _NO_BREAK_BEFORE:
        return True
    return unicodedata.category(ch) in ("Mn", "Me")


def _is_no_break_after(ch: str) -> bool:
    return ord(ch) in _NO_BREAK_AFTER


def _tokenize_thai(run: str, *, require_tokenizer: bool = False) -> list[str] | None:
    """Segment one Thai run; None means 'leave unchanged'."""
    try:
        from pythainlp import word_tokenize
    except Exception as exc:
        if require_tokenizer:
            raise RuntimeError(
                "pythainlp is required for --thai-wrap hair "
                "(install with: pip install -r requirements.txt)"
            ) from exc
        return None
    try:
        tokens = [t for t in word_tokenize(run) if t.strip()]
    except Exception:
        return None
    if not tokens or "".join(tokens) != run:
        return None
    return tokens


def _hint_run(run: str, *, require_tokenizer: bool = False) -> str:
    tokens = _tokenize_thai(run, require_tokenizer=require_tokenizer)
    if tokens is None or len(tokens) < 2:
        return run
    out = tokens[0]
    for tok in tokens[1:]:
        if not tok:
            continue
        if _is_no_break_before(tok[0]) or (out and _is_no_break_after(out[-1])):
            out += tok
        else:
            out += HAIR_SPACE + tok
    return out


def _hint_plain(segment: str, *, require_tokenizer: bool = False) -> str:
    # Normalize any prior hints so the function is strictly idempotent.
    clean_seg = segment.replace(HAIR_SPACE, "").replace(_LEGACY_ZWSP, "").replace(NBSP + "\u0e46", " \u0e46")
    out: list[str] = []
    pos = 0
    for m in _THAI_RUN_RE.finditer(clean_seg):
        out.append(clean_seg[pos : m.start()])
        out.append(_hint_run(m.group(0), require_tokenizer=require_tokenizer))
        pos = m.end()
    out.append(clean_seg[pos:])
    joined = "".join(out)
    return _YAMOK_SPACE_RE.sub(NBSP + "\u0e46", joined)


def add_thai_break_hints(
    text: str,
    *,
    mode: str = "hair",
    require_tokenizer: bool = False,
) -> str:
    """Return `text` processed according to `mode` ('none' or 'hair').

    * ``mode="none"`` strips any stray U+200A/U+200B hints and returns clean text.
    * ``mode="hair"`` inserts U+200A at Thai word boundaries and U+00A0 before ``ๆ``,
      leaving ``{...}`` placeholders and ``<...>`` tags untouched.
    """
    if mode not in VALID_WRAP_MODES:
        raise ValueError(f"Unsupported thai_wrap mode {mode!r}; expected one of {VALID_WRAP_MODES}")
    if not text:
        return text
    if mode == "none":
        return strip_thai_break_hints(text)
    if not has_thai(text):
        return text

    parts: list[str] = []
    pos = 0
    for m in _PROTECTED_RE.finditer(text):
        if m.start() > pos:
            parts.append(_hint_plain(text[pos : m.start()], require_tokenizer=require_tokenizer))
        parts.append(m.group(0))
        pos = m.end()
    parts.append(_hint_plain(text[pos:], require_tokenizer=require_tokenizer))
    return "".join(parts)


def strip_thai_break_hints(text: str) -> str:
    """Remove U+200A / legacy U+200B hints and restore space before ๆ."""
    return (
        text.replace(HAIR_SPACE, "")
        .replace(_LEGACY_ZWSP, "")
        .replace(NBSP + "\u0e46", " \u0e46")
    )
