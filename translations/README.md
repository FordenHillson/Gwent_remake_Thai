# โฟลเดอร์เก็บไฟล์แปลภาษาไทย (`translations/`)

วางไฟล์ `.csv` ที่ดาวน์โหลดจาก Google Sheet (แท็บ `1_Keywords` ถึง `7_Card_Lore`) ลงในโฟลเดอร์นี้

- `PLAN_Thai_Card_Names.md` — แผนแปลชื่อการ์ดเป็นไทยทั้งระบบ (ถอดเสียง + ลูกเล่นคำ/ปรับคำ)
- `Card_Name_Thai_Dictionary.csv` — พจนานุกรมกลางชื่อการ์ดอังกฤษ → ไทย ที่ใช้ในแผน
- `GLOSSARY_Card_Names.csv` — อภิธานคำต่อท้าย/คำศัพท์ชื่อการ์ด

1. ตรวจสอบความถูกต้องของ Tag (`<keyword>`, `<br>`) และ Placeholder (`{Damage}`, `{Boost}`, ฯลฯ):
   ```powershell
   .\w3strings.cmd validate --source extracted\all_strings.json --translated translations\
   ```
2. สร้างไฟล์ `.zip` พร้อมอัปโหลดขึ้น Nexus Mods (ใน `release/`):
   ```powershell
   .\w3strings.cmd release --fallback-en
   ```
   *(หากแปลครบ 100% แล้ว สามารถตัด `--fallback-en` ออกได้ เพื่อบังคับตรวจว่าไม่มีข้อความตกหล่น)*
