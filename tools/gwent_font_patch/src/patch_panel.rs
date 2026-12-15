//! Merge Thai glyphs into the fonts *embedded inside* a Gwent panel .redswf.
//!
//! Why this exists: deck_builder.redswf / gwint_game.redswf embed their own
//! DefineFont3 faces (PFDinTextCondPro-*, GWENT ExtraBold, Arial, Untitled1)
//! with zero Thai glyphs. Pointing $NormalFont at an external Thai face (the
//! first patch attempt) cannot help, because these panels render text with
//! their embedded faces. The fix is to add the missing Thai glyphs to each
//! embedded face, taking the outline/advance/bounds from the Thai_Dialog
//! face of the donor fonts_en.redswf.
//!
//! The panel is a CR2W file: header, then a SWF stream (CFX, compressed)
//! whose 4-byte length field is the *uncompressed* size plus 8 (SWF spec),
//! not the compressed length, so the real stream length is measured by
//! decompressing. Growth is handled by splicing bytes in at the true end
//! of the old stream: the containing export grows, all later offsets and
//! the header file size shift, and CR2W CRCs (changed export + table +
//! header) are recomputed. In-place overwrite of the data that follows
//! the old stream corrupts the file (that data is live CSWfTexture
//! exports), which is what an earlier build of this tool did.

use std::collections::{HashMap, HashSet};
use std::fmt;
use std::io::Write;

use flate2::Decompress;
use flate2::write::ZlibEncoder;
use flate2::Compression;
use flate2::Status;

#[derive(Debug)]
pub enum SwfFontError {
    Invalid(String),
    Io(std::io::Error),
}

impl fmt::Display for SwfFontError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            SwfFontError::Invalid(msg) => write!(f, "{msg}"),
            SwfFontError::Io(err) => write!(f, "I/O error: {err}"),
        }
    }
}

impl std::error::Error for SwfFontError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            SwfFontError::Io(err) => Some(err),
            SwfFontError::Invalid(_) => None,
        }
    }
}

impl From<std::io::Error> for SwfFontError {
    fn from(err: std::io::Error) -> Self {
        SwfFontError::Io(err)
    }
}

const EMPTY_RECT: &[u8] = &[0x00];

// ---------- Font3 parse/write (mirrors thaiw3-core swf_font, kept local
// because Font3/put/read_font3/write_font3 are private there) ----------

struct Font3 {
    head: Vec<u8>,
    flags: u8,
    codes: Vec<u16>,
    shapes: Vec<Vec<u8>>,
    metrics: Vec<u8>,
    advances: Vec<i32>,
    bounds: Vec<Vec<u8>>,
    kerning: Vec<u8>,
}

fn rect_len(d: &[u8], p: usize) -> usize {
    (5 + 4 * (d[p] >> 3) as usize).div_ceil(8)
}

fn read_font3(d: &[u8]) -> Result<Font3, SwfFontError> {
    if d.len() < 7 {
        return Err(SwfFontError::Invalid("truncated DefineFont3".into()));
    }
    let flags = d[2];
    let nl = d[4] as usize;
    let p = 5 + nl;
    if p + 2 > d.len() {
        return Err(SwfFontError::Invalid("truncated DefineFont3".into()));
    }
    let n = u16::from_le_bytes([d[p], d[p + 1]]) as usize;
    let table = p + 2;
    let wide = (flags & 0x08) != 0;
    let size = if wide { 4 } else { 2 };
    let mut offsets = Vec::with_capacity(n + 1);
    for i in 0..=n {
        let pos = table + i * size;
        let off = if wide {
            u32::from_le_bytes([d[pos], d[pos + 1], d[pos + 2], d[pos + 3]]) as usize
        } else {
            u16::from_le_bytes([d[pos], d[pos + 1]]) as usize
        };
        offsets.push(off);
    }
    let mut shapes = Vec::with_capacity(n);
    for i in 0..n {
        shapes.push(d[table + offsets[i]..table + offsets[i + 1]].to_vec());
    }
    let mut p = table + offsets[n];
    if (flags & 0x04) == 0 {
        return Err(SwfFontError::Invalid(
            "DefineFont3 without wide codes".into(),
        ));
    }
    let mut codes = Vec::with_capacity(n);
    for _ in 0..n {
        codes.push(u16::from_le_bytes([d[p], d[p + 1]]));
        p += 2;
    }
    let mut metrics = Vec::new();
    let mut advances = vec![0i32; n];
    let mut bounds = vec![Vec::new(); n];
    if (flags & 0x80) != 0 {
        metrics = d[p..p + 6].to_vec();
        p += 6;
        advances.clear();
        for _ in 0..n {
            advances.push(i16::from_le_bytes([d[p], d[p + 1]]) as i32);
            p += 2;
        }
        bounds.clear();
        for _ in 0..n {
            let ln = rect_len(d, p);
            bounds.push(d[p..p + ln].to_vec());
            p += ln;
        }
    }
    Ok(Font3 {
        head: d[..5 + nl].to_vec(),
        flags,
        codes,
        shapes,
        metrics,
        advances,
        bounds,
        kerning: d[p..].to_vec(),
    })
}

