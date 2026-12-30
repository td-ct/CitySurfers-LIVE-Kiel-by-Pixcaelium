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

eval(sourceBetween($source, 'const DFR_TRANS_M', 'const DFR_TRANS_MAX'));
eval(sourceBetween($source, 'function dfr_board_rule(', 'function dfr_route('));

$check = function (bool $condition, string $message): void {
    if (!$condition) throw new RuntimeException($message);
};

$check(DFR_CHANGE_MIN === 2, 'Mindest-Umsteigezeit ist nicht zwei Minuten');
$check(dfr_board_rule(null) === [null, 0], 'Startzugriff bekommt unnoetigen Puffer');
$check(dfr_board_rule('j3351468|10|123|1174|1174') === [3351468, 2], 'Fahrzeugwechsel ohne Puffer');
$check(dfr_board_rule('w123|1') === [null, 1], 'Ein-Minuten-Fussweg wird nicht auf zwei Minuten ergaenzt');
$check(dfr_board_rule('w123|2') === [null, 0], 'Zwei Minuten Fussweg bekommen Zusatzpuffer');
$check(dfr_board_rule('w123|5') === [null, 0], 'Fuenf Minuten Fussweg werden kuenstlich verlaengert');

$prev = ['trip' => 3351468, 'arr' => 1174];
$check(!dfr_transfer_gap_ok($prev, ['trip' => 3345553, 'dep' => 1174]), 'Screenshot-Transfer mit null Minuten akzeptiert');
$check(!dfr_transfer_gap_ok($prev, ['trip' => 3345553, 'dep' => 1175]), 'Transfer mit einer Minute akzeptiert');
$check(dfr_transfer_gap_ok($prev, ['trip' => 3345553, 'dep' => 1176]), 'Transfer mit zwei Minuten abgelehnt');
$check(dfr_transfer_gap_ok($prev, ['trip' => 3351468, 'dep' => 1174]), 'Gleiches Fahrzeug faelschlich als Umstieg gewertet');
$check(dfr_transfer_gap_ok(['trip' => 1, 'arr' => 1439], ['trip' => 2, 'dep' => 1441]), 'Mitternachtswechsel mit zwei Minuten abgelehnt');
$check(!dfr_transfer_gap_ok(['trip' => 1, 'arr' => 1439], ['trip' => 2, 'dep' => 1440]), 'Mitternachtswechsel mit einer Minute akzeptiert');
$check(!dfr_transfer_gap_ok($prev, ['trip' => 3345553, 'dep' => 1170]), 'Rueckwaerts liegende Abfahrt als Folgetag akzeptiert');

$check(substr_count($source, '$boardRule = dfr_board_rule($parent[$stop] ?? null);') === 1,
    'Boarding-Regel ist nicht in der Wellen-Suche verdrahtet');
$check(substr_count($source, 'dfr_transfer_gap_ok($prevJny, $st2)') === 1,
    'Transfer-pruefung fehlt in der Ergebnisbildung');

echo "OK\n";
