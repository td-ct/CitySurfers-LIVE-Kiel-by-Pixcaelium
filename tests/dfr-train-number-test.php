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
eval(sourceBetween($source, 'class DfrIdx {', 'function dfr_idx('));
eval(sourceBetween($source, 'function dfr_fopen(', 'function dfr_dprof('));
eval(sourceBetween($source, 'function dfr_trip_number(', '/** v0.2.34: Opt-in'));
eval(sourceBetween($source, 'function dfr_train_number_field(', '/** v0.2.9'));
eval(sourceBetween($source, 'function dfr_rc_key(', '/* Treffer'));

$check = function (bool $condition, string $message): void {
    if (!$condition) throw new RuntimeException($message);
};
$fixed = function (string $value): string {
    $value = substr($value, 0, 32);
    return $value . str_repeat("\0", 32 - strlen($value));
};

$dir = sys_get_temp_dir() . '/dfr-train-number-' . bin2hex(random_bytes(6));
if (!mkdir($dir, 0700, true)) throw new RuntimeException('Tempverzeichnis nicht erzeugbar');

try {
    file_put_contents($dir . '/trnumber.bin', $fixed('000506') . $fixed('') . $fixed('001277'));
    $ix = new DfrIdx();
    $ix->dir = $dir;

    $check(dfr_trip_number($ix, 0) === '000506', 'Rohwert 000506 wurde veraendert');
    $check(dfr_trip_number($ix, 1) === '', 'Leere Nummer fehlt');
    $check(dfr_trip_number($ix, 2) === '001277', 'Zweite Nummer falsch gelesen');
    $check(dfr_trip_number($ix, 3) === '', 'Zugriff hinter Dateiende muss leer bleiben');
    $check(dfr_train_number_field($ix, 0, []) === [], 'Opt-out darf kein Feld liefern');
    $check(dfr_train_number_field($ix, 0, ['trainNumbers' => 1]) === ['trainNumber' => '000506'], 'Opt-in Feld fehlt');
    $check(dfr_train_number_field($ix, 1, ['trainNumbers' => 1]) === [], 'Leere Nummer darf nicht ausgegeben werden');

    $missing = new DfrIdx();
    $missing->dir = $dir . '/missing';
    $check(dfr_trip_number($missing, 0) === '', 'Fehlende trnumber.bin muss kompatibel bleiben');

    $off = dfr_rc_key('53.1,10.1', '54.1,11.1', 1170, 200, 8, 'walk', '20261226', false);
    $offAgain = dfr_rc_key('53.1,10.1', '54.1,11.1', 1170, 200, 8, 'walk', '20261226', false);
    $on = dfr_rc_key('53.1,10.1', '54.1,11.1', 1170, 200, 8, 'walk', '20261226', true);
    $check($off === $offAgain, 'Cache-Schluessel ist nicht deterministisch');
    $check($off !== $on, 'Cache trennt trainNumbers nicht');

    $check(substr_count($source, '$leg += dfr_train_number_field($ix, (int)$st[\'trip\'], [\'trainNumbers\' => 1]);') === 1,
        'Routing-Legs sind nicht mit dem Opt-in verdrahtet');

    echo "OK\n";
} finally {
    @unlink($dir . '/trnumber.bin');
    @rmdir($dir);
}
