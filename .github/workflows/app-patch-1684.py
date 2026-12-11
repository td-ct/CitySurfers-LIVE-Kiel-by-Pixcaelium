import os
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True}

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"droute-day": "function drouteQuery", "gradle-name": "versionName"}

def must(s, old, new, name):
    n = s.count(old)
    if n != 1:
        rep["ok"] = False
        hint = HINTS.get(name, name)
        i = s.find(hint)
        ctx = s[max(0, i - 100): i + 900] if i >= 0 else "(Hint nicht gefunden: " + hint + ")"
        note(name, "anchor count=" + str(n) + " | CTX: " + ctx.replace("\n", "\\n"))
        return s
    note(name, "applied")
    return s.replace(old, new)

def push_report_only():
    r = json.dumps(rep, indent=1, ensure_ascii=False)
    open(".build/v1684-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1684-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.84: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    s = must(s,
        '"&time=" + t.time.slice(0, 2) + ":" + t.time.slice(2, 4) + "&limit=8" +',
        '"&time=" + t.time.slice(0, 2) + ":" + t.time.slice(2, 4) + "&day=" + t.date + "&limit=8" +',
        "droute-day")
    s = must(s,
        "  const depMs = Math.max(routeWhenDepMs(), Date.now() - 60000);",
        "  const wm = routeWhenDepMs();\n  const depMs = (!routeNowMode && wm != null) ? wm : Math.max(wm != null ? wm : Date.now(), Date.now() - 60000);",
        "direct-time")
    s = must(s, "Version 1.6.83 · Build: 10.12.2026", "Version 1.6.84 · Build: 11.12.2026", "verline")
    s = must(s, "(Stand v1.6.83)", "(Stand v1.6.84)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 211", "versionCode 212", "gradle-code")
    g = must(g, "versionName '1.6.83'", "versionName '1.6.84'", "gradle-name")
    if not rep["ok"]:
        push_report_only()
        sys.exit(1)
    open("index.html", "w", encoding="utf-8").write(s)
    open("android/app/build.gradle", "w", encoding="utf-8").write(g)
    note("write", "index.html " + str(orig_len) + " -> " + str(len(s)) + " Zeichen")
    # Syntax-Check aller Inline-Script-Bloecke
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
    rep["gradle_md5"] = hashlib.md5(g.encode("utf-8")).hexdigest()
    push_report_only() if False else None
    open(".build/v1684-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.84: delfirouting day=JJJJMMTT senden, Direktweg ab gewaehlter Zeit statt immer jetzt"], check=True)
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
