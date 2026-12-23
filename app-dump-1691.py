#!/usr/bin/env python3
"""Diagnose-Dump v1691 Runde 3: exakte Anker fuer den Patch."""
import io, os, time

SRC = "index.html"
OUT = ".build/v1691-dump.txt"

def lines_with(text, pat):
    return "\n".join(l for l in text.split("\n") if pat in l)

def ctx(text, pat, before=3, after=3, maxhits=5):
    lines = text.split("\n")
    out = []
    n = 0
    for i, l in enumerate(lines):
        if pat in l:
            n += 1
            if n > maxhits:
                break
            out.append("--- Treffer %d (Zeile %d) ---" % (n, i + 1))
            out.extend(lines[max(0, i - before):min(len(lines), i + after + 1)])
    return "\n".join(out)

with io.open(SRC, "r", encoding="utf-8") as f:
    text = f.read()

parts = []
parts.append("### A: tripBeamGeo-Deklaration ###")
parts.append(ctx(text, "let tripBeamGeo", 4, 4, 3))
parts.append("\n### B: tripBeamLast-Deklaration ###")
parts.append(ctx(text, "let tripBeamLast", 4, 4, 3))
parts.append("\n### C: Verline ###")
parts.append(lines_with(text, "Version 1.6.90"))
parts.append("\n### D: Stand ###")
parts.append(lines_with(text, "Stand v1.6.90"))
parts.append("\n### E: ALLE Zeilen mit Ungefaehr-Zeichen ###")
parts.append(lines_with(text, "\u2248"))
parts.append("\n### F: ALLE sztwrap-Zeilen ###")
parts.append(lines_with(text, "sztwrap"))
parts.append("\n### G: ALLE sztBlend/sztChipBlend-Zeilen ###")
parts.append(lines_with(text, "sztBlend("))
parts.append("---")
parts.append(lines_with(text, "sztChipBlend("))
parts.append("\n### H: build.gradle ###")
try:
    with io.open("android/app/build.gradle", "r", encoding="utf-8") as f:
        parts.append(f.read())
except Exception as e:
    parts.append("FEHLER: " + str(e))

os.makedirs(".build", exist_ok=True)
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("ts=%d\n" % int(time.time()))
    f.write("\n".join(parts))
print("dump ok")
