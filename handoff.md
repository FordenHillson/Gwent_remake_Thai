# Gwent Remake Thai Mod (`mod0000_GwentRemake_Thai`)

Date: 2026-12-15 (Asia/Bangkok). Workspace: `C:\Git\Gwent_remake_Thai`
Game: `C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3`

## Status: Unified Single-Folder Mod + Dynamic Runtime Font Binding

- **Dynamic runtime `gfxfontlib.swf` binding (default):** `deck_builder.redswf` and `gwint_game.redswf` are rebound from embedded `PFDinTextCondPro-*` / `GWENT ExtraBold` / `Arial` to Witcher 3's global `gfxfontlib.swf` (`$NormalFont`, `$BoldFont`, `$ItalicFont` -> `fonts_en.redswf`), while keeping `Untitled1` (card power digits) embedded.
  - Gwent Remake now **automatically follows whichever font is active in `ThaiW3Setup` (e.g., `Prompt`, `Sarabun`, `CSPraKas`, `SuperMarket`) or any third-party Thai font mod at runtime**, without needing to rebuild or re-patch.
- **Single mod folder (`mod0000_GwentRemake_Thai`):** Translation (`en.w3strings`) + patched panels (`blob0.bundle` + `metadata.store`) ship together in `content/`. No `fonts_en.redswf` is shipped.
- **`ThaiW3Setup` compatibility:** `C:\Git\ThaiW3Setup\crates\thaiw3-core\src\installer.rs` (`strings_override_base_game_thai`) ignores addon mod translations whose IDs do not target the base game (`>= 2,000,000`).

## Build & Verify

```powershell
cd tools/gwent_font_patch
cargo build --release --bin gwent-font-patch --bin verify_patch

# Default runtime gfxfontlib.swf mode:
.\target\release\gwent-font-patch.exe `
  --source-bundle "c:\Git\Gwent_remake_Thai\mods\modgwent-remake\content\blob0.bundle" `
  --out-dir "c:\Git\Gwent_remake_Thai\dist\mod0000_GwentRemake_Thai\content" `
  --game-dir "C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3"

.\target\release\verify_patch.exe "c:\Git\Gwent_remake_Thai\dist\mod0000_GwentRemake_Thai\content\blob0.bundle"
```

## Installed Artifacts (`mods/mod0000_GwentRemake_Thai/content/`)

- `en.w3strings`: 892,074 bytes (MD5 `53254642BB16BD8A4653831A02D18F87`)
- `blob0.bundle`: 34,252,297 bytes (MD5 `4631168A6165EF856DB3CB15F12B388D`)
- `metadata.store`: 445 bytes (MD5 `8BD06DE088201435BD3178CE35061B22`)
