"""Google Sheet pull and AI-chat JSON batch export/import helpers."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .categorizer import SHEET_COLUMNS, SHEET_TABS
from .validator import load_source_records, validate_translations

FENCE_START_RE = re.compile(r"^\s*```(?:json)?\s*\r?\n?", re.IGNORECASE)
FENCE_END_RE = re.compile(r"\r?\n?\s*```\s*$")

AI_BATCH_INSTRUCTIONS: list[str] = [
    "Translate each item's `en_text` into natural Thai for Gwent (The Witcher 3 card game) and fill in `th_text`.",
    "DO NOT modify `string_id`, `sub_type`, `context`, or `en_text`.",
    "KEEP placeholders like {Damage}, {Boost}, {0} verbatim (case-sensitive).",
    "KEEP <keyword>...</keyword> and <br> tags intact; translate only the text inside <keyword>...</keyword>.",
    "Keep terminology consistent with `glossary_reference` and across Keyword Name / Keyword Desc pairs in this batch.",
    "If `en_text` is a Russian leftover (e.g. 'Пролог' = Prologue, 'Сценарий' = Scenario), translate its meaning into Thai and add a brief note in `notes`.",
    "Return ONLY valid JSON keeping the same structure (at minimum `items` with `string_id`, filled `th_text`, and optional `notes`).",
]


def resolve_tab_name(tab_arg: str) -> str:
    """Resolve an exact or partial tab name (e.g. 'keyword' -> '1_Keywords')."""
    cleaned = tab_arg.strip()
    if not cleaned:
        raise ValueError("Tab name cannot be empty.")

    if cleaned in SHEET_TABS:
        return cleaned

    lower = cleaned.lower()
    for tab in SHEET_TABS:
        if tab.lower() == lower:
            return tab

    matches = [tab for tab in SHEET_TABS if lower in tab.lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous tab name {tab_arg!r}; matches: {', '.join(matches)}")
    raise ValueError(f"Unknown tab {tab_arg!r}. Valid tabs: {', '.join(SHEET_TABS)}")


def normalize_sheet_rows(raw_rows: list[list[str]]) -> list[list[str]]:
    """Normalize raw Google Sheets API rows to the 8-column SHEET_COLUMNS schema."""
    if not raw_rows:
        raise ValueError("Sheet returned no rows (missing header).")

    header = [str(cell).strip() for cell in raw_rows[0]]
    if "String ID" not in header:
        raise ValueError(f"Unexpected sheet header: {header!r} (expected 'String ID').")

    width = len(SHEET_COLUMNS)
    normalized: list[list[str]] = [list(SHEET_COLUMNS)]
    for raw_row in raw_rows[1:]:
        row = [str(cell) if cell is not None else "" for cell in raw_row[:width]]
        if len(row) < width:
            row.extend([""] * (width - len(row)))
        if not row[0].strip():
            continue
        normalized.append(row)
    return normalized


def safe_sheet_cell(value: str) -> str:
    """Protect against accidental Google Sheets formula parsing for literal text."""
    if value and value[0] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def _proc_error(proc: subprocess.CompletedProcess) -> str:
    """Return stderr, or stdout when stderr is empty."""
    return proc.stderr.decode("utf-8", errors="replace").strip() or proc.stdout.decode(
        "utf-8", errors="replace"
    ).strip()


def pull_sheet_to_local(
    spreadsheet_id: str,
    out_dir: Path,
    tabs: list[str] | None = None,
) -> dict[str, dict[str, int]]:
    """Pull tab data from Google Sheets via `gsheets` CLI into local CSV files."""
    gsheets_bin = shutil.which("gsheets")
    if not gsheets_bin:
        raise RuntimeError("`gsheets` CLI not found on PATH.")

    target_tabs = tabs if tabs is not None else list(SHEET_TABS)
    out_dir.mkdir(parents=True, exist_ok=True)
    stats: dict[str, dict[str, int]] = {}

    for tab in target_tabs:
        proc = subprocess.run(
            [gsheets_bin, "readonly", "read", spreadsheet_id, f"'{tab}'!A:H", "--json"],
            capture_output=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Failed to read tab {tab!r} from Google Sheet: {_proc_error(proc)}"
            )

        raw_rows = json.loads(proc.stdout.decode("utf-8"))
        normalized = normalize_sheet_rows(raw_rows)

        csv_path = out_dir / f"{tab}.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(normalized)

        data_rows = normalized[1:]
        translated = sum(1 for r in data_rows if r[4].strip())
        done = sum(1 for r in data_rows if r[5].strip().lower() == "done")
        stats[tab] = {
            "total": len(data_rows),
            "translated": translated,
            "done": done,
        }

    return stats


def load_local_tab_rows(translations_dir: Path, tab: str) -> list[list[str]]:
    """Load one local tab CSV as 8-column sheet rows, including the header row."""
    csv_path = translations_dir / f"{tab}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Translation CSV not found: {csv_path}")

    matrix: list[list[str]] = [list(SHEET_COLUMNS)]
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if not (row.get("String ID") or "").strip():
                continue
            cells = [row.get(col) or "" for col in SHEET_COLUMNS]
            cells[3] = safe_sheet_cell(cells[3])  # English (Original)
            matrix.append(cells)
    return matrix


def build_push_operations(tab: str, matrix: list[list[str]], chunk_size: int = 350) -> list[dict]:
    """Build gsheets batch write operations for one tab in row chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    ops: list[dict] = []
    for start in range(0, len(matrix), chunk_size):
        chunk = matrix[start : start + chunk_size]
        ops.append(
            {
                "op": "write",
                "range": f"'{tab}'!A{start + 1}",
                "data": chunk,
            }
        )
    return ops


