# Spot check omx-mit

Result: 🔴 0 · 🟡 0

Pages checked: 1-11 (all), each compared to src/omx-mit.md against the rendered page (pages 1, 2, 11 via text layer / render).

No findings. Checked cell by cell:
- p5 §2.1 range table (5 rows x 4 cols) and §2.2 bit table (p/v/kp/kd/t, Byte 3 and Byte 6 shared across two fields, bit ranges 63~48 / 47~36 / 35~24 / 23~12 / 11~0): all match.
- p5-6 §2.4 examples 1-3: all pos/vel/kp/kd/tau uint values and Data bytes match; example 1 header on p5 and its body on p6 are on the correct pages.
- p7 §3 return frame, §3.2 error-code table: 16 rows, 0x8-0xF merged note copied to all 8 rows, 0x6 two-line note kept, 0x0 note blank as in PDF.
- p8 §4 formula, symbol list, mode table (Kp / Kd / v_des / τ_ff per mode): match.
- p9 §5 motor_id ranges and 60-motor limit: match.
- p10 §6 parameter table: 01-11 modes, 01-29/01-30 merged description + remark copied to both rows, 01-31, 03-05 (default 100, 0.1%), 07-23/24/25 (12.5 rad / 65.0 rad/s / 18.0 Nm), 05-30 (default 1, Alarm Code 23, remedies 1-2): all values under the right row.
- p1 cover, p3 single line, p2 TOC dropped (R3b), p11 empty: correct.
