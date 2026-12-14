"""Validation and translation progress reporting for Gwent Remake localization."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .categorizer import SHEET_TABS

PLACEHOLDER_RE = re.compile(r"\{[^}]+\}")
TAG_RE = re.compile(r"<[^>]+>")
ALLOWED_TAGS = {"<keyword>", "</keyword>", "<br>"}


@dataclass(slots=True)
class ValidationIssue:
    severity: str  # "ERROR" | "WARNING"
    string_id: int
    tab: str
    message: str


@dataclass(slots=True)
class TabStats:
    tab: str
    total: int = 0
    translated: int = 0
    done: int = 0
    errors: int = 0
    warnings: int = 0


@dataclass(slots=True)
class ValidationReport:
    stats: dict[str, TabStats] = field(default_factory=dict)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "ERROR")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARNING")


def load_source_records(source_path: Path) -> tuple[dict, list[dict]]:
    """Load `all_strings.json` metadata and entry list."""
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    return payload["metadata"], payload["entries"]


def _read_csv_translations(csv_path: Path, out: dict[int, tuple[str, str]], dupes: list[int]) -> None:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return
        # Support either Sheet header ("String ID", "Thai (Translation)", "Status") or JSON-like names
        id_col = "String ID" if "String ID" in reader.fieldnames else "string_id"
        th_col = "Thai (Translation)" if "Thai (Translation)" in reader.fieldnames else "th_text"
        st_col = "Status" if "Status" in reader.fieldnames else "status"
        for row in reader:
            raw_id = (row.get(id_col) or "").strip()
            if not raw_id:
                continue
            sid = int(raw_id)
            if sid in out:
                dupes.append(sid)
            out[sid] = ((row.get(th_col) or ""), (row.get(st_col) or "Todo").strip())


def load_translations(translated_path: Path) -> tuple[dict[int, tuple[str, str]], list[int]]:
    """Load translations from a CSV file, directory of CSVs, or JSON file."""
    out: dict[int, tuple[str, str]] = {}
    dupes: list[int] = []
    if translated_path.is_dir():
        for csv_file in sorted(translated_path.glob("*.csv")):
            _read_csv_translations(csv_file, out, dupes)
    elif translated_path.suffix.lower() == ".json":
        payload = json.loads(translated_path.read_text(encoding="utf-8"))
        entries = payload["entries"] if isinstance(payload, dict) and "entries" in payload else payload
        for row in entries:
            sid = int(row["string_id"])
            if sid in out:
                dupes.append(sid)
            out[sid] = (row.get("th_text") or "", row.get("status") or "Todo")
    else:
        _read_csv_translations(translated_path, out, dupes)
    return out, dupes


def validate_translations(
    source_entries: list[dict],
    translations: dict[int, tuple[str, str]],
    duplicate_ids: list[int] | None = None,
) -> ValidationReport:
    """Validate placeholders, HTML/keyword tags, and IDs across all translated entries."""
    report = ValidationReport()
    for tab in SHEET_TABS:
        report.stats[tab] = TabStats(tab=tab)

    source_ids = {int(e["string_id"]) for e in source_entries}
    if duplicate_ids:
        for sid in duplicate_ids:
            report.issues.append(
                ValidationIssue("ERROR", sid, "?", f"Duplicate String ID {sid} in translated input")
            )

    for sid in sorted(translations):
        if sid not in source_ids:
            report.issues.append(
                ValidationIssue("ERROR", sid, "?", f"Unknown String ID {sid} not present in source")
            )

    for entry in source_entries:
        sid = int(entry["string_id"])
        tab = entry["tab"]
        en_text = entry["en_text"]
        st = report.stats.setdefault(tab, TabStats(tab=tab))
        st.total += 1

        th_text, status = translations.get(sid, ("", "Todo"))
        if status.lower() == "done":
            st.done += 1

        if not th_text.strip():
            continue
        st.translated += 1

        # 1. Exact multiset match for {placeholder}
        en_ph = Counter(PLACEHOLDER_RE.findall(en_text))
        th_ph = Counter(PLACEHOLDER_RE.findall(th_text))
        if en_ph != th_ph:
            missing = list((en_ph - th_ph).elements())
            extra = list((th_ph - en_ph).elements())
            parts = []
            if missing:
                parts.append(f"missing {missing}")
            if extra:
                parts.append(f"unexpected {extra}")
            report.issues.append(
                ValidationIssue("ERROR", sid, tab, f"Placeholder mismatch ({'; '.join(parts)})")
            )
            st.errors += 1

        # 2. Tag integrity: only allowed tags and balanced <keyword>...</keyword>
        th_tags = TAG_RE.findall(th_text)
        unknown_tags = [t for t in th_tags if t not in ALLOWED_TAGS]
        if unknown_tags:
            report.issues.append(
                ValidationIssue("ERROR", sid, tab, f"Unknown/malformed HTML tags: {unknown_tags}")
            )
            st.errors += 1

        en_kw_open = en_text.count("<keyword>")
        th_kw_open = th_text.count("<keyword>")
        th_kw_close = th_text.count("</keyword>")
        if th_kw_open != th_kw_close:
            report.issues.append(
                ValidationIssue(
                    "ERROR",
                    sid,
                    tab,
                    f"Unbalanced <keyword> tags: {th_kw_open} open vs {th_kw_close} close",
                )
            )
            st.errors += 1
        elif th_kw_open != en_kw_open:
            report.issues.append(
                ValidationIssue(
                    "ERROR",
                    sid,
                    tab,
                    f"<keyword> count mismatch: expected {en_kw_open}, got {th_kw_open}",
                )
            )
            st.errors += 1

        # 3. <br> count difference (warning only)
        en_br = en_text.count("<br>")
        th_br = th_text.count("<br>")
        if th_br != en_br:
            report.issues.append(
                ValidationIssue(
                    "WARNING",
                    sid,
                    tab,
                    f"<br> count differs from EN: expected {en_br}, got {th_br}",
                )
            )
            st.warnings += 1

    return report
