#!/usr/bin/env python3
"""Diagnose-Dump v1691: Strahl- und Zeit-Anzeige-Code aus index.html extrahieren."""
import io, re, time

SRC = "index.html"
OUT = ".build/v1691-dump.txt"

def regions(text, patterns, ctx=25, maxhits=40, maxlen=400):
    lines = text.split("\n")
    n = len(lines)
    chosen = []
    used = [False] * n
    for pat in patterns:
        hits = 0
        for i, l in enumerate(lines):
            if hits >= maxhits:
                break
            if pat in l:
                hits += 1
                lo = max(0, i - ctx)
                hi = min(n - 1, i + ctx)
                for j in range(lo, hi + 1):
                    used[j] = True
    out = []
    i = 0
    while i < n:
        if used[i]:
            lo = i
            while i < n and used[i]:
                i += 1
            if i - lo > maxlen:
                out.append("\n".join(lines[lo:lo + 180]))
                out.append("...[gekuerzt %d Zeilen]..." % (i - lo - 360))
                out.append("\n".join(lines[i - 180:i]))
            else:
                out.append("\n".join(lines[lo:i]))
        else:
            i += 1
    return "\n---- BLOCK ----\n".join(out)

with io.open(SRC, "r", encoding="utf-8") as f:
    text = f.read()

parts = []
parts.append("### SECTION 1: updateTripBeam (komplett) ###")
i = text.find("function updateTripBeam")
if i >= 0:
    j = text.find("\nfunction ", i + 20)
    parts.append(text[i:j if j > 0 else i + 9000])
parts.append("\n### SECTION 2: tripBeamGeo ###")
parts.append(regions(text, ["tripBeamGeo"], 22, 40, 400))
parts.append("\n### SECTION 3: tpass ###")
parts.append(regions(text, ["tpass"], 18, 40, 400))
parts.append("\n### SECTION 4: Ungefaehr-Zeichen ###")
parts.append(regions(text, ["\u2248"], 12, 30, 300))
parts.append("\n### SECTION 5: blinken/Animationen ###")
parts.append(regions(text, ["blink", "keyframes", "pulse", "anim-"], 12, 30, 300))
parts.append("\n### SECTION 6: Beam-CSS ###")
parts.append(regions(text, ["tripBeam", "tripbeam", "beam"], 8, 40, 300))
parts.append("\n### SECTION 7: trow-Dots ###")
parts.append(regions(text, ["trow::before", ".trow", "tpass "], 8, 30, 300))
parts.append("\n### SECTION 8: arr/ca./rtest ###")
parts.append(regions(text, ["rtest", "ca.", "Gep."], 8, 30, 300))

with io.open(".build", "w") as f:
    pass
import os
os.makedirs(".build", exist_ok=True)
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("ts=%d\n" % int(time.time()))
    f.write("\n".join(parts))
print("dump ok")
