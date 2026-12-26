# delfirouting v0.2.36: routeNumber

## Ergebnis und Scope

`routeNumbers=1` liefert das additive String-Feld `routeNumber` in:

- `stopcatalog` und `stopnr`,
- dem Abfahrts-Board `dep`,
- dem Fahrtlauf `trip`,
- den `jny`-Legs der Routing-Antwort.

`line` und `trainNumber` bleiben unveraendert. Ohne `routeNumbers=1` wird das Feld nicht ausgegeben. Ist keine oeffentliche Kurznummer vorhanden, wird das Feld ebenfalls weggelassen. Die interne numerische Trip-Nr wird niemals als Liniennummer verwendet.

Die Anzeige in CitySurfers oder TransFinitLauncher ist nicht Teil dieser Aenderung. `index.html` und die Android-Version bleiben unveraendert.

## Datenquelle und reproduzierbarer Stand

Die benoetigten Nummern sind bereits im Original-DODP-Datensatz enthalten. Eine FlixBus-Zusatzquelle und ein Crossfeed-Matching sind nicht erforderlich.

Verwendeter Stand:

- Datei: `20261221_fahrplaene_gesamtdeutschland_gtfs.zip`
- Download: <https://www.opendata-oepnv.de/fileadmin/datasets/delfi/20261221_fahrplaene_gesamtdeutschland_gtfs.zip>
- Oeffentlicher Einstieg: <https://mobi.nrw/gtfs-deutschland-gesamt.zip>
- Groesse: 667.873.716 Bytes
- Last-Modified: 19.12.2026 16:35:41 GMT
- Feed-Version: `2026-12-19T16:08:57`
- Gueltigkeit laut `feed_info.txt`: 05.12.2026 bis 31.03.2027
- SHA-256: `74529bcd42807f7074b731ed9a5034684053c056fd52f326cf5627e363ead741`
- Trips im Import: 3.581.759

Das ist derselbe DODP-Stand wie der aktive Index `dodp_20261221`. Die frueher gepruefte Datei `gtfs_generic_eu.zip` von FlixBus wird fuer die Produktivloesung nicht verwendet.

## Eindeutige ID-Relation

Der Import folgt ausschliesslich dieser Relation:

```text
trips.txt:route_id
  -> routes.txt:route_id
  -> route_short_name
```

Bei Free-Feeds mit abweichender Feldbenennung ist `short_name` der dokumentierte Alias fuer `route_short_name`. `trips.tsv` behaelt `route_id`. `trline.bin`, `line`, Langnamen, Richtungen und Koordinaten sind keine Join-Schluessel.

Wichtige nachgewiesene Relationen:

| Öffentliche Nummer | DODP `route_id` | Beispiel interne Trip-Nr | DODP `trip_id` |
|---|---|---:|---|
| `027` | `3988508_201` | 2807619 | `3501700694` |
| `108` | `3988542_201` | 2807381 | `3501702360` |
| `122` | `3988546_201` | 2807371 | `3501702412` |
| `198` | `3988588_201` | 2807296 | `3501703193` |
| `900` | `3988627_201` | 2807177 | `3501704123` |
| `1326` | `3988556_201` | 2807354 | `3501702593` |
| `109` | `3988543_201` | 2807373 | `3501702388` |
| `N7109` | `7151551_201` | 2806453 | `3523104084` |
| `N109` | `3988636_201` | 2807151 | `3501704339` |

`109` und `N7109` haben trotz gleichem Langnamen `Prague - Paris` verschiedene Routen-IDs. `N109` ist die eigene Route `Prague - Nuremberg - Paris`. Neun Richtungspaare wurden geprueft; die Zuordnung erfolgt nicht ueber die Richtung.

## Import und Binärformat

### `routes.tsv`

Neu ist eine additive vierte Spalte:

```text
route_id \t line \t type \t route_number
```

Die ersten drei Spalten und ihre Werte bleiben gleich. Aeltere Leser, die nur diese Spalten verwenden, bleiben kompatibel.

### `trroute.bin`

