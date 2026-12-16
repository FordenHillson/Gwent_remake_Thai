# Changelog

## [0.1.1] - 2026-12-16
### Changed
- อัปเดตคำแปลจาก Google Sheet แท็บ `1_Keywords` (159 รายการ) พร้อมสถานะและบันทึกการรีวิว
- ปรับปรุงเครื่องมือซิงก์ Google Sheet ให้ทำงานได้ทั้งสองทาง (`pull-sheet` / `push-sheet`) และใช้ `gsheets` จาก `PATH` เท่านั้น

## [0.1.0] - 2026-12-15
### Added
- รวมม็อดเป็นโฟลเดอร์เดียว `mod0000_GwentRemake_Thai` (`en.w3strings` + `blob0.bundle` + `metadata.store`) สำหรับ **Gwent Remake v0.2.0-beta** (The Witcher 3 Next-Gen v4.04)
- แปลข้อความครบทั้ง **4,386 รายการ** (1,207 การ์ด) ครอบคลุมข้อความใหม่ของ 0.2.0: UI Balance Council, ตัวเลือก Balance Council, Blessing ใหม่ (Temperance, Charity, Diligence, Kindness, Patience, Humility), สถานะพิเศษใหม่ และชื่อการ์ด/เนื้อเรื่องที่เพิ่มเข้ามา
- รองรับการติดตั้งผ่าน Vortex, The Witcher 3 Mod Manager (TW3MM) และ Manual โดยใช้ลำดับโหลดทับม็อดต้นฉบับอัตโนมัติ
- เชื่อม UI ของ `deck_builder.redswf` และ `gwint_game.redswf` เข้ากับฟอนต์กลางของเกม (`gfxfontlib.swf`: `$NormalFont`, `$BoldFont`, `$ItalicFont`) โดยคงตัวเลขการ์ด (`Untitled1`) ไว้ และไม่แพ็ก `fonts_en.redswf` ทับม็อดฟอนต์อื่น ทำให้เปลี่ยนฟอนต์ตาม `ThaiW3Setup` หรือม็อดฟอนต์ไทยใด ๆ ได้อัตโนมัติ
- เพิ่มเครื่องมือ Rust `tools/gwent_font_patch` พร้อมตัวตรวจสอบ `verify_patch` และรองรับการแพ็กครบทั้ง 3 ไฟล์ใน `w3strings.cmd release`
