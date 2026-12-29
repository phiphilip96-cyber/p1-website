<?php
// Prüfadresse für die zeitgesteuerte Umschaltung (Countdown bis 01.01.2027, siehe .htaccess).
// Zeigt nur Uhrzeiten, den Stand der Website, ob der Server das CRM erreicht und ob das CRM die Felder der
// Formulare kennt – keine Daten.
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

// Kennt das CRM die Felder, die die Formulare dieser Website mitschicken (Kurswunsch, Nachricht, Aktion)?
// Die Probe schickt eine absichtlich unvollständige Anfrage: ohne Namen, Telefon und E-Mail, nur mit einer zu langen
// Nachricht. Das CRM lehnt sie in jedem Fall schon bei der Eingabeprüfung ab (HTTP 422) und legt nichts an.
// Nennt die Ablehnung das Feld „nachricht“, kennt das CRM die Felder (ja); sonst übergeht es sie (nein).
// Höchstens eine Probe je Minute.
function crm_felder_probe($url = 'https://crm.p1-pforzheim.de/api/public/p1/kontakt') {
    $datei = sys_get_temp_dir() . '/p1_crm_felder.txt';
    $alt = @file_get_contents($datei);
    if ($alt !== false && time() - (int)@filemtime($datei) < 60) return trim($alt);
    if (!function_exists('curl_init')) {
        $erg = 'kein_curl';
    } else {
        $ch = curl_init($url);
        curl_setopt_array($ch, [
            CURLOPT_POST => true,
            CURLOPT_POSTFIELDS => json_encode(['nachricht' => str_repeat('x', 2001)]),
            CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
            CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_TIMEOUT => 5,
        ]);
        $antwort = curl_exec($ch);
        $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
        $nr = curl_errno($ch);
        curl_close($ch);
        if ($code !== 422) {
            $erg = 'unklar_' . ($code ?: 'fehler' . $nr);
        } else {
            $erg = 'nein';
            $j = json_decode((string)$antwort, true);
            $liste = (is_array($j) && isset($j['detail']) && is_array($j['detail'])) ? $j['detail'] : [];
            foreach ($liste as $e) {
                if (is_array($e) && isset($e['loc']) && is_array($e['loc']) && in_array('nachricht', $e['loc'], true)) $erg = 'ja';
            }
        }
    }
    @file_put_contents($datei, $erg, LOCK_EX);
    return $erg;
}
echo "crm_formularfelder=" . crm_felder_probe() . "\n";
echo "php=" . ((function_exists('curl_init') && function_exists('mb_substr')) ? 'ok' : 'unvollstaendig') . "\n";
