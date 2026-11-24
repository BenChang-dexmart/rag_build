"""Candidate fixes for mvp4.check, built from its source by text replacement (mvp4.py itself is untouched)."""
import inspect, re, sys
import mvp4, mvp_index

def section_toks(c):
    """A: number tokens of the cited passage's own section title / headings, section numbers and identifier digits removed."""
    out = set()
    for h in {c.get("section_title") or "", *(c.get("section_headings") or [])}:
        content = h.lstrip("# ").strip()
        while p := mvp4.SECTION_NUMBER_RX.match(content):
            content = content[p.end():]
        content = mvp4.SPACED_IDENTIFIER_RX.sub(" ", content)  # CiA 402, Bit 7: a name, not a value
        ids = mvp4.identifiers(content)
        content = mvp4.IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], content)
        out |= mvp4.num_tokens(mvp_index.ws(content))
    return out

def sect_in(t, sect):
    """A: t is a section-title token exactly, or with a unit after it (24 in 24V); never 607 in 607Eh."""
    return any(x == t or x.startswith(t) and re.fullmatch(mvp4.UNITS, x[len(t):], re.I) for x in sect)

def byte_values(quote):
    """B (byte form): values 0-9 of hex literals printed as two digits, 0Nh or 0x0N (a sub-index, an entry count)."""
    return {int(m[0][-2] if m[0][-1] in "hH" else m[0][-1]) for m in mvp4.HEX_RX.finditer(quote)
            if re.fullmatch(r"0[0-9][hH]|0[xX]0[0-9]", m[0])}

def caption_toks(c, quote):
    """A2: number tokens of the prose line(s) right above the table whose row the quote is (no blank line between)."""
    lines = c["text"].split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("|") and mvp4.has(quote, mvp_index.ws(ln)):
            j = i
            while j > 0 and lines[j - 1].startswith("|"):
                j -= 1
            if j > 0 and lines[j - 1].strip() and not lines[j - 1].startswith(("|", "#")):
                return mvp4.num_tokens(mvp_index.ws(mvp4.SPACED_IDENTIFIER_RX.sub(" ", lines[j - 1])))
            break
    return set()

def unit_key_c(t):
    """C: as unit_key, plural unit words read as singular (13 bits = 13 bit)."""
    return re.sub(r"(bit|pulse|count)s$", r"\1", mvp4.unit_key(t))

SRC = inspect.getsource(mvp4.check)
def make(a=False, b=False, c=False):
    src = SRC
    if a == "caption":
        old = 'head = head_toks(quote, c["text"])'
        src = src.replace(old, old + "\n    sect = section_toks(c) | caption_toks(c, quote)  # A2")
        src = src.replace("not in in_quote and not tok_in(t, head)}", "not in in_quote and not tok_in(t, head) and not (sect_in(t, sect) and t not in unsupported)}")
    elif a:
        old = 'head = head_toks(quote, c["text"])'
        assert old in src; src = src.replace(old, old + "\n    sect = section_toks(c)  # A: the cited passage's own section title")
        old = "not in in_quote and not tok_in(t, head)}"
        assert old in src; src = src.replace(old, "not in in_quote and not tok_in(t, head) and not (sect_in(t, sect) and t not in unsupported)}")
    if b:
        old = "            missing &= num_tokens(remaining)\n"
        assert old in src
        src = src.replace(old, old + "            # B: a plain decimal integer whose value is a hex literal of the quote (02h -> 2)\n"
                                     "            missing = {t for t in missing if not (t.isdigit() and int(t) in hex_values)}\n")
    if b == "byte":
        src = src.replace("int(t) in hex_values)}", "int(t) in byte_values(quote) and t not in unsupported)}  # 02h / 0x02 printed, 2 written")
    if b == "digits":
        src = src.replace("int(t) in hex_values)}", "int(t) in hex_values and int(t) < 10)}  # same digit as printed: 02h -> 2")
    if c:
        assert src.count("unit_key(") == 2
        src = src.replace("unit_key(", "unit_key_c(")
    g = mvp4.__dict__; g.update(section_toks=section_toks, unit_key_c=unit_key_c, sect_in=sect_in, byte_values=byte_values, caption_toks=caption_toks)
    orig = mvp4.check
    exec(compile(src, f"check_patched_{a}{b}{c}", "exec"), g)  # module globals, so test patches of cite_of etc. apply
    new, mvp4.check = g["check"], orig
    return new
