<?php
declare(strict_types=1);

$source = file_get_contents(dirname(__DIR__) . '/delfirouting.php');
if ($source === false) throw new RuntimeException('delfirouting.php nicht lesbar');

function sourceBetween(string $source, string $start, string $end): string {
    $from = strpos($source, $start);
    if ($from === false) throw new RuntimeException('Start-Anker fehlt: ' . $start);
    $to = strpos($source, $end, $from + strlen($start));
    if ($to === false) throw new RuntimeException('End-Anker fehlt: ' . $end);
    return substr($source, $from, $to - $from);
}

eval(sourceBetween($source, 'const DFR_TIMEOUT_S', 'const DFR_MEM'));
eval(sourceBetween($source, 'class DfrIdx {', 'function dfr_idx('));
eval(sourceBetween($source, 'function dfr_board_rule(', 'function dfr_route('));

$GLOBALS['fakeDeps'] = [];
$GLOBALS['fakeTrips'] = [];

function dfr_near_stops(DfrIdx $ix, float $lat, float $lon, int $radius, int $maxN): array {
    if ($lat === 1.0) return [[1, 'A', 0.0, 0]];
    if ($lat === 3.0) return [[3, 'C', 0.0, 0]];
    return [];
}
function dfr_vm_wave(string $vm, int $walkMin, ?float $meters): int { return $walkMin; }
function dfr_dprof(DfrIdx $ix, int $stopNr) { return $GLOBALS['fakeDeps'][$stopNr] ?? [0, '']; }
function dfr_tprof(DfrIdx $ix, int $tripNr) { return $GLOBALS['fakeTrips'][$tripNr] ?? null; }
function dfr_trip_active(DfrIdx $ix, int $tripNr): bool { return true; }
function dfr_trip_label(DfrIdx $ix, int $tripNr): string {
    return [100 => '22', 200 => '81', 201 => '81', 300 => '42'][$tripNr] ?? 'X';
}
function dfr_trip_headsign(DfrIdx $ix, int $tripNr): string { return 'Testziel'; }
function dfr_stop_name(DfrIdx $ix, int $stopNr): string { return [1 => 'A', 2 => 'B', 3 => 'C'][$stopNr] ?? '?'; }
function dfr_stop_ll(DfrIdx $ix, int $stopNr) { return [(float)$stopNr, 0.0]; }
function dfr_trans_near(DfrIdx $ix, int $stopNr): array { return []; }
function dfr_leg_calc(string $vm, float $la1, float $lo1, float $la2, float $lo2): array { return [0, 0]; }
function dfr_trip_seg(DfrIdx $ix, int $tripNr, int $boardSeq, int $boardStop,
    int $exitStop, int $depMin, int $arrMin, int $dM): array { return []; }
function dfr_min2hm(int $m): string { return sprintf('%02d:%02d', intdiv($m, 60) % 48, $m % 60); }

eval(sourceBetween($source, 'function dfr_route(', '/* ============================================================= I/O */'));

function depBlock(array $rows): array {
    $bin = '';
    foreach ($rows as [$dep, $trip, $seq]) $bin .= pack('vVv', $dep, $trip, $seq);
    return [count($rows), $bin];
}
function tripBlock(array $rows): array {
    $bin = '';
    foreach ($rows as [$seq, $dep, $arr, $stop]) $bin .= pack('vvvV', $seq, $dep, $arr, $stop);
    return [count($rows), $bin];
}
function jnyIds(array $conn): array {
    $ids = [];
    foreach ($conn['legs'] as $leg) if ($leg['k'] === 'jny') $ids[] = $leg['tid'];
    return $ids;
}

$check = function (bool $condition, string $message): void {
    if (!$condition) throw new RuntimeException($message);
};

$GLOBALS['fakeDeps'] = [
    1 => depBlock([[1169, 100, 0], [1188, 300, 0]]),
    2 => depBlock([[1174, 200, 0], [1176, 201, 0]]),
    3 => [0, ''],
];
$GLOBALS['fakeTrips'] = [
    100 => tripBlock([[0, 1169, 1169, 1], [1, 1174, 1174, 2]]),
    200 => tripBlock([[0, 1174, 1174, 2], [1, 1185, 1185, 3]]),
    201 => tripBlock([[0, 1176, 1176, 2], [1, 1187, 1187, 3]]),
    300 => tripBlock([[0, 1188, 1188, 1], [1, 1200, 1200, 3]]),
];
$dbg = null;
$result = dfr_route(new DfrIdx(), 1.0, 0.0, 3.0, 0.0, 1165, 200, 8, [], time() + 25,
    'walk', false, $dbg, false, false);
$check(isset($result['conns']) && count($result['conns']) === 1, 'Engine lieferte nicht genau eine gueltige Kette: ' . json_encode($result));
$ids = jnyIds($result['conns'][0]);
$check($ids === [100, 201], 'Engine waehlte nicht die gueltige 19:36-Verbindung: ' . json_encode($ids));
$check(!in_array(200, $ids, true), 'Unzulaessige 19:34-Verbindung blieb in der Ausgabe');

$GLOBALS['fakeDeps'][2] = depBlock([[1174, 200, 0]]);
unset($GLOBALS['fakeTrips'][201]);
$dbg = null;
$result = dfr_route(new DfrIdx(), 1.0, 0.0, 3.0, 0.0, 1165, 200, 8, [], time() + 25,
    'walk', false, $dbg, false, false);
$check(isset($result['conns']) && count($result['conns']) === 1, 'Nur unzulaessige Kette und Direktfahrt: unerwartete Ausgabe');
$ids = jnyIds($result['conns'][0]);
$check($ids === [300], 'Engine fiel nicht auf die spaetere Direktfahrt zurueck: ' . json_encode($ids));

echo "OK\n";
