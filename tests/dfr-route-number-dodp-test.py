#!/usr/bin/env python3
import argparse
import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

EXPECTED = {
    2806453: ('7151551_201', 'N7109'),
    2806454: ('7151551_201', 'N7109'),
    2807150: ('3988636_201', 'N109'),
    2807151: ('3988636_201', 'N109'),
    2807152: ('3988636_201', 'N109'),
    2807177: ('3988627_201', '900'),
    2807182: ('3988627_201', '900'),
    2807296: ('3988588_201', '198'),
    2807298: ('3988588_201', '198'),
    2807354: ('3988556_201', '1326'),
    2807355: ('3988556_201', '1326'),
    2807368: ('3988546_201', '122'),
    2807371: ('3988546_201', '122'),
    2807373: ('3988543_201', '109'),
    2807374: ('3988543_201', '109'),
    2807376: ('3988542_201', '108'),
    2807381: ('3988542_201', '108'),
    2807619: ('3988508_201', '027'),
    2807644: ('3988508_201', '027'),
}
EXPECTED_TRIP_IDS = {
    2807371: '3501702412',
    2807381: '3501702360',
}
DIRECTION_PAIRS = [
    (2806453, 2806454),
    (2807151, 2807152),
    (2807177, 2807182),
    (2807296, 2807298),
    (2807354, 2807355),
    (2807368, 2807371),
    (2807373, 2807374),
    (2807376, 2807381),
    (2807619, 2807644),
]


def rows(archive, member):
    with archive.open(member) as handle:
        yield from csv.DictReader(io.TextIOWrapper(handle, encoding='utf-8-sig', newline=''))


def load_routes(archive):
    routes = {}
    ambiguous = set()
    for row in rows(archive, 'routes.txt'):
        route_id = row['route_id']
        number = row.get('route_short_name', '')
        if route_id in ambiguous:
            continue
        if route_id in routes and routes[route_id].get('route_short_name', '') != number:
            routes[route_id]['route_short_name'] = ''
            ambiguous.add(route_id)
        else:
            routes[route_id] = row
    return routes, ambiguous


def load_catalog(path):
    data = json.loads(Path(path).read_text())
    departures = [dep for day in data['days'] for dep in day['deps']]
    return data, departures


def map_trips(archive, wanted):
    found = {}
    seen = set()
    internal_nr = 0
    for row in rows(archive, 'trips.txt'):
        trip_id = row['trip_id']
        if not trip_id or '\t' in trip_id or trip_id in seen:
            continue
        seen.add(trip_id)
        if internal_nr in wanted:
            found[internal_nr] = row
        internal_nr += 1
    missing = wanted - found.keys()
    assert not missing, f'Trips fehlen im DODP-Import: {sorted(missing)}'
    assert internal_nr == 3581759, f'Unerwartete Tripzahl: {internal_nr}'
    return found, internal_nr


def route_number(routes, trip):
    route = routes.get(trip['route_id'])
    assert route is not None, f"route_id fehlt: {trip['route_id']}"
    return route.get('route_short_name', '')


