import os
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True}

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"shift": "hhmmShift(secs[firstJny].dep", "verline": "Version 1.6.86", "stand": "(Stand v1.6.86)", "gradle-code": "versionCode 214", "gradle-name": "versionName"}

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
    open(".build/v1687-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1687-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.87: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    shift_old = '    if (secs[firstJny].dep) dep = hhmmShift(secs[firstJny].dep, -lead);   // Aufbruch VOR der ersten Fahrt\n    if (secs[lastJny].arr) arr = hhmmShift(secs[lastJny].arr, tail);      // Ankunft NACH dem letzten Zubringer'
    shift_new = '    // v1.6.87: Aufbruch/Ankunft OHNE %1440-Umbruch verschieben: Der Server\n' \
        '    // traegt Betriebstag-Stunden (Nachtbus 24:22 = 00:22 am Folgetag),\n' \
        '    // hafasAbsMs kann Stunden >= 24. hhmmShift wickelte auf 00:xx zurueck\n' \
        '    // und die Karte landete ~23 h in der Vergangenheit (N22-Fund 16.12.).\n' \
        '    const hmAbs2 = t => { const m = /^(\\d{1,2}):(\\d{2})$/.exec(String(t || "")); return m ? Number(m[1]) * 60 + Number(m[2]) : null; };\n' \
        '    const shiftKeep = (t, mins) => { const v = hmAbs2(t); if (v == null) return t; const w = v + (mins || 0); return String(Math.floor(w / 60)).padStart(2, "0") + ":" + String(((w % 60) + 60) % 60).padStart(2, "0"); };\n' \
        '    if (secs[firstJny].dep) dep = shiftKeep(secs[firstJny].dep, -lead);   // Aufbruch VOR der ersten Fahrt\n' \
        '    if (secs[lastJny].arr) arr = shiftKeep(secs[lastJny].arr, tail);      // Ankunft NACH dem letzten Zubringer'
    s = must(s, shift_old, shift_new, "shift")
    s = must(s, "Version 1.6.86 · Build: 15.12.2026", "Version 1.6.87 · Build: 16.12.2026", "verline")
    s = must(s, "(Stand v1.6.86)", "(Stand v1.6.87)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 214", "versionCode 215", "gradle-code")
    g = must(g, "versionName '1.6.86'", "versionName '1.6.87'", "gradle-name")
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
    open(".build/v1687-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.87: Nachtbus-Karten korrekt datieren (shiftKeep ohne 1440-Umbruch, Betriebstag-Stunden >= 24 bleiben erhalten)"], check=True)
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