fn write_font3(f: &Font3) -> Vec<u8> {
    let n = f.codes.len();
    let mut flags = f.flags;
    let mut wide = (flags & 0x08) != 0;
    let shapes_sum: usize = f.shapes.iter().map(Vec::len).sum();
    if !wide && (n + 1) * 2 + shapes_sum > 0xFFFF {
        wide = true;
        flags |= 0x08;
    }
    let size = if wide { 4 } else { 2 };
    let mut pos = (n + 1) * size;
    let mut table = Vec::with_capacity((n + 1) * size);
    for s in &f.shapes {
        if wide {
            table.extend_from_slice(&(pos as u32).to_le_bytes());
        } else {
            table.extend_from_slice(&(pos as u16).to_le_bytes());
        }
        pos += s.len();
    }
    if wide {
        table.extend_from_slice(&(pos as u32).to_le_bytes());
    } else {
        table.extend_from_slice(&(pos as u16).to_le_bytes());
    }
    let mut out = Vec::new();
    out.extend_from_slice(&f.head[..2]);
    out.push(flags);
    out.extend_from_slice(&f.head[3..]);
    out.extend_from_slice(&(n as u16).to_le_bytes());
    out.extend_from_slice(&table);
    for s in &f.shapes {
        out.extend_from_slice(s);
    }
    for &c in &f.codes {
        out.extend_from_slice(&c.to_le_bytes());
    }
    if (flags & 0x80) != 0 {
        out.extend_from_slice(&f.metrics);
        for &a in &f.advances {
            out.extend_from_slice(&(a as i16).to_le_bytes());
        }
        for b in &f.bounds {
            out.extend_from_slice(b);
        }
        out.extend_from_slice(&f.kerning);
    }
    out
}

impl Font3 {
    fn put(&mut self, code: u16, shape: Vec<u8>, advance: i32, bounds: Vec<u8>) {
        let at = match self.codes.iter().position(|&c| c == code) {
            Some(idx) => idx,
            None => {
                let idx = self
                    .codes
                    .iter()
                    .position(|&c| c > code)
                    .unwrap_or(self.codes.len());
                self.codes.insert(idx, code);
                self.shapes.insert(idx, Vec::new());
                self.advances.insert(idx, 0);
                self.bounds.insert(idx, Vec::new());
                idx
            }
        };
        self.shapes[at] = shape;
        if (self.flags & 0x80) != 0 {
            self.advances[at] = advance;
            self.bounds[at] = bounds;
        }
    }
    fn name(&self) -> String {
        let nl = self.head[4] as usize;
        let end = self.head[5..5 + nl]
            .iter()
            .position(|&b| b == 0)
            .map(|i| 5 + i)
            .unwrap_or(5 + nl);
        self.head[5..end].iter().map(|&b| b as char).collect()
    }
}

// ---------- SWF body tag walking ----------

fn tags(body: &[u8]) -> Vec<(u16, usize, usize)> {
    // returns (code, data_start, data_len) for each tag
    let mut out = Vec::new();
    if body.is_empty() {
        return out;
    }
    let nbits = (body[0] >> 3) as usize;
    let mut p = (5 + 4 * nbits).div_ceil(8) + 4;
    while p + 2 <= body.len() {
        let code_len = u16::from_le_bytes([body[p], body[p + 1]]);
        p += 2;
        let code = code_len >> 6;
        let mut ln = (code_len & 0x3F) as usize;
        if ln == 0x3F {
            if p + 4 > body.len() {
                break;
            }
            ln = u32::from_le_bytes([body[p], body[p + 1], body[p + 2], body[p + 3]]) as usize;
            p += 4;
        }
        if p + ln > body.len() {
            break;
        }
        out.push((code, p, ln));
        p += ln;
        if code == 0 {
            break;
        }
    }
    out
}

/// Find the correct export index by scanning the exports table for the
/// CSwfResource class. Returns (export_index, props_end) where props_end
/// = start of the SWF stream minus its 8-byte header search window: we
/// return the stream start minus 8 so the caller treats the 8-byte SWF
/// header as part of the stream, not the export.
///
/// export_index is 0 for both Gwent panels (verified), but this does not
/// hard-code it.
fn find_changed_export(data: &[u8]) -> usize {
    // names table (1): offsets -> strings table (0)
    let soff = u32le(data, 40) as usize;
    let slen = u32le(data, 40 + 4) as usize;
    let strings = &data[soff..soff + slen];
    let noff = u32le(data, 40 + 12) as usize;
    let ncnt = u32le(data, 40 + 12 + 4) as usize;
    let name_at = |o: usize| -> String {
        let mut s = String::new();
        let mut i = o;
        while i < strings.len() && strings[i] != 0 {
            s.push(strings[i] as char);
            i += 1;
        }
        s
    };
    let mut names = Vec::with_capacity(ncnt);
    for i in 0..ncnt {
        names.push(name_at(u32le(data, noff + i * 8) as usize));
    }
    let eoff = u32le(data, 40 + 4 * 12) as usize;
    let ecnt = u32le(data, 40 + 4 * 12 + 4) as usize;
    for i in 0..ecnt {
        let base = eoff + i * 24;
        let cls = u16::from_le_bytes([data[base], data[base + 1]]) as usize;
        if names.get(cls).map(|s| s.as_str()) == Some("CSwfResource") {
            return i;
        }
    }
    0
}

/// Bytes to splice out for a shrink: the redundant tail after the new
/// stream end, up to the end of the old stream length.
/// splice_grow with an empty insert is a no-op for sizes, so we need a
/// true removal here. Implemented by splice_remove.
fn splice_remove(data: &[u8], at: usize, count: usize, changed_export: usize) -> Vec<u8> {
    let delta = count as u32;
    let mut out = Vec::with_capacity(data.len() - count);
    out.extend_from_slice(&data[..at]);
    out.extend_from_slice(&data[at + count..]);

    for off in [24usize, 28usize] {
        let old_size = u32le(&out, off);
        out[off..off + 4].copy_from_slice(&(old_size - delta).to_le_bytes());
    }

    for i in 0..10 {
        let slot = 40 + i * 12;
        let off = u32le(&out, slot);
        if off != 0 && (off as usize) > at {
            out[slot..slot + 4].copy_from_slice(&(off - delta).to_le_bytes());
        }
    }

    let table_off = u32le(&out, 40 + 4 * 12) as usize;
    let count_e = u32le(&out, 40 + 4 * 12 + 4) as usize;
    for i in 0..count_e {
        let base = table_off + i * 24;
        let off = u32le(&out, base + 12) as usize;
        let size = u32le(&out, base + 8) as usize;
        let mut new_off = off;
        let mut new_size = size;
        if off > at {
            new_off = off - count;
        } else if off <= at && off + size > at {
            new_size = size - count;
        }
        if new_off != off {
            out[base + 12..base + 16].copy_from_slice(&(new_off as u32).to_le_bytes());
        }
        if new_size != size {
            out[base + 8..base + 12].copy_from_slice(&(new_size as u32).to_le_bytes());
        }
    }
    fix_crcs_after_rewrite(&mut out, changed_export);
    out
}

