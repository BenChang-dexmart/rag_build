# N22 的獨立審查（原文，2026-12-29）

審查者：另一位 Claude（Opus，只讀），只拿到程式與派工單，沒有拿到 Neon 的報告。
claude_2 重跑了其中三項（標「PM 重跑」），結果和審查者相同。

結論：需要修改

One retry path still lets the original bug through. The rest of the findings are lower-impact false positives and false negatives, plus gaps in the tests and the A/B tool.

| Severity | Location | Problem | Failure scenario (how I got it) | Fix |
|---|---|---|---|---|
| 🟡 | turn.py:700-705, 426 | The retry text tells the model it may "set other to same", and `_carried_topic` only runs when other is "new" | **Ran** with the `site` harness: first reply = real-turn.json run 2; retry = the same JSON with `other="same"`. Note `used=True`, and the lookup was "OMS2E 使用 CAN 通訊時，過壓報警電壓是多少？". The bug comes back. （PM 重跑：相同） | Drop the "set same" option from the retry text, or check "same" when the question is the same as the rejected one |
| 🟡 | turn.py:389-395 | An old topic listed in `holds` gets past the check | **Ran** `check()` with holds `[{"said":"過壓報警","from":1}]`: the question "OMS2E 使用 CAN 時的過壓報警是多少？" passes (`why=None`) （PM 重跑：相同） | Only accept holds the prompt allows, or don't subtract holds from earlier messages |
| 🟡 | turn.py:404 | Rejects legitimate new questions | **Ran**: after "DEV 溫度", the question "OMS2E 的散熱溫度限制是多少？" is rejected (溫度). After "DEV voltage?", "What is the brake voltage of OMS2E?" is rejected. After "DEV 的 CN1 接腳定義", "OMS2E 編碼器怎麼接" written out as 接腳定義 is rejected. Effect: one extra call, then the rule path with the customer's words as typed. （PM 重跑第一例：相同） | Drop the rule that a single shared token is enough |
| 🟡 | turn.py:351-354 | Rejects a legitimate comparison | **Ran**: "OMS2E 比較輕嗎" → "OMS2E 比 DEV 輕嗎？" with about=[OMS2E] gives V2 `product: DEV, not OMS2E` (switch off: None). The fallback loses DEV. Series names are fine: OMSX → OMS1、OMS2 passes. | |
| 🟡 | eval/sys1/turn_ab.py:84-123 | Product detection is not `turn.named` | **Ran** on "OMSX 系列走 CAN 嗎" → "OMS2E 呢": the real request lists OMSX, the tool leaves it out, so the user text and the `about` choices in the schema both differ. Typos, a taken-back name and full-width text matched. | |

**Other findings (reproduced by running):**
- **Switch off:** I found no leak. Every new branch is behind `turn_v2_on()`, and the extra `holds` argument has no effect when the switch is off. The nine-file suite gives 595 passed, 3 skipped, the same as the report.
- **Missed old topics (false negatives):** reworded old topics pass the check: "過電壓保護值", "過壓值" and English "over-voltage limit". （PM 重跑「過電壓保護值」：相同）
- **Tests:** I ran the new tests against copies of turn.py, each with one piece removed (in memory only):
  - Removing `_carried_topic`: 3 tests fail.
  - Removing the new `_placed` branch, the retry text or `_FRAME_WORD`: all 6 pass, so none of these three is tested.
  - The "clean retry" test's fake model returns the clean reply whatever the retry message says.
- **When the retry also fails:** the worker falls back to `handoff`, then `resolve_followup_question`. For "OMS2E 是走 CAN", "用 CAN", "CAN 版" and "接 24V" it returns the customer's words as typed. A bare "OMS2E", "OMS2E 呢" or "OMS2E 的" picks up the old topic; that is correct for real follow-ups. I did not trace `followup_handoff` itself.

**turn_ab request vs the real request (read only):** with the demo switches, the payload keys match `DemoEngine.call_llm`: temperature 0, seed 0, max_tokens 500, response_format name `claims`, `enable_thinking` off. Differences:
- The model id is hardcoded; the host uses `DEMO_LLM_MODEL` or the default repo.
- The tool builds no line or schema for `DEXRAG_NOWABOUT` or `DEXRAG_OWNWORDS` (both off in the demo).
- Old messages beyond 16,000 characters are not cut.
- Only the first call is built, so the retry text is never measured.
- The service lines must be supplied in the shape `_service()` produces.

**`_FRAME_WORD` (judgement):** it is a stop-word list applied to the model's own question and to the chat, not a way of recognising the customer's sentences. The check as a whole, though, is a word-overlap rule rather than one about model names, numbers or safety.

**Prompt sentences that could turn a correct "same" into "new" (judgement):**
- v2:6: "Stating ... what specification, protocol or interface a product has ... is asks".
- v2:9: "new" when the message "introduces a different ... product property".

A reply to the service's ask-back ("是 CAN 版", "接 24V 電源") could read as new. The narrower action list at v2:6 moves setup statements out of "says what is done". In v2b, the new "understood false" sentence (v2b:21) could send "我的是 OMS2E" to the rule path.

需上機確認：
- Whether the real model flips to "same" after the new retry text.
- Whether the host's model id matches the tool's default.

未檢查：
- Real model or host behaviour.
- `followup_handoff`.
- The rest of `test_turn_ab.py` beyond its one comparison with `turn.given`.
