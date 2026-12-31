# AGENTS.md - Projektkontext CitySurfers LIVE @ Kiel by Pixcaelium

Diese Datei haelt den wesentlichen Projektzustand, die Architektur, die Arbeitskonventionen
und das Backlog fuer Coding-Agents (Mistral Code) fest. Stand: 31.12.2026.
Vollstaendige Versions-Changelogs: delfirouting.php Dateikopf (Server, komplette v0.2.x-Serie),
App-Historie: git log plus Feature-Liste im Ueber-Reiter der App (neuester Eintrag v1.6.98).

## 1. Projekt

- OEPNV-Live-App fuer Kiel + bundesweites DB/OEPNV-Routing + Mikromobility (Donkey-Leihraeder)
- Live: https://pixcaelium.timo-damm.de/apps/citysurfers/cslk.html
- Repo: td-ct/CitySurfers-LIVE-Kiel-by-Pixcaelium, Branch main = production, keine Feature-Branches noetig
- Eigner: Timo Damm (td-ct)

## 2. Komponenten im Repo

- index.html (Root, ca. 1,27 MB): die komplette App als Einzelseite (Web + Android-WebView).
  NUR diese Datei pflegen; der APK-Build kopiert sie als assets/index.html in die App.
- android/: Kotlin-Wrapper. Wichtigste Dateien: MainActivity.kt (WebView-Bruecke window.KvgNative,
  geo:/osmand:-Intents), AlarmReceiver.kt, AlarmLocService.kt, GeofenceStore (Abfahrtsalarme).
  versionCode/versionName NUR in android/app/build.gradle (WIRK-Pfad; NICHT app/build.gradle im Root).
- delfirouting.php: eigenes deutschlandweites Tuer-zu-Tuer-Routing aus DELFI/DODP-Fahrplandaten,
  aktuell v0.2.38. Architektur-Doku und kompletter Changelog stehen im Dateikopf.
