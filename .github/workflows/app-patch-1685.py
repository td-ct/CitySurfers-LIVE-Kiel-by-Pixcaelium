import os
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True}

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"tol": "tolMin = 25", "mono": 'matched = "fallback";', "verline": "Version 1.6.84", "stand": "(Stand v1.6.84)", "gradle-code": "versionCode 212", "gradle-name": "versionName"}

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
    open(".build/v1685-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1685-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.85: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    s = must(s,
        "  if (tolMin == null) tolMin = 25;",
        "  if (tolMin == null) tolMin = 10;   /* v1.6.85: unterhalb typischer Takte (81er: 20 min), sonst griff der Fallback auf die Nachbarfahrt (Suedfriedhof-Fund 15.12.2026) */",
        "tol")
    mono_old = '          matched = "fallback";\n        }\n        if (!d || !d.plannedTime) return;'
    mono_new = '          matched = "fallback";\n        }\n        if (matched === "fallback" && idxSelf > 0) {   /* v1.6.85: Monotonie-Check, keine fruehere Sollzeit als die vorige Station */\n          const pm2 = hhmmToMin(d.plannedTime);\n          let prevM = null;\n          for (let pi = idxSelf - 1; pi >= 0; pi--) {\n            const s3 = stopsArr[pi];\n            const k3 = s3.key || (s3.shortName + "|" + tripId);\n            const c3 = tripDelayCache.get(k3) || currentTrip.delay[k3];\n            const v3 = hhmmToMin((c3 && c3.plannedTime) || s3.plannedTime);\n            if (v3 != null) { prevM = v3; break; }\n          }\n          if (pm2 != null && prevM != null && circDiff(pm2, prevM) < 0) return;\n        }\n        if (!d || !d.plannedTime) return;'
    s = must(s, mono_old, mono_new, "mono")
    s = must(s, "Version 1.6.84 · Build: 11.12.2026", "Version 1.6.85 · Build: 15.12.2026", "verline")
    s = must(s, "(Stand v1.6.84)", "(Stand v1.6.85)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 212", "versionCode 213", "gradle-code")
    g = must(g, "versionName '1.6.84'", "versionName '1.6.85'", "gradle-name")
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
    open(".build/v1685-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.85: kvgFillPlanned-Fallback-Toleranz 25->10 min (unterhalb des Takts) + Soll-Monotonie-Check gegen Nachbarfahrten (81er-Suedfriedhof-Fund: falsche Soll 14:17 statt 14:37, +20m-Ketten)"], check=True)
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