fn strip_leading_control(s: &str) -> &str {
    s.trim_start_matches(|c: char| (c as u32) < 0x20 || (0x80..=0x9F).contains(&(c as u32)))
}

/// Update the CR2W `fonts` property glyph counts after merging.
///
/// The CSwfResource export has a `fonts` property: an array of
/// SSwfFontDesc { fontName: String, numGlyphs: Uint32 }. The engine uses
/// numGlyphs to size its font buffers; a stale (smaller) count hangs the
/// loader. We rewrite numGlyphs in place (same byte length), matching
/// entries by font name — the entry's fontName is the trimmed face name
/// (SWF DefineFont3 names carry a leading 0x85/0x95..0x99 byte from the
/// name-length prefix; read_font3's name() keeps it as a Latin-1 char).
///
/// Entry layout (verified on both panels):
///   u32 count
///   per entry: u16 6 ("fontName" prop name idx), u16 3 ("String"),
///              u32 strlen, name bytes,
///              u16 7 ("numGlyphs"), u16 8 ("Uint32"), u32 numGlyphs,
///              u16 0 (terminator)
/// We locate numGlyphs by walking the entries, not by byte search,
/// so a coincidental match inside a name cannot misfire.
fn fix_glyph_counts(
    out: &mut [u8],
    changed_export: usize,
    updates: &[(String, u32, u32)],
) {
    if updates.is_empty() {
        return;
    }
    // names table (1) -> strings (0), to resolve prop names
    let soff = u32le(out, 40) as usize;
    let slen = u32le(out, 44) as usize;
    let strings: Vec<u8> = out[soff..soff + slen].to_vec();
    let noff = u32le(out, 52) as usize;
    let ncnt = u32le(out, 56) as usize;
    let name_at = |o: usize| -> String {
        let mut s = String::new();
        let mut i = o;
        while i < strings.len() && strings[i] != 0 {
            s.push(strings[i] as char);
            i += 1;
        }
        s
    };
    let mut names = Vec::with_capacity(ncnt);
    for i in 0..ncnt {
        names.push(name_at(u32le(out, noff + i * 8) as usize));
    }

    let table_off = u32le(out, 40 + 4 * 12) as usize;
    let base = table_off + changed_export * 24;
    let off = u32le(out, base + 12) as usize;
    let size = u32le(out, base + 8) as usize;
    let end = (off + size).min(out.len());

    // Walk props like logo::read_cr2w to find the `fonts` value range.
    let mut p = off + 1;
    let mut fonts_span: Option<(usize, usize)> = None;
    loop {
        if p + 8 > end {
            break;
        }
        let nm = u16::from_le_bytes([out[p], out[p + 1]]) as usize;
        if nm == 0 {
            break;
        }
        let ln = u32le(out, p + 4) as usize;
        if names.get(nm).map(|s| s.as_str()) == Some("fonts") {
            fonts_span = Some((p + 8, p + 8 + ln));
            break;
        }
        p += 4 + ln;
        if ln == 0 {
            break;
        }
    }
    let Some((fstart, fend)) = fonts_span else {
        eprintln!("  warning: no `fonts` property in CSwfResource exp {changed_export}");
        return;
    };
    let fend = fend.min(end);
    let count = u32le(out, fstart) as usize;
    let mut q = fstart + 4;
    let mut matched = 0usize;
    for _ in 0..count {
        // Each SSwfFontDesc is a CR2W struct: 1 pad byte, then props like
        // read_cr2w (nameidx u16, typeidx u16, len u32 incl. 4-byte quirk,
        // value, advance p += 4 + len), terminated by nameidx 0.
        if q + 3 > fend {
            break;
        }
        q += 1; // struct pad byte
        let mut entry_name = String::new();
        let mut num_off: Option<usize> = None;
        loop {
            if q + 2 > fend {
                break;
            }
            let nm = u16::from_le_bytes([out[q], out[q + 1]]) as usize;
            q += 2;
            if nm == 0 {
                break;
            }
            if q + 6 > fend {
                break;
            }
            q += 2; // type idx
            let ln = u32le(out, q) as usize;
            q += 4;
            let vlen = ln.saturating_sub(4);
            if q + vlen > fend {
                break;
            }
            match names.get(nm).map(|s| s.as_str()) {
                Some("fontName") => {
                    let all: String = out[q..q + vlen].iter().map(|&b| b as char).collect();
                    entry_name = strip_leading_control(&all).to_string();
                }
                Some("numGlyphs") => {
                    num_off = Some(q);
                }
                _ => {}
            }
            q += vlen;
        }
        for (uname, _old, new_n) in updates {
            if entry_name == *uname || entry_name == strip_leading_control(uname) {
                if let Some(vo) = num_off {
                    out[vo..vo + 4].copy_from_slice(&new_n.to_le_bytes());
                }
                matched += 1;
                break;
            }
        }
    }
    if matched != updates.len() {
        eprintln!("  warning: glyph-count update matched {matched} of {} fonts", updates.len());
    }
}

fn u32le(d: &[u8], o: usize) -> u32 {
    u32::from_le_bytes([d[o], d[o + 1], d[o + 2], d[o + 3]])
}

