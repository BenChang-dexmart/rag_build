# agy task: write eval/graph1/dev_g5.jsonl (~22 visible dev questions, Fable plan B2)

Work in /data/Dexmart/rag-post. Read eval/graph1/dev_g4.jsonl and copy its field format exactly (id prefix g5d-001…). Manuals: corpus_v3/<doc_id>.md with <doc_id>.md.pagemap.json for pages. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl. Do not copy questions from eval/ files.

Five failure classes found in a hidden test set (only the class is known). Write questions of the same class, customer style, zh about 2/3, en 1/3:
A. generation, EV, parameter meaning, answer has TWO values (e.g. two settings or a range with two limits). 5 questions on EV manuals; also 1 on BVP.
B. model-mapping, DEV, parameter meaning, answer = a rule plus a value, or a value plus unit, where the value differs by model, axis (M1/M2 parameter pairs such as 01-10 / 01-26), or model code. 7 questions on DEV manuals; the trap is giving the value of the wrong model/axis.
C. generation, M1, alarm cause, answer = a single cause. 4 questions on M1 manuals; customer describes blink count or alarm number.
D. route, M1, procedure, answer = a rule or condition (when / under what condition something is allowed or happens). 4 questions on M1 manuals, worded casually without technical keywords so routing is hard.
Each question: type ("reasoning" or "fact" as fits), class letter in field "g5_class", gold doc_id, page(s), gold quote copied verbatim from that page, expected answer. Every quote must be found on its page (check by program: strip whitespace and compare).
Final message: count per class and language, manuals used, quote-check failures (must be 0).
