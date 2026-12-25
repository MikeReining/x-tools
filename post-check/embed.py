#!/usr/bin/env python3
"""Copy post-check.js into a web page, between its two markers.

  python3 embed.py page.html
"""
import pathlib
import re
import sys

START, END = "/* post-check:start", "/* post-check:end */"
page = pathlib.Path(sys.argv[1])
code = (pathlib.Path(__file__).parent / "post-check.js").read_text()
code = code.split("\nif (typeof module === 'object' && typeof require")[0]  # the terminal part
code = code.split("\n", 1)[1]  # the #! line
html = page.read_text()
pattern = re.compile(re.escape(START) + r"[^\n]*\n.*?" + re.escape(END), re.S)
if not pattern.search(html):
    sys.exit(f"no post-check markers in {page}")
first = pattern.search(html).group(0).split("\n", 1)[0]
page.write_text(pattern.sub(lambda _: f"{first}\n{code.strip()}\n{END}", html, count=1))
print(f"embedded into {page}")
