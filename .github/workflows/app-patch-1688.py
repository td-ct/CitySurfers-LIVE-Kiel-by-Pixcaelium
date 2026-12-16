import os
import time
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True, "ts": time.time()}
FN = "function routeWalkDedupe(cons) {   // v1.6.88: reine Fuss-/Modus-Verbindungen nur die FRUEHESTE behalten\n  // Der Server liefert je Anfrage EINE reine Fussweg-Verbindung (Start -> Ziel);\n  // Blaettern (\"+ Weitere\") haengt sonst mit jeder Seite einen neuen Fussweg an.\n  let best = null;\n  for (const c of (cons || [])) {\n    if (!c || !c.secs || c.secs.some(s => s.kind === \"jny\")) continue;\n    const v = c.depAbsMs != null ? c.depAbsMs : -Infinity;\n    if (best === null || (best[0] === -Infinity && v !== -Infinity) ||\n        (v !== -Infinity && best[0] !== -Infinity && v < best[0])) best = [v, c];\n  }\n  if (best === null) return cons;\n  return (cons || []).filter(c => c === best[1] || !c || !c.secs || c.secs.some(s => s.kind === \"jny\"));\n}\n"
SOLD = "  out = await routeStartTrim(out);   // v1.6.72: bester Einstieg derselben ersten Fahrt (in place, keine Zweitkarte)\n  return routeApplySort(out);\n}\nasync function routeStationLid"
SNEW = "  out = await routeStartTrim(out);   // v1.6.72: bester Einstieg derselben ersten Fahrt (in place, keine Zweitkarte)\n  return routeApplySort(routeWalkDedupe(out));   // v1.6.88: nur ein reiner Fussweg je Suche\n}\nasync function routeStationLid"

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"fn-insert": "function drouteQuery(dc, ac, t) {", "search": "routeStationLid", "more-a": "const fresh = []", "more-b": "c.rtNew = true", "verline": "Version 1.6.87", "stand": "(Stand v1.6.87)", "gradle-code": "versionCode 215", "gradle-name": "versionName"}

def must(s, old, new, name):
    n = s.count(old)
    if n != 1:
        rep["ok"] = False
        hint = HINTS.get(name, name)
        i = s.find(hint)
        ctx = s[max(0, i - 150): i + 900] if i >= 0 else "(Hint nicht gefunden: " + hint + ")"
        note(name, "anchor count=" + str(n) + " | CTX: " + ctx.replace("\n", "\\n"))
        return s
    note(name, "applied")
    return s.replace(old, new)

def push_report_only():
    r = json.dumps(rep, indent=1, ensure_ascii=False)
    open(".build/v1688-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1688-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.88: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    s = must(s, "function drouteQuery(dc, ac, t) {", FN + "function drouteQuery(dc, ac, t) {", "fn-insert")
    s = must(s, SOLD, SNEW, "search")
    # v1.6.88 Blaettern-Stelle: Kontext einsammeln (v1.6.20-Text stimmt nicht mehr)
    mi = s.find("routeMoreCons")
    note("more-dump", "CTX: " + s[mi:mi+1500].replace("\n", "\\n") if mi >= 0 else "routeMoreCons nicht gefunden")
    s = must(s, "  const fresh = [];   // v1.6.21: neue Treffer bekommen rtNew (leichte Farb-Hinterlegung) und sortieren sich sofort ein", "  const fresh = [];   // v1.6.21: neue Treffer bekommen rtNew (leichte Farb-Hinterlegung) und sortieren sich sofort ein\n  const oldWalk = old.some(c => c && c.secs && !c.secs.some(s => s.kind === \"jny\"));   // v1.6.88: es steht schon ein reiner Fussweg in der Liste", "more-a")
    s = must(s, "      c.rtNew = true; sigs.add(routeSig(c)); fresh.push(c);", "      if (!c.direct && c.secs && !c.secs.some(s2 => s2.kind === \"jny\") &&\n          (oldWalk || fresh.some(f2 => f2.secs && !f2.secs.some(s3 => s3.kind === \"jny\")))) continue;   // v1.6.88: nur der erste reine Fussweg\n      c.rtNew = true; sigs.add(routeSig(c)); fresh.push(c);", "more-b")
    s = must(s, "Version 1.6.87 · Build: 16.12.2026", "Version 1.6.88 · Build: 17.12.2026", "verline")
    s = must(s, "(Stand v1.6.87)", "(Stand v1.6.88)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 215", "versionCode 216", "gradle-code")
    g = must(g, "versionName '1.6.87'", "versionName '1.6.88'", "gradle-name")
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
    open(".build/v1688-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.88: reine Fussweg-Verbindungen nur die frueheste behalten (Suche), Blaettern-Fix folgt"], check=True)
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
