# Handoff — Gwent Remake Thai translation

อัปเดตล่าสุด: 14 ธ.ค. 2026 · สาขา `freebuff/964fa49f356f34e9cfad882c` · commit `c7fb488`

ไฟล์นี้สรุปสถานะไว้ให้ session ถัดไปทำงานต่อได้ทันที

---

## 1. สถานะปัจจุบัน

| แท็บ | ทั้งหมด | แปลแล้ว | สถานะ |
|---|---|---|---|
| 1_Keywords | 159 | **159** | เสร็จ (สถานะ Review) |
| 2_Categories_Factions | 81 | 0 | ยังไม่เริ่ม |
| 3_UI_Settings | 153 | 0 | ยังไม่เริ่ม |
| 4_Status_Effects | 16 | 0 | ยังไม่เริ่ม |
| 5_Card_Names | 1193 | 0 | ยังไม่เริ่ม |
| 6_Card_Abilities | 1193 | 0 | ยังไม่เริ่ม |
| 7_Card_Lore | 1188 | 0 | ยังไม่เริ่ม |
| **รวม** | **3983** | **159** | 4.0% |

- `validate` ล่าสุด: **159/3983, 0 error, 0 warning**
- ไฟล์งานหลัก: `translations/1_Keywords.csv`
- ไฟล์แปลแยกชุด: `batches/1_Keywords/translated/1_Keywords_batch_01..13.json`
- **ยังไม่เคยรัน `pack`** และ **ยังไม่เคยทดสอบในเกม** — อย่ากล่าวอ้างว่าทดสอบแล้ว

## 2. คำสั่งที่ใช้จริง (คัดลอกได้เลย)

```bash
# นำเข้าชุดแปล (ใช้ --overwrite ถ้าแถวนั้นมีข้อความแล้ว)
python3 tools/w3strings_cli.py import-batches batches/1_Keywords/translated/1_Keywords_batch_03.json \
  --translated translations --source extracted/all_strings.json [--overwrite]

# ตรวจทั้งโปรเจกต์
python3 tools/w3strings_cli.py validate --source extracted/all_strings.json --translated translations/

# ดูความคืบหน้า (ต้องส่งโฟลเดอร์ ไม่รับไฟล์ CSV)
python3 tools/w3strings_cli.py stats translations/

# สร้างชุดงานสำหรับแท็บที่ยังไม่มี
python3 tools/w3strings_cli.py export-batches --help
```

ข้อควรระวัง
- ใช้ `python3` (ไม่มี `python`), `w3strings.cmd` เป็น PowerShell
- `stats` ไม่รับ path ไฟล์ CSV (`Unsupported path for stats`)
- `import-batches` ไม่ทับแถวที่มีข้อความอยู่แล้ว เว้นแต่ใส่ `--overwrite`
- CSV ของ `translations/` เป็น UTF-8 มี BOM และขึ้นบรรทัด CRLF — แก้ด้วย Python `csv` ไม่ใช่มือ

## 3. glossary (สำคัญที่สุดของงานนี้)

- `glossary_reference` มี **107 คำ** และเหมือนกันทุกไฟล์: batch 13 ไฟล์ + `translated/` 13 ไฟล์
- บล็อกเดียวกันอยู่ใน `batches/1_Keywords/PROMPT.txt` ท้ายไฟล์
- ถ้าเพิ่มคำใหม่ในแท็บถัดไป **ต้องอัปเดตทั้ง 26 ไฟล์ + PROMPT.txt** (ยังไม่ได้รวมเป็นไฟล์เดียว)

คำที่ตัดสินใจแล้วและห้ามเปลี่ยนโดยไม่คุยกันก่อน

