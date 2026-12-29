<?php
// Prüfadresse für die zeitgesteuerte Umschaltung (Countdown bis 01.01.2027, siehe .htaccess).
// Zeigt nur Uhrzeiten und den Stand der Website – keine Daten. Kann mit dem Countdown-Block entfernt werden.
header('Content-Type: text/plain; charset=utf-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex');
$apache = $_SERVER['P1_ZEIT'] ?? $_SERVER['REDIRECT_P1_ZEIT'] ?? '';
$utc = gmdate('YmdHis');
$umschaltung = '20261231230000';   // 01.01.2027 00:00 Uhr in Berlin
$stand = @file_get_contents(__DIR__ . '/stand.txt');
echo "stand=" . trim($stand === false ? 'unbekannt' : $stand) . "\n";
echo "apache_zeit=" . ($apache !== '' ? $apache : 'unbekannt') . "\n";
echo "utc=" . $utc . "\n";
echo "umschaltung_utc=" . $umschaltung . "\n";
if ($apache === '') {
    echo "zeitzone=unbekannt\n";
} else {
    // Apache und PHP lesen die Uhr im Abstand von Millisekunden: mehr als ein paar Sekunden Unterschied heißt andere Zeitzone.
    $a = DateTime::createFromFormat('YmdHis', $apache, new DateTimeZone('UTC'));
    $b = DateTime::createFromFormat('YmdHis', $utc, new DateTimeZone('UTC'));
    $ok = $a && $b && abs($a->getTimestamp() - $b->getTimestamp()) <= 5;
    echo "zeitzone=" . ($ok ? 'utc_ok' : 'NICHT_UTC') . "\n";
    echo "modus=" . (strcmp($apache, $umschaltung) < 0 ? 'countdown' : 'offen') . "\n";
}
