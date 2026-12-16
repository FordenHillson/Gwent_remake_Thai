"""CLI entrypoint for Gwent Remake (.w3strings v164) localization toolkit."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from w3strings_tool.batches import (
    export_translation_batches,
    import_translation_batches,
    pull_sheet_to_local,
    push_sheet_from_local,
    resolve_tab_name,
    safe_sheet_cell,
)
from w3strings_tool.categorizer import (
    SHEET_COLUMNS,
    SHEET_TABS,
    CategorizedRow,
    categorize_entries,
)
from w3strings_tool.codec import (
    MAGIC_TO_LANG,
    W3StringEntry,
    decode_w3strings,
    encode_w3strings,
)
from w3strings_tool.packager import build_nexus_release, load_mod_meta
from w3strings_tool.thai_wrap import add_thai_break_hints
from w3strings_tool.validator import (
    load_source_records,
    load_translations,
    validate_translations,
)

DEFAULT_XML = Path("bin/config/r4game/user_config_matrix/pc/gwentRemake.xml")


def _build_overview_rows(tab_counts: dict[str, int]) -> list[list[str]]:
    total_strings = sum(tab_counts.values())
    rows: list[list[str]] = [
        ["Gwent Remake (The Witcher 3 Next-Gen) — Thai Translation Dashboard", "", "", "", "", ""],
        [f"Mod Version: 0.2.0 | Format: .w3strings v164 (UTF-8) | Total Strings: {total_strings:,}", "", "", "", "", ""],
        ["", "", "", "", "", ""],
        ["Tab Name", "Description", "Total Strings", "Translated (Non-empty)", "Done (Status)", "Progress %"],
    ]
    tab_descriptions = {
        "1_Keywords": "Keyword names & descriptions (translate first for consistent terminology)",
        "2_Categories_Factions": "Row Effects, Card Categories/Tags, Faction names & lore",
        "3_UI_Settings": "In-game UI, Deck Builder, Filters, Match Banners, Mod Settings, Controls",
        "4_Status_Effects": "Infused & special status effect tooltips",
        "5_Card_Names": f"All {tab_counts.get('5_Card_Names', 0):,} card names (with Card ID & faction/set group)",
        "6_Card_Abilities": f"All {tab_counts.get('6_Card_Abilities', 0):,} card abilities (with Card Name context & placeholders)",
        "7_Card_Lore": f"All {tab_counts.get('7_Card_Lore', 0):,} card flavor/lore texts (with Card Name context)",
    }
    first_data_row = 5
    for idx, tab in enumerate(SHEET_TABS):
        r_num = first_data_row + idx
        n_rows = tab_counts.get(tab, 0) + 1  # +1 for header row
        rows.append(
            [
                tab,
                tab_descriptions.get(tab, ""),
                f"=COUNTA('{tab}'!A2:A{n_rows})",
                f"=COUNTIF('{tab}'!E2:E{n_rows}, \"<>\"&\"\")",
                f"=COUNTIF('{tab}'!F2:F{n_rows}, \"Done\")",
                f"=IF(C{r_num}=0, 0, D{r_num}/C{r_num})",
            ]
        )
    last_data_row = first_data_row + len(SHEET_TABS) - 1
    total_row = last_data_row + 1
    rows.append(
        [
            "TOTAL",
            "All categories combined",
            f"=SUM(C{first_data_row}:C{last_data_row})",
            f"=SUM(D{first_data_row}:D{last_data_row})",
            f"=SUM(E{first_data_row}:E{last_data_row})",
            f"=IF(C{total_row}=0, 0, D{total_row}/C{total_row})",
        ]
    )
    rows.extend(
        [
            ["", "", "", "", "", ""],
            ["Translation Rules (IMPORTANT — Do not break tags/placeholders)", "", "", "", "", ""],
            ["Token / Tag", "Rule", "Example (EN)", "Example (TH)", "", ""],
            [
                "{Damage}, {Boost}, {0}, ...",
                "KEEP EXACTLY AS-IS (case-sensitive). Never translate or remove.",
                "Damage an enemy by {Damage}.",
                "สร้างความเสียหายแก่ศัตรู {Damage} หน่วย",
                "",
                "",
            ],
            [
                "<keyword>...</keyword>",
                "KEEP both opening & closing tags. Translate the word inside to match 1_Keywords.",
                "<keyword>Deploy</keyword>: Draw a card.",
                "<keyword>ลงสนาม</keyword>: จั่วการ์ด 1 ใบ",
                "",
                "",
            ],
            [
                "<br>",
                "KEEP <br> for line breaks (do not change to </br> or newline).",
                "Line 1.<br>Line 2.",
                "บรรทัดที่ 1<br>บรรทัดที่ 2",
                "",
                "",
            ],
            [
                "String ID (Column A)",
                "NEVER edit or delete String ID. Used to pack translations back into en.w3strings.",
                "10000002",
                "(Leave untouched)",
                "",
                "",
            ],
        ]
    )
    return rows


def _write_gsheets_batches(rows: list[CategorizedRow], batch_dir: Path, chunk_size: int = 350) -> None:
    batch_dir.mkdir(parents=True, exist_ok=True)
    grouped: dict[str, list[CategorizedRow]] = {tab: [] for tab in SHEET_TABS}
    for r in rows:
        grouped[r.tab].append(r)

    manifest: dict[str, object] = {"tabs": {}, "batches": []}

    overview_rows = _build_overview_rows({t: len(v) for t, v in grouped.items()})
    overview_file = batch_dir / "00_overview.json"
    overview_file.write_text(
        json.dumps([{"op": "write", "range": "Overview!A1", "data": overview_rows}], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    manifest["batches"].append({"tab": "Overview", "file": str(overview_file), "rows": len(overview_rows)})

    for tab_idx, tab in enumerate(SHEET_TABS, start=1):
        tab_rows = grouped[tab]
        sheet_matrix: list[list[str]] = [SHEET_COLUMNS]
        for r in tab_rows:
            row_cells = r.to_sheet_row()
            row_cells[3] = safe_sheet_cell(row_cells[3])  # English (Original)
            sheet_matrix.append(row_cells)

        manifest["tabs"][tab] = {"data_rows": len(tab_rows), "total_grid_rows": len(sheet_matrix)}
        for chunk_idx, start in enumerate(range(0, len(sheet_matrix), chunk_size), start=1):
            chunk = sheet_matrix[start : start + chunk_size]
            start_row_1based = start + 1
            batch_file = batch_dir / f"{tab_idx:02d}_{tab}_part{chunk_idx:02d}.json"
            payload = [{"op": "write", "range": f"'{tab}'!A{start_row_1based}", "data": chunk}]
            batch_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            manifest["batches"].append({"tab": tab, "file": str(batch_file), "rows": len(chunk)})

    (batch_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_extract(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    out_dir = Path(args.out_dir)
    xml_path = Path(args.xml) if args.xml else (DEFAULT_XML if DEFAULT_XML.exists() else None)

    w3file = decode_w3strings(input_path)
    rows = categorize_entries(w3file, xml_path=xml_path)

    out_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir = out_dir / "sheets"
    sheets_dir.mkdir(parents=True, exist_ok=True)

    lang = MAGIC_TO_LANG.get(w3file.magic, "en")
    meta = {
        "source_file": str(input_path),
        "version": w3file.version,
        "lang": lang,
        "key1": w3file.key1,
        "key2": w3file.key2,
        "magic": w3file.magic,
        "total_strings": len(rows),
    }

    (out_dir / "all_strings.json").write_text(
        json.dumps(
            {"metadata": meta, "entries": [r.to_dict() for r in rows]},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    all_csv = out_dir / "all_strings.csv"
    with all_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Tab", *SHEET_COLUMNS])
        for r in rows:
            writer.writerow([r.tab, *r.to_sheet_row()])

    grouped: dict[str, list[CategorizedRow]] = {tab: [] for tab in SHEET_TABS}
    for r in rows:
        grouped[r.tab].append(r)

    for tab, tab_rows in grouped.items():
        tab_csv = sheets_dir / f"{tab}.csv"
        with tab_csv.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(SHEET_COLUMNS)
            for r in tab_rows:
                writer.writerow(r.to_sheet_row())

    if args.export_gsheets_batches:
        _write_gsheets_batches(rows, Path(args.export_gsheets_batches), chunk_size=args.batch_size)

    print(f"Extracted {len(rows)} strings ({lang}, v{w3file.version}) -> {out_dir}")
    for tab in SHEET_TABS:
        print(f"  {tab:24s}: {len(grouped[tab]):4d} rows")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    target = Path(args.path)
    counts: dict[str, dict[str, int]] = {
        tab: {"total": 0, "translated": 0, "done": 0} for tab in SHEET_TABS
    }

    if target.suffix.lower() == ".w3strings":
        w3file = decode_w3strings(target)
        rows = categorize_entries(w3file, xml_path=DEFAULT_XML if DEFAULT_XML.exists() else None)
        for r in rows:
            counts[r.tab]["total"] += 1
    elif target.is_file() and target.suffix.lower() == ".json":
        _, entries = load_source_records(target)
        for e in entries:
            st = counts.setdefault(e["tab"], {"total": 0, "translated": 0, "done": 0})
            st["total"] += 1
            if (e.get("th_text") or "").strip():
                st["translated"] += 1
            if (e.get("status") or "").lower() == "done":
                st["done"] += 1
    elif target.is_dir():
        for tab in SHEET_TABS:
            csv_file = target / f"{tab}.csv"
            if not csv_file.exists():
                continue
            trans, _ = load_translations(csv_file)
            with csv_file.open("r", encoding="utf-8-sig", newline="") as f:
                n_rows = sum(1 for _ in csv.DictReader(f))
            counts[tab]["total"] = n_rows
            counts[tab]["translated"] = sum(1 for th, _ in trans.values() if th.strip())
            counts[tab]["done"] = sum(1 for _, st in trans.values() if st.lower() == "done")
    else:
        raise SystemExit(f"Unsupported path for stats: {target}")

    if args.json:
        print(json.dumps(counts, ensure_ascii=False, indent=2))
        return 0

    tot_all = sum(v["total"] for v in counts.values())
    tot_tr = sum(v["translated"] for v in counts.values())
    tot_dn = sum(v["done"] for v in counts.values())
    print(f"{'Tab':24s} {'Total':>7s} {'Translated':>11s} {'Done':>7s} {'%':>7s}")
    print("-" * 60)
    for tab in SHEET_TABS:
        v = counts[tab]
        pct = (100.0 * v["translated"] / v["total"]) if v["total"] else 0.0
        print(f"{tab:24s} {v['total']:7d} {v['translated']:11d} {v['done']:7d} {pct:6.1f}%")
    print("-" * 60)
    tot_pct = (100.0 * tot_tr / tot_all) if tot_all else 0.0
    print(f"{'TOTAL':24s} {tot_all:7d} {tot_tr:11d} {tot_dn:7d} {tot_pct:6.1f}%")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    _, source_entries = load_source_records(Path(args.source))
    translations, dupes = load_translations(Path(args.translated))
    report = validate_translations(source_entries, translations, dupes)

    if args.json:
        out = {
            "error_count": report.error_count,
            "warning_count": report.warning_count,
            "stats": {
                k: {
                    "total": v.total,
                    "translated": v.translated,
                    "done": v.done,
                    "errors": v.errors,
                    "warnings": v.warnings,
                }
                for k, v in report.stats.items()
            },
            "issues": [
                {
                    "severity": i.severity,
                    "string_id": i.string_id,
                    "tab": i.tab,
                    "message": i.message,
                }
                for i in report.issues
            ],
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for issue in report.issues[:50]:
            print(f"[{issue.severity}] {issue.tab} #{issue.string_id}: {issue.message}")
        if len(report.issues) > 50:
            print(f"... and {len(report.issues) - 50} more issues")
        tot_tr = sum(s.translated for s in report.stats.values())
        tot_all = sum(s.total for s in report.stats.values())
        print(
            f"Validation complete: {tot_tr}/{tot_all} translated, "
            f"{report.error_count} error(s), {report.warning_count} warning(s)."
        )

    if report.error_count > 0 or (args.strict and report.warning_count > 0):
        return 1
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    meta, source_entries = load_source_records(Path(args.source))
    translations, dupes = load_translations(Path(args.translated))

    if not args.skip_validate:
        report = validate_translations(source_entries, translations, dupes)
        if report.error_count > 0:
            for issue in report.issues[:20]:
                if issue.severity == "ERROR":
                    print(f"[ERROR] {issue.tab} #{issue.string_id}: {issue.message}", file=sys.stderr)
            print(f"Aborting pack: {report.error_count} validation error(s) found.", file=sys.stderr)
            return 1

    packed_entries: list[W3StringEntry] = []
    translated_count = 0
    fallback_count = 0
    missing_ids: list[int] = []

    wrap_mode = "none" if args.no_thai_wrap else args.thai_wrap
    try:
        for entry in source_entries:
            sid = int(entry["string_id"])
            key_hash = entry.get("key_hash")
            en_text = entry["en_text"]
            th_text, _ = translations.get(sid, ("", "Todo"))
            if th_text.strip():
                final_text = th_text
                translated_count += 1
            elif args.fallback_en:
                final_text = en_text
                fallback_count += 1
            else:
                missing_ids.append(sid)
                final_text = en_text
            final_text = add_thai_break_hints(
                final_text,
                mode=wrap_mode,
                require_tokenizer=(wrap_mode == "hair"),
            )
            packed_entries.append(W3StringEntry(string_id=sid, key_hash=key_hash, text=final_text))
    except (RuntimeError, ValueError) as exc:
        print(f"Aborting pack: {exc}", file=sys.stderr)
        return 1

    if missing_ids:
        print(
            f"Aborting pack: {len(missing_ids)} untranslated strings (pass --fallback-en to keep EN).",
            file=sys.stderr,
        )
        return 1

    out_path = Path(args.out)
    lang = args.lang or meta.get("lang", "en")
    encode_w3strings(packed_entries, out_path, lang=lang)
    print(
        f"Packed {len(packed_entries)} strings ({translated_count} TH, {fallback_count} EN fallback, thai-wrap={wrap_mode}) "
        f"-> {out_path} ({out_path.stat().st_size:,} bytes)"
    )
    if not (out_path.parent / "blob0.bundle").is_file() or not (out_path.parent / "metadata.store").is_file():
        print(
            f"[WARNING] Missing blob0.bundle or metadata.store in {out_path.parent}.\n"
            "  Without the font patch, ALL Thai text in Gwent Remake renders as squares (□□□).\n"
            "  Build them with: tools\\gwent_font_patch\\target\\release\\gwent-font-patch.exe "
            f"--out-dir \"{out_path.parent}\" --game-dir \"<The Witcher 3>\"",
            file=sys.stderr,
        )
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    meta = load_mod_meta(Path(args.meta) if args.meta else None)
    wrap_mode = "none" if args.no_thai_wrap else args.thai_wrap
    try:
        manifest = build_nexus_release(
            source_path=Path(args.source),
            translated_path=Path(args.translated),
            meta=meta,
            version=args.version,
            dist_dir=Path(args.dist_dir),
            release_dir=Path(args.release_dir),
            fallback_en=args.fallback_en,
            skip_validate=args.skip_validate,
            lang=args.lang,
            thai_wrap=wrap_mode,
            require_font_patch=not args.allow_no_font_patch,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Release failed: {exc}", file=sys.stderr)
        return 1

    ov = manifest["progress"]["overall"]
    fp_status = "INCLUDED (blob0.bundle + metadata.store)" if manifest["font_patch_included"] else "MISSING (--allow-no-font-patch)"
    print(f"Built Nexus release v{manifest['version']} ({ov['translated']}/{ov['total']} TH, {ov['percent']:.1f}%)")
    print(f"  Font patch: {fp_status}")
    print(f"  Thai wrap : {manifest['thai_wrap_mode']}")
    print(f"  Archive   : {manifest['archive_file']} ({manifest['archive_size_bytes']:,} bytes)")
    print(f"  SHA-256   : {manifest['archive_sha256']}")
    print(f"  Manifest  : {manifest['manifest_file']}")
    return 0


def _resolve_sheet_id(args: argparse.Namespace) -> str | None:
    sheet_id = args.sheet_id
    if not sheet_id:
        info_path = Path(args.sheet_info)
        if not info_path.exists():
            print(f"Sheet info not found: {info_path}", file=sys.stderr)
            return None
        sheet_id = json.loads(info_path.read_text(encoding="utf-8")).get("spreadsheet_id")
    if not sheet_id:
        print("Spreadsheet ID not provided and missing in sheet_info.json.", file=sys.stderr)
        return None
    return sheet_id


def _resolve_tab_args(raw_tabs: list[str] | None) -> list[str] | None:
    if not raw_tabs:
        return None
    tabs: list[str] = []
    for raw in raw_tabs:
        for part in raw.split(","):
            part = part.strip()
            if part:
                tabs.append(resolve_tab_name(part))
    return tabs


def cmd_pull_sheet(args: argparse.Namespace) -> int:
    sheet_id = _resolve_sheet_id(args)
    if not sheet_id:
        return 1

    tabs = _resolve_tab_args(args.tab)
    out_dir = Path(args.out_dir)
    try:
        stats = pull_sheet_to_local(sheet_id, out_dir, tabs=tabs)
    except (RuntimeError, ValueError) as exc:
        print(f"Pull failed: {exc}", file=sys.stderr)
        return 1
    print(f"Pulled {len(stats)} tab(s) from Google Sheet -> {out_dir}")
    for tab, st in stats.items():
        pct = (100.0 * st["translated"] / st["total"]) if st["total"] else 0.0
        print(f"  {tab:24s}: {st['translated']:4d}/{st['total']:4d} translated ({pct:5.1f}%)")
    return 0


def cmd_push_sheet(args: argparse.Namespace) -> int:
    sheet_id = _resolve_sheet_id(args)
    if not sheet_id:
        return 1

    tabs = _resolve_tab_args(args.tab)
    try:
        stats = push_sheet_from_local(
            sheet_id,
            Path(args.translated),
            tabs=tabs,
            dry_run=args.dry_run,
        )
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"Push failed: {exc}", file=sys.stderr)
        return 1

    mode = " [DRY RUN]" if args.dry_run else ""
    print(f"Pushed{mode} {len(stats)} tab(s) from {args.translated} -> Google Sheet")
    for tab, st in stats.items():
        pct = (100.0 * st["translated"] / st["rows"]) if st["rows"] else 0.0
        print(f"  {tab:24s}: {st['translated']:4d}/{st['rows']:4d} translated ({pct:5.1f}%), {st['done']} done")
    return 0


def cmd_export_batches(args: argparse.Namespace) -> int:
    manifest = export_translation_batches(
        translations_dir=Path(args.translated),
        tab=args.tab,
        out_dir=Path(args.out_dir),
        batch_size=args.batch_size,
        include_translated=args.include_translated,
    )
    tab = manifest["tab"]
    tab_dir = Path(args.out_dir) / tab
    print(
        f"Exported {manifest['total_items']} item(s) from {tab} into "
        f"{manifest['total_batches']} batch file(s) (size={manifest['batch_size']}) -> {tab_dir}"
    )
    print(f"  Glossary terms : {manifest['glossary_count']}")
    print(f"  Prompt guide   : {tab_dir / 'PROMPT.txt'}")
    print(f"  Put replies in : {tab_dir / 'translated'}")
    return 0


def cmd_import_batches(args: argparse.Namespace) -> int:
    try:
        summary = import_translation_batches(
            input_path=Path(args.input),
            translations_dir=Path(args.translated),
            source_path=Path(args.source),
            default_status=args.status,
            overwrite=args.overwrite,
            skip_validate=args.skip_validate,
            dry_run=args.dry_run,
        )
    except (ValueError, FileNotFoundError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1

    mode = " [DRY RUN]" if summary["dry_run"] else ""
    print(
        f"Imported{mode}: {summary['updated']} updated, "
        f"{summary['skipped_existing']} skipped (already translated), "
        f"{summary['skipped_empty']} skipped (empty) from {summary['files_read']} file(s)."
    )
    if summary["tabs_modified"]:
        print(f"  Tabs modified: {', '.join(summary['tabs_modified'])}")
    for w in summary["warnings"][:10]:
        print(f"  {w}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="w3strings",
        description="Witcher 3 Next-Gen (.w3strings v164) extract / validate / pack CLI for Gwent Remake",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract", help="Decode .w3strings into JSON, CSV, and categorized sheet CSVs")
    p_ext.add_argument("input", help="Path to source .w3strings file")
    p_ext.add_argument("--out-dir", default="extracted", help="Output directory (default: extracted)")
    p_ext.add_argument("--xml", default=None, help="Optional gwentRemake.xml for settings key recovery")
    p_ext.add_argument("--export-gsheets-batches", default=None, help="Optional dir for gsheets batch JSONs")
    p_ext.add_argument("--batch-size", type=int, default=350, help="Rows per gsheets batch file (default: 350)")
    p_ext.set_defaults(func=cmd_extract)

    p_stats = sub.add_parser("stats", help="Show category counts and translation progress")
    p_stats.add_argument("path", help="Path to .w3strings, all_strings.json, or sheets/ directory")
    p_stats.add_argument("--json", action="store_true", help="Output stats as JSON")
    p_stats.set_defaults(func=cmd_stats)

    p_val = sub.add_parser("validate", help="Validate translated placeholders and <keyword>/<br> tags")
    p_val.add_argument("--source", default="extracted/all_strings.json", help="Path to extracted all_strings.json")
    p_val.add_argument("--translated", required=True, help="Translated CSV file, directory of CSVs, or JSON")
    p_val.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    p_val.add_argument("--json", action="store_true", help="Output report as JSON")
    p_val.set_defaults(func=cmd_validate)

    p_pack = sub.add_parser("pack", help="Pack translated CSVs/JSON back into .w3strings v164 (UTF-8)")
    p_pack.add_argument("--source", default="extracted/all_strings.json", help="Path to extracted all_strings.json")
    p_pack.add_argument("--translated", required=True, help="Translated CSV file, directory of CSVs, or JSON")
    p_pack.add_argument(
        "--out",
        default="dist/mod0000_GwentRemake_Thai/content/en.w3strings",
        help="Output .w3strings path",
    )
    p_pack.add_argument("--lang", default="en", help="Target language key (default: en)")
    p_pack.add_argument("--fallback-en", action="store_true", help="Use English text for untranslated rows")
    p_pack.add_argument("--skip-validate", action="store_true", help="Skip tag/placeholder validation")
    p_pack.add_argument(
        "--thai-wrap",
        choices=["none", "hair"],
        default="none",
        help="Thai word-wrap mode: 'none' (default, Universal for all font mods) or 'hair' (U+200A + U+00A0 for ThaiW3Setup)",
    )
    p_pack.add_argument(
        "--no-thai-wrap",
        action="store_true",
        help="Deprecated alias for --thai-wrap none",
    )
    p_pack.set_defaults(func=cmd_pack)

    p_rel = sub.add_parser("release", help="Build Nexus-ready .zip archive and release manifest")
    p_rel.add_argument("--source", default="extracted/all_strings.json", help="Path to extracted all_strings.json")
    p_rel.add_argument("--translated", default="translations", help="Translated CSV file, directory of CSVs, or JSON")
    p_rel.add_argument("--meta", default="nexus/mod_meta.json", help="Path to nexus/mod_meta.json")
    p_rel.add_argument("--version", default=None, help="Override release version from mod_meta.json")
    p_rel.add_argument("--dist-dir", default="dist", help="Staging dist directory (default: dist)")
    p_rel.add_argument("--release-dir", default="release", help="Output release directory (default: release)")
    p_rel.add_argument("--lang", default="en", help="Target language key (default: en)")
    p_rel.add_argument("--fallback-en", action="store_true", help="Use English text for untranslated rows")
    p_rel.add_argument("--skip-validate", action="store_true", help="Skip tag/placeholder validation")
    p_rel.add_argument(
        "--thai-wrap",
        choices=["none", "hair"],
        default="none",
        help="Thai word-wrap mode: 'none' (default, Universal for all font mods) or 'hair' (U+200A + U+00A0 for ThaiW3Setup)",
    )
    p_rel.add_argument(
        "--no-thai-wrap",
        action="store_true",
        help="Deprecated alias for --thai-wrap none",
    )
    p_rel.add_argument(
        "--allow-no-font-patch",
        action="store_true",
        help="Allow building a strings-only archive when blob0.bundle/metadata.store are missing",
    )
    p_rel.set_defaults(func=cmd_release)

    p_pull = sub.add_parser("pull-sheet", help="Pull latest translations from Google Sheet into local CSVs")
    p_pull.add_argument("--sheet-info", default="extracted/sheet_info.json", help="Path to sheet_info.json")
    p_pull.add_argument("--sheet-id", default=None, help="Override Google Spreadsheet ID")
    p_pull.add_argument("--out-dir", default="translations", help="Output directory for CSVs (default: translations)")
    p_pull.add_argument("--tab", action="append", default=None, help="Specific tab(s) to pull (repeatable or comma-separated)")
    p_pull.set_defaults(func=cmd_pull_sheet)

    p_push = sub.add_parser("push-sheet", help="Push local translation CSVs to Google Sheet tabs")
    p_push.add_argument("--sheet-info", default="extracted/sheet_info.json", help="Path to sheet_info.json")
    p_push.add_argument("--sheet-id", default=None, help="Override Google Spreadsheet ID")
    p_push.add_argument("--translated", default="translations", help="Directory containing local CSVs (default: translations)")
    p_push.add_argument("--tab", action="append", default=None, help="Specific tab(s) to push (repeatable or comma-separated)")
    p_push.add_argument("--dry-run", action="store_true", help="Show what would be pushed without writing to Google Sheet")
    p_push.set_defaults(func=cmd_push_sheet)

    p_exp = sub.add_parser("export-batches", help="Export untranslated strings into N-item JSON batches for AI chat")
    p_exp.add_argument("--tab", required=True, help="Tab name or keyword (e.g. 1_Keywords or keyword)")
    p_exp.add_argument("--translated", default="translations", help="Directory containing local CSVs (default: translations)")
    p_exp.add_argument("--out-dir", default="batches", help="Output directory for batch files (default: batches)")
    p_exp.add_argument("--batch-size", type=int, default=10, help="Items per JSON batch file (default: 10)")
    p_exp.add_argument("--include-translated", action="store_true", help="Include already-translated rows")
    p_exp.set_defaults(func=cmd_export_batches)

    p_imp = sub.add_parser("import-batches", help="Merge translated AI-chat JSON batch file(s) back into local CSVs")
    p_imp.add_argument("input", help="Path to a translated JSON file or directory of JSON files")
    p_imp.add_argument("--translated", default="translations", help="Directory containing local CSVs (default: translations)")
    p_imp.add_argument("--source", default="extracted/all_strings.json", help="Path to extracted all_strings.json")
    p_imp.add_argument("--status", default="Review", help="Status to set for imported rows (default: Review)")
    p_imp.add_argument("--overwrite", action="store_true", help="Overwrite rows that already have Thai translations")
    p_imp.add_argument("--skip-validate", action="store_true", help="Skip tag/placeholder validation")
    p_imp.add_argument("--dry-run", action="store_true", help="Validate and preview changes without writing CSVs")
    p_imp.set_defaults(func=cmd_import_batches)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
