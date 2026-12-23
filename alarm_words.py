"""How an alarm code and a blink count are written in a question: one rule for the engine (graph1.link) and the web process
(deploy/tickets.py), which loads no engine module."""
NUM_PATTERN = r'(?:\d{1,4}|one|two|three|four|five|six|seven|eight|nine|ten|一|二|兩|两|三|四|五|六|七|八|九|十)'
BLINK_WORDS = r'(?:blink(?:ing|s)?|flash(?:ing|es)?)'
ALARM_NUMBER = r'(?:(?<![A-Za-z])AL\s*[-_ ]?\s*|(?<![A-Za-z])E-?|(?:alarm|error|fault)(?:\s+error)?\s*(?:code\s*)?|(?:警報碼|異警|錯誤碼|故障碼|警報|報警)\s*)(\d{1,4})'
