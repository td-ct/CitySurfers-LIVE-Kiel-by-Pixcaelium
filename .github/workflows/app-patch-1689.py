import os
import time
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True, "ts": time.time()}

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"tpass": "vis.forEach(i => {", "beamtop": "beam.style.top", "verline": "Version 1.6.88", "stand": "(Stand v1.6.88)", "gradle-code": "versionCode 216", "gradle-name": "versionName"}

def must(s, old, new, name):
    n = s.count(old)
    if n != 1:
        rep["ok"] = False
        hint = HINTS.get(name, name)
        i = s.find(hint)
        ctx = s[max(0, i - 150): i + 700] if i >= 0 else "(Hint nicht gefunden: " + hint + ")"
        note(name, "anchor count=" + str(n) + " | CTX: " + ctx.replace("\n", "\\n"))
        return s
    note(name, "applied")
    return s.replace(old, new)

def push_report_only():
    r = json.dumps(rep, indent=1, ensure_ascii=False)
    open(".build/v1689-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1689-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.89: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    tpass_old = '  vis.forEach(i => {\n    const r2 = rows[i].getBoundingClientRect();\n    rows[i].classList.toggle("tpass", (r2.top + r2.height / 2 - wr.top) <= y + 0.5);\n  });'
    tpass_new = '  // v1.6.89 (Timo, Fund 17.12.2026): Der Strahl ist der EIGENE GPS-Track, kein\n' \
        '  // Streckenabschnitt des Busses. Er beginnt an der OBEREN Station des eigenen\n' \
        '  // Segments (tripBeamGeo.i0), nicht an der ersten sichtbaren Zeile: Expandiert\n' \
        '  // man den Verlauf, waechst der Strahl NICHT nach oben Richtung Bus-Start,\n' \
        '  // und die Stationskreise leuchten nur zwischen Segment-Anfang und Projektion\n' \
        '  // (wo man real war oder gerade steht).\n' \
        '  let yStart = y0;\n' \
        '  if (ug && rows[ug.i0]) {\n' \
        '    const gs0 = rows[ug.i0].getBoundingClientRect();\n' \
        '    yStart = Math.max(y0, Math.min(y1, gs0.top + gs0.height / 2 - wr.top));\n' \
        '  }\n' \
        '  vis.forEach(i => {\n' \
        '    const r2 = rows[i].getBoundingClientRect();\n' \
        '    const cy = r2.top + r2.height / 2 - wr.top;\n' \
        '    rows[i].classList.toggle("tpass", cy >= yStart - 0.5 && cy <= y + 0.5);\n' \
        '  });'
    s = must(s, tpass_old, tpass_new, "tpass")
    beam_old = '  beam.style.top = y0 + "px";\n  const beamH = Math.max(0, Math.round(y - y0));\n  beam.style.height = beamH + "px";\n  tripBeamLast = { show: true, top: y0, h: beamH };   // v1.6.76: Stand fuer den naechsten Re-Render merken'
    beam_new = '  beam.style.top = yStart + "px";   // v1.6.89: Strahl-Anfang am eigenen Segment\n  const beamH = Math.max(0, Math.round(y - yStart));\n  beam.style.height = beamH + "px";\n  tripBeamLast = { show: true, top: yStart, h: beamH };   // v1.6.76: Stand fuer den naechsten Re-Render merken'
    s = must(s, beam_old, beam_new, "beamtop")
    s = must(s, "Version 1.6.88 · Build: 17.12.2026", "Version 1.6.89 · Build: 17.12.2026", "verline")
    s = must(s, "(Stand v1.6.88)", "(Stand v1.6.89)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 216", "versionCode 217", "gradle-code")
    g = must(g, "versionName '1.6.88'", "versionName '1.6.89'", "gradle-name")
    if not rep["ok"]:
        push_report_only()
        sys.exit(1)
    open("index.html", "w", encoding="utf-8").write(s)
    open("android/app/build.gradle", "w", encoding="utf-8").write(g)
    note("write", "index.html " + str(orig_len) + " -> " + str(len(s)) + " Zeichen")
    blocks = re.findall(r"<script>(.*?)</script>", s, re.S)
    bad = 0
    for i, b in enumerate(blocks):
        p = "/tmp/chk" + str(i) + ".js"
        open(p, "w", encoding="utf-8").write(b)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        if r.returncode != 0:
            bad += 1
            note("node-check", "Block " + str(i) + ": " + (r.stderr or "")[:300])
    note("node-check", str(len(blocks)) + " Bloecke, " + str(bad) + " Fehler")
    if bad:
        rep["ok"] = False
        push_report_only()
        sys.exit(1)
    rep["index_bytes"] = len(s.encode("utf-8"))
    rep["index_md5"] = hashlib.md5(s.encode("utf-8")).hexdigest()
    open(".build/v1689-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.89: GPS-Strahl beginnt am eigenen Segment statt am Listenanfang (Expandieren verlaengert ihn nicht mehr nach oben), Stationskreise nur im eigenen Bereich"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("PATCH OK")
except Exception as e:
    rep["ok"] = False
    note("exception", str(e)[:500])
    try:
        push_report_only()
    except Exception as e2:
        print("report push failed: " + str(e2)[:300])
    sys.exit(1)