| อังกฤษ | ไทย | หมายเหตุ |
|---|---|---|
| Assimilate | ดูดซับ | แยกจาก Consume |
| Consume | กลืนกิน | |
| Create | สร้าง | |
| Spawn | เสก | ต่างจาก Summon |
| Summon | อัญเชิญ | |
| Devotion | ศรัทธา | |
| Zeal | มุ่งมั่น | คนละคำกับ Devotion |
| Resilience | คงทน | |
| Vitality | ชีวิตชีวา | |
| Syndicate | ซินดิเคต | |
| Chapter / Prologue / Scenario | บท / บทนำ / แผนการณ์ | แก้จากภาษารัสเซียที่ค้างอยู่ |
| Battlefield, Board | สนาม | ไม่ใช้ "กระดาน" หรือ "สนามรบ" |
| Deck | สำรับ | ไม่ใช้ "เด็ค" |
| Graveyard | สุสาน | |
| Spying | สอดแนม | "สถานะสอดแนม" ไม่ใช่ "ถูกสอดแนม" |
| Melee / Ranged row | แถวระยะประชิด / แถวระยะไกล | |
| Boost | เพิ่มพลัง | Charge = สะสมพลัง |
| Damage | ความเสียหาย | "สร้างความเสียหาย N หน่วย" |

รูปแบบประโยคที่ใช้ตลอด
- เงื่อนไขความสามารถ: `เงื่อนไขความสามารถที่กำหนดให้...`
- ใช้เลขหลัก: "1 ใบ", "2 ใบ", "3 หน่วย" (ไม่ใช้ หนึ่ง/สอง)
- "เมื่อเริ่มเทิร์นของเจ้าของ", "เมื่อจบเทิร์นของเจ้าของ" (ไม่ใส่ "ยูนิต" ต่อท้าย)
- "ถูกลบ" สำหรับ Remove, "ถูกเนรเทศ" สำหรับ Banish, "ถูกทำลาย" สำหรับ Destroy

## 4. งานที่ควรทำต่อ (เรียงตามความคุ้มค่า)

1. **รัน `pack` แล้วทดสอบในเกมกับแท็บ 1_Keywords** — ยังไม่รู้ว่าฟอนต์ไทย/สระ/แท็กแสดงถูกไหม. ถ้าพังต้องแก้ระบบก่อนแปลอีก 3,800 แถว
2. **`export-batches` ให้แท็บ 3–7** — ตอนนี้มี manifest แค่ `1_Keywords` จึงแปลต่อไม่ได้
3. แปล `4_Status_Effects` (16) + `3_UI_Settings` (153) — เล็ก ผู้เล่นเห็นก่อน
4. แปล `2_Categories_Factions` (81) — คำที่คำอธิบายการ์ดอ้างถึง
5. แปล `5_Card_Names` (1193) — ฐานคำสำหรับคำอธิบายการ์ด (ต้องมี glossary ชื่อเฉพาะ)
6. แปล `6_Card_Abilities` (1193) — คุณค่าสูงสุดแต่ใหญ่ ต้องรอคำนิ่งก่อน
7. แปล `7_Card_Lore` (1188) — เรื่องเล่า ไม่กระทบการเล่น ทำท้ายสุด
8. รวม glossary เป็นไฟล์เดียว (ตอนนี้ซ้ำ 26 ที่)
9. ตกลงขั้นตอนรีวิว: ทุกแถวยังเป็น `Review` ยังไม่มีแถวไหนเป็น `Done`

## 5. Git

- commit `c7fb488` "Translate all 159 rows of 1_Keywords and unify the Thai glossary" push ขึ้นสาขาแล้ว
- **ยังไม่ได้เปิด PR** — ยังไม่ได้ merge เข้า `main`; ลิงก์ compare พร้อมหัวข้อ/คำอธิบายถูกส่งให้ผู้ใช้ในแชตแล้ว
- Git identity ตั้งเฉพาะ repo นี้: `FordenHillson <FordenHillson@users.noreply.github.com>` (ไม่แตะค่า global)
- ยังไม่มี `gh` CLI และไม่มี token ในเครื่อง — เปิด PR ผ่านหน้าเว็บเท่านั้น

## 6. กติกาการทำงานที่ตกลงกัน

- ผู้ช่วยแปลเอง ไม่ใช้ API AI
- ห้ามแก้ `string_id`, `sub_type`, `context`, `en_text`
- คง `{Placeholder}`, `<keyword>...</keyword>`, `<br>` ไว้เหมือนเดิม
- ข้อความรัสเซียที่ค้าง: แปลความหมาย + ใส่หมายเหตุใน `Notes` (ทำแล้วที่ 10003695, 10003782, 10003801)
- ยังไม่ได้ทดสอบในเกม ห้ามสรุปว่าใช้งานได้จริง
