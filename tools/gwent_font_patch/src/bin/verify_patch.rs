use std::collections::HashMap;
use std::path::PathBuf;
use std::process::ExitCode;

use flate2::{Decompress, FlushDecompress, Status};
use gwent_font_patch::bundle::read_bundle;

const HEADER_SIZE: usize = 160;
const HEADER_CRC_SEED: u32 = 0xDEAD_BEEF;
const TABLE_ELEM_SIZES: [usize; 10] = [1, 8, 8, 16, 24, 24, 16, 1, 1, 1];
const EXPECTED_PANELS: &[&str] = &[
    "engine\\swf\\deck_builder.redswf",
    "engine\\swf\\gwint_game.redswf",
];

fn u16le(d: &[u8], o: usize) -> u16 {
    u16::from_le_bytes([d[o], d[o + 1]])
}

fn u32le(d: &[u8], o: usize) -> u32 {
    u32::from_le_bytes([d[o], d[o + 1], d[o + 2], d[o + 3]])
}

fn strip_ctrl(s: &str) -> &str {
    s.trim_start_matches(|c: char| (c as u32) < 0x20 || (0x80..=0x9F).contains(&(c as u32)))
}

fn rect_len(d: &[u8], p: usize) -> usize {
    (5 + 4 * (d[p] >> 3) as usize).div_ceil(8)
}

fn decompress_stream(raw: &[u8]) -> Result<(Vec<u8>, usize), String> {
    let mut dec = Decompress::new(true);
    let mut out = Vec::new();
    let mut buf = [0u8; 64 * 1024];
    loop {
        let in_before = dec.total_in() as usize;
        let out_before = dec.total_out() as usize;
        let st = dec
            .decompress(&raw[in_before..], &mut buf, FlushDecompress::None)
            .map_err(|e| format!("zlib: {e}"))?;
        let produced = dec.total_out() as usize - out_before;
        out.extend_from_slice(&buf[..produced]);
        if st == Status::StreamEnd {
            break;
        }
        if dec.total_in() as usize >= raw.len() && produced == 0 {
            return Err("truncated SWF zlib stream".into());
        }
    }
    Ok((out, dec.total_in() as usize))
}

fn read_u30(d: &[u8], q: &mut usize) -> Result<usize, String> {
    let mut res = 0usize;
    let mut shift = 0u32;
    for _ in 0..5 {
        let b = *d.get(*q).ok_or("EOF in ABC u30")?;
        *q += 1;
        res |= ((b & 0x7F) as usize) << shift;
        if (b & 0x80) == 0 {
            return Ok(res);
        }
        shift += 7;
    }
    Err("malformed ABC u30".into())
}

fn skip_varint(d: &[u8], q: &mut usize) -> Result<(), String> {
    for _ in 0..5 {
        let b = *d.get(*q).ok_or("EOF in ABC varint")?;
        *q += 1;
        if (b & 0x80) == 0 {
            return Ok(());
        }
    }
    Err("malformed ABC varint".into())
}

