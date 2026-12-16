# Gwent Remake (The Witcher 3 Remastered 5.02) — Thai Translation Mod & Toolkit

โปรเจกต์นี้คือ **ม็อดแปลภาษาไทย (`mod0000_GwentRemake_Thai`)** สำหรับม็อด **[Gwent Remake](https://www.nexusmods.com/witcher3/mods/16026)** บนเกม **The Witcher 3: Wild Hunt (Remastered 5.02)** (อ้างอิงม็อดต้นฉบับเวอร์ชัน `0.2.0-beta`) ครอบคลุมข้อความทั้งหมดในม็อด **4,386 รายการ** พร้อมแพตช์เชื่อมระบบฟอนต์ UI ภาษาไทย **และรวบรวมเครื่องมือประกอบครบชุด** ตั้งแต่การแกะข้อความ จัดการคำแปล ตรวจสอบความถูกต้อง แพตช์ฟอนต์ ไปจนถึงสร้างแพ็กเกจพร้อมเผยแพร่ขึ้น Nexus Mods

## เกี่ยวกับม็อด (About the Mod)

- **ม็อดต้นฉบับ**: [Gwent Remake บน Nexus Mods](https://www.nexusmods.com/witcher3/mods/16026) (Mod ID `16026`)
- **ไฟล์ที่ตัวม็อดส่งมอบ (`mods/mod0000_GwentRemake_Thai/content/`)**:
  - `en.w3strings` — ไฟล์ข้อความแปลภาษาไทยครบทั้ง 4,386 รายการ (ชื่อการ์ด, ความสามารถ, เนื้อเรื่องการ์ด, Keyword, UI และตั้งค่าม็อด)
  - `blob0.bundle` และ `metadata.store` — แพตช์หน้า UI ของ Gwent Remake (`deck_builder.redswf`, `gwint_game.redswf`) ให้เชื่อมกับฟอนต์กลางของเกม (`gfxfontlib.swf`) โดยอัตโนมัติ
- **ความเข้ากันได้**: ตั้งชื่อโฟลเดอร์นำหน้าด้วย `mod0000_` เพื่อให้โหลดทับ `modgwent-remake` โดยอัตโนมัติ ไม่แก้ไขไฟล์ของม็อดต้นฉบับ และไม่ต้องใช้ Script Merger
- **สิ่งที่ต้องมีในการเล่น**:
  1. ตัวเกม **The Witcher 3: Wild Hunt (Remastered 5.02)**
  2. ติดตั้งม็อดต้นฉบับ **[Gwent Remake](https://www.nexusmods.com/witcher3/mods/16026)** (อ้างอิงเวอร์ชัน `0.2.0-beta`)
  3. ติดตั้งม็อดแปลภาษาไทยสำหรับเวอร์ชัน **Remastered 5.02** — แนะนำ **[ThaiW3Setup](https://github.com/FordenHillson/ThaiW3Setup)** (หรือม็อดแปลไทย/ฟอนต์ไทย 5.02 อื่นที่ใช้ช่องภาษา English)
  4. ตั้งค่าภาษาข้อความในเกมเป็น **English** (หรือตัวเลือก **ภาษาไทย** ในช่อง English ของ ThaiW3Setup)

## เครื่องมือประกอบในโปรเจกต์ (Bundled Tools)

1. **W3Strings Localization CLI (`w3strings.cmd` / `tools/w3strings_cli.py` และ `tools/w3strings_tool/`)**
   - เครื่องมือ Python 3 (ใช้ไลบรารีมาตรฐาน ไม่ต้องติดตั้งแพ็กเกจเพิ่ม) สำหรับแกะไฟล์ `.w3strings` (`extract`), ดูสถิติความคืบหน้า (`stats`), ซิงก์คำแปลกับ Google Sheet ทั้งสองทาง (`pull-sheet`, `push-sheet`), ส่งออก/นำเข้าชุดคำแปลแบบ JSON Batch สำหรับช่วยแปล (`export-batches`, `import-batches`), ตรวจสอบ Tag และ Placeholder (`validate`), แพ็กไฟล์ `.w3strings` v164 UTF-8 (`pack`) และสร้างไฟล์ `.zip` พร้อม Manifest สำหรับ Nexus Mods (`release`)
2. **Gwent Font Patcher (`tools/gwent_font_patch/`)**
   - เครื่องมือภาษา Rust (`gwent-font-patch` และ `verify_patch`) สำหรับแก้ไขไฟล์ Flash UI (`deck_builder.redswf`, `gwint_game.redswf`) ใน `blob0.bundle` ให้เปลี่ยนไปใช้ฟอนต์กลางของเกม (`$NormalFont`, `$BoldFont`, `$ItalicFont` จาก `gfxfontlib.swf`) และตรวจสอบความสมบูรณ์ของโครงสร้าง CR2W / CRC
3. **ชุดข้อมูลคำแปล เอกสารเผยแพร่ และชุดทดสอบ (`translations/`, `extracted/`, `nexus/`, `tests/`)**
   - ไฟล์ `.csv` คำแปลแยก 7 หมวดหมู่ พร้อมอภิธานศัพท์ชื่อการ์ด (`GLOSSARY_Card_Names.csv`), เทมเพลตหน้าม็อด BBCode / ข้อมูลเวอร์ชันสำหรับ Nexus Mods และชุดทดสอบอัตโนมัติด้วย `unittest`

---

## ลิงก์ Google Sheet สำหรับแปลภาษา

- **Google Sheet**: https://docs.google.com/spreadsheets/d/1cblcYSLd6hcA_YTY4ikoycM_BThh9trTEuzDKm2acx4/edit
- **จำนวนข้อความทั้งหมด**: **4,386 รายการ** แบ่งเป็น 8 แท็บ:
  1. `Overview` — Dashboard สรุปความคืบหน้าอัตโนมัติ + กฎการแปล Tag/Placeholder
  2. `1_Keywords` (159) — ชื่อและคำอธิบาย Keyword (แนะนำให้แปลแท็บนี้ก่อนเพื่อยึดคำศัพท์กลาง)
  3. `2_Categories_Factions` (81) — Row Effects, Card Categories/Tags, Factions & Lore
  4. `3_UI_Settings` (500) — UI ในเกม, Deck Builder, ตัวกรอง, แบนเนอร์, หน้า Settings, Starter Decks, Balance Council
  5. `4_Status_Effects` (30) — คำอธิบายสถานะพิเศษ / Infused
  6. `5_Card_Names` (1,207) — ชื่อการ์ดทั้งหมด
  7. `6_Card_Abilities` (1,207) — ความสามารถการ์ด (มีคอลัมน์ `Context / Card Name` และ `Tags / Placeholders` แสดงกำกับ)
  8. `7_Card_Lore` (1,202) — บทพูดและคำโปรยเนื้อเรื่องของการ์ด

---

## คำสั่ง CLI (`w3strings.cmd` / `tools/w3strings_cli.py`)

ใช้งานผ่าน PowerShell จากโฟลเดอร์หลักของโปรเจกต์ (ใช้ Python 3 มาตรฐาน ไม่ต้องติดตั้ง library เพิ่ม):

### 1. แกะข้อความจาก `.w3strings`
```powershell
.\w3strings.cmd extract mods\modgwent-remake\content\en.w3strings --out-dir extracted
```
- สร้าง `extracted/all_strings.json`, `extracted/all_strings.csv` และไฟล์ CSV แยกตามแท็บใน `extracted/sheets/`

### 2. ดูสรุปจำนวนข้อความ / ความคืบหน้า
```powershell
.\w3strings.cmd stats extracted\all_strings.json
# หรือดูความคืบหน้าจากโฟลเดอร์ CSV ที่ดาวน์โหลดมาจาก Google Sheet:
.\w3strings.cmd stats translations\
```

### 3. ตรวจสอบความถูกต้องของ Tag และ Placeholder
```powershell
.\w3strings.cmd validate --source extracted\all_strings.json --translated translations\
```
- ตรวจ `{Placeholder}` (เช่น `{Damage}`, `{Boost}`, `{0}`) ว่าครบและสะกดตรง case
- ตรวจ `<keyword>...</keyword>` ว่าเปิด-ปิดครบและจำนวนตรงกับต้นฉบับ
- แจ้งเตือนหากจำนวน `<br>` ต่างจากต้นฉบับ

### 4. แพ็กคำแปลภาษาไทยกลับเป็น `en.w3strings` (v164 UTF-8)
```powershell
.\w3strings.cmd pack --source extracted\all_strings.json --translated translations\ --out dist\mod0000_GwentRemake_Thai\content\en.w3strings --fallback-en
```
- `--fallback-en` จะใช้ข้อความภาษาอังกฤษต้นฉบับสำหรับแถวที่ยังไม่ได้แปล (สามารถทดลองเปิดเล่นในเกมได้ทันทีแม้ยังแปลไม่ครบ 100%)
- **การตัดบรรทัดภาษาไทย (`--thai-wrap`):**
  - `--thai-wrap none` (**ค่าเริ่มต้น / Universal**): ไม่แทรกอักขระซ่อนใดๆ ปลอดภัย **0 สี่เหลี่ยม** กับม็อดฟอนต์ไทยทุกเจ้า (ทั้ง **ThaiW3Setup** และม็อดฟอนต์ไทยจาก Nexus/w3tu)
  - `--thai-wrap hair` (**สำหรับ ThaiW3Setup**): ตัดคำด้วย PyThaiNLP แล้วแทรก **U+200A (Hair Space)** + **U+00A0 หน้า `ๆ`** ให้ตรงกับฟอนต์ของ ThaiW3Setup เพื่อให้ Scaleform ตัดบรรทัดตามคำได้เนียน (ต้องติดตั้ง `pip install -r requirements.txt` และห้ามใช้กับม็อดฟอนต์ไทยเจ้าอื่นที่ไม่มี glyph `U+200A`)

### 5. สร้างแพ็กเกจ `.zip` สำหรับอัปโหลดขึ้น Nexus Mods
```powershell
# 1) สำหรับผู้ใช้ ThaiW3Setup (สร้างไฟล์ *_ThaiWrap.zip)
.\w3strings.cmd release --fallback-en --thai-wrap hair

# 2) แบบ Universal สำหรับม็อดแปลไทย 5.02 ตัวอื่น (สร้างไฟล์ *.zip)
.\w3strings.cmd release --fallback-en
```
- อ่านค่าจาก [mod_meta.json](nexus/mod_meta.json) → ตรวจสอบ Tag/Placeholder → แพ็ก `en.w3strings` และหากมี `blob0.bundle` + `metadata.store` ใน `dist\mod0000_GwentRemake_Thai\content\` จะแพ็กรวมทั้งหมดลงไฟล์ `.zip` (โครงสร้าง `mods/mod0000_GwentRemake_Thai/content/` รองรับทั้ง **Vortex**, **TW3MM**, และ **Manual**) พร้อมไฟล์ `.manifest.json` ที่มี SHA-256 และตารางความคืบหน้า BBCode

### 6. ซิงก์คำแปลกับ Google Sheet (สองทาง) และจัดการชุดแปล Batch

การซิงก์ใช้ `gsheets` CLI ที่ต้องมีใน `PATH` (ติดตั้งและล็อกอินด้วย `gsheets auth login` ก่อน) โดยทั้งสองคำสั่งอ่าน Spreadsheet ID จาก `extracted/sheet_info.json` หรือส่งผ่าน `--sheet-id`

```powershell
# ดึงจาก Google Sheet -> translations/ (ทุกแท็บ หรือระบุแท็บ)
.\w3strings.cmd pull-sheet
.\w3strings.cmd pull-sheet --tab 1_Keywords

# ส่งจาก translations/ -> Google Sheet (ทุกแท็บ หรือระบุแท็บ)
.\w3strings.cmd push-sheet --dry-run --tab 1_Keywords
.\w3strings.cmd push-sheet --tab 1_Keywords
.\w3strings.cmd push-sheet
```
- `push-sheet` เขียนทับข้อมูลทั้งแท็บในช่วง `A:H` (รวมหัวตาราง) ด้วยไฟล์ `translations/<tab>.csv` ในเครื่อง โดยแบ่งส่งทีละ 350 แถว ใช้ `--dry-run` เพื่อดูจำนวนแถวและความคืบหน้าของไฟล์ที่จะส่งโดยไม่เขียนลง Sheet และใช้ `--sheet-id` เพื่อระบุ Spreadsheet อื่นชั่วคราว
- คำสั่ง `pull-sheet` และ `push-sheet` ใช้ `--tab` ซ้ำได้หรือคั่นด้วยจุลภาค (เช่น `--tab 1_Keywords,3_UI_Settings`)
- **วิธีซิงก์สองทางที่ปลอดภัย**: ถ้ามีการแก้ทั้งในเครื่องและบน Sheet ให้ `pull-sheet --tab <แท็บ>` ก่อนเพื่อดูเวอร์ชันล่าสุด แล้วจึงแก้ไฟล์ใน `translations/` และ `push-sheet --tab <แท็บ>` กลับขึ้นไป (เช่น แท็บ `1_Keywords` ที่ผ่านการรีวิวบน Sheet ต้องดึงมาก่อน ไม่เขียนทับด้วยไฟล์เก่า)

```powershell
# ส่งออกข้อความที่ยังไม่ได้แปลเป็นไฟล์ JSON batch (เช่น หมวด 1_Keywords)
.\w3strings.cmd export-batches --tab 1_Keywords

# นำเข้าไฟล์ JSON batch ที่แปลแล้วกลับเข้า translations/
.\w3strings.cmd import-batches batches\1_Keywords\translated
```

---

## แพตช์ฟอนต์ภาษาไทยสำหรับ Gwent Remake (`tools/gwent_font_patch`)

เนื่องจากไฟล์ UI ของ Gwent Remake (`deck_builder.redswf`, `gwint_game.redswf`) เดิมฝังฟอนต์ที่ไม่มีตัวอักษรไทยไว้ในไฟล์เอง เครื่องมือ `gwent-font-patch` จึงทำหน้าที่เชื่อม TextField และ ActionScript (`DoABC`) ของทั้ง 2 ไฟล์เข้ากับฟอนต์กลางของเกม (`gfxfontlib.swf` → `$NormalFont`, `$BoldFont`, `$ItalicFont` จาก `fonts_en.redswf`) โดยคง `Untitled1` (ตัวเลขพลังการ์ด) ไว้เหมือนเดิม และไม่แพ็ก `fonts_en.redswf` ซ้ำ:
- เปลี่ยนฟอนต์ใน **ThaiW3Setup** หรือใช้ม็อดฟอนต์ไทยเจ้าใด ฟอนต์ในหน้า Gwent Remake จะเปลี่ยนตามอัตโนมัติโดยไม่ชนกัน

```powershell
cd tools/gwent_font_patch
cargo build --release --bin gwent-font-patch --bin verify_patch

# สร้าง blob0.bundle + metadata.store ลงโฟลเดอร์เดียวกับ en.w3strings (build ได้อิสระบนทุกเครื่อง)
.\target\release\gwent-font-patch.exe `
  --out-dir "..\..\dist\mod0000_GwentRemake_Thai\content" `
  --game-dir "C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3"

# ตรวจสอบโครงสร้าง CR2W / CRC / font bindings
.\target\release\verify_patch.exe "..\..\dist\mod0000_GwentRemake_Thai\content\blob0.bundle"

# ตรวจสอบความพร้อมของเครื่อง (ไฟล์ม็อด 3 ไฟล์, mods.settings, ฟอนต์ไทย และรองรับ U+200A หรือไม่)
.\target\release\gwent-font-patch.exe --diagnose --game-dir "C:\Program Files (x86)\Steam\steamapps\common\The Witcher 3"
```

---

## โครงสร้างโปรเจกต์

- `tools/` — เครื่องมือ CLI (`w3strings_cli.py`, `w3strings_tool/` ได้แก่ `codec.py`, `categorizer.py`, `validator.py`, `packager.py`, `batches.py`) และ Rust tool (`tools/gwent_font_patch/`) สำหรับแพตช์ฟอนต์หน้า UI ของ Gwent Remake ให้เชื่อมกับ `gfxfontlib.swf` กลางของเกม
- `extracted/` — ข้อความที่แกะออกมาจาก `en.w3strings` ต้นฉบับ (`all_strings.json`, `sheets/*.csv`)
- `translations/` — โฟลเดอร์เก็บไฟล์ `.csv` คำแปลจาก Google Sheet (`1_Keywords.csv` ถึง `7_Card_Lore.csv`) และ `GLOSSARY_Card_Names.csv`
- `batches/` — โฟลเดอร์ชั่วคราวสำหรับส่งออก/นำเข้าชุดแปลแบบ JSON Batch
- `tests/` — ชุดทดสอบอัตโนมัติ (`test_w3strings.py`) สำหรับตรวจสอบ codec, validator และ packager
- `nexus/` — ไฟล์เตรียมเผยแพร่ขึ้น Nexus Mods:
  - [mod_meta.json](nexus/mod_meta.json) — ข้อมูลเวอร์ชัน, ชื่อม็อด, ชื่อโฟลเดอร์, Nexus Mod ID ต้นฉบับ
  - [DESCRIPTION.bbcode](nexus/DESCRIPTION.bbcode) — คำอธิบายหน้าม็อดภาษาไทย+อังกฤษแบบ BBCode พร้อมวางบน Nexus
  - [CHANGELOG.md](nexus/CHANGELOG.md) — บันทึกการเปลี่ยนแปลงแต่ละเวอร์ชัน
  - [PERMISSIONS_CHECKLIST.md](nexus/PERMISSIONS_CHECKLIST.md) — เช็กลิสต์ก่อนกด Publish บน Nexus Mods
  - `images/` — โฟลเดอร์เก็บรูปปก/ภาพตัวอย่าง (ดูรายการใน `nexus/images/README.md`)
- `dist/` & `release/` — ผลลัพธ์ไฟล์ม็อดและ `.zip` สำหรับอัปโหลด (ไม่ถูก commit ขึ้น Git)

---

## ขั้นตอนนำไฟล์แปลจาก Google Sheet ไปทดสอบ / เผยแพร่

1. ดึงคำแปลล่าสุดด้วย `.\w3strings.cmd pull-sheet` หรือดาวน์โหลดแต่ละแท็บ (`1_Keywords` ถึง `7_Card_Lore`) จาก Google Sheet เป็น `.csv` (File → Download → Comma-separated values) เก็บไว้ในโฟลเดอร์ `translations/` *(หรือสั่งให้ผู้ช่วย AI ดึงจาก Google Sheet แล้วรัน `release` ให้โดยตรงก็ได้)* หากแก้คำแปลในเครื่องและต้องการอัปเดตกลับขึ้น Google Sheet ให้รัน `.\w3strings.cmd push-sheet --tab <แท็บ>`
2. รัน `.\w3strings.cmd validate --source extracted\all_strings.json --translated translations\` และ `.\w3strings.cmd release --fallback-en`
3. คัดลอกโฟลเดอร์ `dist\mod0000_GwentRemake_Thai` ไปวางใน `<โฟลเดอร์เกม The Witcher 3>\mods\` (ใช้ร่วมกับม็อดฟอนต์ภาษาไทยของเกม เพื่อให้แสดงผลสระและวรรณยุกต์ภาษาไทยได้ถูกต้อง) หรือนำ `.zip` ใน `release/` ไปอัปโหลดขึ้น Nexus Mods ตาม [PERMISSIONS_CHECKLIST.md](nexus/PERMISSIONS_CHECKLIST.md)

---

## กฎสำคัญเวลาแปลใน Google Sheet

- **ห้ามแก้คอลัมน์ A (`String ID`)** — ใช้จับคู่ตอนแพ็กกลับเข้าเกม
- **ห้ามแปลหรือลบ `{...}`** เช่น `{Damage}`, `{Boost}`, `{MaxTargets}`, `{0}`
- **คง `<keyword>...</keyword>` ไว้เสมอ** — แปลเฉพาะคำข้างในแท็กให้ตรงกับแท็บ `1_Keywords`
- **คง `<br>` ไว้** สำหรับการขึ้นบรรทัดใหม่

---

## ทดสอบชุดทดสอบอัตโนมัติ

```powershell
python -m unittest discover -s tests -v
```
