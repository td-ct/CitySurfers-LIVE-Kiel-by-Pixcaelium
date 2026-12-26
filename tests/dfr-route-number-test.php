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

define('DFR_V', 'delfirouting test');
eval(sourceBetween($source, 'function dfr_csv(', '/** Header-Aliase'));
eval(sourceBetween($source, 'function dfr_hmap(', '/* -------------------------------------------------------------- Logs'));
eval(sourceBetween($source, 'class DfrIdx {', 'function dfr_idx('));
eval(sourceBetween($source, 'function dfr_fopen(', 'function dfr_dprof('));
eval(sourceBetween($source, 'function dfr_trip_route_number(', '/** v0.2.9'));
eval(sourceBetween($source, 'function dfr_rc_key(', '/* Treffer'));

$GLOBALS['dfrFixtureDir'] = '';
function dfr_dodp_find(): ?array {
    return [$GLOBALS['dfrFixtureDir'] . '/fixture.zip', 0];
}
function dfr_zip_lines($zipPath, string $member): ?array {
    $fh = fopen($GLOBALS['dfrFixtureDir'] . '/' . $member, 'rb');
    return $fh === false ? null : [null, $fh];
}
eval(sourceBetween($source, 'function dfr_relbl_trroute(', '/** v0.2.31'));

$check = function (bool $condition, string $message): void {
    if (!$condition) throw new RuntimeException($message);
};

$check(dfr_route_number_clean(' 027 ') === '027', 'Fuehrende Null verloren');
$check(dfr_route_number_clean('N7109') === 'N7109', 'Alphanumerische Nummer veraendert');
$check(dfr_route_number_clean("N\t7109") === 'N 7109', 'Tab nicht neutralisiert');
$check(strlen(dfr_fixed32('027')) === 32, 'Binärrecord nicht 32 Byte');
$check(dfr_fixed32('') === str_repeat("\0", 32), 'Leerrecord nicht aligned');
$map = []; $seen = []; $ambiguous = [];
$check(dfr_route_number_merge($map, $seen, $ambiguous, 'r1', '027') === '027', 'Erste Route nicht uebernommen');
$check(dfr_route_number_merge($map, $seen, $ambiguous, 'r1', '027') === '027', 'Identische Duplikat-Route verworfen');
$check(dfr_route_number_merge($map, $seen, $ambiguous, 'r1', '27') === '', 'Konflikt nicht als unbekannt markiert');
$check($map['r1'] === '' && isset($ambiguous['r1']), 'Konflikt nicht gemeldet');
$check(dfr_route_number_merge($map, $seen, $ambiguous, 'r1', '027') === '', 'Konflikt spaeter doch ausgegeben');

$dir = sys_get_temp_dir() . '/dfr-route-number-' . bin2hex(random_bytes(6));
if (!mkdir($dir, 0700, true)) throw new RuntimeException('Tempverzeichnis nicht erzeugbar');
$GLOBALS['dfrFixtureDir'] = $dir;