fn verify_panel(path: &str, d: &[u8]) -> Result<(), String> {
    if d.len() < HEADER_SIZE || &d[..4] != b"CR2W" {
        return Err(format!("{path}: not a CR2W file"));
    }
    let fsz = u32le(d, 24) as usize;
    let bsz = u32le(d, 28) as usize;
    if fsz != d.len() || bsz != d.len() {
        return Err(format!(
            "{path}: size mismatch fileSize@24={fsz} bufferSize@28={bsz} actual={}",
            d.len()
        ));
    }

    let stored_hcrc = u32le(d, 32);
    let mut hdr = d[..HEADER_SIZE].to_vec();
    hdr[32..36].copy_from_slice(&HEADER_CRC_SEED.to_le_bytes());
    let calc_hcrc = crc32fast::hash(&hdr);
    if stored_hcrc != calc_hcrc {
        return Err(format!(
            "{path}: header CRC mismatch {stored_hcrc:#010x} != {calc_hcrc:#010x}"
        ));
    }

    for (i, &elem_sz) in TABLE_ELEM_SIZES.iter().enumerate() {
        let off = u32le(d, 40 + i * 12) as usize;
        let cnt = u32le(d, 40 + i * 12 + 4) as usize;
        let crc = u32le(d, 40 + i * 12 + 8);
        if cnt > 0 {
            let end = off
                .checked_add(cnt * elem_sz)
                .filter(|&e| e <= d.len())
                .ok_or_else(|| format!("{path}: table{i} out of bounds"))?;
            let calc = crc32fast::hash(&d[off..end]);
            if crc != calc {
                return Err(format!(
                    "{path}: table{i} CRC mismatch {crc:#010x} != {calc:#010x}"
                ));
            }
        }
    }

    let soff = u32le(d, 40) as usize;
    let slen = u32le(d, 44) as usize;
    let strings = &d[soff..soff + slen];
    let noff = u32le(d, 52) as usize;
    let ncnt = u32le(d, 56) as usize;
    let mut names = Vec::with_capacity(ncnt);
    for i in 0..ncnt {
        let o = u32le(d, noff + i * 8) as usize;
        let end = strings[o..].iter().position(|&b| b == 0).unwrap_or(0) + o;
        names.push(strings[o..end].iter().map(|&b| b as char).collect::<String>());
    }

    let eoff = u32le(d, 40 + 4 * 12) as usize;
    let ecnt = u32le(d, 40 + 4 * 12 + 4) as usize;
    let mut prev_end: Option<usize> = None;
    let mut exp0: Option<(usize, usize)> = None;
    for ei in 0..ecnt {
        let base = eoff + ei * 24;
        let sz = u32le(d, base + 8) as usize;
        let off = u32le(d, base + 12) as usize;
        let crc = u32le(d, base + 20);
        if off + sz > d.len() {
            return Err(format!("{path}: export{ei} out of bounds"));
        }
        let calc = crc32fast::hash(&d[off..off + sz]);
        if crc != calc {
            return Err(format!(
                "{path}: export{ei} CRC mismatch {crc:#010x} != {calc:#010x}"
            ));
        }
        if let Some(pe) = prev_end {
            if off != pe {
                return Err(format!("{path}: export{ei} gap/overlap {pe} != {off}"));
            }
        }
        prev_end = Some(off + sz);
        if ei == 0 {
            exp0 = Some((off, sz));
        }
    }
    if prev_end != Some(d.len()) {
        return Err(format!("{path}: exports end at {prev_end:?} != {}", d.len()));
    }
    let (exp0_off, exp0_sz) = exp0.ok_or_else(|| format!("{path}: no exports"))?;

    let (at, body, consumed) = {
        let mut found = None;
        let mut from = exp0_off;
        while from < exp0_off + exp0_sz {
            let Some(rel) = d[from..exp0_off + exp0_sz].windows(3).position(|w| w == b"CFX" || w == b"CWS") else {
                break;
            };
            let cand = from + rel;
            if cand + 8 <= exp0_off + exp0_sz {
                if let Ok((b, c)) = decompress_stream(&d[cand + 8..]) {
                    if !b.is_empty() {
                        found = Some((cand, b, c));
                        break;
                    }
                }
            }
            from = cand + 1;
        }
        found.ok_or_else(|| format!("{path}: no valid SWF stream in export0"))?
    };

    if at < 4 || u32le(d, at - 4) != (8 + consumed) as u32 {
        return Err(format!(
            "{path}: SWF DataBuffer size@at-4={} != 8+consumed={}",
            if at >= 4 { u32le(d, at - 4) } else { 0 },
            8 + consumed
        ));
    }
    if at + 8 + consumed != exp0_off + exp0_sz - 4
        || d[at + 8 + consumed..exp0_off + exp0_sz] != [0, 0, 0, 0]
    {
        return Err(format!("{path}: unexpected export0 tail after SWF stream"));
    }
    let claimed = u32le(d, at + 4) as usize;
    if claimed != body.len() + 8 {
        return Err(format!(
            "{path}: SWF FileLength {claimed} != body.len()+8 {}",
            body.len() + 8
        ));
    }

    let nbits = (body[0] >> 3) as usize;
    let mut p = (5 + 4 * nbits).div_ceil(8) + 4;
    let mut font_counts: HashMap<String, u32> = HashMap::new();
    let mut font_thai: HashMap<String, usize> = HashMap::new();
    let mut untitled_fid: Option<u16> = None;
    let mut import_fontlib_idx: Option<usize> = None;
    let mut first_edit_idx: Option<usize> = None;
    let mut edit_tags: Vec<Vec<u8>> = Vec::new();
    let mut abc_tags: Vec<Vec<u8>> = Vec::new();
    let mut tag_idx = 0usize;

    while p + 2 <= body.len() {
        let cl = u16le(&body, p);
        p += 2;
        let code = cl >> 6;
        let mut ln = (cl & 0x3F) as usize;
        if ln == 0x3F {
            ln = u32le(&body, p) as usize;
            p += 4;
        }
        if p + ln > body.len() {
            return Err(format!("{path}: truncated SWF tag {code}"));
        }
        let td = &body[p..p + ln];
        match code {
            71 => {
                if td == b"gfxfontlib.swf\x00\x01\x00\x00\x00" {
                    import_fontlib_idx = Some(tag_idx);
                }
            }
            75 => {
                let fid = u16le(td, 0);
                let flags = td[2];
                let nl = td[4] as usize;
                let name_end = 5 + td[5..5 + nl].iter().position(|&b| b == 0).unwrap_or(nl);
                let raw_name: String = td[5..name_end].iter().map(|&b| b as char).collect();
                let clean_name = strip_ctrl(&raw_name).to_string();
                if clean_name.eq_ignore_ascii_case("Untitled1") {
                    untitled_fid = Some(fid);
                }
                let ng = u16le(td, 5 + nl) as usize;
                let tbl = 5 + nl + 2;
                let wide = (flags & 8) != 0;
                let esz = if wide { 4 } else { 2 };
                let last_off = if wide {
                    u32le(td, tbl + ng * esz) as usize
                } else {
                    u16le(td, tbl + ng * esz) as usize
                };
                let mut q = tbl + last_off;
                let mut thai = 0usize;
                for _ in 0..ng {
                    let c = u16le(td, q);
                    if (0x0E01..=0x0E5B).contains(&c) {
                        thai += 1;
                    }
                    q += 2;
                }
                if (flags & 0x80) != 0 {
                    q += 6 + 2 * ng;
                    for _ in 0..ng {
                        q += rect_len(td, q);
                    }
                }
                if q < td.len() {
                    let kerncnt = u16le(td, q) as usize;
                    if q + 2 + kerncnt * 6 != td.len() {
                        return Err(format!("{path}: Font3 {clean_name:?} kerning leftover"));
                    }
                }
                font_counts.insert(clean_name.clone(), ng as u32);
                font_thai.insert(clean_name, thai);
            }
            37 => {
                if first_edit_idx.is_none() {
                    first_edit_idx = Some(tag_idx);
                }
                edit_tags.push(td.to_vec());
            }
            82 => abc_tags.push(td.to_vec()),
            _ => {}
        }
        p += ln;
        tag_idx += 1;
        if code == 0 {
            break;
        }
    }
    if p != body.len() {
        return Err(format!("{path}: {} trailing bytes after End tag", body.len() - p));
    }

    // Match CR2W SSwfFontDesc.numGlyphs
    let mut q = exp0_off + 1;
    let mut cr2w_fonts: HashMap<String, u32> = HashMap::new();
    loop {
        let nm = u16le(d, q) as usize;
        if nm == 0 {
            break;
        }
        let ln = u32le(d, q + 4) as usize;
        if names.get(nm).map(String::as_str) == Some("fonts") {
            let mut fq = q + 8;
            let fcnt = u32le(d, fq) as usize;
            fq += 4;
            for _ in 0..fcnt {
                fq += 1;
                let mut fn_val = String::new();
                let mut ng_val = 0u32;
                loop {
                    let snm = u16le(d, fq) as usize;
                    fq += 2;
                    if snm == 0 {
                        break;
                    }
                    fq += 2;
                    let sln = u32le(d, fq) as usize - 4;
                    fq += 4;
                    match names.get(snm).map(String::as_str) {
                        Some("fontName") => {
                            let s: String = d[fq..fq + sln].iter().map(|&b| b as char).collect();
                            fn_val = strip_ctrl(&s).to_string();
                        }
                        Some("numGlyphs") => ng_val = u32le(d, fq),
                        _ => {}
                    }
                    fq += sln;
                }
                cr2w_fonts.insert(fn_val, ng_val);
            }
            break;
        }
        q += 4 + ln;
    }
    if cr2w_fonts != font_counts {
        return Err(format!(
            "{path}: CR2W numGlyphs {cr2w_fonts:?} != SWF Font3 {font_counts:?}"
        ));
    }

    if let Some(imp_idx) = import_fontlib_idx {
        // Runtime gfxfontlib.swf mode
        if let Some(ed_idx) = first_edit_idx {
            if imp_idx >= ed_idx {
                return Err(format!(
                    "{path}: ImportAssets2(gfxfontlib.swf) @{imp_idx} must precede first DefineEditText @{ed_idx}"
                ));
            }
        }
        let mut class_counts: HashMap<String, usize> = HashMap::new();
        for td in &edit_tags {
            let rlen = rect_len(td, 2);
            let f1 = td[2 + rlen];
            let f2 = td[2 + rlen + 1];
            let mut ep = 2 + rlen + 2;
            if (f1 & 0x01) != 0 {
                let fid = u16le(td, ep);
                if Some(fid) != untitled_fid {
                    return Err(format!(
                        "{path}: DefineEditText still references embedded FontID {fid}"
                    ));
                }
                continue;
            }
            if (f2 & 0x80) == 0 || (f2 & 0x01) == 0 {
                return Err(format!(
                    "{path}: DefineEditText missing HasFontClass/UseOutlines (f1={f1:#x}, f2={f2:#x})"
                ));
            }
            let nul = td[ep..].iter().position(|&b| b == 0).ok_or("unterminated FontClass")?;
            let fc = std::str::from_utf8(&td[ep..ep + nul]).map_err(|_| "non-UTF8 FontClass")?;
            if !matches!(fc, "$NormalFont" | "$BoldFont" | "$ItalicFont") {
                return Err(format!("{path}: unexpected FontClass {fc:?}"));
            }
            *class_counts.entry(fc.to_string()).or_insert(0) += 1;
            ep += nul + 1 + 2; // FontClass + NUL + FontHeight
            if (f1 & 0x04) != 0 {
                ep += 4;
            }
            if (f1 & 0x02) != 0 {
                ep += 2;
            }
            if (f2 & 0x20) != 0 {
                ep += 9;
            }
            let vn = td[ep..].iter().position(|&b| b == 0).ok_or("unterminated VarName")?;
            ep += vn + 1;
            if (f1 & 0x80) != 0 && ep < td.len() {
                let tn = td[ep..].iter().position(|&b| b == 0).ok_or("unterminated InitialText")?;
                let txt = std::str::from_utf8(&td[ep..ep + tn]).unwrap_or("");
                for bad in ["PFDinTextCondPro-", "GWENT ExtraBold", "face=\"Arial\"", "face='Arial'"] {
                    if txt.contains(bad) {
                        return Err(format!("{path}: DefineEditText HTML still contains {bad:?}"));
                    }
                }
            }
        }
        let mut abc_fonts = 0usize;
        for td in &abc_tags {
            let nul = td[4..].iter().position(|&b| b == 0).ok_or("unterminated DoABC name")?;
            let mut aq = 4 + nul + 1 + 4;
            let ic = read_u30(td, &mut aq)?;
            for _ in 1..ic {
                skip_varint(td, &mut aq)?;
            }
            let uc = read_u30(td, &mut aq)?;
            for _ in 1..uc {
                skip_varint(td, &mut aq)?;
            }
            let dc = read_u30(td, &mut aq)?;
            if dc > 1 {
                aq += (dc - 1) * 8;
            }
            let sc = read_u30(td, &mut aq)?;
            for _ in 1..sc {
                let sl = read_u30(td, &mut aq)?;
                let s = std::str::from_utf8(&td[aq..aq + sl]).unwrap_or("");
                aq += sl;
                if s.contains("PFDinTextCondPro-") || s.contains("GWENT ExtraBold") {
                    return Err(format!("{path}: DoABC string still contains embedded font: {s:?}"));
                }
                if s.contains("$NormalFont") || s.contains("$BoldFont") || s.contains("$ItalicFont") {
                    abc_fonts += 1;
                }
            }
        }
        if abc_fonts == 0 {
            return Err(format!("{path}: expected DoABC runtime font references"));
        }
        println!(
            "OK {path}: {} bytes, {ecnt} exports, runtime gfxfontlib.swf ({class_counts:?}, {abc_fonts} DoABC strings, CRCs & numGlyphs match)",
            d.len(),
        );
    } else {
        for (name, thai) in &font_thai {
            if *thai < 87 {
                return Err(format!("{path}: Font3 {name:?} has only {thai} Thai glyphs (< 87)"));
            }
        }
        println!(
            "OK {path}: {} bytes, {ecnt} exports, {} embedded fonts (all >=87 Thai glyphs, CRCs & numGlyphs match)",
            d.len(),
            font_counts.len()
        );
    }
    Ok(())
}

fn run() -> Result<(), String> {
    let args: Vec<String> = std::env::args().collect();
    let patch = args
        .get(1)
        .map(PathBuf::from)
        .ok_or("usage: verify_patch <blob0.bundle>")?;
    let files = read_bundle(&patch).map_err(|e| format!("read bundle: {e}"))?;
    println!("bundle files ({}):", files.len());
    for f in &files {
        println!("  {} ({} bytes)", f.path, f.data.len());
    }
    if files.iter().any(|f| f.path.ends_with("fonts_en.redswf")) {
        return Err("bundle must NOT ship fonts_en.redswf (would override user font mods)".into());
    }
    for req in EXPECTED_PANELS {
        let file = files
            .iter()
            .find(|f| f.path == *req)
            .ok_or_else(|| format!("missing required panel: {req}"))?;
        verify_panel(&file.path, &file.data)?;
    }
    println!("ALL VERIFICATION CHECKS PASSED");
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("VERIFY FAILED: {e}");
            ExitCode::FAILURE
        }
    }
}
