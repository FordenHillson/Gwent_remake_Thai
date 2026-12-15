"""Nexus Mods release packager for Gwent Remake — Thai Translation."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .categorizer import SHEET_TABS
from .codec import W3StringEntry, decode_w3strings, encode_w3strings
from .thai_wrap import VALID_WRAP_MODES, add_thai_break_hints
from .validator import load_source_records, load_translations, validate_translations

DEFAULT_META_PATH = Path("nexus/mod_meta.json")

DEFAULT_META: dict[str, object] = {
    "display_name": "Gwent Remake - Thai Translation",
    "archive_prefix": "GwentRemake_Thai",
    "mod_folder": "mod0000_GwentRemake_Thai",
    "version": "0.1.0",
    "author": "YOUR_NEXUS_USERNAME",
    "game": "The Witcher 3: Wild Hunt (Next-Gen 4.04)",
    "target_mod_name": "Gwent Remake",
    "target_mod_nexus_id": 16026,
    "target_mod_url": "https://www.nexusmods.com/witcher3/mods/16026",
    "target_mod_version": "0.1.2-beta",
    "spreadsheet_id": "1cblcYSLd6hcA_YTY4ikoycM_BThh9trTEuzDKm2acx4",
}


def load_mod_meta(meta_path: Path | None = None) -> dict[str, object]:
    """Load `nexus/mod_meta.json`, merging over sensible defaults."""
    merged = dict(DEFAULT_META)
    path = meta_path or DEFAULT_META_PATH
    if path.exists():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        merged.update(loaded)
    return merged


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sanitize_version(value: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "", value.strip())
    return clean or "0.1.0"


def _build_bbcode_progress(per_tab: dict[str, dict[str, object]], overall: dict[str, object]) -> str:
    lines = [
        f"[b]ความคืบหน้าโดยรวม / Overall Progress:[/b] {overall['translated']} / {overall['total']} ({overall['percent']:.1f}%)",
        "[list]",
    ]
    for tab in SHEET_TABS:
        st = per_tab[tab]
        lines.append(f"[*][b]{tab}[/b]: {st['translated']} / {st['total']} ({st['percent']:.1f}%)")
    lines.append("[/list]")
    return "\n".join(lines)


def _normalize_wrap_mode(thai_wrap: str | bool) -> str:
    if isinstance(thai_wrap, bool):
        return "hair" if thai_wrap else "none"
    if thai_wrap not in VALID_WRAP_MODES:
        raise ValueError(f"Unsupported thai_wrap mode {thai_wrap!r}; expected one of {VALID_WRAP_MODES}")
    return thai_wrap


def build_nexus_release(
    *,
    source_path: Path,
    translated_path: Path,
    meta: dict[str, object],
    version: str | None = None,
    dist_dir: Path = Path("dist"),
    release_dir: Path = Path("release"),
    fallback_en: bool = False,
    skip_validate: bool = False,
    lang: str = "en",
    thai_wrap: str | bool = "none",
    require_font_patch: bool = True,
) -> dict[str, object]:
    """Validate, pack, integrity-check, and package a Nexus-ready .zip + manifest."""
    wrap_mode = _normalize_wrap_mode(thai_wrap)

    file_meta, source_entries = load_source_records(source_path)
    translations, dupes = load_translations(translated_path)
    report = validate_translations(source_entries, translations, dupes)

    if not skip_validate and report.error_count > 0:
        sample = "; ".join(
            f"{i.tab} #{i.string_id}: {i.message}"
            for i in report.issues
            if i.severity == "ERROR"
        )[:600]
        raise ValueError(f"Validation failed with {report.error_count} error(s): {sample}")

    packed_entries: list[W3StringEntry] = []
    translated_count = 0
    fallback_count = 0
    missing_count = 0

    for entry in source_entries:
        sid = int(entry["string_id"])
        key_hash = entry.get("key_hash")
        en_text = entry["en_text"]
        th_text, _ = translations.get(sid, ("", "Todo"))
        if th_text.strip():
            final_text = th_text
            translated_count += 1
        elif fallback_en:
            final_text = en_text
            fallback_count += 1
        else:
            missing_count += 1
            final_text = en_text
        final_text = add_thai_break_hints(
            final_text,
            mode=wrap_mode,
            require_tokenizer=(wrap_mode == "hair"),
        )
        packed_entries.append(W3StringEntry(string_id=sid, key_hash=key_hash, text=final_text))

    if missing_count > 0:
        raise ValueError(
            f"{missing_count} untranslated strings remain (pass --fallback-en to keep EN for untranslated rows)"
        )

    mod_folder = str(meta["mod_folder"])
    archive_prefix = str(meta["archive_prefix"])
    rel_version = _sanitize_version(version or str(meta["version"]))
    target_ver_raw = str(meta["target_mod_version"])
    target_ver_short = _sanitize_version(target_ver_raw.split("-")[0])
    target_lang = lang or str(file_meta.get("lang", "en"))

    content_dir = dist_dir / mod_folder / "content"
    bundle_path = content_dir / "blob0.bundle"
    meta_store_path = content_dir / "metadata.store"
    if bundle_path.exists() != meta_store_path.exists():
        raise ValueError(
            "Incomplete font patch in dist content dir: blob0.bundle and metadata.store must both exist"
        )
    has_font_patch = bundle_path.exists() and meta_store_path.exists()
    if require_font_patch and not has_font_patch:
        raise ValueError(
            f"Missing font patch files in {content_dir} (blob0.bundle and metadata.store). "
            "Without them, ALL Thai text in Gwent Remake renders as squares (□□□). "
            "Build them first with tools\\gwent_font_patch\\target\\release\\gwent-font-patch.exe "
            "(or pass --allow-no-font-patch for a strings-only build)."
        )

    w3_rel_path = f"mods/{mod_folder}/content/{target_lang}.w3strings"
    w3_out_path = content_dir / f"{target_lang}.w3strings"
    encode_w3strings(packed_entries, w3_out_path, lang=target_lang)

    # Post-pack integrity check
    decoded = decode_w3strings(w3_out_path)
    if len(decoded.entries) != len(packed_entries):
        raise RuntimeError(
            f"Post-pack integrity check failed: expected {len(packed_entries)} entries, got {len(decoded.entries)}"
        )
    for exp, got in zip(packed_entries, decoded.entries):
        if (exp.string_id, exp.key_hash, exp.text) != (got.string_id, got.key_hash, got.text):
            raise RuntimeError(f"Post-pack integrity mismatch at string ID {exp.string_id}")

    release_dir.mkdir(parents=True, exist_ok=True)
    zip_stem = f"{archive_prefix}_v{rel_version}_for_GR{target_ver_short}"
    if wrap_mode == "hair":
        zip_stem += "_ThaiWrap"
    zip_path = release_dir / f"{zip_stem}.zip"

    archive_entries = [w3_rel_path]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(w3_out_path, arcname=w3_rel_path)
        if has_font_patch:
            bundle_rel = f"mods/{mod_folder}/content/blob0.bundle"
            meta_rel = f"mods/{mod_folder}/content/metadata.store"
            zf.write(bundle_path, arcname=bundle_rel, compress_type=zipfile.ZIP_STORED)
            zf.write(meta_store_path, arcname=meta_rel)
            archive_entries.extend([bundle_rel, meta_rel])

    per_tab: dict[str, dict[str, object]] = {}
    for tab in SHEET_TABS:
        st = report.stats[tab]
        pct = round(100.0 * st.translated / st.total, 1) if st.total else 0.0
        per_tab[tab] = {
            "total": st.total,
            "translated": st.translated,
            "done": st.done,
            "percent": pct,
        }

    tot_all = len(source_entries)
    tot_done = sum(report.stats[t].done for t in SHEET_TABS)
    overall = {
        "total": tot_all,
        "translated": translated_count,
        "fallback_en": fallback_count,
        "done": tot_done,
        "percent": round(100.0 * translated_count / tot_all, 1) if tot_all else 0.0,
    }

    manifest: dict[str, object] = {
        "mod_name": meta["display_name"],
        "mod_folder": mod_folder,
        "version": rel_version,
        "target_mod_name": meta["target_mod_name"],
        "target_mod_nexus_id": meta["target_mod_nexus_id"],
        "target_mod_version": target_ver_raw,
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "archive_file": str(zip_path),
        "archive_size_bytes": zip_path.stat().st_size,
        "archive_sha256": _sha256_file(zip_path),
        "archive_entries": archive_entries,
        "font_patch_included": has_font_patch,
        "thai_wrap_mode": wrap_mode,
        "w3strings_path_in_archive": w3_rel_path,
        "w3strings_size_bytes": w3_out_path.stat().st_size,
        "w3strings_sha256": _sha256_file(w3_out_path),
        "validation": {
            "error_count": report.error_count,
            "warning_count": report.warning_count,
        },
        "progress": {
            "overall": overall,
            "by_tab": per_tab,
        },
        "bbcode_progress_snippet": _build_bbcode_progress(per_tab, overall),
    }

    manifest_path = release_dir / f"{zip_stem}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["manifest_file"] = str(manifest_path)
    return manifest