/// Decompress one zlib stream; also return how many input bytes it consumed.
/// The SWF header length field is the *uncompressed* size, not the compressed
/// length, so the real stream length must be measured this way.
fn decompress_stream(raw: &[u8]) -> Result<(Vec<u8>, usize), SwfFontError> {
    let mut dec = Decompress::new(true);
    let mut out = Vec::new();
    let mut buf = [0u8; 64 * 1024];
    loop {
        let in_before = dec.total_in() as usize;
        let out_before = dec.total_out() as usize;
        let status = dec
            .decompress(&raw[in_before..], &mut buf, flate2::FlushDecompress::None)
            .map_err(|e| SwfFontError::Invalid(format!("zlib: {e}")))?;
        let produced = dec.total_out() as usize - out_before;
        out.extend_from_slice(&buf[..produced]);
        if status == Status::StreamEnd {
            break;
        }
        if dec.total_in() as usize >= raw.len() && produced == 0 {
            return Err(SwfFontError::Invalid("truncated SWF zlib stream".into()));
        }
    }
    Ok((out, dec.total_in() as usize))
}

const HEADER_SIZE: usize = 160;
const HEADER_CRC_SEED: u32 = 0xDEAD_BEEF;

/// Fix CR2W CRCs after an in-place stream rewrite (same file size).
/// Mirrors thaiw3-core logo::fix_crcs for the one changed export.
fn fix_crcs_after_rewrite(out: &mut [u8], changed_export: usize) {
    let table_off = u32le(out, 40 + 4 * 12) as usize;
    let count = u32le(out, 40 + 4 * 12 + 4) as usize;
    let base = table_off + changed_export * 24;
    let off = u32le(out, base + 12) as usize;
    let size = u32le(out, base + 8) as usize;
    if off + size <= out.len() {
        let crc = crc32fast::hash(&out[off..off + size]);
        out[base + 20..base + 24].copy_from_slice(&crc.to_le_bytes());
    }
    let table_crc = crc32fast::hash(&out[table_off..table_off + count * 24]);
    let slot = 40 + 4 * 12 + 8;
    out[slot..slot + 4].copy_from_slice(&table_crc.to_le_bytes());
    fix_header_crc(out);
}

fn fix_header_crc(out: &mut [u8]) {
    out[32..36].copy_from_slice(&HEADER_CRC_SEED.to_le_bytes());
    let hdr_crc = crc32fast::hash(&out[..HEADER_SIZE]);
    out[32..36].copy_from_slice(&hdr_crc.to_le_bytes());
}

/// Splice `insert` bytes at `at` into a CR2W file grown by insert.len():
/// shift the following bytes, move any table/export offset that points at or
/// after `at`, grow any export that contains the insertion point, update the
/// header file size, and recompute CRCs for exports whose bytes changed.
fn splice_grow(
    data: &[u8],
    at: usize,
    insert: &[u8],
    changed_export: usize,
) -> Vec<u8> {
    let delta = insert.len() as u32;
    let mut out = Vec::with_capacity(data.len() + insert.len());
    out.extend_from_slice(&data[..at]);
    out.extend_from_slice(insert);
    out.extend_from_slice(&data[at..]);

    // header fileSize (@24) and bufferSize (@28)
    for off in [24usize, 28usize] {
        let old_size = u32le(&out, off);
        out[off..off + 4].copy_from_slice(&(old_size + delta).to_le_bytes());
    }

    // header tables: shift offsets pointing at/after the splice
    for i in 0..10 {
        let slot = 40 + i * 12;
        let off = u32le(&out, slot);
        if off != 0 && (off as usize) >= at {
            out[slot..slot + 4].copy_from_slice(&(off + delta).to_le_bytes());
        }
    }

    // exports table (index 4)
    let table_off = u32le(&out, 40 + 4 * 12) as usize;
    let count = u32le(&out, 40 + 4 * 12 + 4) as usize;
    for i in 0..count {
        let base = table_off + i * 24;
        let off = u32le(&out, base + 12) as usize;
        let size = u32le(&out, base + 8) as usize;
        let mut new_off = off;
        let mut new_size = size;
        if off >= at {
            new_off = off + insert.len();
        } else if off <= at && off + size >= at {
            // contains the splice point (or starts exactly at it): grow
            new_size = size + insert.len();
        }
        if new_off != off {
            out[base + 12..base + 16].copy_from_slice(&(new_off as u32).to_le_bytes());
        }
        if new_size != size {
            out[base + 8..base + 12].copy_from_slice(&(new_size as u32).to_le_bytes());
        }
    }
    fix_crcs_after_rewrite(&mut out, changed_export);
    out
}

/// Merge codes present in `donor` but missing in `target` face.
/// Returns the new tag body, or None if nothing was added.
fn merge_into_face(d: &[u8], donor: &Font3) -> Result<Option<Vec<u8>>, SwfFontError> {
    let mut f = read_font3(d)?;
    let have: HashSet<u16> = f.codes.iter().copied().collect();
    let missing: Vec<usize> = donor
        .codes
        .iter()
        .enumerate()
        .filter_map(|(i, c)| (!have.contains(c)).then_some(i))
        .collect();
    if missing.is_empty() {
        return Ok(None);
    }
    for i in missing {
        let bounds = if donor.bounds[i].is_empty() {
            EMPTY_RECT.to_vec()
        } else {
            donor.bounds[i].clone()
        };
        f.put(donor.codes[i], donor.shapes[i].clone(), donor.advances[i], bounds);
    }
    Ok(Some(write_font3(&f)))
}

fn thai_glyph_count(f: &Font3) -> usize {
    f.codes
        .iter()
        .filter(|&&c| (0x0E01..=0x0E5B).contains(&c))
        .count()
}

