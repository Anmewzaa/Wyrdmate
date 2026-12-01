# สถานะและแผนงาน

สถานะของโครงการ ณ วันที่ผลวัดล่าสุด (2026-11-21) เมื่อสถานะเปลี่ยน ให้แก้ทั้งไฟล์นี้และ `CLAUDE.md`

## 1. เสร็จแล้ว

| รายการ | สถานะ |
|---|---|
| engine | search s1–s11 + UCI + node limit ([SEARCH.md](SEARCH.md)) |
| net inference | NNUE พร้อม accumulator แบบ incremental ([NET.md](NET.md)) |
| datagen / trainer | self-play และ training ด้วย bullet บน GPU ([TRAINING.md](TRAINING.md)) |
| net 12 รุ่น | `wyrd-i` (ผู้เล่นสร้างข้อมูลเท่านั้น) ถึง `wyrd-ix` แล้วเริ่มเลขใหม่ที่ `wyrd-1` , `wyrd-1-i` และ `wyrd-1-ii` (**ปัจจุบันคือ `wyrd-1-ii`**: ≈ +40 / +51 Elo เทียบ wyrd-1-i ที่ 10k / 50k จากข้อมูลรอบ 11 กำไรเริ่มลดลง เฉลี่ยสองการเทรน ≈ +29 / +45 [EVALUATION.md](EVALUATION.md) ข้อ 8.6; `wyrd-1-i`: ≈ +74 / +71 Elo เทียบ wyrd-1 ที่ 10k / 50k จาก 3 ชุดอิสระ ข้อมูลรอบ 10 มากขึ้นต่อรอบ [EVALUATION.md](EVALUATION.md) ข้อ 8.5; `wyrd-1`: ≈ +62 / +53 Elo เทียบ wyrd-ix ที่ 10k / 50k จาก 3 ชุดอิสระ ข้อมูลชุดเดียวกันแต่ตัดตำแหน่งซ้ำ D-013) |
| เครื่องมือวัดผล | `ab.ps1` (A/B, เวลาเท่ากัน), ladder, เทียบ Stockfish, หน้า `monitor.py` ([EVALUATION.md](EVALUATION.md)) |
| เว็บเดโม | `web/` + GitHub Pages ใช้ `wyrd-1-ii` เป็นค่าเริ่มต้น |
| ladder ปัจจุบัน | วัดซ้ำกับ `wyrd-1-i` + s11 (2026-11-21): 51,200 node = +516 Elo เทียบ 1,600 node (`wyrd-1`: +564); เทียบ Stockfish: 51,200 node ≈ `UCI_Elo` 2290 (หยาบ ใกล้เพดานที่ตั้งไว้ 2300, [EVALUATION.md](EVALUATION.md) ข้อ 6.1) ([EVALUATION.md](EVALUATION.md) ข้อ 5) |

ผลที่เพิ่มต่อรอบ: +115, +81, +31, +64, +47, +34 Elo, รอบ 8 ที่ `wdl` 0.0 ได้ −9 / −12 ไม่รับ แต่ที่ `wdl` 0.1 ได้ +57 / +80 รับเป็น `wyrd-viii` ([EVALUATION.md](EVALUATION.md) ข้อ 8.3) รอบ 9 ได้ `wyrd-ix` ราว +25 (รอบ 7 ลอง 3 ครั้ง: `r7a` และ `r7b` ไม่รับ `r7c` ที่ใช้ข้อมูลจาก s10 ได้รับเป็น `wyrd-vii`) ([TRAINING.md](TRAINING.md) ข้อ 5)

## 2. งานที่เหลือ

| ลำดับ | งาน | สถานะ | หมายเหตุ |
|---:|---|---|---|
| 1 | hidden size (16, 64, 128 เทียบ 32) | **ทำแล้ว** | net ใหญ่ขึ้นไม่คุ้มที่เวลาเท่ากัน คง 32 ([EVALUATION.md](EVALUATION.md) ข้อ 8.1) ยังไม่ได้ลองหลาย hidden layer หรือ feature ละเอียดขึ้น |
| 2 | ปรับ search ต่อ | เปิดอยู่ | margin ของ futility/delta ปรับแล้วไม่ช่วย ([EVALUATION.md](EVALUATION.md) ข้อ 7.4) reverse futility pruning ทำแล้ว (s11: +62 / +60 Elo ที่เวลาเท่ากัน, [EVALUATION.md](EVALUATION.md) ข้อ 7.6) SEE ทำแล้ว (s10: +97 / +65 Elo ที่ node เท่ากัน, +45 / +30 ที่เวลาเท่ากัน, [EVALUATION.md](EVALUATION.md) ข้อ 7.5) ลอง PVS ครั้งที่ 3 และ aspiration window แล้วไม่รับ (ข้อ 7.3, 7.7) razoring ลองแล้วไม่รับ (ข้อ 7.10) ที่เหลือ: TT ข้ามตา, ปรับ threshold ของ SEE, ปรับ LMR ([SEARCH.md](SEARCH.md) ข้อ 10) |
| 3 | datagen คุณภาพสูงขึ้น | **ทำแล้ว** | 20,000 node ต่อ move (`r7b`) ได้ +22 / +14 Elo ที่ 10k / 50k ไม่ผ่านเกณฑ์ ไม่รับ ([EVALUATION.md](EVALUATION.md) ข้อ 8.2) ลองข้อมูลมากขึ้นต่อรอบแล้ว (รอบ 10: 42,000 เกม ได้ `wyrd-1-i` ≈ +74 / +71 Elo, ข้อ 8.5) |
| 4 | distillation | ยังไม่ทำ | เทรน net ใหญ่ของเราเองเป็นครูให้ net เล็ก (ยังอยู่ในแนว self-play ต้องบันทึกที่มาตามกฎเหล็กข้อ 1) |
| 5 | input feature ที่ฉลาดขึ้น (เช่น king buckets) | ยังไม่ทำ | แลกกับ RAM |
| 6 | วัด Stockfish ใหม่ | **ทำแล้ว** | wyrd-1 + s11 ([EVALUATION.md](EVALUATION.md) ข้อ 6.1) ถ้าจะวัดต่อ เพิ่ม `UCI_Elo` สูงกว่า 2300 เพราะ 51,200 node ใกล้เพดาน |
| 7 | **firmware `no_std`** | **เลื่อนไว้ ยังไม่มีบอร์ด ESP32** | ดูข้อ 3 |

