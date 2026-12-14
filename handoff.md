# Handoff — Gwent Remake Thai translation

อัปเดตล่าสุด: 14 ธ.ค. 2026 · สาขา `freebuff/40acd394e309a500d0183d85` · แท็บ 6 แปลครบ 1193/1193 แล้ว · แท็บ 7 แปลแล้ว 360/1188 (แถวที่ 1–360)

ไฟล์นี้สรุปสถานะไว้ให้ session ถัดไปทำงานต่อได้ทันที

---

## 1. สถานะปัจจุบัน

| แท็บ | ทั้งหมด | แปลแล้ว | สถานะ |
|---|---|---|---|
| 1_Keywords | 159 | **159** | เสร็จ (สถานะ Review) |
| 2_Categories_Factions | 81 | **81** | เสร็จ (สถานะ Review) |
| 3_UI_Settings | 153 | **153** | เสร็จ (สถานะ Review) |
| 4_Status_Effects | 16 | **16** | เสร็จ (สถานะ Review) |
| 5_Card_Names | 1193 | **1193** | เสร็จ (สถานะ Review) |
| 6_Card_Abilities | 1193 | **1193** | เสร็จ (สถานะ Review) |
| 7_Card_Lore | 1188 | **360** | กำลังทำ (แถว 1–360, สถานะ Review) |
| **รวม** | **3983** | **3155** | 79.2% |

- `validate` ล่าสุด: **3155/3983, 0 error, 0 warning**
- `stats translations/`: 1_Keywords 159/159, 2_Categories_Factions 81/81, 3_UI_Settings 153/153, 4_Status_Effects 16/16, 5_Card_Names 1193/1193 (100%), 6_Card_Abilities 1193/1193 (100%), 7_Card_Lore 360/1188 (30.3%)
- ไฟล์งานหลัก: `translations/1_Keywords.csv`, `translations/3_UI_Settings.csv`, `translations/4_Status_Effects.csv`, `translations/5_Card_Names.csv`, `translations/6_Card_Abilities.csv`, `translations/7_Card_Lore.csv`
- แท็บ 5 แปลลง CSV ตรงๆ (ไม่ได้แยกชุด `batches/5_Card_Names/`) — ไม่มี manifest ของแท็บ 5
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

- **glossary ชื่อเฉพาะของแท็บ 5: `translations/GLOSSARY_Card_Names.csv`** (คอลัมน์ English, Thai, Type, Note)
- กติกาแท็บ 5 ที่ใช้จริง
  - ชื่อเฉพาะคน / สถานที่ / ตระกูล / ชื่อเฉพาะในโลก (Ciri, Yennefer, Nilfgaard, An Craite, Tir ná Lia) → **คงอักษรโรมัน** ไม่ทับศัพท์ (292 แถว มีหมายเหตุ `ชื่อเฉพาะ คงอักษรเดิม`)
  - สัตว์ประหลาด → ทับศัพท์ไทย (Nekker = เนกเกอร์, Ghoul = กูล, Foglet = ฟอกเล็ต)
  - คำบอกประเภท/ยศ/คำคุณศัพท์ → แปลไทย (Warrior = นักรบ, Sergeant = จ่า, Higher Vampire = แวมไพร์ชั้นสูง)
  - เซน (Aard, Igni, Yrden, Axii, Quen) คงอักษรเดิม
  - รูปแบบ `ชื่อ: คำต่อท้าย` ใช้ `: ` เหมือนต้นฉบับ
- เหตุผลที่คงชื่อเฉพาะเป็นอักษรโรมัน: ชื่อยาวแบบทับศัพท์เสี่ยงล้นช่องชื่อการ์ด ซึ่งยังไม่ทดสอบฟอนต์/ความกว้าง (ดูข้อ 4.1) และผู้เล่นไทยรู้จักชื่ออังกฤษอยู่แล้ว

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

1. **รัน `pack` แล้วทดสอบในเกมกับแท็บ 1, 3, 4** — ยังไม่รู้ว่าฟอนต์ไทย/สระ/แท็กแสดงถูกไหม. ถ้าพังต้องแก้ระบบก่อนแปลอีก 1,188 แถว. **ควรทดสอบชื่อการ์ดยาวๆ ของแท็บ 5 ด้วย** (เช่น `การปรับแต่งธรรมชาติ: ชีวิตชีวา`) ว่าล้นช่องหรือไม่
2. ~~แปล `2_Categories_Factions` (81)~~ — ทำแล้ว 81/81 (Review) แต่ยังต้องตัดสินใจชื่อเฉพาะที่มีหมายเหตุ (ดู glossary ข้อ 3)
3. `export-batches` ให้แท็บ 5–7 — ตอนนี้มี manifest แค่ 1, 3, 4
4. ~~แปล `5_Card_Names` (1193)~~ — ทำแล้ว 1193/1193 (Review) + glossary `translations/GLOSSARY_Card_Names.csv` ต้องรอรีวิวชื่อเฉพาะและทดสอบความยาวชื่อในเกม
5. ~~แปล `6_Card_Abilities` (1193)~~ — ทำแล้ว 1193/1193 (Review); glossary ของแท็บ 1/3/4 + `translations/GLOSSARY_Card_Names.csv`
6. แปล `7_Card_Lore` (1188) — **กำลังทำ: 360/1188 แล้ว** (แถว 1–360 = String ID 10000001–10001080) เรื่องเล่า ไม่กระทบการเล่น; แถวถัดไป = 361 (String ID `10001083`)
7. รวม glossary เป็นไฟล์เดียว (ตอนนี้ซ้ำหลายที่ + มีไฟล์ใหม่ `GLOSSARY_Card_Names.csv`)
8. ตกลงขั้นตอนรีวิว: ทุกแถวยังเป็น `Review` ยังไม่มีแถวไหนเป็น `Done`

