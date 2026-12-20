import os
import time
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True, "ts": time.time()}

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"cdate": "const depEff = c.dep && (c.dep.dTimeR || c.dep.dTimeS);", "verline": "Version 1.6.89", "stand": "(Stand v1.6.89)", "gradle-code": "versionCode 217", "gradle-name": "versionName"}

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
    open(".build/v1690-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1690-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.90: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    old = "    const depEff = c.dep && (c.dep.dTimeR || c.dep.dTimeS);\n    out.push({ dep: dbHHMM(depEff),"
    new = ("    const depEff = c.dep && (c.dep.dTimeR || c.dep.dTimeS);\n"
           "    /* v1.6.90 (Timo-Fund 20.12.2026, Kiel Hbf 23:17): TripSearch liefert Verbindungen\n"
           "     * ueber Mitternacht ohne Tagesoffset, wenn der Betriebstag vom Suchdatum\n"
           "     * abweicht (Zug 00:02 ab Juebek). Mit dem SUCHDATUM gerechnet landen die als\n"
           "     * heute frueh, bis zu 24 h in der Vergangenheit, und der Fruehere-Anker\n"
           "     * (boundMs = fruehester Treffer) sprang bei DB-Stationen um ~12-24 h zurueck.\n"
           "     * Fix: Datums-Basis = Betriebstag der Verbindung (outCon.date), Fallback\n"
           "     * jid-Endung (wie Abfahrtsstellungen) nur bei offset-freien Zeiten, sonst\n"
           "     * Suchdatum. Tagesoffset-Praefixe bleiben relativ zur Datums-Basis. */\n"
           "    const jnyJid = secs.length ? (secs.find(sc2 => sc2 && sc2.jid) || {}).jid : null;\n"
           "    const dRawEff = String((c.dep && (c.dep.dTimeR || c.dep.dTimeS)) || \"\");\n"
           "    const cDate = (c.date && /^\\d{8}$/.test(String(c.date))) ? String(c.date) :\n"
           "      (dRawEff.length <= 6 && jnyJid) ? hafasJidDate(jnyJid, date) : date;\n"
           "    out.push({ dep: dbHHMM(depEff),")
    s = must(s, old, new, "cdate")
    old2 = "      depAbsMs: hafasAbsMs(date, depEff),   // Abfahrt absolut (Echtzeit vor Plan): zaehlt xm / abgefahren\n      depAbsMsP: hafasAbsMs(date, c.dep && c.dep.dTimeS),   // Planzeit: Blaetter-/Identitaets-Marke"
    new2 = "      depAbsMs: hafasAbsMs(cDate, depEff),   // Abfahrt absolut (Echtzeit vor Plan): zaehlt xm / abgefahren\n      depAbsMsP: hafasAbsMs(cDate, c.dep && c.dep.dTimeS),   // Planzeit: Blaetter-/Identitaets-Marke"
    s = must(s, old2, new2, "cdate2")
    s = must(s, "Version 1.6.89 · Build: 17.12.2026", "Version 1.6.90 · Build: 20.12.2026", "verline")
    s = must(s, "(Stand v1.6.89)", "(Stand v1.6.90)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 217", "versionCode 218", "gradle-code")
    g = must(g, "versionName '1.6.89'", "versionName '1.6.90'", "gradle-name")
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
    open(".build/v1690-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.90: Betriebstag statt Suchdatum fuer absolute NAH.SH-Routenzeiten (Fruehere-Sprung bei DB-Stationen um 12-24 h zu weit)"], check=True)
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
