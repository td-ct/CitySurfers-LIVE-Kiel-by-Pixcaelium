#!/usr/bin/env python3
"""Diagnose-Dump v1691 Runde 2: sztBlend/sztChipBlend/rttripfill/Trip-Renderer."""
import io, os, time

SRC = "index.html"
OUT = ".build/v1691-dump.txt"

def funcs(text, names):
    out = []
    for nm in names:
        i = 0
        while True:
            i = text.find(nm, i)
            if i < 0:
                break
            j = text.find("\n", i + len(nm))
            out.append(text[i:j + 1] if j > 0 else text[i:i + 200])
            i += len(nm)
    return "\n".join(out)

def regions(text, patterns, ctx=25, maxhits=40, maxlen=400):
    lines = text.split("\n")
    n = len(lines)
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
parts.append("### S1: Funktionskoepfe sztBlend/sztChipBlend/sztClockOf/sztWrapDiff ###")
parts.append(funcs(text, ["function sztBlend", "function sztChipBlend", "function sztClockOf", "function sztWrapDiff", "function sztWatchChipHTML"]))
parts.append("\n### S2: sztBlend/Sztl/Sztt-Aufrufe und Markup ###")
parts.append(regions(text, ["sztBlend(", "sztl", "sztt"], 10, 40, 260))
parts.append("\n### S3: rttripfill (Gesamtroute-Strahl) ###")
parts.append(regions(text, ["rttripfill"], 20, 40, 400))
parts.append("\n### S4: tripbeam-Markup ###")
parts.append(regions(text, ["tripbeam"], 12, 40, 300))
parts.append("\n### S5: data-tri Renderer (trow-Bau) ###")
parts.append(regions(text, ["data-tri"], 20, 20, 400))
parts.append("\n### S6: currentBus/tripOpen ###")
parts.append(regions(text, ["tripOpen"], 10, 20, 250))
parts.append("\n### S7: alle Ungefaehr-Zeichen (Zeilen) ###")
parts.append(funcs(text, ["\u2248"]))

os.makedirs(".build", exist_ok=True)
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write("ts=%d\n" % int(time.time()))
    f.write("\n".join(parts))
print("dump ok")
