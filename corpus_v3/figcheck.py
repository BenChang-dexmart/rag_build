"""List vector figures whose gate words hold >=5 numbers but whose fig block in src/<doc>.md has none (dropped values)."""
import re, sys
from verify import gate, split_pages, split_figs, NUMBER, SRC
for doc in sys.argv[1:]:
    blocks = {b["id"]: b for ls in split_pages(SRC / f"{doc}.md").values() for b in split_figs(ls)[1]}
    for p, pg in gate(doc, "figures.json")["pages"].items():
        for f in pg.get("figures", []):
            n = sum(len(NUMBER.findall(w[0])) for w in f["words"])
            if not f["raster"] and n >= 5 and f["id"] in blocks and not NUMBER.findall("\n".join(blocks[f["id"]]["lines"][1:])):
                print(f"{doc} p{p} {f['id']}: figure prints {n} numbers, fig block has none")
    for b in blocks.values():  # a sorted run of bare numbers is a bag made to satisfy C11, not a transcription (BRIEF R7)
        for ln in b["lines"][1:]:
            xs = ln.split()
            if len(xs) >= 6 and all(NUMBER.fullmatch(x) for x in xs) and (xs == sorted(xs) or xs == sorted(xs, key=float)) and xs != [str(i) for i in range(1, len(xs) + 1)]:
                print(f"{doc} {b['id']}: fig block line is a sorted bag of {len(xs)} numbers")
