import os, re, subprocess, sys

os.makedirs(".build", exist_ok=True)
try:
    s = open("index.html", encoding="utf-8").read()
    out = []
    m = re.search(r"function parseRoutePage", s)
    out.append("### parseRoutePage ###")
    out.append(s[m.start():m.start()+11000] if m else "nicht gefunden")
    m2 = re.search(r"function routeNahshLoop", s)
    out.append("### routeNahshLoop-Anfang ###")
    out.append(s[m2.start():m2.start()+2600] if m2 else "nicht gefunden")
    txt = "\n".join(out)
    open(".build/v1690-dump.txt", "w", encoding="utf-8").write(txt)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1690-dump.txt"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Diagnose v1.6.90 Runde 4: parseRoutePage komplett (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("DUMP OK " + str(len(txt)))
except Exception as e:
    print("ERR " + str(e)[:300])
    sys.exit(1)