def push_sheet_from_local(
    spreadsheet_id: str,
    translations_dir: Path,
    tabs: list[str] | None = None,
    dry_run: bool = False,
    chunk_size: int = 350,
) -> dict[str, dict[str, int]]:
    """Push local translation CSVs to Google Sheet tabs via `gsheets mutate batch`."""
    gsheets_bin = None
    if not dry_run:
        gsheets_bin = shutil.which("gsheets")
        if not gsheets_bin:
            raise RuntimeError("`gsheets` CLI not found on PATH.")

    target_tabs = tabs if tabs is not None else list(SHEET_TABS)
    stats: dict[str, dict[str, int]] = {}

    for raw_tab in target_tabs:
        tab = resolve_tab_name(raw_tab)
        matrix = load_local_tab_rows(translations_dir, tab)
        ops = build_push_operations(tab, matrix, chunk_size=chunk_size)
        data_rows = matrix[1:]
        translated = sum(1 for r in data_rows if r[4].strip())
        done = sum(1 for r in data_rows if r[5].strip().lower() == "done")
        stats[tab] = {
            "rows": len(data_rows),
            "translated": translated,
            "done": done,
        }

        if dry_run:
            continue

        with tempfile.TemporaryDirectory() as tmp:
            batch_file = Path(tmp) / f"{tab}.json"
            batch_file.write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(
                [gsheets_bin, "mutate", "batch", spreadsheet_id, "-f", str(batch_file)],
                capture_output=True,
            )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Failed to push tab {tab!r} to Google Sheet: {_proc_error(proc)}"
            )

    return stats


def load_keyword_glossary(translations_dir: Path) -> dict[str, str]:
    """Build {English Keyword Name: Thai Translation} from 1_Keywords.csv."""
    kw_csv = translations_dir / "1_Keywords.csv"
    if not kw_csv.exists():
        return {}

    glossary: dict[str, str] = {}
    with kw_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if (row.get("Sub-Type") or "").strip() != "Keyword Name":
                continue
            en_text = (row.get("English (Original)") or "").strip()
            th_text = (row.get("Thai (Translation)") or "").strip()
            if en_text and th_text and th_text != en_text:
                glossary[en_text] = th_text
    return glossary