fn select_donor_faces(
    donor_body: &[u8],
    preferred_face: Option<&str>,
) -> Result<(String, HashMap<u8, Font3>), SwfFontError> {
    let mut families: HashMap<String, Vec<(usize, Font3)>> = HashMap::new();
    for (code, s, l) in tags(donor_body) {
        if code != 75 {
            continue;
        }
        let Ok(f) = read_font3(&donor_body[s..s + l]) else {
            continue;
        };
        let thai_cnt = thai_glyph_count(&f);
        if thai_cnt < 50 {
            continue;
        }
        let fam = strip_leading_control(&f.name()).to_string();
        families.entry(fam).or_default().push((thai_cnt, f));
    }
    if families.is_empty() {
        return Err(SwfFontError::Invalid(
            "donor fonts_en has no DefineFont3 face with Thai glyphs".into(),
        ));
    }

    let chosen_family = if let Some(sub) = preferred_face {
        let needle = sub.to_ascii_lowercase();
        families
            .iter()
            .filter(|(name, _)| name.to_ascii_lowercase().contains(&needle))
            .max_by_key(|(name, faces)| {
                let max_thai = faces.iter().map(|(c, _)| *c).max().unwrap_or(0);
                let has_reg = faces.iter().any(|(_, f)| (f.flags & 0x03) == 0);
                (max_thai, has_reg, std::cmp::Reverse((*name).clone()))
            })
            .map(|(name, _)| name.clone())
            .ok_or_else(|| {
                SwfFontError::Invalid(format!("donor has no Thai face matching {sub:?}"))
            })?
    } else {
        let has_non_thai_prefix = families.keys().any(|n| !n.starts_with("Thai_"));
        families
            .iter()
            .filter(|(name, _)| !has_non_thai_prefix || !name.starts_with("Thai_"))
            .max_by_key(|(name, faces)| {
                let max_thai = faces.iter().map(|(c, _)| *c).max().unwrap_or(0);
                let has_reg = faces.iter().any(|(_, f)| (f.flags & 0x03) == 0);
                let is_dialog = *name == "Thai_Dialog";
                (is_dialog, max_thai, has_reg)
            })
            .map(|(name, _)| name.clone())
            .unwrap()
    };

    let mut by_style: HashMap<u8, Font3> = HashMap::new();
    for (_cnt, f) in families.remove(&chosen_family).unwrap_or_default() {
        let style = f.flags & 0x03;
        by_style
            .entry(style)
            .and_modify(|existing| {
                if f.codes.len() > existing.codes.len() {
                    // Replace with fuller face of the same style
                    *existing = Font3 {
                        head: f.head.clone(),
                        flags: f.flags,
                        codes: f.codes.clone(),
                        shapes: f.shapes.clone(),
                        metrics: f.metrics.clone(),
                        advances: f.advances.clone(),
                        bounds: f.bounds.clone(),
                        kerning: f.kerning.clone(),
                    };
                }
            })
            .or_insert(f);
    }
    let mut styles: Vec<u8> = by_style.keys().copied().collect();
    styles.sort_unstable();
    eprintln!("  donor face family: {chosen_family:?} (styles: {styles:?})");
    Ok((chosen_family, by_style))
}

fn target_style(d: &[u8], clean_name: &str) -> u8 {
    let flags_style = d.get(2).copied().unwrap_or(0) & 0x03;
    if flags_style != 0 {
        return flags_style;
    }
    let lower = clean_name.to_ascii_lowercase();
    if lower.contains("bold") {
        1
    } else if lower.contains("italic") {
        2
    } else {
        0
    }
}

fn find_swf_stream(data: &[u8]) -> Result<(usize, Vec<u8>, usize), SwfFontError> {
    let mut from = 0usize;
    while let Some(rel) = data[from..].windows(3).position(|w| w == b"CFX" || w == b"CWS") {
        let cand = from + rel;
        if cand + 8 <= data.len() {
            if let Ok((b, c)) = decompress_stream(&data[cand + 8..]) {
                if !b.is_empty() {
                    return Ok((cand, b, c));
                }
            }
        }
        from = cand + 1;
    }
    Err(SwfFontError::Invalid("no SWF stream in panel".into()))
}

fn splice_swf_body(
    data: &[u8],
    at: usize,
    consumed: usize,
    new_body: &[u8],
    glyph_count_updates: &[(String, u32, u32)],
) -> Result<Vec<u8>, SwfFontError> {
    if at < 4 || u32le(data, at - 4) != (8 + consumed) as u32 {
        return Err(SwfFontError::Invalid(format!(
            "unexpected CR2W SWF size prefix before stream at {at}"
        )));
    }
    let mut enc = ZlibEncoder::new(Vec::new(), Compression::best());
    enc.write_all(new_body)
        .map_err(|e| SwfFontError::Invalid(format!("zlib: {e}")))?;
    let stream = enc
        .finish()
        .map_err(|e| SwfFontError::Invalid(format!("zlib: {e}")))?;

    let tail_start = at + 8 + consumed;
    let changed_export = find_changed_export(data);
    let mut out = if stream.len() >= consumed {
        let extra = stream.len() - consumed;
        splice_grow(data, tail_start, &vec![0u8; extra], changed_export)
    } else {
        let shrink_by = consumed - stream.len();
        splice_remove(data, tail_start - shrink_by, shrink_by, changed_export)
    };
    out[at - 4..at].copy_from_slice(&((8 + stream.len()) as u32).to_le_bytes());
    out[at + 4..at + 8].copy_from_slice(&((new_body.len() + 8) as u32).to_le_bytes());
    out[at + 8..at + 8 + stream.len()].copy_from_slice(&stream);
    if !glyph_count_updates.is_empty() {
        fix_glyph_counts(&mut out, changed_export, glyph_count_updates);
    }
    fix_crcs_after_rewrite(&mut out, changed_export);
    Ok(out)
}

fn emit_tag(out: &mut Vec<u8>, code: u16, payload: &[u8], force_long: bool) {
    if !force_long && payload.len() < 0x3F {
        out.extend_from_slice(&((code << 6) | (payload.len() as u16)).to_le_bytes());
    } else {
        out.extend_from_slice(&((code << 6) | 0x3F).to_le_bytes());
        out.extend_from_slice(&(payload.len() as u32).to_le_bytes());
    }
    out.extend_from_slice(payload);
}

