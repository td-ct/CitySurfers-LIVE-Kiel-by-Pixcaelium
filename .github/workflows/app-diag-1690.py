import os, re, subprocess, sys

os.makedirs(".build", exist_ok=True)
try:
    s = open("index.html", encoding="utf-8").read()
    out = []
    out.append("### TripSearch-Stellen ###")
    for m in re.finditer(r"TripSearch", s):
        out.append("--- @"+str(m.start())+" ---")
        out.append(s[max(0,m.start()-400):m.start()+400])
    out.append("")
    out.append("### svcResL-Stellen ###")
    n = 0
    for m in re.finditer(r"svcResL", s):
        a = max(0, m.start()-350)
        seg = s[a:m.start()+350]
        if "TripSearch" in seg or "connL" in seg or "jnyL" in seg or "outConL" in seg:
            out.append("--- @"+str(m.start())+" ---")
            out.append(seg)
            n += 1
            if n > 12: break
    out.append("")
    out.append("### outConL-Stellen ###")
    for m in re.finditer(r"outConL|conL\b", s):
        a = max(0, m.start()-300)
        out.append("--- @"+str(m.start())+" ---")
        out.append(s[a:m.start()+500])
    txt = "\n".join(out)
    if len(txt) > 100000:
        txt = txt[:100000] + "\n### ABGESCHNITTEN"
    open(".build/v1690-dump.txt", "w", encoding="utf-8").write(txt)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1690-dump.txt"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Diagnose v1.6.90 Runde 3: TripSearch-Verbindungs-Mapping (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("DUMP OK " + str(len(txt)))
except Exception as e:
    print("ERR " + str(e)[:300])
    sys.exit(1)
