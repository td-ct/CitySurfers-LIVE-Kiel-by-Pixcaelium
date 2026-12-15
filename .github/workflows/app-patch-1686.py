import os
import json, re, subprocess, sys, hashlib

os.makedirs(".build", exist_ok=True)
rep = {"steps": [], "ok": True}
FN = "// v1.6.86: Soll-Verlauf der KVG-Fahrt bevorzugt aus dem eigenen Router\n// (delfirouting): stopcatalog an der Einstiegsstation (Linie + Abfahrtszeit\n// -> TripNr, gecacht), dann ?trip=<nr> mit dem KOMPLETTEN Soll-Verlauf, die\n// DELFI-Stationen werden sequentiell (seq monoton) ueber gefallte Namen auf\n// die KVG-Liste abgebildet. Fuellt tripDelayCache exakt (info.delfi = true,\n// 30 min gueltig); kvgFillPlanned laeuft anschliessend nur fuer Restluecken\n// (Boards als Fallback). Zu geringe Trefferquote = Rueckrollen, lieber\n// keine Soll-Zeit als eine falsche (81er-Suedfriedhof-Fund 15.12.2026).\nconst DFR_STOPCAT_TTL_MS = 30 * 60 * 1000;   // Einstiegsstation|Linie|Zeit -> TripNr\nconst dfrTripOfCache = new Map();\nfunction dfrNameFold(s) {\n  return String(s || \"\").toLowerCase()\n    .replace(/ä/g, \"a\").replace(/ö/g, \"o\").replace(/ü/g, \"u\").replace(/ß/g, \"ss\")\n    .replace(/[^a-z0-9]/g, \"\");\n}\nfunction dfrNameMatch(delfiName, kvgName) {\n  const a = dfrNameFold(delfiName), b = dfrNameFold(kvgName);\n  if (!a || !b || Math.min(a.length, b.length) < 4) return false;\n  return a.endsWith(b) || b.endsWith(a);\n}\nasync function dfrFillPlanned() {\n  const tripId = currentTrip.tripId;\n  const stopsArr = currentTrip.stops || [];\n  if (!stopsArr.length || !currentTrip.route) return;\n  const fi = currentTrip.fromIdx != null ? currentTrip.fromIdx : 0;\n  const entry = stopsArr[Math.max(0, Math.min(fi, stopsArr.length - 1))];\n  const entrySt = stops.find(x => x && x.shortName === entry.shortName);\n  if (!entrySt || !isFinite(entrySt.lat) || !isFinite(entrySt.lon)) return;\n  const dep0 = findDepOf(currentTrip.sn, tripId);\n  const depPlanned = (dep0 && dep0.plannedTime) || (entry.time || \"\") || \"\";\n  if (!/^\\d{1,2}:\\d{2}$/.test(depPlanned)) return;\n  const ck = entry.shortName + \"|\" + currentTrip.route + \"|\" + depPlanned;\n  let tNr = null;\n  const cc = dfrTripOfCache.get(ck);\n  if (cc && Date.now() - (cc.ts || 0) < DFR_STOPCAT_TTL_MS) tNr = cc.tripNr;\n  if (tNr == null) {\n    const res = await apiFetch(\"delfi\", drouteURL() +\n      \"?stopcatalog=\" + entrySt.lat + \",\" + entrySt.lon + \"&days=1&lines=\" +\n      encodeURIComponent(currentTrip.route));\n    if (!res.ok) return;\n    const j = await res.json().catch(() => null);\n    if (!j || !j.ok || !j.days || !j.days.length) return;\n    const [ph, pm] = depPlanned.split(\":\").map(Number);\n    const want = ph * 60 + pm;\n    let best = null, bestDiff = null;\n    for (const d of (j.days[0].deps || [])) {\n      if (String(d.line || \"\").trim() !== String(currentTrip.route).trim()) continue;\n      const diff = Math.abs(d.depMin - want);\n      if (diff > 3) continue;   // mehr als 3 min daneben: andere Fahrt\n      if (bestDiff == null || diff < bestDiff) { best = d; bestDiff = diff; }\n    }\n    if (!best) return;\n    tNr = best.trip;\n    dfrTripOfCache.set(ck, { tripNr: tNr, ts: Date.now() });\n  }\n  const res2 = await apiFetch(\"delfi\", drouteURL() + \"?trip=\" + encodeURIComponent(tNr));\n  if (!res2.ok) return;\n  const t = await res2.json().catch(() => null);\n  if (!t || !t.ok || !t.stops || !t.stops.length) return;\n  let lastSeq = -1, matched = 0;\n  const ts = Date.now();\n  for (let i = 0; i < stopsArr.length; i++) {\n    const s = stopsArr[i];\n    let hit = null;\n    for (const ds of t.stops) {\n      if ((Number(ds.seq) || 0) <= lastSeq) continue;\n      if (!dfrNameMatch(ds.name, s.name)) continue;\n      hit = ds; break;\n    }\n    if (!hit) continue;\n    lastSeq = Number(hit.seq) || 0;\n    matched++;\n    const key = s.key || (s.shortName + \"|\" + tripId);\n    const planned = hit.dep || \"\";\n    const actual = s.time || (currentTrip.delay[key] && currentTrip.delay[key].actualTime) || planned;\n    const [ah2, am2] = String(actual).split(\":\").map(Number);\n    const [ph2, pm2] = planned.split(\":\").map(Number);\n    const info = { plannedTime: planned, actualTime: actual,\n      delayMin: (isFinite(ah2) && isFinite(am2) && isFinite(ph2) && isFinite(pm2))\n        ? (ah2 * 60 + am2) - (ph2 * 60 + pm2) : null, ts };\n    info.delfi = true;\n    tripDelayCache.set(key, info);\n    currentTrip.delay[key] = info;\n  }\n  if (matched < Math.max(3, stopsArr.length * 0.4)) {\n    // Richtungszweifel oder Namensluecken: Zuwenig passt -> delfi-Eintraege zuruecknehmen,\n    // kvgFillPlanned fuellt dann per Boards (alter, jetzt toleranter Pfad).\n    for (const s2 of stopsArr) {\n      const k2 = s2.key || (s2.shortName + \"|\" + tripId);\n      const c2 = tripDelayCache.get(k2);\n      if (c2 && c2.delfi) { tripDelayCache.delete(k2); delete currentTrip.delay[k2]; }\n    }\n  }\n}\n\n"