ผลข้อ 3: ข้อมูลคุณภาพสูงขึ้น (node ต่อ move มากขึ้น) ไม่ช่วยพอจะผ่านเกณฑ์ แต่ข้อมูลปริมาณมากขึ้นช่วยจริง (รอบ 10) วงวน self-play จึงยังไม่ตัน ลำดับที่แนะนำต่อ: search ต่อ (ข้อ 2) หรือไปทำ firmware

## 3. firmware (เลื่อนไว้)

ยังไม่มีบอร์ด ESP32 และยังไม่ได้เลือกชิปเป้าหมาย ตัวเลขความเร็ว RAM และเวลาต่อ move บนบอร์ดต้องมีบอร์ดจริงจึงวัดได้ ก่อนนั้นเป็นการประมาณทั้งหมด

**ที่ทำได้ก่อนโดยไม่ต้องมีบอร์ด:**

- แก้ search ให้ไม่ใช้ `Vec` และไม่ clone กระดานต่อ node (ประวัติ hash, `tried_quiet`, รายการ move) เป็นบัฟเฟอร์ขนาดคงที่ ผลต้องเหมือนเดิม
  (test เดิมผ่าน และ A/B match ไม่แพ้)
- ตรวจว่า engine ส่วน search/eval build ผ่านแบบ `no_std` ด้วย target ของ ESP32 (`cargo check`)

**ข้อกำหนดของ firmware (กฎเหล็กข้อ 5):**

- `#![no_std]` และอยู่นอก workspace (build ด้วย target ของ ESP32 แยก)
- weights `i16`/`i8` และ accumulator แบบ incremental
- ไม่จัดสรรหน่วยความจำ (allocation) ใน hot path ของ search
- ผลลัพธ์ต้องตรงกับ engine บนพีซีทุกตำแหน่งก่อนลงบอร์ด (ใช้ `examples/validate.rs` เป็นแนวทาง)
- ฝังไฟล์ net ด้วย `include_bytes!` และติด tag เวอร์ชันที่ flash ลงบอร์ด (D-007, D-008)
- งบ RAM ต้องนับ: net 49 KB, TT 64 KB, history 16 KB, accumulator < 1 KB จากทั้งหมด ~520 KB
- เมื่อมีบอร์ด: เลือกชิป (ESP32-C3/C6 เป็น RISC-V ติดตั้งง่ายกว่า, ESP32 ดั้งเดิมเป็น Xtensa ต้องใช้ `espup`) แล้ววัด node ต่อวินาทีจริง เพื่อกำหนด `node_limit` ที่ให้เวลาต่อ move พอดี
  และ engine ยังต้องมี time management (ตอนนี้จำกัดได้แค่ node)

## 4. ความเสี่ยงและข้อสังเกต

- ยังไม่เคยรันบนบอร์ดจริง
- `wdl` ทบทวนแล้ว (D-012): 0.1 ดีกว่า 0.0 มาก แต่ลองค่า 0.05 และ 0.15 แล้ว (ข้อ 8.4: ไม่ดีกว่า 0.1) และพบว่าการเทรนซ้ำสูตรเดิมแกว่งราว +13 ถึง +27 Elo เทียบ wyrd-1 จึงเปรียบเทียบ net ที่ต่างกันไม่เกิน ~25 Elo จากการเทรนครั้งเดียวไม่ได้
- ผลวัดทั้งหมดเทียบกับรุ่นก่อนของโครงการเอง ส่วนเทียบ Stockfish เป็นค่าประมาณหยาบ
- กำไรต่อรอบการเทรนลดลง ขนาด net ไม่ใช่คอขวดตามผลข้อ 8.1 ที่เหลือคือคุณภาพข้อมูล (ข้อ 2 ลำดับ 3 ตอบข้อนี้) ซึ่งยังเป็นข้อสันนิษฐาน