def export_translation_batches(
    translations_dir: Path,
    tab: str,
    out_dir: Path,
    batch_size: int = 10,
    include_translated: bool = False,
) -> dict:
    """Export untranslated (or all) rows of `tab` into N-item JSON batches for AI chat."""
    if batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")

    resolved_tab = resolve_tab_name(tab)
    csv_path = translations_dir / f"{resolved_tab}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Translation CSV not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    items: list[dict[str, object]] = []
    for row in rows:
        raw_id = (row.get("String ID") or "").strip()
        if not raw_id:
            continue
        th_text = row.get("Thai (Translation)") or ""
        if not include_translated and th_text.strip():
            continue
        items.append(
            {
                "string_id": int(raw_id),
                "sub_type": row.get("Sub-Type") or "",
                "context": row.get("Context / Card Name") or "",
                "en_text": row.get("English (Original)") or "",
                "th_text": th_text,
                "tags_placeholders": row.get("Tags / Placeholders") or "",
                "notes": row.get("Notes") or "",
            }
        )

    glossary = load_keyword_glossary(translations_dir)
    tab_dir = out_dir / resolved_tab
    translated_dir = tab_dir / "translated"
    tab_dir.mkdir(parents=True, exist_ok=True)
    translated_dir.mkdir(parents=True, exist_ok=True)

    for stale_file in tab_dir.glob(f"{resolved_tab}_batch_*.json"):
        stale_file.unlink()

    total_items = len(items)
    total_batches = (total_items + batch_size - 1) // batch_size if total_items else 0
    pad_width = max(2, len(str(total_batches)))

    batches_meta: list[dict[str, object]] = []
    for idx, start in enumerate(range(0, total_items, batch_size), start=1):
        chunk = items[start : start + batch_size]
        batch_filename = f"{resolved_tab}_batch_{idx:0{pad_width}d}.json"
        batch_path = tab_dir / batch_filename
        payload = {
            "batch_info": {
                "tab": resolved_tab,
                "batch_number": idx,
                "total_batches": total_batches,
                "count": len(chunk),
                "string_id_range": [chunk[0]["string_id"], chunk[-1]["string_id"]],
            },
            "instructions_for_ai": AI_BATCH_INSTRUCTIONS,
            "glossary_reference": glossary,
            "items": chunk,
        }
        batch_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        batches_meta.append(
            {
                "file": batch_filename,
                "batch_number": idx,
                "count": len(chunk),
                "string_id_range": [chunk[0]["string_id"], chunk[-1]["string_id"]],
            }
        )

    manifest = {
        "tab": resolved_tab,
        "batch_size": batch_size,
        "include_translated": include_translated,
        "total_items": total_items,
        "total_batches": total_batches,
        "glossary_count": len(glossary),
        "batches": batches_meta,
    }
    (tab_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    prompt_text = (
        f"ช่วยแปลข้อมูลในไฟล์ JSON ที่แนบมานี้ (หมวด {resolved_tab}) จากภาษาอังกฤษเป็นภาษาไทยสำหรับเกม Gwent (The Witcher 3)\n"
        "เงื่อนไขสำคัญ:\n"
        "1. ห้ามแก้ค่า `string_id`, `sub_type`, `context` และ `en_text`\n"
        "2. เติมคำแปลภาษาไทยลงในช่อง `th_text` ของแต่ละรายการให้ครบทุกข้อ\n"
        "3. คง Placeholder เช่น {Damage}, {Boost}, {0} ไว้เหมือนเดิมทุกตัวอักษร (ตัวเล็ก-ใหญ่ตรงกัน)\n"
        "4. คงแท็ก `<keyword>...</keyword>` และ `<br>` ไว้ครบถ้วน (แปลเฉพาะคำข้างใน `<keyword>...</keyword>`)\n"
        "5. ใช้คำศัพท์ให้สอดคล้องกับ `glossary_reference` และจับคู่คำแปลระหว่าง Keyword Name กับ Keyword Desc ให้ตรงกัน\n"
        "6. หากเจอคำภาษารัสเซียหลงเหลืออยู่ (เช่น 'Пролог' = Prologue, 'Сценарий' = Scenario) ให้แปลความหมายเป็นภาษาไทยและระบุหมายเหตุสั้นๆ ใน `notes`\n"
        "7. ตอบกลับเป็น JSON ที่ถูกต้อง (Valid JSON) เพียงอย่างเดียว โดยคงโครงสร้างเดิมไว้เพื่อให้ระบบนำไปอัพเดทต่อได้ทันที\n"
    )
    (tab_dir / "PROMPT.txt").write_text(prompt_text, encoding="utf-8")

    return manifest


def parse_batch_json_file(path: Path) -> list[dict]:
    """Parse a translated batch JSON file (supports wrapper dict, bare list, and markdown fences)."""
    raw_text = path.read_text(encoding="utf-8-sig").strip()
    if raw_text.startswith("```"):
        raw_text = FENCE_START_RE.sub("", raw_text, count=1)
        raw_text = FENCE_END_RE.sub("", raw_text, count=1).strip()

    data = json.loads(raw_text)
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if isinstance(data.get("items"), list):
            items = data["items"]
        elif isinstance(data.get("entries"), list):
            items = data["entries"]
        else:
            raise ValueError(f"JSON in {path} must contain an 'items' or 'entries' list.")
    else:
        raise ValueError(f"Unsupported JSON root type in {path}: {type(data).__name__}")

    parsed: list[dict] = []
    for item in items:
        if not isinstance(item, dict) or "string_id" not in item:
            raise ValueError(f"Invalid item in {path}: expected object with 'string_id'.")
        parsed.append(
            {
                "string_id": int(item["string_id"]),
                "th_text": str(item.get("th_text") or ""),
                "notes": str(item.get("notes") or ""),
                "status": str(item.get("status") or ""),
            }
        )
    return parsed


def import_translation_batches(
    input_path: Path,
    translations_dir: Path,
    source_path: Path,
    default_status: str = "Review",
    overwrite: bool = False,
    skip_validate: bool = False,
    dry_run: bool = False,
) -> dict:
    """Merge translated AI-chat JSON file(s) back into `translations_dir` CSVs with validation."""
    if input_path.is_dir():
        json_files = [
            p for p in sorted(input_path.glob("*.json")) if p.name.lower() != "manifest.json"
        ]
    elif input_path.is_file():
        json_files = [input_path]
    else:
        raise FileNotFoundError(f"Input path not found: {input_path}")

    if not json_files:
        raise ValueError(f"No batch JSON files found in {input_path}")

    incoming: dict[int, tuple[str, str, str]] = {}
    skipped_empty = 0
    for jf in json_files:
        for item in parse_batch_json_file(jf):
            sid = item["string_id"]
            th_text = item["th_text"]
            if not th_text.strip():
                skipped_empty += 1
                continue
            notes = item["notes"]
            item_status = item["status"].strip()
            if sid in incoming and incoming[sid][0] != th_text:
                raise ValueError(
                    f"Conflicting translations for String ID {sid} across batch files (last: {jf.name})."
                )
            incoming[sid] = (th_text, notes, item_status)

    tab_rows: dict[str, list[dict[str, str]]] = {}
    tab_fieldnames: dict[str, list[str]] = {}
    sid_location: dict[int, tuple[str, int]] = {}

    for tab in SHEET_TABS:
        csv_path = translations_dir / f"{tab}.csv"
        if not csv_path.exists():
            continue
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = list(reader.fieldnames or SHEET_COLUMNS)
            rows = list(reader)
        tab_fieldnames[tab] = fieldnames
        tab_rows[tab] = rows
        for idx, row in enumerate(rows):
            raw_id = (row.get("String ID") or "").strip()
            if raw_id:
                sid_location[int(raw_id)] = (tab, idx)

    unknown_ids = sorted(sid for sid in incoming if sid not in sid_location)
    if unknown_ids:
        raise ValueError(
            f"Unknown String ID(s) not found in {translations_dir}: {unknown_ids[:10]}"
        )

    updated = 0
    skipped_existing = 0
    modified_tabs: set[str] = set()

    for sid, (th_text, notes, item_status) in incoming.items():
        tab, row_idx = sid_location[sid]
        row = tab_rows[tab][row_idx]
        existing_th = row.get("Thai (Translation)") or ""
        if existing_th.strip() and not overwrite:
            skipped_existing += 1
            continue
        row["Thai (Translation)"] = th_text
        row["Status"] = item_status or default_status
        if notes.strip():
            row["Notes"] = notes
        updated += 1
        modified_tabs.add(tab)

    warnings: list[str] = []
    if not skip_validate:
        _, source_entries = load_source_records(source_path)
        merged_translations: dict[int, tuple[str, str]] = {}
        for tab, rows in tab_rows.items():
            for row in rows:
                raw_id = (row.get("String ID") or "").strip()
                if not raw_id:
                    continue
                merged_translations[int(raw_id)] = (
                    row.get("Thai (Translation)") or "",
                    (row.get("Status") or "Todo").strip(),
                )
        report = validate_translations(source_entries, merged_translations)
        if report.error_count > 0:
            err_lines = [
                f"[{i.severity}] {i.tab} #{i.string_id}: {i.message}"
                for i in report.issues
                if i.severity == "ERROR"
            ][:20]
            raise ValueError(
                f"Validation failed with {report.error_count} error(s):\n" + "\n".join(err_lines)
            )
        warnings = [
            f"[{i.severity}] {i.tab} #{i.string_id}: {i.message}"
            for i in report.issues
            if i.severity == "WARNING"
        ]

    if not dry_run:
        for tab in sorted(modified_tabs):
            csv_path = translations_dir / f"{tab}.csv"
            with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=tab_fieldnames[tab])
                writer.writeheader()
                writer.writerows(tab_rows[tab])

    return {
        "files_read": len(json_files),
        "updated": updated,
        "skipped_existing": skipped_existing,
        "skipped_empty": skipped_empty,
        "tabs_modified": sorted(modified_tabs),
        "warnings": warnings,
        "dry_run": dry_run,
    }
