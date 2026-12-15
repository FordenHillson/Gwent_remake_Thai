//! Build a Thai font patch mod for Gwent Remake.
//!
//! By default, this tool rebinds `deck_builder.redswf` and `gwint_game.redswf`
//! from their embedded `PFDinTextCondPro-*` / `GWENT ExtraBold` / `Arial` fonts
//! to Witcher 3's runtime `gfxfontlib.swf` (`$NormalFont`, `$BoldFont`,
//! `$ItalicFont` -> `fonts_en.redswf`), while keeping `Untitled1` (card power
//! digits) embedded. That way Gwent Remake automatically follows whichever
//! Thai font is active in `ThaiW3Setup` or any third-party font mod.
//!
//! Optional `--embed` (with `--donor-bundle <blob0.bundle>` or `--game-dir`)
//! switches to static embedded glyph merging instead.
//!
//! Usage:
//!   gwent-font-patch [--source-bundle <modgwent-remake/content/blob0.bundle>] \
//!     --out-dir <dist/mod0000_GwentRemake_Thai/content> \
//!     [--game-dir <The Witcher 3>] [--embed] [--donor-bundle <blob0.bundle>] \
//!     [--donor-face <substr>]
//!
//!   gwent-font-patch --diagnose --game-dir <The Witcher 3>

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use gwent_font_patch::bundle::{iter_bundle, BundleFile};
use gwent_font_patch::metastore::write_mod_content;
use gwent_font_patch::mods_settings;
use gwent_font_patch::patch_panel;

const FONT_PATH: &str = "gameplay\\gui_new\\swf\\witcher3\\fonts_en.redswf";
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

fn sorted_active_mod_bundles(game_dir: &Path) -> Vec<(String, PathBuf)> {
    let mods_dir = game_dir.join("mods");
    let Ok(entries) = std::fs::read_dir(&mods_dir) else {
        return Vec::new();
    };
    let settings = mods_settings::read(Some(game_dir));

    let mut candidates: Vec<(bool, i32, String, PathBuf)> = Vec::new();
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
        if mods_settings::disabled(&name, &settings) {
            continue;
        }
        let bundle_path = path.join("content").join("blob0.bundle");
        if !bundle_path.is_file() {
            continue;
        }
        let prio = settings
            .get(&name.to_ascii_lowercase())
            .and_then(|s| s.priority);
        candidates.push((prio.is_none(), prio.unwrap_or(0), name, bundle_path));
    }
    candidates.sort_by(|a, b| {
        a.0.cmp(&b.0)
            .then_with(|| a.1.cmp(&b.1))
            .then_with(|| a.2.to_ascii_lowercase().cmp(&b.2.to_ascii_lowercase()))
    });
    candidates
        .into_iter()
        .map(|(_, _, name, path)| (name, path))
        .collect()
}

fn detect_installed_thai_font(game_dir: &Path) -> Option<(String, PathBuf, Vec<u8>)> {
    for (name, bundle_path) in sorted_active_mod_bundles(game_dir) {
        if name.eq_ignore_ascii_case(PATCH_NAME)
            || name.eq_ignore_ascii_case("mod0000_ThaiPatch_GwentRemake")
            || name.eq_ignore_ascii_case("modgwent-remake")
        {
            continue;
        }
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
            return Err(
                format!("donor fonts_en.redswf has no Thai glyphs: {}", path.display()).into(),
            );
        }
        println!("using donor font from {}", path.display());
        return Ok(file.data);
    }

    if let Some(game) = game_dir {
        if let Some((mod_name, bundle_path, data)) = detect_installed_thai_font(Path::new(game)) {
            println!(
                "auto-detected Thai donor font from {mod_name} ({})",
                bundle_path.display()
            );
            return Ok(data);
        }
        return Err(format!(
            "no active Thai font mod found in {game}\\mods (pass --donor-bundle <path> to specify one)"
        )
        .into());
    }

    Err("embed mode requires --donor-bundle <path> or --game-dir <The Witcher 3>".into())
}

fn resolve_source_bundle(explicit: Option<String>, game_dir: Option<&str>) -> Result<PathBuf, String> {
    if let Some(s) = explicit {
        let p = PathBuf::from(s);
        if p.is_file() {
            return Ok(p);
        }
        return Err(format!("source bundle not found: {}", p.display()));
    }
    let mut candidates = Vec::new();
    if let Some(g) = game_dir {
        candidates.push(
            PathBuf::from(g)
                .join("mods")
                .join("modgwent-remake")
                .join("content")
                .join("blob0.bundle"),
        );
    }
    candidates.push(PathBuf::from("mods/modgwent-remake/content/blob0.bundle"));
    for c in &candidates {
        if c.is_file() {
            return Ok(c.clone());
        }
    }
    Err(
        "--source-bundle <path> is required (could not auto-locate modgwent-remake/content/blob0.bundle)"
            .into(),
    )
}

