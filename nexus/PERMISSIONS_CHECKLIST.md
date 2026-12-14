# Nexus Mods Upload & Permissions Checklist

เช็กลิสต์ก่อนอัปโหลดม็อดขึ้น **Nexus Mods** (The Witcher 3: Wild Hunt)

## 1. ตรวจสอบสิทธิ์จากม็อดต้นฉบับ (Permissions)
- เปิดหน้าม็อดต้นฉบับ: https://www.nexusmods.com/witcher3/mods/16026
- กดดูแท็บ **Permissions and credits** ของผู้สร้าง Gwent Remake
- เนื่องจากไฟล์ `.zip` ของเรามีทั้ง `en.w3strings` และไฟล์ UI ที่แพตช์เชื่อมฟอนต์กลาง (`deck_builder.redswf`, `gwint_game.redswf` ใน `blob0.bundle`) ควรตรวจสอบเงื่อนไขและขออนุญาตผู้สร้างม็อดต้นฉบับก่อนเผยแพร่ไฟล์ที่ดัดแปลง `.redswf` พร้อมให้เครดิตลิงก์กลับไปยัง Mod #16026 อย่างชัดเจน

## 2. การตั้งค่าหน้า Mod บน Nexus Mods
- **Mod Title**: `Gwent Remake - Thai Translation`
- **Category**: `Translations`
- **Game Version / Tags**: `Next-Gen (4.04)`, `Thai`, `Translation`
- **Requirements**:
  - เพิ่ม `Gwent Remake` (Nexus ID `16026`) เป็น **Required**
  - ระบุใน Description ว่าต้องใช้ร่วมกับม็อดฟอนต์ภาษาไทยสำหรับ Witcher 3 Next-Gen

## 3. การตั้งค่าไฟล์อัปโหลด (Files Tab)
- ใช้ไฟล์ `.zip` ที่สร้างจากคำสั่ง:
  ```powershell
  .\w3strings.cmd release --fallback-en
  ```
- ตรวจสอบโครงสร้างภายใน `.zip` (ต้องเห็น `mods/mod0000_GwentRemake_Thai/content/en.w3strings` และ `blob0.bundle` + `metadata.store` เมื่อสร้างแพตช์ฟอนต์ไว้ใน `dist/`)
- ตั้ง **File Version** ให้ตรงกับ `version` ใน [mod_meta.json](mod_meta.json)
- เลือกหมวด **Main Files**
- คัดลอกเนื้อหาจาก [DESCRIPTION.bbcode](DESCRIPTION.bbcode) (พร้อมอัปเดตตัวเลขความคืบหน้าจาก `release/*.manifest.json`) และ [CHANGELOG.md](CHANGELOG.md) ไปวาง

## 4. ตรวจซ้ำก่อนกด Publish
- [ ] `.\w3strings.cmd validate --source extracted\all_strings.json --translated translations\` ผ่าน 0 errors
- [ ] ทดสอบเปิดเกมจริง: ชื่อการ์ด, ความสามารถ, `<keyword>`, `<br>` และหน้า Mod Settings แสดงผลภาษาไทยครบไม่เป็นสี่เหลี่ยม/ภาษาต่างดาว
- [ ] อัปโหลดรูปภาพหน้าปกและภาพตัวอย่างในแท็บ Media (ดูรายการแนะนำใน `nexus/images/README.md`)