fn replace_font_names(s: &str, replace_arial: bool) -> String {
    let mut out = s
        .replace("PFDinTextCondPro-Bold", "$BoldFont")
        .replace("PFDinTextCondPro-Italic 2", "$ItalicFont")
        .replace("PFDinTextCondPro-Italic", "$ItalicFont")
        .replace("PFDinTextCondPro-Regular", "$NormalFont")
        .replace("GWENT ExtraBold", "$BoldFont");
    if replace_arial {
        out = out.replace("face=\"Arial\"", "face=\"$NormalFont\"")
            .replace("face='Arial'", "face='$NormalFont'");
    }
    out
}

fn rebind_edit_text(
    d: &[u8],
    font_id_to_class: &HashMap<u16, &'static str>,
) -> Result<Option<Vec<u8>>, SwfFontError> {
    if d.len() < 5 {
        return Ok(None);
    }
    let rlen = rect_len(d, 2);
    let flags_pos = 2 + rlen;
    if flags_pos + 2 > d.len() {
        return Err(SwfFontError::Invalid("truncated DefineEditText".into()));
    }
    let f1 = d[flags_pos];
    let f2 = d[flags_pos + 1];
    if (f1 & 0x01) == 0 || (f2 & 0x80) != 0 {
        return Ok(None);
    }
    let mut p = flags_pos + 2;
    if p + 2 > d.len() {
        return Err(SwfFontError::Invalid("truncated DefineEditText fontId".into()));
    }
    let fid = u16::from_le_bytes([d[p], d[p + 1]]);
    p += 2;
    let Some(&font_class) = font_id_to_class.get(&fid) else {
        return Ok(None);
    };

    let mut out = Vec::with_capacity(d.len() + 16);
    out.extend_from_slice(&d[..flags_pos]);
    out.push(f1 & !0x01); // clear HasFont
    out.push(f2 | 0x81);  // set HasFontClass | UseOutlines
    out.extend_from_slice(font_class.as_bytes());
    out.push(0);

    // FontHeight (2) + optional TextColor (4) + optional MaxLength (2) + optional Layout (9)
    let mut fixed = 2usize;
    if (f1 & 0x04) != 0 {
        fixed += 4;
    }
    if (f1 & 0x02) != 0 {
        fixed += 2;
    }
    if (f2 & 0x20) != 0 {
        fixed += 9;
    }
    if p + fixed > d.len() {
        return Err(SwfFontError::Invalid("truncated DefineEditText layout".into()));
    }
    out.extend_from_slice(&d[p..p + fixed]);
    p += fixed;

    // VariableName (null-terminated)
    let var_nul = d[p..]
        .iter()
        .position(|&b| b == 0)
        .ok_or_else(|| SwfFontError::Invalid("unterminated DefineEditText varName".into()))?;
    out.extend_from_slice(&d[p..=p + var_nul]);
    p += var_nul + 1;

    // InitialText (if HasText)
    if (f1 & 0x80) != 0 && p < d.len() {
        let txt_nul = d[p..]
            .iter()
            .position(|&b| b == 0)
            .ok_or_else(|| SwfFontError::Invalid("unterminated DefineEditText text".into()))?;
        let text = std::str::from_utf8(&d[p..p + txt_nul])
            .map_err(|_| SwfFontError::Invalid("non-UTF8 DefineEditText text".into()))?;
        let replaced = replace_font_names(text, true);
        out.extend_from_slice(replaced.as_bytes());
        out.push(0);
        p += txt_nul + 1;
    }
    if p < d.len() {
        out.extend_from_slice(&d[p..]);
    }
    Ok(Some(out))
}

fn read_u30(d: &[u8], q: &mut usize) -> Result<usize, SwfFontError> {
    let mut res = 0usize;
    let mut shift = 0u32;
    for _ in 0..5 {
        let b = *d
            .get(*q)
            .ok_or_else(|| SwfFontError::Invalid("unexpected EOF in ABC u30".into()))?;
        *q += 1;
        res |= ((b & 0x7F) as usize) << shift;
        if (b & 0x80) == 0 {
            return Ok(res);
        }
        shift += 7;
    }
    Err(SwfFontError::Invalid("malformed ABC u30".into()))
}

fn skip_abc_varint(d: &[u8], q: &mut usize) -> Result<(), SwfFontError> {
    for _ in 0..5 {
        let b = *d
            .get(*q)
            .ok_or_else(|| SwfFontError::Invalid("unexpected EOF in ABC varint".into()))?;
        *q += 1;
        if (b & 0x80) == 0 {
            return Ok(());
        }
    }
    Err(SwfFontError::Invalid("malformed ABC varint".into()))
}

fn write_u30(out: &mut Vec<u8>, mut v: usize) {
    loop {
        let mut b = (v & 0x7F) as u8;
        v >>= 7;
        if v != 0 {
            b |= 0x80;
        }
        out.push(b);
        if v == 0 {
            break;
        }
    }
}