### 4.1 ชื่อการ์ด 11 แถวที่ย่อให้พอดีช่องการ์ด (ต้องดูในเกม)

วัดด้วยจำนวนอักษรที่กินความกว้าง (สระบน/ล่างไทยไม่นับ) เทียบกับชื่ออังกฤษของใบเดียวกัน. แถวพวกนี้ไทยเดิมกว้างกว่าอังกฤษ จึงย่อ. ยังไม่เห็นในเกม — ตอนทดสอบให้เข้าดูการ์ดกลุ่มนี้โดยตรง

| String ID | ชื่ออังกฤษ | ชื่อไทยใหม่ | กว้างเดิม → ใหม่ |
|---|---|---|---|
| 10002365 | Van Moorlehem's Cupbearer | คนรินเหล้า van Moorlehem | 29 → 22 |
| 10000539 | Dol Blathanna Bomber | วางระเบิด Dol Blathanna | 26 → 22 |
| 10002341 | Vernossiel's Commando | คอมมานโด Vernossiel | 26 → 19 |
| 10000973 | Hanmarvyn's Blue Dream | ฝันสีน้ำเงินของ Hanmarvyn | 25 → 21 |
| 10001882 | Treant Mantis: Stalk | ตั๊กแตนตรีแอนท์: ย่างก้าว | 24 → 19 |
| 10002631 | Shaping Nature: Boost | ปรับแต่งธรรมชาติ: เพิ่มพลัง | 24 → 21 |
| 10000266 | Blue Stripes Commando | คอมมานโดลายทางน้ำเงิน | 24 → 19 |
| 10000116 | Stammelford's Tremors | แผ่นดินไหว Stammelford | 23 → 20 |
| 10000575 | Blue Mountain Elite | ชั้นยอด Blue Mountain | 23 → 19 |
| 10001945 | Treant Mantis: Strike | ตั๊กแตนตรีแอนท์: จู่โจม | 22 → 17 |
| 10001642 | Call of Harmony | เสียงเรียกแห่งไมตรี | 22 → 15 |

ทุกแถวมี `Notes` = `ย่อชื่อให้พอดีช่องการ์ด`. ถ้าในเกมยังล้น ให้ย่อต่อหรือเปลี่ยนคำ; ถ้าล้นแม้แต่ชื่อสั้น (เช่น 10001642 = 15 ช่อง) แปลว่าปัญหาอยู่ที่ฟอนต์/กรอบชื่อ ไม่ใช่ความยาวข้อความ

## 5. Git

- commit `240ae74` "Translate tab 5_Card_Names (1193/1193)" + `9c5ecdc` "Note shortened card names in handoff" + `2f8a139` "Translate first 180 rows of tab 6_Card_Abilities" + `b4576b8` "Translate rows 181-360 of tab 6_Card_Abilities" push ขึ้นสาขา `freebuff/40acd394e309a500d0183d85` แล้ว; commit ล่าสุดคือ "Translate rows 361-540 of tab 6_Card_Abilities"
- งานแท็บ 6 ครบ 1193 แถว commit แล้ว (รอบละ 180 แถว + รอบปิดท้าย 293 แถว) commit "Translate rest of tab 6_Card_Abilities"
- งานแท็บ 7 : commit "Translate first 180 rows of tab 7_Card_Lore" (แถว 1–180) + commit "Translate rows 181-360 of tab 7_Card_Lore" (แถว 181–360)
- PR ยังไม่ได้เปิด — เปิดได้ที่ https://github.com/FordenHillson/Gwent_remake_Thai/pull/new/freebuff/40acd394e309a500d0183d85
- Git identity ตั้งเฉพาะ repo นี้: `FordenHillson <FordenHillson@users.noreply.github.com>` (ไม่แตะค่า global)
- `gh` CLI ติดตั้งแล้วที่ `~/.local/bin/gh` (2.107.0) แต่ยังไม่ล็อกอิน/ไม่มี token — ใช้ `gh pr create` ได้เมื่อมี secret `GH_TOKEN`; ถ้าไม่มีให้เปิด PR ผ่านหน้าเว็บ

## 6. กติกาการทำงานที่ตกลงกัน

- ผู้ช่วยแปลเอง ไม่ใช้ API AI
- ห้ามแก้ `string_id`, `sub_type`, `context`, `en_text`
- คง `{Placeholder}`, `<keyword>...</keyword>`, `<br>` ไว้เหมือนเดิม
- ข้อความรัสเซียที่ค้าง: แปลความหมาย + ใส่หมายเหตุใน `Notes` (ทำแล้วที่ 10003695, 10003782, 10003801)
- ยังไม่ได้ทดสอบในเกม ห้ามสรุปว่าใช้งานได้จริง
