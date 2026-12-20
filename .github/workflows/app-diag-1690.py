import os, re, subprocess, sys, json

os.makedirs(".build", exist_ok=True)
try:
    s = open("index.html", encoding="utf-8").read()
    out = []
    def dump(name, startPat, span=6000):
        m = re.search(startPat, s)
        if not m:
            out.append("### " + name + ": START nicht gefunden (" + startPat + ")")
            return
        out.append("### " + name + " ###")
        out.append(s[m.start():m.start()+span])
        out.append("")
    dump("hafasJidDateFn", r"function hafasJidDate", 1400)
    dump("TripSearch-Verwendungen", r"meth: \\"TripSearch\\"", 4000)
    out.append("### TripSearch-Stellen ###")
    for m in re.finditer(r"TripSearch", s):
        a = max(0, m.start()-300)
        out.append("--- @"+str(m.start())+" ---")
        out.append(s[a:m.start()+300])
    dump("rsNahshConn-Builder", r"function rsNahshConnOf|function rsConnOf|function nahshConnOf", 7000)
    out.append("### depAbsMs-Zuweisungen im rs-Bereich ###")
    for m in re.finditer(r"depAbsMs(?!P) *=", s):
        a = max(0, m.start()-220)
        seg = s[a:m.start()+120]
        if "hafas" in seg or "rs" in seg or "jid" in seg or "conn" in seg.lower():
            out.append("--- @"+str(m.start())+" ---")
            out.append(seg)
    # alle Verwendungsstellen
    out.append("### hafasJidDate-Verwendungen ###")
    for m in re.finditer(r"hafasJidDate", s):
        a = max(0, m.start()-260)
        out.append("--- Stelle @"+str(m.start())+" ---")
        out.append(s[a:m.start()+260])
    out.append("")
    dump("routePastJumpInit", r"routePastJumpMin", 1200)
    out.append("### ROUTE_PAST-Konstanten ###")
    for m in re.finditer(r"ROUTE_PAST_[A-Z_]+ *= *[0-9]+", s):
        out.append(s[m.start():m.end()])
    dump("hafasAbsMsFn", r"function hafasAbsMs", 1000)
    txt = "\n".join(out)
    if len(txt) > 100000:
        txt = txt[:100000] + "\n### ABGESCHNITTEN"
    open(".build/v1690-dump.txt", "w", encoding="utf-8").write(txt)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1690-dump.txt"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Diagnose v1.6.90: jid/Betriebstag-Verwendungen (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("DUMP OK " + str(len(txt)))
except Exception as e:
    print("ERR " + str(e)[:300])
    sys.exit(1)