fn rebind_do_abc(d: &[u8]) -> Result<(Vec<u8>, usize), SwfFontError> {
    if d.len() < 9 {
        return Err(SwfFontError::Invalid("truncated DoABC".into()));
    }
    let nul = d[4..]
        .iter()
        .position(|&b| b == 0)
        .ok_or_else(|| SwfFontError::Invalid("unterminated DoABC name".into()))?;
    let mut q = 4 + nul + 1 + 4; // flags + name + NUL + minor/major

    // int[], uint[], double[] copied verbatim
    let pre_start = q;
    let int_cnt = read_u30(d, &mut q)?;
    for _ in 1..int_cnt {
        skip_abc_varint(d, &mut q)?;
    }
    let uint_cnt = read_u30(d, &mut q)?;
    for _ in 1..uint_cnt {
        skip_abc_varint(d, &mut q)?;
    }
    let dbl_cnt = read_u30(d, &mut q)?;
    if dbl_cnt > 1 {
        let bytes = (dbl_cnt - 1) * 8;
        if q + bytes > d.len() {
            return Err(SwfFontError::Invalid("truncated DoABC doubles".into()));
        }
        q += bytes;
    }

    let mut out = Vec::with_capacity(d.len());
    out.extend_from_slice(&d[..pre_start]);
    out.extend_from_slice(&d[pre_start..q]);

    let str_cnt = read_u30(d, &mut q)?;
    write_u30(&mut out, str_cnt);
    let mut replaced_count = 0usize;
    for _ in 1..str_cnt {
        let slen = read_u30(d, &mut q)?;
        if q + slen > d.len() {
            return Err(SwfFontError::Invalid("truncated DoABC string".into()));
        }
        let raw = &d[q..q + slen];
        q += slen;
        if let Ok(s) = std::str::from_utf8(raw) {
            if s.contains("PFDinTextCondPro-") || s.contains("GWENT ExtraBold") {
                let updated = replace_font_names(s, false);
                write_u30(&mut out, updated.len());
                out.extend_from_slice(updated.as_bytes());
                replaced_count += 1;
                continue;
            }
        }
        write_u30(&mut out, slen);
        out.extend_from_slice(raw);
    }
    out.extend_from_slice(&d[q..]);
    Ok((out, replaced_count))
}

/// Rebind embedded UI fonts (`PFDinTextCondPro-*`, `GWENT ExtraBold`, `Arial`) in a
/// Gwent Remake panel to Witcher 3's runtime `gfxfontlib.swf` (`$NormalFont`,
/// `$BoldFont`, `$ItalicFont`), leaving `Untitled1` (card power digits) embedded.
pub fn rebind_panel_to_fontlib(data: &[u8]) -> Result<Option<Vec<u8>>, SwfFontError> {
    let (at, body, consumed) = find_swf_stream(data)?;

    let mut font_id_to_class: HashMap<u16, &'static str> = HashMap::new();
    for (code, s, l) in tags(&body) {
        if code != 75 || l < 5 {
            continue;
        }
        let td = &body[s..s + l];
        let fid = u16::from_le_bytes([td[0], td[1]]);
        let nl = td[4] as usize;
        if 5 + nl > td.len() {
            continue;
        }
        let name_end = 5 + td[5..5 + nl].iter().position(|&b| b == 0).unwrap_or(nl);
        let raw_name: String = td[5..name_end].iter().map(|&b| b as char).collect();
        let clean = strip_leading_control(&raw_name);
        if clean.eq_ignore_ascii_case("Untitled1") {
            continue;
        }
        let lower = clean.to_ascii_lowercase();
        let class = if lower.contains("bold") {
            "$BoldFont"
        } else if lower.contains("italic") {
            "$ItalicFont"
        } else {
            "$NormalFont"
        };
        font_id_to_class.insert(fid, class);
    }
    if font_id_to_class.is_empty() {
        return Ok(None);
    }

    const IMPORT_FONTLIB: &[u8] = b"gfxfontlib.swf\x00\x01\x00\x00\x00";
    let nbits = (body[0] >> 3) as usize;
    let head_len = (5usize + 4 * nbits).div_ceil(8) + 4;
    let mut new_body = Vec::with_capacity(body.len());
    new_body.extend_from_slice(&body[..head_len]);
    let mut p = head_len;
    let mut has_import = false;
    let mut edit_count = 0usize;
    let mut abc_count = 0usize;

    while p + 2 <= body.len() {
        let hdr_start = p;
        let code_len = u16::from_le_bytes([body[p], body[p + 1]]);
        p += 2;
        let code = code_len >> 6;
        let mut ln = (code_len & 0x3F) as usize;
        if ln == 0x3F {
            ln = u32::from_le_bytes([body[p], body[p + 1], body[p + 2], body[p + 3]]) as usize;
            p += 4;
        }
        if p + ln > body.len() {
            new_body.extend_from_slice(&body[hdr_start..]);
            break;
        }
        let tag_data = &body[p..p + ln];
        if code == 71 {
            has_import = true;
            new_body.extend_from_slice(&body[hdr_start..p + ln]);
        } else if code == 37 {
            if let Some(rebuilt) = rebind_edit_text(tag_data, &font_id_to_class)? {
                emit_tag(&mut new_body, 37, &rebuilt, false);
                edit_count += 1;
            } else {
                new_body.extend_from_slice(&body[hdr_start..p + ln]);
            }
        } else if code == 82 {
            let (rebuilt, cnt) = rebind_do_abc(tag_data)?;
            emit_tag(&mut new_body, 82, &rebuilt, true);
            abc_count += cnt;
        } else {
            new_body.extend_from_slice(&body[hdr_start..p + ln]);
            if code == 9 && !has_import {
                emit_tag(&mut new_body, 71, IMPORT_FONTLIB, false);
                has_import = true;
            }
        }
        p += ln;
        if code == 0 {
            break;
        }
    }

    if edit_count == 0 && abc_count == 0 {
        return Ok(None);
    }
    eprintln!("  rebound {edit_count} DefineEditText and {abc_count} DoABC string(s) to gfxfontlib.swf");
    let out = splice_swf_body(data, at, consumed, &new_body, &[])?;
    Ok(Some(out))
}

