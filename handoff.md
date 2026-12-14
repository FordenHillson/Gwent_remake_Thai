# Handoff — Gwent Remake Thai translation

อัปเดตล่าสุด: 14 ธ.ค. 2026 · สาขา `freebuff/12205240761fd3bf6237310e` · commit `56eb6b3`

ไฟล์นี้สรุปสถานะไว้ให้ session ถัดไปทำงานต่อได้ทันที

---

## 1. สถานะปัจจุบัน

| แท็บ | ทั้งหมด | แปลแล้ว | สถานะ |
|---|---|---|---|
| 1_Keywords | 159 | **159** | เสร็จ (สถานะ Review) |
| 2_Categories_Factions | 81 | **81** | เสร็จ (สถานะ Review) |
| 3_UI_Settings | 153 | **153** | เสร็จ (สถานะ Review) |
| 4_Status_Effects | 16 | **16** | เสร็จ (สถานะ Review) |
| 5_Card_Names | 1193 | 0 | ยังไม่เริ่ม |
| 6_Card_Abilities | 1193 | 0 | ยังไม่เริ่ม |
| 7_Card_Lore | 1188 | 0 | ยังไม่เริ่ม |
| **รวม** | **3983** | **409** | 10.3% |

- `validate` ล่าสุด: **409/3983, 0 error, 0 warning**
- `stats translations/`: 1_Keywords 159/159, 2_Categories_Factions 81/81, 3_UI_Settings 153/153, 4_Status_Effects 16/16 (100%)
- ไฟล์งานหลัก: `translations/1_Keywords.csv`, `translations/3_UI_Settings.csv`, `translations/4_Status_Effects.csv`
- ไฟล์แปลแยกชุด:
  - `batches/1_Keywords/translated/1_Keywords_batch_01..13.json`
  - `batches/2_Categories_Factions/translated/*.json` (9 ไฟล์)
  - `batches/3_UI_Settings/translated/*.json` (16 ไฟล์)
  - `batches/4_Status_Effects/translated/*.json` (2 ไฟล์)
- ทุกแถวที่แปลแล้วมีสถานะ `Review` — **ยังไม่มีแถวไหนเป็น `Done`**
- **ยังไม่เคยรัน `pack`** และ **ยังไม่เคยทดสอบในเกม** — อย่ากล่าวอ้างว่าทดสอบแล้ว

## 2. คำสั่งที่ใช้จริง (คัดลอกได้เลย)

```bash
# สร้างชุดงานสำหรับแท็บที่ยังไม่มี manifest
python3 tools/w3strings_cli.py export-batches --tab 2_Categories_Factions \
  --translated translations --out-dir batches

# นำเข้าชุดแปล (ใช้ --overwrite ถ้าแถวนั้นมีข้อความแล้ว)
python3 tools/w3strings_cli.py import-batches batches/3_UI_Settings/translated/3_UI_Settings_batch_01.json \
  --translated translations --source extracted/all_strings.json [--overwrite]

# ตรวจทั้งโปรเจกต์
python3 tools/w3strings_cli.py validate --source extracted/all_strings.json --translated translations/

# ดูความคืบหน้า (ต้องส่งโฟลเดอร์ ไม่รับไฟล์ CSV)
python3 tools/w3strings_cli.py stats translations/
```

ข้อควรระวัง
- ใช้ `python3` (ไม่มี `python`), `w3strings.cmd` เป็น PowerShell
- `stats` ไม่รับ path ไฟล์ CSV (`Unsupported path for stats`)
- `import-batches` ไม่ทับแถวที่มีข้อความอยู่แล้ว เว้นแต่ใส่ `--overwrite`
- CSV ของ `translations/` เป็น UTF-8 มี BOM และขึ้นบรรทัด CRLF — แก้ด้วย Python `csv` ไม่ใช่มือ
- `git push` ทาง HTTPS ใช้ไม่ได้ (ไม่มี credential) — ใช้ `cloud_git push` แทน

## 3. glossary (สำคัญที่สุดของงานนี้)

- `glossary_reference` มี **107 คำ** ในชุด `1_Keywords`, **79 คำ** ในชุด `3_UI_Settings` และ `4_Status_Effects`
- บล็อก glossary อยู่ในทุกไฟล์ batch + `translated/` + ท้าย `PROMPT.txt` ของแต่ละแท็บ (รวมแล้ว 28 ไฟล์ขึ้นไป)
- ถ้าเพิ่มคำใหม่ **ต้องอัปเดตทุกไฟล์ + PROMPT.txt** (ยังไม่ได้รวมเป็นไฟล์เดียว)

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
| Deathwish | ปณิธานสุดท้าย | |
| Infused | เสริมสถานะ | |
| Coin | เหรียญ | |
| Lock | ล็อก | |
| Mulligan | จั่วแทน | |
| Banish | เนรเทศ | |
| Provision | ค่าจัดสำรับ | ใช้คำเดียวกันทุกที่ (เช่น 10003921) |