fn run_diagnostics(game_dir: &Path) {
    println!("\n=== Gwent Remake Thai Diagnostics ({}) ===", game_dir.display());
    let mods_dir = game_dir.join("mods");
    let installed_content = mods_dir.join(PATCH_NAME).join("content");

    // 1. Check installed mod0000_GwentRemake_Thai files
    let required = ["en.w3strings", "blob0.bundle", "metadata.store"];
    let mut missing = Vec::new();
    for f in required {
        let p = installed_content.join(f);
        if p.is_file() {
            let sz = std::fs::metadata(&p).map(|m| m.len()).unwrap_or(0);
            println!("  [OK] {PATCH_NAME}\\content\\{f} ({sz} bytes)");
        } else {
            missing.push(f);
            println!("  [MISSING] {PATCH_NAME}\\content\\{f}");
        }
    }
    if missing.iter().any(|&f| f == "blob0.bundle" || f == "metadata.store") {
        println!(
            "  [ERROR] Missing blob0.bundle or metadata.store in {PATCH_NAME}\\content\\!\n          \
             Without them, Gwent Remake uses its embedded non-Thai font and renders ALL Thai text as squares (□□□)."
        );
    }

    // 2. Check mods.settings priority
    let settings = mods_settings::read(Some(game_dir));
    if mods_settings::disabled(PATCH_NAME, &settings) {
        println!("  [ERROR] {PATCH_NAME} is disabled in mods.settings!");
    } else {
        let ahead = mods_settings::loses_to(PATCH_NAME, &["modgwent-remake".to_string()], &settings);
        if ahead.is_empty() {
            println!("  [OK] mods.settings priority: {PATCH_NAME} loads before modgwent-remake");
        } else {
            println!(
                "  [ERROR] mods.settings priority conflict: {} loads before {PATCH_NAME}!\n          \
                 Set [{PATCH_NAME}] Priority=0 (or lower than modgwent-remake) in Documents\\The Witcher 3\\mods.settings.",
                ahead.join(", ")
            );
        }
    }

    // 3. Check active fonts_en.redswf in load order
    let mut winning_font: Option<(String, patch_panel::FontInspection)> = None;
    for (name, bundle_path) in sorted_active_mod_bundles(game_dir) {
        let Ok(found) = iter_bundle(&bundle_path, |n, _| n == FONT_PATH) else {
            continue;
        };
        if let Some(f) = found.into_iter().next() {
            if let Some(info) = patch_panel::inspect_fonts_en(&f.data) {
                winning_font = Some((name, info));
                break;
            }
        }
    }

    match winning_font {
        Some((mod_name, info)) => {
            if info.has_thai {
                println!(
                    "  [OK] Active Thai font mod: {mod_name} (faces: {})",
                    info.face_names.join(", ")
                );
                if info.has_hair_space {
                    println!(
                        "  [OK] Font supports U+200A (Hair Space): YES -> safe to use `--thai-wrap hair` (or default `none`)."
                    );
                } else {
                    println!(
                        "  [INFO] Font supports U+200A (Hair Space): NO -> use Universal `--thai-wrap none` (default) to avoid □ between words."
                    );
                }
                if info.has_zwsp {
                    println!("  [INFO] Font has U+200B glyph.");
                }
            } else {
                println!(
                    "  [ERROR] Active fonts_en.redswf from {mod_name} has NO Thai glyphs! Install a Thai font mod (e.g. ThaiW3Setup)."
                );
            }
        }
        None => {
            println!(
                "  [ERROR] No active mod provides {FONT_PATH} with Thai glyphs!\n          \
                 Install ThaiW3Setup (modThaiFont) or a Witcher 3 Thai font mod, otherwise Thai text renders as squares (□□□)."
            );
        }
    }
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let diagnose_only = args.iter().any(|a| a == "--diagnose");
    let game_dir = arg_value(&args, "--game-dir");

    if diagnose_only {
        let game = game_dir
            .as_deref()
            .ok_or("--diagnose requires --game-dir <The Witcher 3>")?;
        run_diagnostics(Path::new(game));
        return Ok(());
    }

    let source_path = resolve_source_bundle(arg_value(&args, "--source-bundle"), game_dir.as_deref())?;
    let out_dir = arg_value(&args, "--out-dir").ok_or("--out-dir <path> is required")?;
    let donor_bundle = arg_value(&args, "--donor-bundle");
    let donor_face = arg_value(&args, "--donor-face");
    let embed_mode = args.iter().any(|a| a == "--embed")
        || donor_bundle.is_some()
        || donor_face.is_some();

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

    if by_path.contains_key(FONT_PATH) {
        warnings.push(format!(
            "source bundle unexpectedly ships {FONT_PATH}; skipping so user Thai font mods are not overridden"
        ));
    } else {
        println!("target mod has no fonts_en.redswf; skipping fonts_en so installed Thai font mods are not overridden");
    }

    let donor_swf_body = if embed_mode {
        let donor_font = load_donor_font(donor_bundle.as_deref(), game_dir.as_deref())?;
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
                    println!(
                        "merged Thai into embedded fonts of {panel} ({} -> {} bytes)",
                        data.len(),
                        v.len()
                    );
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
                    println!(
                        "rebound {panel} to gfxfontlib.swf ({} -> {} bytes)",
                        data.len(),
                        v.len()
                    );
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

    // 5) Check mods.settings + run diagnostics when --game-dir is provided.
    if let Some(game) = game_dir {
        patch_mods_settings(Path::new(&game))?;
        run_diagnostics(Path::new(&game));
    } else {
        println!(
            "note: pass --game-dir to check {PATCH_NAME} priority and active Thai font mod"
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
