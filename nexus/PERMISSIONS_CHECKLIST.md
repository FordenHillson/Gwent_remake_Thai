# Nexus Mods Upload & Publishing Guide (`nexus/`)

คู่มือและเช็กลิสต์สำหรับเตรียมข้อมูลและอัปโหลดม็อดขึ้น **Nexus Mods** (The Witcher 3: Wild Hunt — Remastered 5.02)

## 1. ตรวจสอบสิทธิ์จากม็อดต้นฉบับ (Permissions)
- เปิดหน้าม็อดต้นฉบับ: https://www.nexusmods.com/witcher3/mods/16026
- กดดูแท็บ **Permissions and credits** ของผู้สร้าง Gwent Remake (**x4lva**)
- เนื่องจากไฟล์ `.zip` ของเรามีทั้ง `en.w3strings` และไฟล์ UI ที่แพตช์เชื่อมฟอนต์กลาง (`deck_builder.redswf`, `gwint_game.redswf` ใน `blob0.bundle`) ควรตรวจสอบเงื่อนไขและขออนุญาตผู้สร้างม็อดต้นฉบับก่อนเผยแพร่ไฟล์ที่ดัดแปลง `.redswf` พร้อมให้เครดิตลิงก์กลับไปยัง Mod #16026 อย่างชัดเจน

## 2. การตั้งค่าหน้า Mod บน Nexus Mods (Details & Requirements)
- **Mod Title**: `Gwent Remake - Thai Translation`
- **Category**: `Translations`
- **Game Version / Tags**: `Remastered (5.02)`, `Thai`, `Translation`
- **Brief Overview / Short Description** *(ก๊อปปี้ไปวางในช่องสรุปสั้นบนหน้า Nexus)*:
  ```text
  ม็อดแปลภาษาไทยครบ 100% (4,386 ข้อความ / 1,207 การ์ด) พร้อมแพตช์เชื่อมฟอนต์ไทยอัตโนมัติสำหรับ Gwent Remake บน The Witcher 3 Remastered 5.02 (แนะนำใช้คู่กับ ThaiW3Setup)
  Complete 100% Thai translation (4,386 strings) with runtime Thai font binding for Gwent Remake on Witcher 3 Remastered 5.02.
  ```
- **Requirements Settings**:
  - **Nexus Mods Requirements**: เพิ่ม `Gwent Remake` (Nexus ID `16026`) เป็น **Required**
  - **Off-site Requirements**:
    - **Name**: `ThaiW3Setup (Recommended Thai Mod for Remastered 5.02)`
    - **URL**: `https://github.com/FordenHillson/ThaiW3Setup`
    - **Notes**: `แนะนำสำหรับตัวเกม Remastered 5.02 (หรือม็อดแปลไทย 5.02 อื่นที่ใช้ช่องภาษา English)`

## 3. การสร้างและตั้งค่าไฟล์อัปโหลด (Files Tab — อัปโหลด 2 ตัวเลือก)

สร้างไฟล์ `.zip` ทั้ง 2 รูปแบบจากโฟลเดอร์หลักของโปรเจกต์:
```powershell
# 1) สำหรับผู้ใช้ ThaiW3Setup (สร้างไฟล์ *_ThaiWrap.zip)
.\w3strings.cmd release --fallback-en --thai-wrap hair

# 2) แบบ Universal สำหรับม็อดแปลไทย 5.02 ตัวอื่น (สร้างไฟล์ *.zip)
.\w3strings.cmd release --fallback-en
```

ตรวจสอบโครงสร้างภายใน `.zip` ทั้งคู่ (ต้องเห็น `mods/mod0000_GwentRemake_Thai/content/` ครบ 3 ไฟล์: `en.w3strings`, `blob0.bundle`, `metadata.store`) และตั้ง **File Version** ให้ตรงกับ `version` ใน [mod_meta.json](mod_meta.json)

### ไฟล์ที่ 1: สำหรับผู้ใช้ ThaiW3Setup (แนะนำ)
- **File**: `release/GwentRemake_Thai_v<version>_for_GR0.2.0_ThaiWrap.zip`
- **File Display Name**: `Gwent Remake - Thai Translation (For ThaiW3Setup - Recommended)`
- **Category**: `Main Files`
- **File Description** *(ก๊อปปี้วางในช่องคำอธิบายไฟล์บน Nexus)*:
  ```text
  [เลือกติดตั้งเพียง 1 ไฟล์เท่านั้น] สำหรับผู้ที่ติดตั้งม็อดภาษาไทยด้วย ThaiW3Setup (Remastered 5.02) โดยเฉพาะ — รองรับการตัดคำภาษาไทยขึ้นบรรทัดใหม่สวยงาม (ห้ามใช้กับม็อดฟอนต์ไทยเจ้าอื่น เพราะจะขึ้นสี่เหลี่ยม □ คั่นระหว่างคำ)

  [Install ONE file only] Recommended for ThaiW3Setup users (includes Thai word-wrap spacing). Do NOT use with other Thai font mods.
  ```

### ไฟล์ที่ 2: แบบ Universal (สำหรับม็อดแปลไทย 5.02 ตัวอื่น)
- **File**: `release/GwentRemake_Thai_v<version>_for_GR0.2.0.zip`
- **File Display Name**: `Gwent Remake - Thai Translation (Universal - For Other 5.02 Thai Mods)`
- **Category**: `Main Files`
- **File Description** *(ก๊อปปี้วางในช่องคำอธิบายไฟล์บน Nexus)*:
  ```text
  [เลือกติดตั้งเพียง 1 ไฟล์เท่านั้น] เวอร์ชันมาตรฐาน (Universal) สำหรับผู้ใช้ม็อดแปลไทย / ฟอนต์ไทย Remastered 5.02 ตัวอื่น (ที่ใช้ช่องภาษา English) ไม่มีอักขระตัดคำพิเศษ ปลอดภัยไม่ขึ้นสี่เหลี่ยมคั่นคำ (ผู้ใช้ ThaiW3Setup ก็สามารถใช้ไฟล์นี้ได้เช่นกัน)

  [Install ONE file only] Universal plain UTF-8 build for other Remastered 5.02 Thai font mods on the English slot (safe for all fonts, also works with ThaiW3Setup).
  ```

- คัดลอกเนื้อหาหน้าม็อดจาก [DESCRIPTION.bbcode](DESCRIPTION.bbcode) และบันทึกการเปลี่ยนแปลงจาก [CHANGELOG.md](CHANGELOG.md) ไปวางในหน้า Nexus Mods

## 4. ตรวจซ้ำก่อนกด Publish
- [ ] `.\w3strings.cmd validate --source extracted\all_strings.json --translated translations\` ผ่าน 0 errors
- [ ] รัน `python -m unittest discover -s tests -v` ผ่านครบทุกเทสต์
- [ ] ทดสอบเปิดเกมจริง (Remastered 5.02 + Gwent Remake + ThaiW3Setup): ชื่อการ์ด, ความสามารถ, `<keyword>`, `<br>` และหน้า Mod Settings แสดงผลภาษาไทยครบไม่เป็นสี่เหลี่ยม/ภาษาต่างดาว
- [ ] อัปโหลดรูปภาพหน้าปกและภาพตัวอย่างในแท็บ Media (ดูรายการแนะนำใน `nexus/images/README.md`)