def note(step, detail=""):
    rep["steps"].append({"step": step, "detail": detail})

HINTS = {"fn-insert": "async function kvgFillPlanned() {", "todo": "TRIP_PLANNED_TTL_MS;\n  });", "hook": "await kvgFillPlanned();", "verline": "Version 1.6.85", "stand": "(Stand v1.6.85)", "gradle-code": "versionCode 213", "gradle-name": "versionName"}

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
    open(".build/v1686-report.json", "w", encoding="utf-8").write(r)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", ".build/v1686-report.json"], check=True)
    subprocess.run(["git", "commit", "-m", "App-Patch v1.6.86: " + ("ERFOLG" if rep["ok"] else "FEHLGESCHLAGEN") + " (Report)"], check=True)
    subprocess.run(["git", "push"], check=True)

try:
    s = open("index.html", encoding="utf-8").read()
    orig_len = len(s)
    s = must(s, "async function kvgFillPlanned() {", FN + "async function kvgFillPlanned() {", "fn-insert")
    todo_old = "    const c = tripDelayCache.get(key);\n    return !c || Date.now() - (c.ts || 0) > TRIP_PLANNED_TTL_MS;\n  });"
    todo_new = "    const c = tripDelayCache.get(key);\n    if (c && c.delfi && Date.now() - (c.ts || 0) < 30 * 60 * 1000) return;   /* v1.6.86: Router-Soll bleibt 30 min gueltig */\n    return !c || Date.now() - (c.ts || 0) > TRIP_PLANNED_TTL_MS;\n  });"
    s = must(s, todo_old, todo_new, "todo")
    hook_old = "    currentTrip.fromIdx = fi > 0 ? fi : 0;\n    // Soll-Zeiten aller Haltestellen automatisch mitladen (mit Cache-TTL, Batches)\n    await kvgFillPlanned();"
    hook_new = "    currentTrip.fromIdx = fi > 0 ? fi : 0;\n    // v1.6.86: Soll-Verlauf bevorzugt aus dem eigenen Router (delfirouting),\n    // Boards (kvgFillPlanned) nur noch fuer Restluecken als Fallback.\n    await dfrFillPlanned();\n    await kvgFillPlanned();"
    s = must(s, hook_old, hook_new, "hook")
    s = must(s, "Version 1.6.85 · Build: 15.12.2026", "Version 1.6.86 · Build: 15.12.2026", "verline")
    s = must(s, "(Stand v1.6.85)", "(Stand v1.6.86)", "stand")
    g = open("android/app/build.gradle", encoding="utf-8").read()
    g = must(g, "versionCode 213", "versionCode 214", "gradle-code")
    g = must(g, "versionName '1.6.85'", "versionName '1.6.86'", "gradle-name")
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
    open(".build/v1686-report.json", "w", encoding="utf-8").write(json.dumps(rep, indent=1, ensure_ascii=False))
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-m", "App v1.6.86: Soll-Verlauf der KVG-Fahrten bevorzugt aus delfirouting (stopcatalog -> trip -> Namens-Abbildung), kvgFillPlanned nur noch Fallback fuer Restluecken"], check=True)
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