- Ein Record je interner Trip-Nr, genau 32 Bytes.
- Bytes 0 bis 30: unveraenderte oeffentliche Kurznummer, hoechstens 31 Bytes.
- Rest: NUL-Padding.
- Unbekannte Nummer: 32 NUL-Bytes, damit alle Folge-Offsets aligned bleiben.
- Zugriff: `tripNr * 32`, lokale Datei, kein HTTP und keine Datenbankabfrage.
- Handle-Cache wie bei den anderen Binärdateien plus Trip-Cache pro Request.

`027` bleibt `027`, `N7109` bleibt `N7109`. Leere Werte werden nicht durch `trip`, `line` oder einen Langnamen ersetzt.

Beide Importpfade, DODP-Vollbau und Free-Feed-Failsafe, schreiben die Datei. Vor dem Anhaengen wird `Dateigroesse == Anzahl Trips * 32` geprueft. Bei fehlender oder falscher Alignment bricht der Import mit `trroute_mismatch` ab, statt falsche Offsets zu erzeugen. Die Import-Logmeldung zaehlt fehlende Nummern und mehrdeutige Routen-IDs. Widersprechende doppelte `route_id` bleiben auch beim Vollbau ohne Nummernwert.

### Rebuild mit `relbl=1`

Fuer einen bereits vorhandenen DODP-Index:

```bash
php delfirouting.php relbl=1
```

Voraussetzung ist das zum Index passende DODP-Zip im bisherigen Suchpfad. Der Rebuild:

1. liest `routes.txt` und erkennt widersprechende Kurznamen je `route_id`,
2. geht `trips.tsv` und `trips.txt` in Importreihenfolge durch,
3. prueft je Datensatz sowohl `trip_id` als auch `route_id`,
4. schreibt `trroute.bin.tmp` und benennt die Datei nach der Groessenpruefung atomar um,
5. meldet `trroute`, `trroute_trips`, `trroute_missing` und `trroute_ambiguous`.

Bei Trip-/Routen-Mismatch bleibt eine vorhandene `trroute.bin` unveraendert. Nach dem Deploy ist `trroute === "ok"` und `trroute_trips === trip_rows` zu pruefen. Fehlende Nummern und Mehrdeutigkeiten sind als Datenluecken zu bewerten, nicht durch Namenraten zu fuellen.

Ein spaeterer Vollbau erzeugt die Datei automatisch und benötigt keinen separaten Rebuild.

## API und Beispiel-JSON

Abnahmeaufruf:

```text
delfirouting.php?stopcatalog=49.47949,8.47037&days=1&trainNumbers=1&routeNumbers=1
```

Abfahrt vorher, Live v0.2.35:

```json
{
  "line": "Frankfurt - Lyon",
  "dir": "Basel SBB (Meret Oppenheim-Street)",
  "dep": "09:20",
  "depMin": 560,
  "seq": 1,
  "trip": 2807371,
  "stop_nr": 370237,
  "stop_name": "Mannheim, Hauptbahnhof"
}
```

Dieselbe Abfahrt nachher mit `routeNumbers=1`:

```json
{
  "line": "Frankfurt - Lyon",
  "dir": "Basel SBB (Meret Oppenheim-Street)",
  "dep": "09:20",
  "depMin": 560,
  "seq": 1,
  "trip": 2807371,
  "stop_nr": 370237,
  "stop_name": "Mannheim, Hauptbahnhof",
  "routeNumber": "122"
}
```

Trip-Auszug vorher:

```json
{
  "ok": true,
  "v": "delfirouting 0.2.35",
  "src": "dodp",
  "day": "20261226",
  "trip": 2807371,
  "line": "Frankfurt - Lyon",
  "dir": "Basel SBB (Meret Oppenheim-Street)",
  "active": true
}
```

Trip-Auszug nachher, `stops` hier nur aus Platzgruenden weggelassen:

```json
{
  "ok": true,
  "v": "delfirouting 0.2.36",
  "src": "dodp",
  "day": "20261226",
  "trip": 2807371,
  "line": "Frankfurt - Lyon",
  "dir": "Basel SBB (Meret Oppenheim-Street)",
  "active": true,
  "routeNumber": "122"
}
```

Fuer `trip=2807381&trainNumbers=1&routeNumbers=1` lautet der neue Wert `"routeNumber": "108"`. Ein Aufruf ohne `routeNumbers=1` enthaelt weiterhin kein Feld.

## Verifikation

### Automatisierte Tests