try {
    $values = ['027', '', 'N7109', '109', 'N109', '122', '108'];
    $binary = '';
    foreach ($values as $value) $binary .= dfr_fixed32($value);
    file_put_contents($dir . '/trroute.bin', $binary);
    $ix = new DfrIdx();
    $ix->dir = $dir;

    foreach ($values as $nr => $value)
        $check(dfr_trip_route_number($ix, $nr) === $value, 'Routennummer falsch gelesen bei Trip ' . $nr);
    $check(dfr_trip_route_number($ix, 99) === '', 'Interne Trip-Nr wurde als Nummer ausgegeben');
    $check(dfr_route_number_field($ix, 0, []) === [], 'Opt-out liefert routeNumber');
    $check(dfr_route_number_field($ix, 0, ['routeNumbers' => 1]) === ['routeNumber' => '027'], 'Opt-in 027 fehlt');
    $check(dfr_route_number_field($ix, 2, ['routeNumbers' => 1]) === ['routeNumber' => 'N7109'], 'Opt-in N7109 fehlt');
    $check(dfr_route_number_field($ix, 1, ['routeNumbers' => 1]) === [], 'Unbekannte Nummer wurde erfunden');

    $missing = new DfrIdx();
    $missing->dir = $dir . '/missing';
    $check(dfr_trip_route_number($missing, 0) === '', 'Fehlende trroute.bin ist nicht kompatibel');

    $keys = [];
    foreach ([[false, false], [false, true], [true, false], [true, true]] as [$train, $route]) {
        $key = dfr_rc_key('49.1,8.1', '50.1,9.1', 560, 200, 8, 'walk', '20261226', $train, $route);
        $check(!isset($keys[$key]), 'Cache-Schluessel trennt Opt-ins nicht');
        $keys[$key] = true;
    }
    $check(dfr_rc_key('49.1,8.1', '50.1,9.1', 560, 200, 8, 'walk', '20261226', false) ===
        dfr_rc_key('49.1,8.1', '50.1,9.1', 560, 200, 8, 'walk', '20261226', false, false),
        'Standard-Opt-out ist nicht kompatibel');

    file_put_contents($dir . '/routes.txt',
        "route_id,route_short_name,route_long_name,route_type\n" .
        "r0,000,Unused,201\n" .
        "r1,027,Amsterdam/Groningen/Essen - Munich,201\n" .
        "r2,N7109,Prague - Paris,201\n" .
        "r3,109,Prague - Paris,201\n" .
        "r4,N109,Prague - Nuremberg - Paris,201\n" .
        "r5,,Ohne Nummer,201\n" .
        "r6,122,Frankfurt - Lyon,201\n" .
        "r6,999,Konflikt,201\n");
    file_put_contents($dir . '/trips.txt',
        "route_id,service_id,trip_id\n" .
        "r0,s,t0\n" .
        "r1,s,t1\n" .
        "r2,s,t2\n" .
        "r3,s,t3\n" .
        "r4,s,t4\n" .
        "r5,s,t5\n" .
        "r6,s,t6\n");
    $trips = "0\tt1\tr1\n1\tt2\tr2\n2\tt3\tr3\n3\tt4\tr4\n4\tt5\tr5\n5\tt6\tr6\n";
    file_put_contents($dir . '/trips.tsv', $trips);

    $result = dfr_relbl_trroute($dir);
    $check($result['status'] === 'ok', 'relbl trroute schlug fehl: ' . json_encode($result));
    $check($result['trips'] === 6, 'relbl Tripzahl falsch');
    $check($result['missing'] === 2, 'Fehlende und mehrdeutige Nummern nicht gemeldet');
    $check($result['ambiguous'] === 1, 'Routenkonflikt nicht gemeldet');
    $rebuilt = file_get_contents($dir . '/trroute.bin');
    $expected = '';
    foreach (['027', 'N7109', '109', 'N109', '', ''] as $value) $expected .= dfr_fixed32($value);
    $check($rebuilt === $expected, 'relbl Relation oder String-Erhalt falsch');

    file_put_contents($dir . '/trips.tsv', "0\tt1\tfalsch\n1\tt2\tr2\n2\tt3\tr3\n3\tt4\tr4\n4\tt5\tr5\n5\tt6\tr6\n");
    $result = dfr_relbl_trroute($dir);
    $check($result['status'] === 'mismatch', 'Routen-ID-Mismatch nicht abortiert');
    $check(file_get_contents($dir . '/trroute.bin') === $expected, 'Bestand nach Routen-Mismatch veraendert');

    file_put_contents($dir . '/trips.tsv', "0\tfalsch\tr1\n1\tt2\tr2\n2\tt3\tr3\n3\tt4\tr4\n4\tt5\tr5\n5\tt6\tr6\n");
    $result = dfr_relbl_trroute($dir);
    $check($result['status'] === 'mismatch', 'Trip-ID-Mismatch nicht abortiert');
    $check(file_get_contents($dir . '/trroute.bin') === $expected, 'Bestand nach Trip-Mismatch veraendert');

    $check(substr_count($source, 'fwrite($fTrroute, $trrouteCache[$ri]);') === 2,
        'Beide Importpfade schreiben nicht trroute.bin');
    $check(substr_count($source, '+ dfr_route_number_field($ix, $tripNr, $q);') === 1,
        'Trip-Ausgabe nicht verdrahtet');
    $check(substr_count($source, '$e += dfr_route_number_field($ix, $trip, $q);') === 1,
        'Abfahrts-Board nicht verdrahtet');
    $check(substr_count($source, "+ dfr_route_number_field(\$ix, \$trip, \$q);") === 1,
        'Stopcatalog nicht verdrahtet');
    $check(substr_count($source, "['routeNumbers' => 1]") === 1,
        'Routing-Legs nicht verdrahtet');

    echo "OK\n";
} finally {
    foreach (['trroute.bin', 'trroute.bin.tmp', 'routes.txt', 'trips.txt', 'trips.tsv'] as $file)
        @unlink($dir . '/' . $file);
    @rmdir($dir);
}
