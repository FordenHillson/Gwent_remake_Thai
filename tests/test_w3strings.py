"""Automated tests for w3strings v164 codec, categorizer, validator, and CLI."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from w3strings_cli import main as cli_main  # noqa: E402
from w3strings_tool.batches import normalize_sheet_rows  # noqa: E402
from w3strings_tool.categorizer import SHEET_COLUMNS, SHEET_TABS, categorize_entries  # noqa: E402
from w3strings_tool.codec import W3StringEntry, decode_w3strings, encode_w3strings  # noqa: E402
from w3strings_tool.thai_wrap import ZWSP, add_thai_break_hints, strip_thai_break_hints  # noqa: E402
from w3strings_tool.validator import validate_translations  # noqa: E402

EN_W3STRINGS = ROOT / "mods" / "modgwent-remake" / "content" / "en.w3strings"
XML_CONFIG = ROOT / "bin" / "config" / "r4game" / "user_config_matrix" / "pc" / "gwentRemake.xml"


class TestW3StringsToolkit(unittest.TestCase):
    def test_lossless_en_roundtrip(self) -> None:
        orig = decode_w3strings(EN_W3STRINGS)
        self.assertEqual(orig.version, 164)
        self.assertEqual(len(orig.entries), 3983)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "roundtrip_en.w3strings"
            encode_w3strings(orig.entries, out_path, lang="en")
            redecoded = decode_w3strings(out_path)

        self.assertEqual(redecoded.version, orig.version)
        self.assertEqual(redecoded.key1, orig.key1)
        self.assertEqual(redecoded.key2, orig.key2)
        self.assertEqual(redecoded.magic, orig.magic)
        self.assertEqual(
            [(e.string_id, e.key_hash, e.text) for e in redecoded.entries],
            [(e.string_id, e.key_hash, e.text) for e in orig.entries],
        )

    def test_decode_all_languages_in_mod(self) -> None:
        content_dir = EN_W3STRINGS.parent
        w3_files = sorted(content_dir.glob("*.w3strings"))
        self.assertEqual(len(w3_files), 9)
        for path in w3_files:
            decoded = decode_w3strings(path)
            self.assertEqual(len(decoded.entries), 3983, msg=f"Failed count in {path.name}")
            by_id = {e.string_id: e.text for e in decoded.entries}
            self.assertIn(by_id[10000002], ("Ciri", "Цири"), msg=f"Unexpected 10000002 in {path.name}")

    def test_thai_utf8_roundtrip(self) -> None:
        orig = decode_w3strings(EN_W3STRINGS)
        thai_samples = {
            10000000: "<keyword>ลงสนาม</keyword>: สร้างความเสียหาย {Damage} หน่วยแก่ยูนิตศัตรู {MaxTargets} ตัว<br>เมื่อคุณแพ้ในรอบนี้",
            10000002: "ซิริ (Ciri)",
            10003951: "ระดับเสียงเอฟเฟกต์ (SFX)",
        }
        modified = [
            W3StringEntry(
                string_id=e.string_id,
                key_hash=e.key_hash,
                text=thai_samples.get(e.string_id, e.text),
            )
            for e in orig.entries
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "thai_en.w3strings"
            encode_w3strings(modified, out_path, lang="en")
            redecoded = decode_w3strings(out_path)
        by_id = {e.string_id: e.text for e in redecoded.entries}
        for sid, expected in thai_samples.items():
            self.assertEqual(by_id[sid], expected)

    def test_categorizer_full_coverage(self) -> None:
        orig = decode_w3strings(EN_W3STRINGS)
        rows = categorize_entries(orig, xml_path=XML_CONFIG)
        self.assertEqual(len(rows), 3983)
        self.assertEqual(len({r.string_id for r in rows}), 3983)

        by_tab = {t: 0 for t in SHEET_TABS}
        for r in rows:
            by_tab[r.tab] += 1
        self.assertEqual(sum(by_tab.values()), 3983)
        self.assertEqual(by_tab["5_Card_Names"], 1193)
        self.assertEqual(by_tab["6_Card_Abilities"], 1193)
        self.assertEqual(by_tab["7_Card_Lore"], 1188)

        by_id = {r.string_id: r for r in rows}
        self.assertEqual(by_id[10000002].tab, "5_Card_Names")
        self.assertEqual(by_id[10000000].tab, "6_Card_Abilities")
        self.assertIn("Ciri", by_id[10000000].context)
        self.assertEqual(by_id[10003951].tab, "3_UI_Settings")
        self.assertEqual(by_id[10003951].key_name, "gwr_settings_sfx_volume")

    def test_validator_catches_tag_and_placeholder_errors(self) -> None:
        source = [
            {
                "string_id": 10000000,
                "tab": "6_Card_Abilities",
                "en_text": "<keyword>Deploy</keyword>: Damage {MaxTargets} units by {Damage}.<br>End.",
            },
            {
                "string_id": 10000002,
                "tab": "5_Card_Names",
                "en_text": "Ciri",
            },
        ]
        bad = {
            10000000: ("<keyword>ลงสนาม: ทำดาเมจ {maxtargets} หน่วย", "Draft"),
            10000002: ("ซิริ", "Done"),
        }
        report = validate_translations(source, bad)
        self.assertGreaterEqual(report.error_count, 2)
        self.assertEqual(report.warning_count, 1)  # missing <br>

        good = {
            10000000: ("<keyword>ลงสนาม</keyword>: ทำดาเมจ {MaxTargets} ตัว {Damage} หน่วย<br>จบ", "Done"),
            10000002: ("ซิริ", "Done"),
        }
        clean = validate_translations(source, good)
        self.assertEqual(clean.error_count, 0)
        self.assertEqual(clean.warning_count, 0)

    def test_cli_extract_validate_pack_e2e(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ext_dir = tmp_path / "extracted"
            out_w3 = tmp_path / "out" / "en.w3strings"

            self.assertEqual(
                cli_main(["extract", str(EN_W3STRINGS), "--out-dir", str(ext_dir)]), 0
            )
            # Simulate translating 10000002 in 5_Card_Names.csv
            names_csv = ext_dir / "sheets" / "5_Card_Names.csv"
            with names_csv.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
                fieldnames = list(rows[0].keys())
            for r in rows:
                if r["String ID"] == "10000002":
                    r["Thai (Translation)"] = "ซิริ"
                    r["Status"] = "Done"
            with names_csv.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(rows)

            self.assertEqual(
                cli_main(
                    [
                        "validate",
                        "--source",
                        str(ext_dir / "all_strings.json"),
                        "--translated",
                        str(ext_dir / "sheets"),
                    ]
                ),
                0,
            )
            self.assertEqual(
                cli_main(
                    [
                        "pack",
                        "--source",
                        str(ext_dir / "all_strings.json"),
                        "--translated",
                        str(ext_dir / "sheets"),
                        "--out",
                        str(out_w3),
                        "--fallback-en",
                    ]
                ),
                0,
            )
            redecoded = decode_w3strings(out_w3)
            by_id = {e.string_id: e.text for e in redecoded.entries}
            self.assertEqual(len(by_id), 3983)
            self.assertEqual(by_id[10000002], "ซิริ")

    def test_cli_release_nexus_zip_e2e(self) -> None:
        meta_path = ROOT / "nexus" / "mod_meta.json"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ext_dir = tmp_path / "extracted"
            dist_dir = tmp_path / "dist"
            rel_dir = tmp_path / "release"

            self.assertEqual(
                cli_main(["extract", str(EN_W3STRINGS), "--out-dir", str(ext_dir)]), 0
            )
            # Translate 10000002 (5_Card_Names) and 10003951 (3_UI_Settings)
            updates = {
                "5_Card_Names.csv": {"10000002": "ซิริ"},
                "3_UI_Settings.csv": {"10003951": "ระดับเสียงเอฟเฟกต์"},
            }
            for fname, mapping in updates.items():
                p = ext_dir / "sheets" / fname
                with p.open("r", encoding="utf-8-sig", newline="") as f:
                    rows = list(csv.DictReader(f))
                    fieldnames = list(rows[0].keys())
                for r in rows:
                    if r["String ID"] in mapping:
                        r["Thai (Translation)"] = mapping[r["String ID"]]
                        r["Status"] = "Done"
                with p.open("w", encoding="utf-8-sig", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fieldnames)
                    w.writeheader()
                    w.writerows(rows)

            rc = cli_main(
                [
                    "release",
                    "--source",
                    str(ext_dir / "all_strings.json"),
                    "--translated",
                    str(ext_dir / "sheets"),
                    "--meta",
                    str(meta_path),
                    "--version",
                    "0.1.0",
                    "--dist-dir",
                    str(dist_dir),
                    "--release-dir",
                    str(rel_dir),
                    "--fallback-en",
                ]
            )
            self.assertEqual(rc, 0)

            zips = list(rel_dir.glob("*.zip"))
            self.assertEqual(len(zips), 1)
            zip_path = zips[0]

            with zipfile.ZipFile(zip_path, "r") as zf:
                self.assertEqual(
                    zf.namelist(),
                    ["mods/mod0000_GwentRemake_Thai/content/en.w3strings"],
                )
                extracted_w3 = tmp_path / "from_zip_en.w3strings"
                extracted_w3.write_bytes(
                    zf.read("mods/mod0000_GwentRemake_Thai/content/en.w3strings")
                )

            decoded = decode_w3strings(extracted_w3)
            by_id = {e.string_id: e.text for e in decoded.entries}
            self.assertEqual(len(by_id), 3983)
            self.assertEqual(by_id[10000002], "ซิริ")
            self.assertEqual(by_id[10003951], "ระดับเสียงเอฟเฟกต์")

            manifest_path = rel_dir / f"{zip_path.stem}.manifest.json"
            self.assertTrue(manifest_path.exists())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["progress"]["overall"]["translated"], 2)
            self.assertEqual(manifest["progress"]["overall"]["total"], 3983)
            self.assertEqual(
                manifest["archive_sha256"],
                hashlib.sha256(zip_path.read_bytes()).hexdigest(),
            )

            # Also verify that when blob0.bundle + metadata.store exist in dist, release packs all 3 files
            content_dir = dist_dir / "mod0000_GwentRemake_Thai" / "content"
            (content_dir / "blob0.bundle").write_bytes(b"POTATO70dummy")
            (content_dir / "metadata.store").write_bytes(b"\x03VTMdummy")
            rc2 = cli_main(
                [
                    "release",
                    "--source",
                    str(ext_dir / "all_strings.json"),
                    "--translated",
                    str(ext_dir / "sheets"),
                    "--meta",
                    str(meta_path),
                    "--version",
                    "0.1.0",
                    "--dist-dir",
                    str(dist_dir),
                    "--release-dir",
                    str(rel_dir),
                    "--fallback-en",
                ]
            )
            self.assertEqual(rc2, 0)
            with zipfile.ZipFile(zip_path, "r") as zf:
                self.assertEqual(
                    zf.namelist(),
                    [
                        "mods/mod0000_GwentRemake_Thai/content/en.w3strings",
                        "mods/mod0000_GwentRemake_Thai/content/blob0.bundle",
                        "mods/mod0000_GwentRemake_Thai/content/metadata.store",
                    ],
                )

    def test_normalize_sheet_rows_pads_short_rows_and_preserves_thai(self) -> None:
        raw = [
            list(SHEET_COLUMNS),
            ["10003671", "Keyword Name", "gwr_keyword_adrenaline", "Adrenaline", "อะดรีนาลิน", "Review"],
            ["", "", "", "", "", ""],
            ["10003695", "Keyword Name", "Keyword", "Глава", "Глава", "Review", "", "ไม่ชัวร์"],
        ]
        normalized = normalize_sheet_rows(raw)
        self.assertEqual(len(normalized), 3)
        self.assertEqual(len(normalized[1]), 8)
        self.assertEqual(normalized[1][4], "อะดรีนาลิน")
        self.assertEqual(normalized[1][7], "")
        self.assertEqual(normalized[2][7], "ไม่ชัวร์")

    def test_cli_export_and_import_batches_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ext_dir = tmp_path / "extracted"
            tr_dir = tmp_path / "translations"
            batch_root = tmp_path / "batches"
            tr_dir.mkdir(parents=True)

            self.assertEqual(
                cli_main(["extract", str(EN_W3STRINGS), "--out-dir", str(ext_dir)]), 0
            )
            for csv_file in (ext_dir / "sheets").glob("*.csv"):
                (tr_dir / csv_file.name).write_bytes(csv_file.read_bytes())

            # Mark 3 rows in 1_Keywords.csv as already translated (including Russian leftover กлава->Глава)
            kw_csv = tr_dir / "1_Keywords.csv"
            with kw_csv.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
                fieldnames = list(rows[0].keys())
            for r in rows:
                if r["String ID"] == "10003671":
                    r["Thai (Translation)"] = "อะดรีนาลิน"
                    r["Status"] = "Review"
                elif r["String ID"] == "10003672":
                    r["Thai (Translation)"] = "คำอธิบายอะดรีนาลิน"
                    r["Status"] = "Review"
                elif r["String ID"] == "10003695":
                    r["Thai (Translation)"] = "Глава"
                    r["Status"] = "Review"
            with kw_csv.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fieldnames)
                w.writeheader()
                w.writerows(rows)

            rc = cli_main(
                [
                    "export-batches",
                    "--tab",
                    "keyword",
                    "--translated",
                    str(tr_dir),
                    "--out-dir",
                    str(batch_root),
                    "--batch-size",
                    "10",
                ]
            )
            self.assertEqual(rc, 0)

            tab_dir = batch_root / "1_Keywords"
            self.assertTrue((tab_dir / "translated").is_dir())
            self.assertTrue((tab_dir / "PROMPT.txt").is_file())
            manifest = json.loads((tab_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["total_items"], 156)  # 159 - 3 translated
            self.assertEqual(manifest["total_batches"], 16)  # 15*10 + 6

            b1 = json.loads((tab_dir / "1_Keywords_batch_01.json").read_text(encoding="utf-8"))
            self.assertEqual(len(b1["items"]), 10)
            self.assertEqual(b1["glossary_reference"], {"Adrenaline": "อะดรีนาลิน"})
            self.assertNotIn("Глава", b1["glossary_reference"])

            # Simulate AI chat replies in 3 formats: wrapper JSON, bare list, and markdown-fenced JSON
            reply_dir = tab_dir / "translated"
            b1["items"][0]["th_text"] = "ซุ่มโจมตี"
            b1["items"][0]["notes"] = "แปลทดสอบ"
            (reply_dir / "reply_01.json").write_text(
                json.dumps(b1, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (reply_dir / "reply_02_bare.json").write_text(
                json.dumps(
                    [{"string_id": b1["items"][1]["string_id"], "th_text": "คำอธิบายซุ่มโจมตี"}],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (reply_dir / "reply_03_fenced.json").write_text(
                "```json\n"
                + json.dumps(
                    {"items": [{"string_id": 10003671, "th_text": "อะดรีนาลินใหม่"}]},
                    ensure_ascii=False,
                )
                + "\n```",
                encoding="utf-8",
            )

            # Dry run should not modify 1_Keywords.csv
            rc = cli_main(
                [
                    "import-batches",
                    str(reply_dir),
                    "--translated",
                    str(tr_dir),
                    "--source",
                    str(ext_dir / "all_strings.json"),
                    "--dry-run",
                ]
            )
            self.assertEqual(rc, 0)
            with kw_csv.open("r", encoding="utf-8-sig", newline="") as f:
                after_dry = {r["String ID"]: r for r in csv.DictReader(f)}
            self.assertEqual(after_dry["10003673"]["Thai (Translation)"], "")

            # Real import without --overwrite keeps 10003671 unchanged, updates 10003673 & 10003674
            rc = cli_main(
                [
                    "import-batches",
                    str(reply_dir),
                    "--translated",
                    str(tr_dir),
                    "--source",
                    str(ext_dir / "all_strings.json"),
                ]
            )
            self.assertEqual(rc, 0)
            with kw_csv.open("r", encoding="utf-8-sig", newline="") as f:
                after_imp = {r["String ID"]: r for r in csv.DictReader(f)}
            self.assertEqual(after_imp["10003671"]["Thai (Translation)"], "อะดรีนาลิน")
            self.assertEqual(after_imp["10003673"]["Thai (Translation)"], "ซุ่มโจมตี")
            self.assertEqual(after_imp["10003673"]["Status"], "Review")
            self.assertEqual(after_imp["10003673"]["Notes"], "แปลทดสอบ")
            self.assertEqual(after_imp["10003674"]["Thai (Translation)"], "คำอธิบายซุ่มโจมตี")

            # Import with --overwrite updates 10003671
            rc = cli_main(
                [
                    "import-batches",
                    str(reply_dir),
                    "--translated",
                    str(tr_dir),
                    "--source",
                    str(ext_dir / "all_strings.json"),
                    "--overwrite",
                    "--status",
                    "Done",
                ]
            )
            self.assertEqual(rc, 0)
            with kw_csv.open("r", encoding="utf-8-sig", newline="") as f:
                after_ow = {r["String ID"]: r for r in csv.DictReader(f)}
            self.assertEqual(after_ow["10003671"]["Thai (Translation)"], "อะดรีนาลินใหม่")
            self.assertEqual(after_ow["10003671"]["Status"], "Done")

            # Bad placeholder / tag should fail validation and leave CSV untouched
            bad_file = tmp_path / "bad.json"
            bad_file.write_text(
                json.dumps(
                    [{"string_id": 10000000, "th_text": "<keyword>ลงสนาม: {wrong}"}],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            rc = cli_main(
                [
                    "import-batches",
                    str(bad_file),
                    "--translated",
                    str(tr_dir),
                    "--source",
                    str(ext_dir / "all_strings.json"),
                ]
            )
            self.assertEqual(rc, 1)


class TestThaiWrapHints(unittest.TestCase):
    """Thai text has no spaces between words, so pack inserts U+200B hints."""

    def test_hints_only_add_invisible_boundaries(self) -> None:
        samples = [
            "สร้างความเสียหายแก่ศัตรู {Damage} หน่วยแก่ยูนิตศัตรู {MaxTargets} ตัว<br>เมื่อคุณแพ้ในรอบนี้",
            "<keyword>ลงสนาม</keyword>: สร้างความเสียหาย {Damage} หน่วย",
            "เงื่อนไขความสามารถที่กำหนดให้มีการ์ดในมือไม่เกินจำนวนที่ระบุ การ์ด จะถูกเน้น",
        ]
        for s in samples:
            hinted = add_thai_break_hints(s)
            self.assertEqual(strip_thai_break_hints(hinted), s)
            self.assertEqual(add_thai_break_hints(hinted), hinted)  # idempotent
            if "{Damage}" in s:
                self.assertIn("{Damage}", hinted)
            if "<keyword>" in s:
                self.assertIn("<keyword>", hinted)
        # A long Thai phrase must actually receive hints (needs pythainlp;
        # without it the helper is a documented no-op fallback).
        joined = " ".join(add_thai_break_hints(s) for s in samples)
        self.assertTrue(ZWSP not in joined or joined.count(ZWSP) >= 3)
        self.assertTrue(len(joined) >= sum(len(s) for s in samples))

    def test_pack_inserts_hints_and_no_thai_wrap_disables(self) -> None:
        from w3strings_tool.validator import load_translations as _lt

        translations, _ = _lt(ROOT / "translations")
        target_sid = 10003672  # Adrenaline keyword description
        self.assertIn(target_sid, translations)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "en.w3strings"
            rc = cli_main(
                [
                    "pack",
                    "--source", str(ROOT / "extracted" / "all_strings.json"),
                    "--translated", str(ROOT / "translations"),
                    "--out", str(out),
                    "--fallback-en",
                    "--skip-validate",
                ]
            )
            self.assertEqual(rc, 0)
            by_id = {e.string_id: e.text for e in decode_w3strings(out).entries}
            got = by_id[target_sid]
            self.assertEqual(strip_thai_break_hints(got), translations[target_sid][0])
            default_hints = got.count(ZWSP)

            out2 = Path(tmp) / "en_nowrap.w3strings"
            rc2 = cli_main(
                [
                    "pack",
                    "--source", str(ROOT / "extracted" / "all_strings.json"),
                    "--translated", str(ROOT / "translations"),
                    "--out", str(out2),
                    "--fallback-en",
                    "--skip-validate",
                    "--no-thai-wrap",
                ]
            )
            self.assertEqual(rc2, 0)
            by_id2 = {e.string_id: e.text for e in decode_w3strings(out2).entries}
            self.assertEqual(by_id2[target_sid].count(ZWSP), 0)
            # Visible text identical either way.
            self.assertEqual(
                strip_thai_break_hints(got), by_id2[target_sid]
            )
            # With pythainlp installed the default pack must add hints.
            try:
                import pythainlp  # noqa: F401

                self.assertGreater(default_hints, 0)
            except ImportError:
                self.assertEqual(default_hints, 0)


if __name__ == "__main__":
    unittest.main()