```bash
php -l delfirouting.php
php tests/dfr-route-number-test.php
php tests/dfr-train-number-test.php
node --test tests/train-number.test.js

python3 tests/dfr-route-number-dodp-test.py \
  --zip /tmp/dodp-20261221.zip \
  --mannheim-before /tmp/dfr-mannheim-before.json \
  --mannheim-after /tmp/dfr-mannheim-after.json \
  --mannheim-optout-after /tmp/dfr-mannheim-optout-after.json
```

Ergebnisse:

- PHP-Lint: keine Syntaxfehler.
- Neuer PHP-Test: `OK`, einschließlich String-Erhalt, Opt-in/Opt-out, Cache-Trennung, Rebuild und Mismatch-Abbruch.
- Bestehender PHP-Zugnummer-Test: `OK`.
- Bestehende JavaScript-Tests: 6 von 6 bestanden.
- DODP-Test: 3.581.759 Trips, 19 Abnahme-Trips, neun Richtungspaare, keine mehrdeutigen Routen im verwendeten Stand.

### Mannheim und Trip-Abnahme

Die PHP-Ausgabe wurde zusaetzlich gegen einen temporaeren Sparindex mit denselben Binärformaten ausgefuehrt. Grundlage waren die gespeicherten Live-Antworten v0.2.35 und der oben dokumentierte DODP-Stand.

- Vorher: 1.800 Abfahrten, 1.733 mit `trainNumber`, 67 ohne `trainNumber`.
- Alle 67 fehlenden Zugnummern betreffen `stop_nr=370237`.
- Alle 67 Faelle sind im DODP der Agency `13794` (`FlixBus-de`) zugeordnet und haben eine nicht leere `route_short_name`.
- Mit Opt-in: weiterhin 1.800 Abfahrten; alle 1.800 haben in diesem Katalog eine DODP-Kurznummer und erhalten `routeNumber` als String.
- Ohne Opt-in: weiterhin 1.800 Abfahrten und kein `routeNumber`.
- Vergleich ueber `(depMin, stop_nr, trip, seq)`: Keine Abfahrt verloren oder hinzugekommen, alle vorherigen Abfahrtsfelder und Werte unveraendert.
- `trip=2807371`: `routeNumber === "122"`, bisherige Felder und fuenf Haltestellen unveraendert.
- `trip=2807381`: `routeNumber === "108"`, bisherige Felder und sieben Haltestellen unveraendert.
- Trip ohne Opt-in: kein `routeNumber`, bisherige Werte unveraendert.
- Separater `dep`-Lauf: drei Abfahrten, mit Opt-in drei `routeNumber`, ohne Opt-in keine; alle Bestandsfelder gleich.

Der Sparindex rekonstruiert Profile aus gerundeten JSON-Koordinaten. Deshalb vergleicht der automatisierte Test Abfahrtsidentitaeten und Inhalte, nicht die repräsentative Plattform-Nr oder die Reihenfolge gleich koordinierter Plattformen. Am Produktivcode wurden Stationsauswahl und Sortierung nicht geaendert. Ein lokaler Lauf mit 1.800 Abfahrten blieb unter einer Sekunde; das ist keine Produktiv-Benchmark.

Es wurde kein Deployment auf den Live-Server durchgefuehrt.

## Lizenz und Attribution

Die verwendeten Stammdaten stammen aus dem DELFI-Datensatz ueber die Deutschlandweite Open-Data-Plattform im ÖPNV:

- Daten: DELFI e.V., deutschlandweite Sollfahrplandaten GTFS.
- Lizenz laut Katalog: Creative Commons Namensnennung 4.0 International, CC BY 4.0.
- Lizenztext: <https://creativecommons.org/licenses/by/4.0/>
- Katalog: <https://www.opendata-oepnv.de/ht/de/organisation/delfi/startseite>

Passende Attribution:

```text
Fahrplandaten: DELFI e.V., bereitgestellt ueber die Deutschlandweite
Open-Data-Plattform im OEPNV (DODP), CC BY 4.0.
```

Die zusaetzliche FlixBus-Quelle `gtfs_generic_eu.zip` und deren ODbL-1.0-Bedingungen sind fuer diese Implementation nicht anwendbar, weil die Datei weder importiert noch zur Laufzeit abgefragt wird. Die Nummern stammen direkt aus dem CC-BY-DODP-Datensatz.
