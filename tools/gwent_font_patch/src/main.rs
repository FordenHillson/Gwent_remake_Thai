//! Build a Thai font patch mod for Gwent Remake.
//!
//! By default, this tool rebinds `deck_builder.redswf` and `gwint_game.redswf`
//! from their embedded `PFDinTextCondPro-*` / `GWENT ExtraBold` / `Arial` fonts
//! to Witcher 3's runtime `gfxfontlib.swf` (`$NormalFont`, `$BoldFont`,
//! `$ItalicFont` -> `fonts_en.redswf`), while keeping `Untitled1` (card power
//! digits) embedded. That way Gwent Remake automatically follows whichever
//! Thai font is active in `ThaiW3Setup` or any third-party font mod.
//!
//! Optional `--embed` (or `--donor-bundle` / `--font` / `--donor-face`) switches
//! to static embedded glyph merging instead.
//!
//! Usage:
//!   gwent-font-patch --source-bundle <modgwent-remake/content/blob0.bundle> \
//!     --out-dir <dist/mod0000_GwentRemake_Thai/content> \
//!     [--game-dir <The Witcher 3>] [--embed] [--donor-bundle <blob0.bundle>] \
//!     [--font <name>] [--donor-face <substr>]
//!
//! Writes `blob0.bundle` and `metadata.store` into the same `content/` folder
//! as `en.w3strings` so the entire Thai translation + font patch ships as one mod.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use thaiw3_core::assets::{font_files, glyph_aliases, write_mod_content, FONT_PATH};
use thaiw3_core::bundle::{iter_bundle, BundleFile};
use thaiw3_core::mods_settings;
use thaiw3_core::swf_font::{alias_glyphs, merge_glyphs};

mod patch_panel;

const TARGET_PANELS: &[&str] = &[
    "engine\\swf\\deck_builder.redswf",
    "engine\\swf\\gwint_game.redswf",
    "gameplay\\gui_new\\swf\\common\\panel_common.redswf",
];

const PATCH_NAME: &str = "mod0000_GwentRemake_Thai";
const PATCH_PRIORITY: i32 = 0;

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::FAILURE
        }
    }
}

fn arg_value(args: &[String], flag: &str) -> Option<String> {
    args.windows(2)
        .find(|w| w[0] == flag)
        .map(|w| w[1].clone())
}

fn detect_installed_thai_font(game_dir: &Path) -> Option<(String, PathBuf, Vec<u8>)> {
    let mods_dir = game_dir.join("mods");
    let entries = std::fs::read_dir(&mods_dir).ok()?;
    let settings = mods_settings::read(Some(game_dir));

    let mut candidates: Vec<(i32, String, PathBuf)> = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        if !path.is_dir() {
            continue;
        }
        let Some(name) = path.file_name().and_then(|s| s.to_str()).map(str::to_string) else {
            continue;
        };
        if name.starts_with('.') || name.starts_with('_') {
            continue;
        }
        if name.eq_ignore_ascii_case(PATCH_NAME)
            || name.eq_ignore_ascii_case("mod0000_ThaiPatch_GwentRemake")
            || name.eq_ignore_ascii_case("modgwent-remake")
        {
            continue;
        }
        if mods_settings::disabled(&name, &settings) {
            continue;
        }
        let bundle_path = path.join("content").join("blob0.bundle");
        if !bundle_path.is_file() {
            continue;
        }
        let prio = settings
            .get(&name.to_ascii_lowercase())
            .and_then(|s| s.priority)
            .unwrap_or(i32::MAX);
        candidates.push((prio, name, bundle_path));
    }
    candidates.sort_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.to_ascii_lowercase().cmp(&b.1.to_ascii_lowercase())));

    for (_prio, name, bundle_path) in candidates {
        let Ok(found) = iter_bundle(&bundle_path, |n, _| n == FONT_PATH) else {
            continue;
        };
        if let Some(f) = found.into_iter().next() {
            if patch_panel::has_thai_fonts(&f.data) {
                return Some((name, bundle_path, f.data));
            }
        }
    }
    None
}

