<?php
// Prüfadresse für die zeitgesteuerte Umschaltung (Countdown bis 01.01.2027, siehe .htaccess).
// Zeigt nur Uhrzeiten, den Stand der Website und ob der Server das CRM erreicht – keine Daten.
// Kann mit dem Countdown-Block entfernt werden.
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

// Erreicht dieser Server das CRM? Die Formulare (kontakt.php) schicken ihre Anfragen von hier aus dorthin.
// Höchstens eine Probe je Minute, das Ergebnis liegt so lange in einer Zwischendatei.
function crm_probe() {
    $datei = sys_get_temp_dir() . '/p1_crm_probe.txt';
    $alt = @file_get_contents($datei);
    if ($alt !== false && time() - (int)@filemtime($datei) < 60) return trim($alt);
    if (!function_exists('curl_init')) {
        $erg = 'kein_curl';
    } else {
        $ch = curl_init('https://crm.p1-pforzheim.de/api/health');
        curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_TIMEOUT => 5]);
        curl_exec($ch);
        $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
        $nr = curl_errno($ch);
        curl_close($ch);
        $erg = ($code >= 200 && $code < 300) ? 'erreichbar' : ('nicht_erreichbar_' . ($code ?: 'fehler' . $nr));
    }
    @file_put_contents($datei, $erg, LOCK_EX);
    return $erg;
}
echo "crm=" . crm_probe() . "\n";
echo "php=" . ((function_exists('curl_init') && function_exists('mb_substr')) ? 'ok' : 'unvollstaendig') . "\n";