/// Merge Thai glyphs into the fonts embedded in one panel .redswf.
/// Returns the new file bytes (possibly longer than the input), or None
/// if no face changed (e.g. panel_common has no embedded fonts).
pub fn merge_thai_into_panel(
    data: &[u8],
    donor_body: &[u8],
    preferred_face: Option<&str>,
) -> Result<Option<Vec<u8>>, SwfFontError> {
    let (at, body, consumed) = find_swf_stream(data)?;

    let (_chosen_family, donors_by_style) = select_donor_faces(donor_body, preferred_face)?;
    let fallback_donor = donors_by_style
        .get(&0)
        .or_else(|| donors_by_style.values().next())
        .ok_or_else(|| SwfFontError::Invalid("donor has no usable Thai face".into()))?;

    let nbits = (body[0] >> 3) as usize;
    let head_len = (5usize + 4 * nbits).div_ceil(8) + 4;
    let mut new_body = Vec::with_capacity(body.len());
    new_body.extend_from_slice(&body[..head_len]);
    let mut p = head_len;
    let mut faces_merged = 0usize;
    // (trimmed face name, old glyph count, new glyph count) per merged face.
    // Used to fix the CR2W `fonts` property (SSwfFontDesc.numGlyphs), which
    // would otherwise still claim the old count and hang the loader.
    let mut glyph_count_updates: Vec<(String, u32, u32)> = Vec::new();
    loop {
        if p + 2 > body.len() {
            break;
        }
        let hdr_start = p;
        let code_len = u16::from_le_bytes([body[p], body[p + 1]]);
        p += 2;
        let code = code_len >> 6;
        let mut ln = (code_len & 0x3F) as usize;
        if ln == 0x3F {
            ln = u32::from_le_bytes([body[p], body[p + 1], body[p + 2], body[p + 3]]) as usize;
            p += 4;
        }
        if p + ln > body.len() {
            new_body.extend_from_slice(&body[hdr_start..]);
            break;
        }
        let tag_data = &body[p..p + ln];
        if code == 75 {
            let old_f = read_font3(tag_data).ok();
            let clean_name = old_f
                .as_ref()
                .map(|f| strip_leading_control(&f.name()).to_string())
                .unwrap_or_default();
            let style = target_style(tag_data, &clean_name);
            let donor = donors_by_style.get(&style).unwrap_or(fallback_donor);
            match merge_into_face(tag_data, donor)? {
                Some(new_data) => {
                    emit_tag(&mut new_body, 75, &new_data, true);
                    faces_merged += 1;
                    if let Some(old_f) = old_f {
                        let new_n = read_font3(&new_data).map(|f| f.codes.len() as u32).unwrap_or(old_f.codes.len() as u32);
                        glyph_count_updates.push((clean_name, old_f.codes.len() as u32, new_n));
                    }
                }
                None => new_body.extend_from_slice(&body[hdr_start..p + ln]),
            }
        } else {
            new_body.extend_from_slice(&body[hdr_start..p + ln]);
        }
        p += ln;
        if code == 0 {
            break;
        }
    }
    if faces_merged == 0 {
        return Ok(None);
    }
    eprintln!("  merged Thai glyphs into {faces_merged} embedded face(s)");
    let out = splice_swf_body(data, at, consumed, &new_body, &glyph_count_updates)?;
    Ok(Some(out))
}

/// Decompressed SWF body (tags) of a standalone fonts .redswf donor file,
/// supporting compressed (CFX/CWS) and uncompressed (GFX/FWS) CR2W wrappers.
pub fn donor_body(donor_redswf: &[u8]) -> Result<Vec<u8>, SwfFontError> {
    for sig in [b"CFX", b"CWS", b"GFX", b"FWS"] {
        let mut from = 0usize;
        while let Some(rel) = donor_redswf[from..].windows(3).position(|w| w == sig) {
            let cand = from + rel;
            if cand + 8 <= donor_redswf.len() && (5..=40).contains(&donor_redswf[cand + 3]) {
                let body = if sig == b"CFX" || sig == b"CWS" {
                    decompress_stream(&donor_redswf[cand + 8..]).ok().map(|(b, _)| b)
                } else {
                    let slice = if cand >= 4 {
                        let stored = u32le(donor_redswf, cand - 4) as usize;
                        if stored >= 8 && cand + stored <= donor_redswf.len() {
                            &donor_redswf[cand + 8..cand + stored]
                        } else {
                            &donor_redswf[cand + 8..]
                        }
                    } else {
                        &donor_redswf[cand + 8..]
                    };
                    Some(slice.to_vec())
                };
                if let Some(b) = body {
                    if tags(&b).iter().any(|&(code, _, _)| code == 75) {
                        return Ok(b);
                    }
                }
            }
            from = cand + 1;
        }
    }
    Err(SwfFontError::Invalid("donor fonts_en has no SWF DefineFont3 stream".into()))
}

/// Summary of a Witcher 3 `fonts_en.redswf` file's Thai and word-wrap glyph support.
#[derive(Debug, Clone)]
pub struct FontInspection {
    pub has_thai: bool,
    pub has_hair_space: bool,
    pub has_zwsp: bool,
    pub face_names: Vec<String>,
}

/// Inspect `fonts_en.redswf` for Thai glyph coverage, `U+200A` (Hair Space), and `U+200B` (ZWSP).
pub fn inspect_fonts_en(donor_redswf: &[u8]) -> Option<FontInspection> {
    let body = donor_body(donor_redswf).ok()?;
    let mut thai_faces = 0usize;
    let mut all_thai_have_hair = true;
    let mut any_zwsp = false;
    let mut face_names = Vec::new();

    for (code, s, l) in tags(&body) {
        if code != 75 {
            continue;
        }
        let Ok(f) = read_font3(&body[s..s + l]) else {
            continue;
        };
        let clean = strip_leading_control(&f.name()).to_string();
        if !face_names.contains(&clean) {
            face_names.push(clean);
        }
        if thai_glyph_count(&f) >= 50 {
            thai_faces += 1;
            if !f.codes.contains(&0x200A) {
                all_thai_have_hair = false;
            }
            if f.codes.contains(&0x200B) {
                any_zwsp = true;
            }
        }
    }

    Some(FontInspection {
        has_thai: thai_faces > 0,
        has_hair_space: thai_faces > 0 && all_thai_have_hair,
        has_zwsp: any_zwsp,
        face_names,
    })
}

/// Returns true if `donor_redswf` contains at least one DefineFont3 face with >= 50 Thai glyphs.
pub fn has_thai_fonts(donor_redswf: &[u8]) -> bool {
    inspect_fonts_en(donor_redswf)
        .map(|info| info.has_thai)
        .unwrap_or(false)
}