fn load_donor_font(
    donor_bundle: Option<&str>,
    font: Option<&str>,
    game_dir: Option<&str>,
) -> Result<Vec<u8>, Box<dyn std::error::Error>> {
    if let Some(bundle_str) = donor_bundle {
        let path = PathBuf::from(bundle_str);
        if !path.is_file() {
            return Err(format!("donor bundle not found: {}", path.display()).into());
        }
        let found = iter_bundle(&path, |n, _| n == FONT_PATH)?;
        let file = found
            .into_iter()
            .next()
            .ok_or_else(|| format!("donor bundle has no {FONT_PATH}: {}", path.display()))?;
        if !patch_panel::has_thai_fonts(&file.data) {
            return Err(format!("donor fonts_en.redswf has no Thai glyphs: {}", path.display()).into());
        }
        println!("using donor font from {}", path.display());
        return Ok(file.data);
    }

    if let Some(font_name) = font {
        let donor = font_files(font_name)?;
        let data = donor
            .into_iter()
            .find(|f| f.path == FONT_PATH)
            .ok_or("Thai donor bundle has no fonts_en.redswf")?
            .data;
        println!("using built-in donor font {font_name}");
        return Ok(data);
    }

    if let Some(game) = game_dir {
        if let Some((mod_name, bundle_path, data)) = detect_installed_thai_font(Path::new(game)) {
            println!("auto-detected Thai donor font from {mod_name} ({})", bundle_path.display());
            return Ok(data);
        }
        println!("note: no active Thai font mod found in {game}\\mods; falling back to built-in CSPraKas");
    } else {
        println!("note: no --donor-bundle, --font, or --game-dir specified; falling back to built-in CSPraKas");
    }

    let donor = font_files("CSPraKas")?;
    Ok(donor
        .into_iter()
        .find(|f| f.path == FONT_PATH)
        .ok_or("Thai donor bundle has no fonts_en.redswf")?
        .data)
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let source = arg_value(&args, "--source-bundle")
        .ok_or("--source-bundle <path> is required")?;
    let out_dir = arg_value(&args, "--out-dir").ok_or("--out-dir <path> is required")?;
    let font = arg_value(&args, "--font");
    let donor_bundle = arg_value(&args, "--donor-bundle");
    let donor_face = arg_value(&args, "--donor-face");
    let embed_mode = args.iter().any(|a| a == "--embed")
        || font.is_some()
        || donor_bundle.is_some()
        || donor_face.is_some();
    let game_dir = arg_value(&args, "--game-dir");

    let source_path = PathBuf::from(&source);
    if !source_path.is_file() {
        return Err(format!("source bundle not found: {}", source_path.display()).into());
    }

    // 1) Collect the target mod's own panels + its fonts_en.redswf (if any).
    let wanted: Vec<String> = TARGET_PANELS
        .iter()
        .map(|s| s.to_string())
        .chain(std::iter::once(FONT_PATH.to_string()))
        .collect();
    let found = iter_bundle(&source_path, |n, _| wanted.iter().any(|w| w == n))?;
    let by_path: HashMap<String, Vec<u8>> = found
        .iter()
        .map(|f| (f.path.clone(), f.data.clone()))
        .collect();

    let mut warnings: Vec<String> = Vec::new();
    let mut files: Vec<BundleFile> = Vec::new();

    // 2) Only ship fonts_en.redswf if the target mod ships one itself; otherwise
    //    leave fonts_en.redswf to the user's installed font mod.
    if let Some(orig) = by_path.get(FONT_PATH) {
        let donor_font = load_donor_font(
            donor_bundle.as_deref(),
            font.as_deref(),
            game_dir.as_deref(),
        )?;
        let merged = merge_glyphs(orig, &donor_font)?;
        let aliased = alias_glyphs(&merged, &glyph_aliases())?;
        println!("merged Thai glyphs into target fonts_en.redswf ({} bytes)", aliased.len());
        files.push(BundleFile {
            path: FONT_PATH.to_string(),
            data: aliased,
        });
    } else {
        println!("target mod has no fonts_en.redswf; skipping fonts_en so installed Thai font mods are not overridden");
    }

    let donor_swf_body = if embed_mode {
        let donor_font = load_donor_font(
            donor_bundle.as_deref(),
            font.as_deref(),
            game_dir.as_deref(),
        )?;
        Some(patch_panel::donor_body(&donor_font)?)
    } else {
        println!("mode: dynamic runtime gfxfontlib.swf ($NormalFont / $BoldFont / $ItalicFont)");
        None
    };

    for panel in TARGET_PANELS {
        let Some(data) = by_path.get(*panel) else {
            warnings.push(format!("panel not found in target bundle: {panel}"));
            continue;
        };
        let patched = if let Some(ref body) = donor_swf_body {
            match patch_panel::merge_thai_into_panel(data, body, donor_face.as_deref()) {
                Ok(Some(v)) => {
                    println!("merged Thai into embedded fonts of {panel} ({} -> {} bytes)", data.len(), v.len());
                    v
                }
                Ok(None) => {
                    println!("{panel}: no embedded fonts to merge (uses external fonts_en)");
                    data.clone()
                }
                Err(e) => {
                    warnings.push(format!("{panel}: embedded-merge skipped ({e})"));
                    data.clone()
                }
            }
        } else {
            match patch_panel::rebind_panel_to_fontlib(data) {
                Ok(Some(v)) => {
                    println!("rebound {panel} to gfxfontlib.swf ({} -> {} bytes)", data.len(), v.len());
                    v
                }
                Ok(None) => {
                    println!("{panel}: already uses external fonts_en");
                    data.clone()
                }
                Err(e) => {
                    warnings.push(format!("{panel}: fontlib rebind skipped ({e})"));
                    data.clone()
                }
            }
        };
        if patched != *data {
            files.push(BundleFile {
                path: panel.to_string(),
                data: patched,
            });
        } else {
            warnings.push(format!("{panel}: no embedded fonts / no change"));
        }
    }

    if files.len() < 2 {
        return Err(format!(
            "only {} file(s) patched; refusing to write an incomplete patch",
            files.len()
        )
        .into());
    }

    // 4) Write blob0.bundle + metadata.store for the patch mod.
    let content_dir = PathBuf::from(&out_dir);
    write_mod_content(&content_dir, &files)?;
    println!(
        "wrote {} file(s) -> {}",
        files.len(),
        content_dir.join("blob0.bundle").display()
    );

    // 5) mods.settings: patch must load before modThaiFont and modgwent-remake
    //    (lower priority number wins). Only touch an existing file's sections
    //    for our mods; never rewrite the whole file (Mod Manager owns it).
    if let Some(game) = game_dir {
        patch_mods_settings(Path::new(&game))?;
    } else {
        println!(
            "note: pass --game-dir to also write {PATCH_NAME} Priority={PATCH_PRIORITY} into mods.settings"
        );
    }

    for w in &warnings {
        println!("warning: {w}");
    }
    Ok(())
}

fn patch_mods_settings(game_dir: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let settings = mods_settings::read(Some(game_dir));
    let others = ["modgwent-remake"];
    let ahead = mods_settings::loses_to(PATCH_NAME, &others.map(|s| s.to_string()), &settings);
    if ahead.is_empty() {
        println!("mods.settings: {PATCH_NAME} already loads first (or no competing entries)");
        return Ok(());
    }

    let paths = mods_settings::settings_paths(Some(game_dir));
    let Some(path) = paths.iter().find(|p| p.is_file()) else {
        // No mods.settings yet: create one with just our entry. Mods without an
        // entry load after numbered ones, so Priority=0 alone is enough.
        let path = &paths[0];
        if let Some(parent) = path.parent() {
            std::fs::create_dir_all(parent)?;
        }
        let text = format!("[{PATCH_NAME}]\nEnabled=1\nPriority={PATCH_PRIORITY}\n");
        std::fs::write(path, text)?;
        println!("created {} with Priority={PATCH_PRIORITY}", path.display());
        return Ok(());
    };

    eprintln!(
        "warning: in {}, {} load before {PATCH_NAME}. Set {PATCH_NAME} Priority=0 in your Mod Manager.",
        path.display(),
        ahead.join(", ")
    );
    Ok(())
}
