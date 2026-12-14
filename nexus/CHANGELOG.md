# Changelog

## [0.1.0] - Unreleased
### Added
- รวมม็อดเป็นโฟลเดอร์เดียว `mod0000_GwentRemake_Thai` (`en.w3strings` + `blob0.bundle` + `metadata.store`) สำหรับ **Gwent Remake v0.1.2-beta** (The Witcher 3 Next-Gen v4.04)
- รองรับการติดตั้งผ่าน Vortex, The Witcher 3 Mod Manager (TW3MM) และ Manual โดยใช้ลำดับโหลดทับม็อดต้นฉบับอัตโนมัติ
- เชื่อม UI ของ `deck_builder.redswf` และ `gwint_game.redswf` เข้ากับฟอนต์กลางของเกม (`gfxfontlib.swf`: `$NormalFont`, `$BoldFont`, `$ItalicFont`) โดยคงตัวเลขการ์ด (`Untitled1`) ไว้ และไม่แพ็ก `fonts_en.redswf` ทับม็อดฟอนต์อื่น ทำให้เปลี่ยนฟอนต์ตาม `ThaiW3Setup` หรือม็อดฟอนต์ไทยใด ๆ ได้อัตโนมัติ
- เพิ่มเครื่องมือ Rust `tools/gwent_font_patch` พร้อมตัวตรวจสอบ `verify_patch` และรองรับการแพ็กครบทั้ง 3 ไฟล์ใน `w3strings.cmd release`