def compare_catalogs(before, after, trips, routes, opt_in):
    assert len(before['days']) == len(after['days']), 'Tagesstruktur veraendert'
    route_count = 0
    for before_day, after_day in zip(before['days'], after['days']):
        assert before_day['day'] == after_day['day'], 'Tag veraendert'
        before_deps = before_day['deps']
        after_deps = after_day['deps']
        assert len(before_deps) == len(after_deps), 'Abfahrten verloren oder hinzugekommen'
        identity = lambda dep: (dep['depMin'], dep['stop_nr'], dep['trip'], dep['seq'])
        old_by_id = {identity(dep): dep for dep in before_deps}
        new_by_id = {identity(dep): dep for dep in after_deps}
        assert len(old_by_id) == len(before_deps) and len(new_by_id) == len(after_deps), 'Doppelte Abfahrts-Identitaet'
        assert old_by_id.keys() == new_by_id.keys(), 'Abfahrten verloren, hinzugekommen oder veraendert'
        for departure_id, old in old_by_id.items():
            new = new_by_id[departure_id]
            for key, value in old.items():
                assert key in new and new[key] == value, f'Bestandsfeld veraendert: {key} bei Trip {old["trip"]}'
            extras = set(new) - set(old)
            assert extras <= {'routeNumber'}, f'Unerwartete neue Felder: {extras}'
            expected = route_number(routes, trips[old['trip']])
            if opt_in and expected:
                assert new.get('routeNumber') == expected, f"routeNumber falsch bei Trip {old['trip']}"
                assert isinstance(new['routeNumber'], str), 'routeNumber ist kein String'
                route_count += 1
            else:
                assert 'routeNumber' not in new, f"routeNumber ohne Opt-in oder ohne Quelle bei Trip {old['trip']}"
    return route_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', required=True)
    parser.add_argument('--mannheim-before')
    parser.add_argument('--mannheim-after')
    parser.add_argument('--mannheim-optout-after')
    args = parser.parse_args()
    assert bool(args.mannheim_before) or not (args.mannheim_after or args.mannheim_optout_after)

    before = before_deps = None
    wanted = set(EXPECTED)
    if args.mannheim_before:
        before, before_deps = load_catalog(args.mannheim_before)
        assert len(before['days']) == 1, 'Mannheim-Test erwartet days=1'
        assert len(before_deps) == 1800, f'Mannheim: {len(before_deps)} statt 1800 Abfahrten'
        missing_train = [dep for dep in before_deps if 'trainNumber' not in dep]
        assert len(missing_train) == 67, f'Mannheim: {len(missing_train)} statt 67 ohne trainNumber'
        assert {dep['stop_nr'] for dep in missing_train} == {370237}, 'Bussteig 370237 abweichend'
        wanted.update(dep['trip'] for dep in before_deps)

    with zipfile.ZipFile(args.zip) as archive:
        routes, ambiguous = load_routes(archive)
        trips, trip_rows = map_trips(archive, wanted)

        for nr, (route_id, number) in EXPECTED.items():
            trip = trips[nr]
            assert trip['route_id'] == route_id, f'Trip {nr}: route_id falsch'
            assert route_number(routes, trip) == number, f'Trip {nr}: routeNumber falsch'
        for nr, trip_id in EXPECTED_TRIP_IDS.items():
            assert trips[nr]['trip_id'] == trip_id, f'Trip {nr}: GTFS trip_id falsch'
        for left, right in DIRECTION_PAIRS:
            assert trips[left]['trip_headsign'] != trips[right]['trip_headsign'], f'Richtungsfall {left}/{right} nicht unterscheidbar'
            assert trips[left]['route_id'] == trips[right]['route_id'], f'Richtungsfall {left}/{right}: Route wechselt'
        assert trips[2806453]['route_id'] != trips[2807373]['route_id'], 'N7109 und 109 wurden vermischt'
        assert trips[2807151]['route_id'] != trips[2807373]['route_id'], 'N109 und 109 wurden vermischt'
        assert route_number(routes, trips[2807619]) == '027', '027 wurde numerisch verfälscht'
        assert route_number(routes, trips[2806453]) == 'N7109', 'N7109 wurde numerisch verfälscht'

        summary = {
            'dodp_trips': trip_rows,
            'acceptance_trips': len(EXPECTED),
            'direction_pairs': len(DIRECTION_PAIRS),
            'ambiguous_routes': len(ambiguous),
            'trip_2807371': {'trip_id': trips[2807371]['trip_id'], 'route_id': trips[2807371]['route_id'], 'routeNumber': route_number(routes, trips[2807371])},
            'trip_2807381': {'trip_id': trips[2807381]['trip_id'], 'route_id': trips[2807381]['route_id'], 'routeNumber': route_number(routes, trips[2807381])},
        }

        if before is not None:
            missing_train = [dep for dep in before_deps if 'trainNumber' not in dep]
            numbers = {dep['trip']: route_number(routes, trips[dep['trip']]) for dep in missing_train}
            assert all(numbers.values()), 'Mannheim: eine bisher fehlende Nummer bleibt ohne DODP-Quelle'
            agencies = {routes[trips[dep['trip']]['route_id']].get('agency_id') for dep in missing_train}
            assert agencies == {'13794'}, f'Mannheim: unerwartete Agencies {agencies}'
            counts = Counter(numbers.values())
            expected_counts = {'027': 8, '108': 8, '122': 2, '109': 2, 'N109': 2, '198': 2, '900': 2, '1326': 1}
            for number, count in expected_counts.items():
                assert counts[number] == count, f'Mannheim {number}: {counts[number]} statt {count}'
            summary['mannheim_before'] = {
                'departures': len(before_deps),
                'without_trainNumber': len(missing_train),
                'with_dodp_routeNumber': len(numbers),
                'routeNumber_counts': dict(sorted(counts.items())),
            }

        if args.mannheim_after:
            after, _ = load_catalog(args.mannheim_after)
            summary['mannheim_after_routeNumbers'] = compare_catalogs(before, after, trips, routes, True)
        if args.mannheim_optout_after:
            after, _ = load_catalog(args.mannheim_optout_after)
            summary['mannheim_optout_routeNumbers'] = compare_catalogs(before, after, trips, routes, False)

    print(json.dumps({'ok': True, **summary}, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
