import os, json, re, subprocess, sys

os.makedirs(".build", exist_ok=True)
rep = {"ok": True}

try:
    s = open("index.html", encoding="utf-8").read()
    out = []
    def dump(name, startPat, span=6000):
        m = re.search(startPat, s)
        if not m:
            out.append("### " + name + ": START nicht gefunden (" + startPat + ")")
            return
        i = m.start()
        seg = s[i:i+span]
        out.append("### " + name + " ###")
        out.append(seg)
        out.append("")
    dump("rowSyncFrac", r"function rowSyncFrac")
    dump("updateTripBeam", r"function updateTripBeam")
    dump("tripBeamGeo", r"tripBeamGeo", 3500)
    dump("rhombHit", r"function rhombHit")
    dump("tripProgressUpdate", r"function tripProgressUpdate")
    dump("beamRender", r"tripbeam", 9000)
    txt = "\n".join(out)
    if len(txt) > 110000:
        txt = txt[:110000] + "\n### ABGESCHNITTEN"
    rep["len"] = len(txt)
    open(".build/v1689-dump.txt", "w", encoding="utf-8").write(txt)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1689-dump.txt"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Diagnose v1.6.89: Strahl-Code extrahiert (nur Report)"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("DUMP OK " + str(len(txt)))
except Exception as e:
    rep["ok"] = False
    rep["err"] = str(e)[:400]
    try:
        open(".build/v1689-dump.txt", "w", encoding="utf-8").write(json.dumps(rep))
        subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
        subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
        subprocess.run(["git", "add", ".build/v1689-dump.txt"], check=True)
        subprocess.run(["git", "commit", "-m", "App-Diagnose v1.6.89: FEHLER (Report)"], check=True)
        subprocess.run(["git", "push"], check=True)
    except Exception as e2:
        print("report push failed: " + str(e2)[:200])
    sys.exit(1)
