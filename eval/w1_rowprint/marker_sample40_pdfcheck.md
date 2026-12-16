# marker_sample40 PDF check (text via pdftotext -layout, authoritative PDFs in 驅動器手冊2)

Result: 40 correct, 0 mis-marked, 0 missed, 0 value differences. 7 rows (2,30,15,28,33,16,36) are literally correct but the row-level marker is broader in scope than the PDF text (see notes).

| # | doc | pdf page | verdict | note |
|---|---|---|---|---|
| 0 | dev-com-en | 5 | correct | marker text found in the same PDF row |
| 1 | bvp-com-zh | 21 | correct | marker text found in the same PDF row |
| 2 | dev-um-en | 11 | correct | marker is the bit-level note 'Bit 10~15: Reserved' inside the description; the parameter 06-16 itself is NOT reserved (scope caveat: a row-level 保留 tag would mislead) |
| 3 | canopen-zh | 65 | correct | marker text found in the same PDF row |
| 4 | ev-ss-en | 8 | correct | marker text found in the same PDF row |
| 5 | ev-ss-zh | 10 | correct | marker text found in the same PDF row |
| 6 | canopen-zh | 79 | correct | marker text found in the same PDF row |
| 7 | ev-um | 46 | correct | PDF page break/merged cell: 保留 sits above the 000Ah label, vertically centred group {0/2 保留,1,3}; correct |
| 8 | bvp-com-zh | 26 | correct | marker text found in the same PDF row |
| 9 | canopen-en | 76 | correct | marker text found in the same PDF row |
| 10 | bvp-com-en | 22 | correct | marker text found in the same PDF row |
| 11 | lc1-com | 9 | correct | marker text found in the same PDF row |
| 12 | canopen-zh | 58 | correct | marker text found in the same PDF row |
| 13 | bvp-com-zh | 14 | correct | marker text found in the same PDF row |
| 14 | ev-um | 46 | correct | marker text found in the same PDF row |
| 15 | canopen-zh | 70 | correct | 'Reserved for BVP' = dedicated to BVP, a real PDO mapping, not a reserved entry (semantic caveat) |
| 16 | bvp-com-en | 17 | correct | '(unsupported)' belongs to code 136(88h) only; the cell is shared by history rows 4800h-4805h (scope caveat) |
| 17 | canopen-zh | 36 | correct | marker text found in the same PDF row |
| 18 | lc1-com | 10 | correct | marker text found in the same PDF row |
| 19 | bvp-com-zh | 15 | correct | marker text found in the same PDF row |
| 20 | ev-um | 41 | correct | marker text found in the same PDF row |
| 21 | lc1-com | 29 | correct | marker text found in the same PDF row |
| 22 | dev-com-en | 26 | correct | marker text found in the same PDF row |
| 23 | dev-um-en | 8 | correct | Reserved belongs to pin 14 YH2 (third column); pin 10 YH0 also Reserved but is not in this row |
| 24 | lc1-com | 16 | correct | marker text found in the same PDF row |
| 25 | bvp-ss-zh | 3 | correct | marker text found in the same PDF row |
| 26 | dev-com-zh | 17 | correct | marker text found in the same PDF row |
| 27 | canopen-zh | 78 | correct | marker text found in the same PDF row |
| 28 | canopen-zh | 70 | correct | same as 15 |
| 29 | bvp-com-en | 21 | correct | marker text found in the same PDF row |
| 30 | ev-um | 15 | correct | same as 2: '13~15 保留' is a bit note, parameter 06-16 is active (scope caveat) |
| 31 | bvp-com-en | 21 | correct | marker text found in the same PDF row |
| 32 | lc1-com | 17 | correct | marker text found in the same PDF row |
| 33 | canopen-en | 66 | correct | same as 15 |
| 34 | canopen-zh | 41 | correct | index 1400h-1403h header on p40 (merged cell), sub 04h Read Only 00h 保留 on p41; correct |
| 35 | dev-com-zh | 24 | correct | marker text found in the same PDF row |
| 36 | dev-com-en | 19 | correct | same as 16 |
| 37 | bvp-ss-zh | 1 | correct | marker text found in the same PDF row |
| 38 | lc1-com | 18 | correct | marker text found in the same PDF row |
| 39 | dev-com-zh | 15 | correct | 001Dh label on p14; sub 2 保留 on p15; correct |