ชื่อเฉพาะที่เก็บเป็นภาษาอังกฤษ: `Aen Elle` (10003667), `Gwent Remake` (10003961)

ชื่อเฉพาะในแท็บ 2 (ตัดสินใจรอบนี้ ยังรอรีวิว)

| อังกฤษ | ไทย |
|---|---|
| Monsters | สัตว์ประหลาด |
| Nilfgaard | ไนล์ฟกอร์ด |
| Northern Realms | อาณาจักรเหนือ |
| Scoia'tael | สกอียาเทล |
| Skellige | สเกลลิเก |
| Wild Hunt | การล่าป่า |
| Witcher | วิทเชอร์ |
| Row Effect | ผลแถว |

รูปแบบประโยคที่ใช้ตลอด
- เงื่อนไขความสามารถ: `เงื่อนไขความสามารถที่กำหนดให้...`
- ใช้เลขหลัก: "1 ใบ", "2 ใบ", "3 หน่วย" (ไม่ใช้ หนึ่ง/สอง)
- "เมื่อเริ่มเทิร์นของเจ้าของ", "เมื่อจบเทิร์นของเจ้าของ" (ไม่ใส่ "ยูนิต" ต่อท้าย)
- "ถูกลบ" สำหรับ Remove, "ถูกเนรเทศ" สำหรับ Banish, "ถูกทำลาย" สำหรับ Destroy

## 4. งานที่ควรทำต่อ (เรียงตามความคุ้มค่า)

1. **รัน `pack` แล้วทดสอบในเกมกับแท็บ 1, 3, 4** — ยังไม่รู้ว่าฟอนต์ไทย/สระ/แท็กแสดงถูกไหม. ถ้าพังต้องแก้ระบบก่อนแปลอีก 3,655 แถว
2. ~~แปล `2_Categories_Factions` (81)~~ — ทำแล้ว 81/81 (Review) แต่ยังต้องตัดสินใจชื่อเฉพาะที่มีหมายเหตุ (ดู glossary ข้อ 3)
3. `export-batches` ให้แท็บ 5–7 — ตอนนี้มี manifest แค่ 1, 3, 4
4. แปล `5_Card_Names` (1193) — ฐานคำสำหรับคำอธิบายการ์ด (ต้องมี glossary ชื่อเฉพาะ)
5. แปล `6_Card_Abilities` (1193) — คุณค่าสูงสุดแต่ใหญ่ ต้องรอคำนิ่งก่อน
6. แปล `7_Card_Lore` (1188) — เรื่องเล่า ไม่กระทบการเล่น ทำท้ายสุด
7. รวม glossary เป็นไฟล์เดียว (ตอนนี้ซ้ำหลายที่)
8. ตกลงขั้นตอนรีวิว: ทุกแถวยังเป็น `Review` ยังไม่มีแถวไหนเป็น `Done`

## 5. Git

- commit `56eb6b3` "Translate tabs 3_UI_Settings and 4_Status_Effects" (42 ไฟล์) push ขึ้นสาขา `freebuff/12205240761fd3bf6237310e` แล้ว
- PR ยังไม่ได้เปิด — เปิดได้ที่ https://github.com/FordenHillson/Gwent_remake_Thai/pull/new/freebuff/12205240761fd3bf6237310e
- Git identity ตั้งเฉพาะ repo นี้: `FordenHillson <FordenHillson@users.noreply.github.com>` (ไม่แตะค่า global)
- ยังไม่มี `gh` CLI และไม่มี token ในเครื่อง — เปิด PR ผ่านหน้าเว็บเท่านั้น

## 6. กติกาการทำงานที่ตกลงกัน

- ผู้ช่วยแปลเอง ไม่ใช้ API AI
- ห้ามแก้ `string_id`, `sub_type`, `context`, `en_text`
- คง `{Placeholder}`, `<keyword>...</keyword>`, `<br>` ไว้เหมือนเดิม
- ข้อความรัสเซียที่ค้าง: แปลความหมาย + ใส่หมายเหตุใน `Notes` (ทำแล้วที่ 10003695, 10003782, 10003801)
- ยังไม่ได้ทดสอบในเกม ห้ามสรุปว่าใช้งานได้จริง
