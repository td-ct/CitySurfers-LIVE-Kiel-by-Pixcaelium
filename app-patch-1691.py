#!/usr/bin/env python3
"""App-Patch v1.6.91: Strahl ab Einstiegs-Station kontinuierlich, kein Blink-Wechsel, ~ statt Ungefaehr-Zeichen."""
import io, os, re, json, time, subprocess, tempfile, sys

subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=False)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=False)

REP = ".build/v1691-report.json"
def report(d):
    d["ts"] = int(time.time())
    os.makedirs(".build", exist_ok=True)
    with io.open(REP, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    subprocess.run(["git", "add", REP], check=False)
    subprocess.run(["git", "commit", "-m", "v1691 report [skip ci]"], check=False)
    subprocess.run(["git", "push"], check=False)

def fail(name, info):
    info["fail"] = name
    report(info)
    print("PATCH FEHLGESCHLAGEN: " + name)
    sys.exit(1)

with io.open("index.html", "r", encoding="utf-8") as f:
    txt = f.read()

edits = []

# E1: Verline
edits.append(("verline",
  "Version 1.6.90 \u00b7 Build: 20.12.2026",
  "Version 1.6.91 \u00b7 Build: 23.12.2026", 1))

# E2: Stand
edits.append(("stand",
  "(Stand v1.6.90)",
  "(Stand v1.6.91)", 1))

# E3: tripBeamBoard-Deklaration
edits.append(("decl",
  "let tripBeamGeo = null;      // v1.6.83: letzter akzeptierter GPS-Stand {i0,i1,f} (Raute), friert zwischen den Rauten ein",
  "let tripBeamGeo = null;      // v1.6.83: letzter akzeptierter GPS-Stand {i0,i1,f} (Raute), friert zwischen den Rauten ein\nlet tripBeamBoard = null;   // v1.6.91: eingefrorener Einstieg {trip, i0}: Strahl-Anfang bleibt an der Einstiegs-Station stehen", 1))

# E4: Einstieg einfrieren
edits.append(("freeze",
  "  if (acc) tripBeamGeo = { i0: acc.i0, i1: acc.i1, f: acc.f };",
  "  if (acc) tripBeamGeo = { i0: acc.i0, i1: acc.i1, f: acc.f };\n  if (acc && (tripBeamBoard == null || tripBeamBoard.trip !== currentTrip.tripId))\n    tripBeamBoard = { trip: currentTrip.tripId, i0: acc.i0 };   // v1.6.91: Einstieg einfrieren", 1))

# E5: yStart-Block + Kommentar
edits.append(("ystart",
  "  // v1.6.23 (Timo): Port aus dem Gesamtfahrtverlauf - der Strahl aktiviert die\n  // Stationskreise STATIONSSYNCHRON, jeder Kreis genau im Moment des geometri-\n  // schen Passierens, vor und zurueck mitlaufend. EINE Farbe wie der Strahl.\n  // v1.6.89 (Timo, Fund 17.12.2026): Der Strahl ist der EIGENE GPS-Track, kein\n  // Streckenabschnitt des Busses. Er beginnt an der OBEREN Station des eigenen\n  // Segments (tripBeamGeo.i0), nicht an der ersten sichtbaren Zeile: Expandiert\n  // man den Verlauf, waechst der Strahl NICHT nach oben Richtung Bus-Start,\n  // und die Stationskreise leuchten nur zwischen Segment-Anfang und Projektion\n  // (wo man real war oder gerade steht).\n  let yStart = y0;\n  if (ug && rows[ug.i0]) {\n    const gs0 = rows[ug.i0].getBoundingClientRect();\n    yStart = Math.max(y0, Math.min(y1, gs0.top + gs0.height / 2 - wr.top));\n  }",
  "  // v1.6.23 (Timo): Port aus dem Gesamtfahrtverlauf - der Strahl aktiviert die\n  // Stationskreise STATIONSSYNCHRON, jeder Kreis genau im Moment des geometri-\n  // schen Passierens, vor und zurueck mitlaufend. EINE Farbe wie der Strahl.\n  // v1.6.91 (Timo, Klarstellung nach dem v1.6.89-Missverstaendnis): Der Strahl\n  // beginnt an der EINSTIEGS-Station (eingefroren bei der ersten akzeptierten\n  // GPS-Projektion dieser Fahrt, tripBeamBoard) und laeuft KONTINUIERLICH bis\n  // zur Spitze; die Spitze laeuft mit dem GPS vor und zurueck. Er startet NICHT\n  // am oberen Ende des jeweils aktuellen Segments neu (v1.6.89 verkuerzte ihn\n  // so bei jedem Segmentwechsel): Expandieren verschiebt den Anfang nicht, und\n  // die passierten Stationskreise bleiben beleuchtet.\n  const bIdx = (tripBeamBoard && tripBeamBoard.trip === currentTrip.tripId && rows[tripBeamBoard.i0]) ?\n    tripBeamBoard.i0 : (ug && rows[ug.i0] ? ug.i0 : null);\n  let yStart = y0;\n  if (bIdx != null) {\n    const gs0 = rows[bIdx].getBoundingClientRect();\n    yStart = Math.max(y0, Math.min(y1, gs0.top + gs0.height / 2 - wr.top));\n  }", 1))

# E6: sztBlend ruhig
edits.append(("sztblend",
  "// Wechsel-Blend: Live-Wert und kursiver Raum-Zeit-Wert in einem Stapel (CSS)\nfunction sztBlend(liveTxt, sztTxt) {\n  return '<span class=\"sztwrap\"><span class=\"sztl\">' + escapeHtml(String(liveTxt)) + \"</span>\" +\n    '<span class=\"sztt szt\">' + escapeHtml(String(sztTxt)) + \"</span></span>\";\n}",
  "// v1.6.91 (Timo): Der 4-Sekunden-Wechsel (sztAlt-Animationen) ist raus - es\n// blinkt nichts mehr. Steht ein Live-Wert zur Verfuegung, ruht er; ohne Live\n// bleibt stattdessen die kursive Raum-Zeit-Schaetzung stehen.\nfunction sztBlend(liveTxt, sztTxt) {\n  const lv = (liveTxt == null) ? \"\" : String(liveTxt);\n  return (lv !== \"\" && lv !== \"\u2013\") ? escapeHtml(lv) :\n    '<span class=\"szt\">' + escapeHtml(String(sztTxt)) + \"</span>\";\n}", 1))

# E7: sztChipBlend ruhig
edits.append(("sztchipblend",
  "function sztChipBlend(liveD, sztD) {\n  return '<span class=\"sztwrap\"><span class=\"sztl\">' + sztChip(liveD, false) + \"</span>\" +\n    '<span class=\"sztt\">' + sztChip(sztD, true) + \"</span></span>\";\n}",
  "function sztChipBlend(liveD, sztD) {   // v1.6.91: ruhiger Chip statt Wechsel, Live vor Raum-Zeit\n  return (liveD != null) ? sztChip(liveD, false) : sztChip(sztD != null ? sztD : 0, true);\n}", 1))

# E8: Watch-Stelle auf reine Live-Uebergabe
edits.append(("watchsite",
  "          sztRowAktuell = sztBlend(actual || planned || \"\u2013\", stxt);",
  "          sztRowAktuell = sztBlend(actual, stxt);", 1))

# E9: zwei identische Aufrufstellen (unterschiedliche Einrueckung, gemeinsamer Kern)
edits.append(("routeSites",
  "sztBlend(actual || planned || \"\u2013\", \"\u2248\" + sztClockOf(pet))",
  "sztBlend(actual, \"\u2248\" + sztClockOf(pet))", 2))

# E10: zR-Stelle
edits.append(("zrsite",
  "zR = sztBlend(zR || zP || \"\u2013\", \"\u2248\" + sztClockOf(pet));",
  "zR = sztBlend(zR, \"\u2248\" + sztClockOf(pet));", 1))

# E11: rtTimeCols dep-Stelle (ohne Echtzeit: Schaetzung ruhig statt geplant)
edits.append(("rtcdep",
  "if (w.delay !== 0) akt = sztBlend(P, \"\u2248\" + sztClockOf(pet));",
  "if (w.delay !== 0) akt = sztBlend(\"\", \"\u2248\" + sztClockOf(pet));", 1))

# E12: CSS-Wechselstapel entfernen
edits.append(("css",
  "  .sztwrap { display: inline-grid; vertical-align: bottom; }   /* Live- und Raum-Zeit-Wert im Stapel */\n  .sztwrap > span { grid-area: 1 / 1; }\n  .sztwrap .sztl { animation: sztAltA 4s steps(1, end) infinite; }\n  .sztwrap .sztt { animation: sztAltB 4s steps(1, end) infinite; }\n  @keyframes sztAltA { 0% { opacity: 1; } 50% { opacity: 0; } 100% { opacity: 0; } }\n  @keyframes sztAltB { 0% { opacity: 0; } 50.01% { opacity: 1; } 100% { opacity: 1; } }",
  "  /* v1.6.91: Wechsel-Stapel (Live/Raum-Zeit) samt sztAlt-Animationen entfernt - nichts blinkt mehr */", 1))

# E13: Hilfe-Satz ueber das Blinken aktualisieren
edits.append(("helpblink",
  "erscheint der kursive Raum-Zeit-Wert <b>im Wechsel mit der Live-Angabe</b> \u2013 beide Werte blinken abwechselnd auf, jeder steht genau 2 Sekunden, so bleibst du nie auf einer Zahl sitzen, ohne die andere zu kennen.",
  "erscheint der kursive Raum-Zeit-Wert ruhig statt der Live-Angabe - ohne Wechsel-Blinken (v1.6.91): Steht eine Live-Angabe zur Verfuegung, ruht sie, Kopfzeile und Chips zeigen die Raum-Zeit daneben; ohne Live bleibt die kursive Schaetzung stehen.", 1))

info = {"edits": {}}
for name, old, new, cnt in edits:
    c = txt.count(old)
    info["edits"][name] = c
    if c != cnt:
        lines = [i + 1 for i, l in enumerate(txt.split("\n")) if old.split("\n")[0] in l]
        info["context_" + name] = lines[:5]
        fail("Anker " + name + " count=" + str(c) + " erwartet " + str(cnt), info)
    txt = txt.replace(old, new)

# E14: Ungefaehr-Zeichen global durch ~ ersetzen
nApprox = txt.count("\u2248")
txt = txt.replace("\u2248", "~")
info["approx_ersetzt"] = nApprox

# Nachpruefungen
checks = {
    "sztwrap": txt.count("sztwrap"),
    "sztAlt": txt.count("sztAlt"),
    "classsztl": txt.count('class="sztl"'),
    "classsztt": txt.count('class="sztt"'),
    "board": txt.count("tripBeamBoard"),
    "v1691": txt.count("1.6.91"),
    "rest1690": txt.count("v1.6.90"),
}
info["nachpruef"] = checks
if checks["sztwrap"] != 0 or checks["sztAlt"] != 0 or checks["classsztl"] != 0 or checks["classsztt"] != 0:
    fail("CSS-Reste vorhanden", info)
if checks["board"] < 3:
    fail("tripBeamBoard zu selten", info)
if checks["rest1690"] != 0:
    info["restzeilen"] = [i + 1 for i, l in enumerate(txt.split("\n")) if "v1.6.90" in l][:5]
    fail("v1.6.90-Reste (erlaubt nur im Versionslog)", info)

# node --check je Inline-Script-Block
blocks = re.findall(r"<script(?![^>]*src=)[^>]*>(.*?)</script>", txt, re.S)
errs = []
for bi, b in enumerate(blocks):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
        tf.write(b)
        p = tf.name
    r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
    if r.returncode != 0:
        errs.append({"block": bi, "err": r.stderr[:400]})
    os.unlink(p)
info["node_bloecke"] = len(blocks)
info["node_fehler"] = errs
if errs:
    fail("node --check Fehler", info)

# build.gradle
with io.open("android/app/build.gradle", "r", encoding="utf-8") as f:
    g = f.read()
if g.count("versionCode 218") != 1 or g.count("versionName '1.6.90'") != 1:
    fail("gradle-Anker", info)
g = g.replace("versionCode 218", "versionCode 219").replace("versionName '1.6.90'", "versionName '1.6.91'")

with io.open("index.html", "w", encoding="utf-8") as f:
    f.write(txt)
with io.open("android/app/build.gradle", "w", encoding="utf-8") as f:
    f.write(g)

info["ok"] = True
report(info)
subprocess.run(["git", "add", "index.html", "android/app/build.gradle"], check=False)
r = subprocess.run(["git", "commit", "-m",
    "App v1.6.91: Strahl laeuft kontinuierlich ab Einstiegs-Station (eingefroren, Spitze laeuft mit GPS mit), Wechsel-Blinken entfernt, ~ statt Ungefaehr-Zeichen; versionCode 219"], check=False)
if r.returncode == 0:
    subprocess.run(["git", "push"], check=False)
print("PATCH OK")
