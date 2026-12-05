import re, sys, html
s = open(sys.argv[1], errors="replace").read()
s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
s = re.sub(r"(?i)</(tr|p|div|h\d|li|table)>|<br\s*/?>", "\n", s)
s = re.sub(r"(?i)</t[dh]>", " | ", s)
t = html.unescape(re.sub(r"<[^>]+>", " ", s))
t = "\n".join(re.sub(r"[ \t\xa0]+", " ", l).strip() for l in t.split("\n"))
t = re.sub(r"\n{2,}", "\n", t)
open(sys.argv[2], "w").write(t)
