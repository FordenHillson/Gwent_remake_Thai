# Gwent Remake Thai Mod (`mod0000_GwentRemake_Thai`)

Date: 2026-12-15 (Asia/Bangkok). Workspace: `C:\Git\Gwent_remake_Thai`
Game: `C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3`

## Status: Standalone Font Patcher + Dual-Mode Thai Wrap + Unified Single-Folder Mod

- **Dynamic runtime `gfxfontlib.swf` binding (default):** `deck_builder.redswf` and `gwint_game.redswf` are rebound from embedded `PFDinTextCondPro-*` / `GWENT ExtraBold` / `Arial` to Witcher 3's global `gfxfontlib.swf` (`$NormalFont`, `$BoldFont`, `$ItalicFont` -> `fonts_en.redswf`), while keeping `Untitled1` (card power digits) embedded.
  - Gwent Remake now **automatically follows whichever font is active in `ThaiW3Setup` (`modThaiFont`) or any third-party Thai font mod at runtime**, without needing to rebuild or re-patch.
- **Standalone `tools/gwent_font_patch`:** No longer depends on `../../../ThaiW3Setup`; compiles and runs on any machine with Rust. Includes `--diagnose --game-dir <path>` to check all 3 mod files, `mods.settings` priority, active Thai font mod, and `U+200A` glyph support.
- **Safe Thai Word-Wrap (`--thai-wrap`):**
  - `--thai-wrap none` (**default / Universal**): Plain Thai UTF-8 (strips any `U+200A`/`U+200B`), guaranteed 0 missing-glyph squares on **all** Thai font mods (`ThaiW3Setup` and third-party mods).
  - `--thai-wrap hair` (**ThaiW3Setup Word-Wrap**): Inserts `U+200A` (Hair Space) + `U+00A0` before `ๆ` (matching `ThaiW3Setup`). Produces `*_ThaiWrap.zip`. Do **not** use `U+200B` (missing in Scaleform fonts) or `hair` on third-party fonts lacking `U+200A`.
- **Single mod folder (`mod0000_GwentRemake_Thai`):** Translation (`en.w3strings`) + patched panels (`blob0.bundle` + `metadata.store`) must ALL ship together in `content/`. `w3strings.cmd release` now refuses to build without `blob0.bundle` + `metadata.store` unless `--allow-no-font-patch` is passed.

## Build & Verify

```powershell
cd tools\gwent_font_patch
cargo build --release --bin gwent-font-patch --bin verify_patch

# Build blob0.bundle + metadata.store (auto-locates modgwent-remake from --game-dir or ./mods):
.\target\release\gwent-font-patch.exe `
  --out-dir "..\..\dist\mod0000_GwentRemake_Thai\content" `
  --game-dir "C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3"

.\target\release\verify_patch.exe "..\..\dist\mod0000_GwentRemake_Thai\content\blob0.bundle"
.\target\release\gwent-font-patch.exe --diagnose --game-dir "C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3"
```

```powershell
# From repo root:
python -m unittest discover -s tests -v
.\w3strings.cmd validate --source extracted\all_strings.json --translated translations\
.\w3strings.cmd release --fallback-en
```
