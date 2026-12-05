"""Print table rows of a saved HTML page as 'cell | cell | cell'. Usage: rows.py file.html [regex]"""
import html, re, sys
s = open(sys.argv[1], errors="replace").read()
s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
pat = re.compile(sys.argv[2], re.I) if len(sys.argv) > 2 else None
for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", s):
    if re.search(r"(?i)<table", tr):
        continue
    cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
             for c in re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)]
    line = " | ".join(cells)
    if line.strip(" |") and (pat is None or pat.search(line)):
        print(line[:int(sys.argv[3]) if len(sys.argv) > 3 else 400])