- donkeyproxy.php: Donkey-Leihrad-Proxy, haelt donkeynames.json (Stationsnamen-Cache) neben sich.
- gtfsproxy.php: gtfs.de-Echtzeit-Overlay fuer geplante Fern-Abfahrten.
- delfiproxy.php: aelterer DELFI-Proxy (22.11.2026).
- README.md: Projektbeschreibung + Server-Stand-Absaetze (ca. 95 KB).
- .github/workflows/build-apk.yml: APK-Bau bei Push auf main mit geaenderten APP-Dateien.
  paths-ignore: .build/**, delfirouting.php, donkeyproxy.php, gtfsproxy.php, delfiproxy.php, README.md
  (Server-Dateien bauen keine APK; gemischte Commits mit App-Dateien bauen schon).
- .github/workflows/dfr-php-lint.yml: laeuft php -l bei jedem Push mit geaenderter delfirouting.php
  und committet den Report .build/dfr-lint.txt (ts + Ergebnis, [skip ci]).
- .build/: nur Lint-Report.

## 3. Versionsschema (verbindlich, Regel von Timo)

- SemVar-Variante: v0.x.x = Pre-Release. Major- und Minor-Spruenge NUR auf Timos Kommando,
  Patch-Versionen macht der Agent selbst. Start v0.1.0, production-Branch = main.
- App: aktuell v1.6.98 / versionCode 226. Naechstes: v1.6.99 / versionCode 227.
- Server: aktuell v0.2.38. Naechstes: v0.2.39.
- Bei JEDEM Versionssprung mitpflegen: android/app/build.gradle (versionCode/versionName),
  DFR_V + Kopfzeile + Changelog-Eintrag in delfirouting.php.
- Fertige Dateien IMMER direkt auf main pushen, ohne Nachfrage (Timos Upload-Skript zieht sich main).
  Keine Experimente auf main; wenige gebuendelte, fokussierte Aenderungen pro Version.

## 4. Deploy (wichtig)

- KEIN CI-Deploy. Timo laedt Web (cslk.html), APK (Release android-latest) und die PHP-Server-Dateien
  mit seinem EIGENEN Upload-Skript auf pixcaelium.timo-damm.de hoch.
- Server- und App-Aenderungen auf main werden erst mit Timos naechstem Upload-Lauf live wirksam.
- Live-Host: Netcup, PHP 8.4 (fpm-fcgi), FPM laeuft als www-data.
- APK-Installation nur per Deinstallieren + Neuinstallieren (Debug-Key).

## 5. App-Architektur (Kurzfassung)

- Reiter: Verbindungen (pink), Abfahrten, Mikromobility "MM" (blau, Reiter-Typ m), Favoriten
  (dynamische Knoepfe, Langdruck-Menu), Fern-Stationen (eigenstaendige Reiter, sn-Praefix).
- Regional-Dienste mit Fallback svcForCoords (BBox): Kiel = KVG; Berlin/Brandenburg = VBB;
  Stuttgart = VVS; Dresden = DVB; sonst bundesweit nah.sh (Maske 511). Vierte/fuenfte LED-Kette
  zeigt je Dienst eine LED, Aufklapp-Liste im Ueber-Reiter.
- Fern-Stationssuche ab 3 Buchstaben ueber nah.sh-LocMatch (Typ S, Treffer unter den Kieler Ergebnissen).
- Abfahrtstafeln seit v1.6.96: HAFAS-Boards standardmäßig auf die ausgewaehlte Elternstation ueber
  mMastLocX/globalIdL begrenzt, nicht ueber Name oder Umkreis. Die Option 📍 Umgebung je Reiter zeigt
  Zusatzabfahrten in separaten auswählbaren Stationsgruppen. Zusammengehörige Steige bleiben ueber die
  Parent-ID gruppiert, zum Beispiel An der Au mit zwei und Schneiderkamp mit vier Steigen.
- Mikromobility: Stationssuche mischt Donkey-Stationen unter, MM-Routing-Dialog mit Stations-/Rad-Auswahl,
  Miet-Deeplinks, Akku-Filtern; Bugreport schickt offene Reiter als Gruppen.
- Abfahrtsalarme: Android-seitig, Geofencing + Alarm-Services, je Alarm-Art eigene Small-Icons
  (Eule/Taube/Eichhoernchen).
- GPS-Fahrt-Strahl (tripBeam): Strahl beginnt an der EINSTIEGS-Station (tripBeamBoard, eingefroren bei
  der ersten akzeptierten GPS-Projektion der Fahrt, Reset je tripId), laeuft KONTINUIERLICH bis zur
  GPS-Spitze; die Spitze pendelt mit dem GPS vor und zurueck; passierte Stationskreise (.tpass) bleiben
  beleuchtet; keine Neustarts an Segmentgrenzen (v1.6.91-Logik).
- Zeitanzeige: Live-Wert steht ruhig; ohne Live bleibt die kursive ~Schaetzung stehen; kein Wechsel-Blinken
  (seit v1.6.91 entfernt); ~ statt Ungefaehr-Zeichen.
- Sekunden-Countdowns seit v1.6.97: Stationsboard, Fahrtverlauf, Routen und erweiterte Halte nutzen die
  vorhandene CD_MAX_S=180-Grenze. Echte Live-Zielsekunden haben Vorrang, auch am GPS-Halt ohne eigene ETA;
  Gehzeitschätzungen bleiben in Minuten und Planminuten werden nicht als echte Echtzeitpraezision ausgegeben.
- Routensuche seit v1.6.97: zusaetzliche Sortierung 🕒 Abfahrt ueber routeDepCompare, auch fuer Gruppen und
  Direktwege. Frühere/Spätere schalten automatisch darauf um; routeMoreCons filtert Treffer ausserhalb der
  Blatterrichtung und vergrossert den Suchsprung bei Dubletten, Luecken und reinen Fussweg-Seiten.
- Flachmodus seit v1.6.98: Die ungruppierte Abfahrtsliste zeigt zwei lesbare Zeilen je Verbindung
  mit voller Richtung und Station. Frühere steht oben, Spätere unten; bis zu sechs neue Treffer je
  Druck werden über allen erreichbaren Haltestellen gesammelt und bei Refreshs behalten.
- Bugreport/Support-Mail mit Geraete- und Reiterkontext.

## 6. Server delfirouting.php (Kurzfassung, Details im Dateikopf)

- Primaerquelle: DODP-Gesamtdeutschland-Zip (opendata-oepnv.de), gesucht in delfidata/-Ordnern,
  Dateiname muss gesamt/deutschland enthalten, 21 Tage nach mtime frisch.
  Failsafe: download.gtfs.de-free-Feeds (fv/rv/nv).
- Einmaliger Vollbau: php delfirouting.php import=1 budget=0 (CLI, memory 1024M).
  VORHER IMMER Zip-Alter pruefen: ohne frisches Zip NICHT laufen lassen, sonst vergiftet der
  Free-Failsafe-Anhaengen den DODP-Index (Vorfall 21.12., gehaertet ab v0.2.30).
- Index idx/dodp_<day0>/ (aktuell live: dodp_20261221, valid_until 20270427, ca. 3,58 Mio Trips):
  stops.tsv, routes.tsv (route_id/line/type/route_number), trips.tsv (nr/trip_id/route_id),
  trline.bin (32 B Routenlabel je Trip), trnumber.bin (32 B Zugnummer je Trip, seit v0.2.34),
  trroute.bin (32 B oeffentliche Routennummer je Trip, seit v0.2.36), tripday.bin (16 B
  128-Tage-Aktivbitmaske je Trip), tprof/dprof/didx/tidx/trans/trx, nms/nidx, sll, gridb_*,
  svcday.tsv, state.json. Genaue Formatdoku im Dateikopf (Abschnitt Datensaetze).
- Zug-Labels: DODP codiert Fernverkehr als per-Nummern-Routen; numerische route_short_names der
  Typen 101/102 bekommen den Praefix aus DFR_TRAIN_PRE (101 = ICE, 102 = IC), also "ICE 28".
- relbl=1 (CLI, ca. 2-4 min): baut trline.bin, trnumber.bin UND trroute.bin des aktiven
  DODP-Indexes neu (tmp + atomarer rename), KEIN Vollbau. trroute prueft trip_id UND route_id,
  meldet fehlende/mehrdeutige Nummern und laesst den Bestand bei Mismatch unveraendert.
  trnumber-Merge-Walk: trips.tsv (geordnete Teilfolge) gegen die Zip-trips.txt; passt das Zip nicht
  mehr zum Index, wird trnumber uebersprungen und trline trotzdem erneuert.
- Weitere Modi: probe=1 (inkl. rcache-Selbsttest mit php_uid/apcu/err), diag=1 (Tiefendiagnose),
  warm=1. CLI-Args OHNE "?" und OHNE "&" (php delfirouting.php import=1 budget=0).
- Ergebnis-Cache rcache: APCu + Datei-Shards, DFR_RC_TTL = 600 s, Key enthaelt DFR_V und das
  trainNumbers- und routeNumbers-Opt-in (Versionssprung leert den Cache automatisch, alle
  Opt-in-Varianten werden getrennt). Nur der Routing-Modus wird gecacht.
- Zeitbudget 25 s je Query, Early-Exit 12 s nach erster Zielankunft, KEIN set_time_limit im Web-Pfad
  (nur die bestehenden CLI-Stellen duerfen).
- Engine: multiplelokale RMX-CSA-Variante mit Wellen; muster-bewusster Scan (erste Abfahrt je
  Linien-Muster je Stop je Welle, DFR_DEP_CAP = 24 Muster, DFR_PAT_GAP = 25).
- Near-Stops seit v0.2.37: Sortierung nach Gehzeit, echter Distanz und Stop-Nr. Bei exakter
  Steigkoordinate gewinnt Distanz 0; kein Import oder relbl=1 fuer diesen Patch noetig.
- Mindest-Umsteigezeit seit v0.2.38: DFR_CHANGE_MIN=2. dfr_board_rule verhindert zu fruehe
  Fahrzeugwechsel schon beim Einsteigen, dfr_transfer_gap_ok verwirft unzulässige Restketten.
  Fusswegzeit zaehlt auf die zwei Minuten an, dasselbe Fahrzeug ist ausgenommen. App-seitig
  filtert routeFilterTransfers solche Ketten auch mit aelteren Router-Versionen.

### API (HTTP, Auszug aus der Parameter-Meldung)

- Routing: from=lat,lon to=lat,lon dep|time=HH:MM day=JJJJMMTT walk=200..5000 limit=1..8
  vm=walk|bike|ebike|scoot dbg=1
- Abfahrts-Board: dep=lat,lon (Soll + Echtzeit heute: dly/depRT je Fahrt)
- Ganzer Fahrtlauf: trip=<TripNr>
- Stops: stopsearch=<name>&limit=1..50, stopnear=lat,lon&r=50..5000&limit=1..50,
  stopcatalog=lat,lon | stopnr=<nr> mit days=1..N, lines=A,B (Filter auf Routenlabel),
  destination=lat,lon (nur Fahrten, die das Ziel bedienen; Antwort-Flag destinationFiltered)
- Seit v0.2.34 OPT-IN: &trainNumbers=1 liefert zusaetzlich trainNumber als unveraenderten Rohwert
  aus trips.txt:trip_short_name. line bleibt der Matching-Key fuer Filter/Alarme (UNVERAENDERT);
  ohne trainNumbers=1 bleiben die Fachdaten unveraendert. Ausgaben: stopcatalog, dep-Board, trip
  und seit v0.2.35 auch jny-Legs der Routing-Antwort. Der Cache trennt beide Opt-in-Varianten.
- Datenlage seit v0.2.35: Bei DB ist trip_short_name typischerweise die nullgepolsterte oeffentliche
  Zugnummer (000506 = ICE 506), nicht generell ein opaker Code. App v1.6.93 zeigt bei eindeutig
  erkannten Bahnlabels (u.a. ICE/IC/EC/EN/NJ/RJ/RE/RB/MEX/S) "Zug-Nr. ..." an und ergaenzt bei
  anderen Linien eine abweichende routeNumber als "Linie ...". Duplikate und fehlende Werte bleiben
  ohne Zusatz; nicht erkannte Labels und Bus-interne Fahrtcodes werden nicht als Zugnummer ausgegeben.
  Seit v0.2.36 liefert &routeNumbers=1 zusaetzlich
  routeNumber als String aus trips.txt:route_id -> routes.txt:route_id -> route_short_name;
  line und trainNumber bleiben unveraendert, unbekannte Nummern entfallen. Quelle, Binärformat,
  Deployment und Abnahmetests: docs/delfirouting-route-numbers.md. Separater offener Label-Fehler: RJ 174
  erscheint als ICE 27, weil das Gattungspraefix allein aus route_type abgeleitet wird.

## 7. Arbeitskonventionen fuer Agents

- Antworte/Arbeite auf Deutsch. KEINE Gedankenstriche (Em/En-Dash) in neuen Texten
  (UI, Changelog, Doku): stattdessen " - " oder "->".
- Changelog-Klammern immer paarig halten; Verify-Asserts eng fuehren (eigene neue Kommentare
  in Suchmustern koennen Zaehl-Asserts falsch triggern).
- index.html ist zu gross fuer Werkzeuge zum Komplettlesen: gezielte Anker-Patches mit
  Eindeutigkeits-Asserts, Inline-Script-Bloecke nach Aenderung mit node --check pruefen,
  nach Push raw-Verifikation per Commit-SHA-URL (CDN-Cache laeuft der raw-main ~5 min hinterher).
- delfirouting.php: nach JEDEM Push OHNE [skip ci] den Lint-Report pruefen
  (.build/dfr-lint.txt, ts muss NACH dem Push liegen, "No syntax errors detected").
- [skip ci] im Commit-Text verhindert ALLE Workflows (auch den Lint) - nur fuer Aufraeum-Commits
  ohne PHP-/App-Aenderung nutzen (z. B. Doku-Dateien).
- Commits, die Workflows selbst mit GITHUB_TOKEN machen, triggern KEINE weiteren Workflows;
  normale Commits per API/PAT (als User) triggern Workflows normal.
- PHP 8.4 strict_types: Parameter-Typen genau beachten (float->int Cast-Fehler warf frueher
  TypeError mit leerem HTTP 500).
- Fehler, die in try/catch-Failsafes still verschluckt werden, verbergen Ursachen: bei
  "Feature greift nie trotz korrektem Code" zuerst ALLE benutzten Konstanten gegen ihre
  Definition pruefen (DFR_RC_TTL fehlte 10 Versionen lang vollkommen still).
- Patch-Pitfalls: Einfuege-Indizes erst NACH allen frueheren Einfuegungen berechnen;
  Klammer-Pruefung bei Teilbloecken als NETTO-Bilanz Alt vs. Neu vergleichen, nicht gegen null.

## 8. Stand 31.12.2026

- Arbeitsstand: delfirouting v0.2.38 und App v1.6.98 / versionCode 226. PHP 8.4-Lint,
  neue und bestehende Server-Regressionstests, einundsechzig JavaScript-Tests und DODP-Abnahmetests
  sind lokal erfolgreich. Der APK-Build der App v1.6.98 steht nach dem Push an; Java und
  Android-SDK fehlen fuer einen lokalen Build.
- Flachmodus seit v1.6.98: Zweizeilige Verbindungszeilen ohne gekürzte Richtung oder Station,
  Frühere oben und Spätere unten. Das Paging sammelt bis zu sechs neue Abfahrten über allen
  erreichbaren Haltestellen, dedupliziert nach Fahrt und Verbindung einschließlich Kalendertag und
  bleibt bei automatischen Refreshs erhalten. Reine Board- und Planwerte bekommen keine Sekunden.
  Zwölf neue Regressionstests, insgesamt 61 JavaScript-Tests.
- Router-Patch v0.2.37: Vor dem Upload wählte die zweite Kontrollkoordinate 54.35522,10.07167
  noch Stop 278622 statt 306993. Nach dem Upload sind beide dep-Aufrufe aus der Patch-Anleitung
  auf Version 0.2.37, Stop-Auswahl und die vier Klausdorf-Trips 3344584/3344586/3344588/3344590
  zu pruefen. Import und relbl=1 sind nicht erforderlich.
- Router-Patch v0.2.38: Read-only Reproduktion An der Au -> metro-Kino ab 19:25 bestaetigte bei
  v0.2.37 zwei Karten mit Linie 22 an 19:34 und Linie 81 ab 19:34. Die Folgeseite ab 19:29
  lieferte vier gueltige spaetere Verbindungen ab 19:48. Engine- und Helfer-Tests pruefen die
  Zwei-Minuten-Grenze, Same-Vehicle und Rueckwaertszeiten. Produktive Abnahme bleibt offen.
- Live-Stand 30.12.2026: cslk.html ist weiterhin App v1.6.96 Build 27.12.2026 und delfirouting
  antwortet mit v0.2.37. Die Aenderungen aus PR #9 sind damit produktiv noch nicht aktiv.
- Live-Server: v0.2.36 mit neu gebauter trroute.bin produktiv verifiziert. Mannheim lieferte
  mit beiden Opt-ins 1.800 Abfahrten und 1.800 routeNumber-Werte, ohne routeNumbers weiterhin
  1.800 Abfahrten und kein routeNumber-Feld; alle bisherigen Felder blieben unveraendert.
- Past-Abfrage 26.12.2026 ab 18:00 Uhr: Der Router lieferte 14 Fahrten ab 18:04. Der bisherige
  Live-Filter entfernte sie bei Betrachtung um 22:41 wieder. Seit App v1.6.94 zeigt nur die
  explizit zeitverankerte Liste diese vergangenen Fahrplanfahrten; „Jetzt“ bleibt unveraendert.
- Abfahrtszeilen seit v1.6.95: HAFAS matchId wird in DB-, Fernstations- und Anker-Boards
  mitgefuehrt, prod.number dient als Fallback. Erkannte Zugzeilen zeigen die Nummer blau und
  die Zeit mit Status zweizeilig links unter dem Label; Buszeilen und Routing bleiben unveraendert.
  RE70 am 26.12. um 23:08 hat in DELFI 011238, angezeigt Zug-Nr. 11238. Ein erneuter HAFAS-
  Live-Abruf um 23:10 lieferte HAMM Internal Server Error, daher kein neuer Live-Abgleich.
- Sekunden-Countdowns seit v1.6.97: Der Fahrtverlauf nutzt an der Einstiegsstation die vorhandene
  Live-Zielsekunde aus dem Stationsboard, auch am GPS-Halt ohne ETA. Routen zeigen Abfahrts- und
  Ankunfts-Countdowns auch an Zwischenabschnitten und erweiterten Halten. CD_MAX_S bleibt 180 Sekunden;
  sieben neue Regressionstests pruefen Zielprioritaet, Grenze und Renderpfade.
- Routensuche seit v1.6.97: 🕒 Abfahrt sortiert verbindlich nach absoluter Abfahrt, auch in Gruppen und
  Direktwegen. Der Sortier-Klick uebernimmt das Ergebnis jetzt. Frühere/Spätere schalten automatisch um;
  spätere Seiten mit Dubletten, zu frühen Treffern oder nur neuem Fussweg werden uebersprungen. Zehn neue
  Regressionstests. Read-only Stichproben gegen delfirouting 0.2.37 um 18:37, 18:45 und 18:46
  bestaetigten die nach Ankunft sortierten wenigen Treffer und wechselnden Fusswege.
- Mindest-Umsteigezeit seit v1.6.97 und v0.2.38: routeFilterTransfers verwirft Ketten unter zwei
  Minuten auch mit altem Router, nach den automatischen Suchrunden und vor dem Einsammeln jeder
  Blaetterseite. Vier weitere JavaScript-Tests, insgesamt 49. Vier PHP-Testdateien pruefen Helfer,
  Engine, Zug- und Routennummern; kein Import und kein relbl=1, keine produktive Gesamtabnahme.
- Stationsboards seit v1.6.96: Echte NAH.SH-Antworten bestaetigen die Parent-Filterung. Kiel ZOB
  behielt 36 eigene Busabfahrten aus 100 Eintraegen, 64 Hbf-Zugabfahrten wurden ausgeschlossen.
  An der Au blieben 100/100 Eintraege mit beiden Steigen, Schneiderkamp 100/100 mit allen vier Steigen.
  Die Umgebungsoption zeigt andere Parent-IDs als eigene Gruppen mit auswählbarem Stationskopf.
- Live-Index dodp_20261221 hat trnumber.bin; in der Hamburg-Hbf-Stichprobe enthielten 121/121
  Abfahrten trainNumber. 50/50 ueber Zeit und Richtung zugeordnete Fahrten stimmten nach Entfernen
  fuehrender Nullen mit HAFAS matchId ueberein; sechs Fernzuege auch mit prod.name/number.
- Weiterhin verifiziert: Hamburg Hbf -> Berlin Di 07:00 = DIREKT-ICE 27, 07:33->09:24, 144 min,
  0 Umstieg; Kiel-Queries 3,4-3,8 s frisch; destination-Filter produktionsreif. Nicht verallgemeinern:
  RJ 174 wurde gleichzeitig als ICE 27 gelabelt, die Zugnummer 000174 stimmte dagegen.

## 9. Offene Aufgaben / Backlog (zurueckgestellt waehrend der Entwicklung)

1. trainNumber fuer weitere, bisher nicht eindeutig erkannte Bahnlabels und Betreiber freigeben:
   agency_id im Import mitfuehren, Betreiberegeln und Stichproben gegen HAFAS/SIRI/OpenBoards
   ergaenzen. Die App verwendet bis dahin konservative Labelregeln. AKN-Sonderfall mit verlorenem
   fuehrendem 2 bewusst behandeln, nicht weltweit einfach Nullen entfernen.
2. Gattungs-Labels getrennt reparieren: RJ 174 erscheint derzeit als ICE 27, weil DFR_TRAIN_PRE allein
   aus route_type 101/102 ableitet. Zugnummer und Linienlabel nicht wieder vermischen.
3. App v1.6.99-Kandidat (NUR Idee, nie beauftragt): Zwei-Farb-Strahl - GPS-Strahl blau/lila plus
   gruener Bus-Fortschritts-Teilstrahl durch die Knoten.
4. Strahl-Verhalten v1.6.91 von Timo im naechsten Bus-Ritt testen (Einstieg, kontinuierlicher
   Strahl, pendelnde Spitze, ~-Zeiten, kein Blinken). Web-Version jeweils erst nach seinem Upload.
5. Feature-Liste im Ueber-Reiter der App hat weiterhin eine Luecke bei v1.6.84-91; neuester Eintrag ist
   jetzt v1.6.98. Aeltere Versionen bei Bedarf nachpflegen.
6. Timo kann aufraeumen: alter Index backup_dodp_20261123 (ca. 215 MB) und Branch dfr-lint
   (leer, Workflow laeuft laengst auf main).
7. Berlin-Binnen-Routings brauchen 18-25 s gegen den 25-s-Timeout (v0.2.14-Kostfall-Klasse;
   praktisch unkritisch, weil die App in Berlin VBB nutzt und delfirouting dort nur Fallback ist).
8. nah.sh-Vergleichsmessungen kann nur Timo selbst fahren (Zugangs-/Testkontext).
9. 240er-Benchmark-Matrix (Shell-Skript, liegt im Google-Drive-Ordner _MISTRAL) gegen neue Staende
   wiederholen, wenn sich die Engine aendert.
10. Fuer eine vollstaendig typisierte Bahn-/Bus-Unterscheidung koennte der Router route_type als
    additives Opt-in-Feld liefern. Bis dahin zeigt CitySurfers Zugnummern nur bei konservativ
    erkannten Bahnlabels und keine Bus-internen Fahrtcodes. TransFinitLauncher ist separat.

## 10. Verifikations- und Testrezepte

- Regressionstests: node --test tests/*.test.js, php tests/dfr-train-number-test.php,
  php tests/dfr-route-number-test.php, php tests/dfr-transfer-test.php und
  php tests/dfr-transfer-engine-test.php. DODP-Abnahme mit
  `python3 tests/dfr-route-number-dodp-test.py --zip <dodp.zip> --mannheim-before <vor.json`
  optional ergaenzen um `--mannheim-after <opt-in.json> --mannheim-optout-after <opt-out.json>`.
  Details und exemplarischer Aufruf: docs/delfirouting-route-numbers.md.
- Server-Selbsttest: ?probe=1 (liefert Version, Index, rcache-Selbsttest mit Rechten/APCu/Fehlern).
- Kiel-Routing (Linie 22): ?from=54.34751,10.09477&to=54.35518,10.07141 (Kronshagen Vulkanweg ->
  Kiel An der Au).
- Abfahrts-Board: ?dep=54.34751,10.09477
- Stop-Katalog: ?stopcatalog=53.55285,10.00716&days=7 (HH Hbf), kombinierbar mit
  &destination=54.31499,10.13198 (nur direkte Hamburg-Kiel-Fahrten, destinationFiltered:true)
  und &lines=RE7 und seit v0.2.34 &trainNumbers=1.
- Fahrtlauf: ?trip=<TripNr>
- Langstrecken (15-25 s Serverzeit, Messtrick): ERSTEN identischen Abruf feuern (laeuft evtl. ins
  Fetcher-Timeout, der Server cacht das Ergebnis trotzdem im rcache), DANACH denselben Abruf
  identisch wiederholen -> Treffer mit cached:1 in Millisekunden. TTL 600 s.
- Nach App-Push: APK-Build beobachten, Release android-latest pruefen (versionName/versionCode im
  AXML, gebuendelte index.html byte-identisch mit main).
- Nach delfirouting-Push: .build/dfr-lint.txt (ts + "No syntax errors detected").

## 11. Historie-Kurzfassung der letzten App-Versionen (Details: git log)

- v1.6.89 (vc 217): GPS-Strahl als eigener Track statt kompletter Bus-Verlauf (tripBeamGeo).
- v1.6.90 (vc 218): Fruehere-Sprung-Fix bei DB-Stationen (NAH.SH-TripSearch-Tagesoffset um
  Mitternacht, parseRoutePage nutzt outCon.date).
- v1.6.91 (vc 219): Strahl ab Einstiegs-Station (tripBeamBoard) kontinuierlich bis zur pendelnden
  GPS-Spitze, keine Segment-Restarts; Wechsel-Blinken der Zeitanzeige entfernt; alle Ungefaehr-
  Zeichen durch ~ ersetzt; Hilfe-Satz aktualisiert.
- v1.6.98 (vc 226): Flachmodus der Haltestellensuche mit zwei lesbaren Zeilen je Abfahrt,
  vollständiger Richtung und Station sowie Frühere oben und Spätere unten. Bis zu sechs neue
  Verbindungen je Druck über allen erreichbaren Haltestellen, taggenaue Deduplizierung und
  erhaltene Seiten bei Refreshs. Zwölf neue Tests, insgesamt 61 JavaScript-Tests.
- v1.6.97 (vc 225): Sekunden-Countdowns in Fahrtverlauf, Routen, Zwischenabschnitten und erweiterten
  Halten. Live-Zielsekunden aus dem Stationsboard haben an der Einstiegsstation Vorrang, auch ohne GPS-ETA.
  Die 180-Sekunden-Grenze bleibt unveraendert. Routensuche mit verbindlicher 🕒-Abfahrtssortierung,
  korrigiertem Sortier-Klick und robustem Frühere/Spätere-Paging ueber Dubletten und Fussweg-Seiten.
  Mindest-Umsteigezeit von zwei Minuten in App und Router, Same-Vehicle ausgenommen. Einundzwanzig neue
  Tests, insgesamt 49 JavaScript-Tests.
- v1.6.96 (vc 224): HAFAS-Abfahrtstafeln standardmäßig exakt auf die ausgewählte Elternstation
  begrenzt. Option 📍 Umgebung mit separaten, auswählbaren Stationsgruppen und je Reiter gespeichertem
  Zustand. Parent-Gruppierung erhält An der Au und Schneiderkamp vollständig; Paginierung und Alarme
  filtern erst nach den Rohseiten. Zehn neue Tests, insgesamt 28 JavaScript-Tests.
- v1.6.95 (vc 223): Zugnummern auch aus HAFAS-Live-Boards via matchId, prod.number als
  Fallback. Erkannte Zugzeilen in den Abfahrtsuebersichten sind zweizeilig: Linienlabel und
  Zugnummer blau oben, Abfahrtszeit mit Status links darunter. Sieben neue Tests fuer
  Felduebernahme, Anker-Pfad, CSS-Klassen und unveraenderte Buszeilen.
- v1.6.94 (vc 222): Fix fuer ausdruecklich zeitverankerte Abfahrtslisten in der Vergangenheit.
  Der Live-Filter fuer abgefahrene Verbindungen wird nur dort ausgelassen; „Jetzt“ behält die
  bisherige Drei-Minuten-Grenze. Drei Regressionstests decken Past-, Live- und Grenzwert ab.
- v1.6.93 (vc 221): routeNumbers=1 in den delfirouting-App-Abfragen mit Nummernanzeige; Zugnummern
  auch fuer erkannte Regional- und weitere Bahnlabels, abweichende routeNumber als "Linie ..." bei
  Fernbussen und anderen Linien. Stringwerte wie 027/N7109 bleiben erhalten, Duplikate, fehlende Werte,
  unsichere Labels und Bus-interne Fahrtcodes bleiben ohne Zusatz; acht JavaScript-Regressionstests.
- v1.6.92 (vc 220): trainNumber in delfirouting-Routing-Legs und App-Abfragen; numerische ICE/IC-Anzeige
  mit Zug-Nr. nach Entfernen fuehrender Nullen, Opt-in-getrennter Cache und Fallback fuer alle anderen
  Linien/Betreiber. Datenlage und RJ/ICE-Label-Sonderfall dokumentiert.

Server-Historie: komplette v0.2.x-Serie im Kopf von delfirouting.php (v0.2.27 Zielfilter +
ICE-Label, v0.2.28 probe-Selbsttest, v0.2.29 rcache-Wurzelfix DFR_RC_TTL, v0.2.30 Import-Haertung,
v0.2.31 Typ-Praefixe + relbl, v0.2.32/33 muster-bewusster Scan, v0.2.34 opt-in trainNumber,
v0.2.35 trainNumber in Routing-Legs + Cache-Trennung + Datenlagen-Korrektur,
v0.2.36 opt-in routeNumber aus der DODP-Routenrelation + trroute.bin + Rebuild und Abnahmetests,
v0.2.37 Near-Stops nach Gehzeit + echter Distanz + Stop-Nr,
v0.2.38 Mindest-Umsteigezeit zwei Minuten + Engine- und App-Filter).
