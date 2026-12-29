<?php
// Kontaktformular P1 Performance Center
// 1. legt die Anfrage direkt im CRM an (Nobiro, crm.p1-pforzheim.de): Lead "Neuer Lead", Rückruf-Aufgabe,
//    WhatsApp-Bestätigung über die Freigabe-Zentrale – derselbe Weg wie das bisherige Kontaktformular.
// 2. versucht zusätzlich eine E-Mail an info@ mit allen Angaben (Kurs, Nachricht). Auf dem jetzigen Server
//    (Container ohne Mailprogramm) kommt sie nicht an: Was das CRM nicht annimmt, erreicht niemanden –
//    der Besucher sieht dann die Fehlerseite.

// Meldungen von PHP gehören ins Protokoll des Servers, nie in die Antwort an den Besucher: Der Container läuft
// ohne php.ini (PHP zeigt Meldungen dann an), und eine einzige Zeile vor der Weiterleitung würde sie verhindern.
ini_set('display_errors', '0');

$crm_url    = 'https://crm.p1-pforzheim.de/api/public/p1/kontakt';
$empfaenger = 'info@p1-pforzheim.de';
$absender   = 'website@p1-pforzheim.de'; // Adresse deiner Domain (bei IONOS als Postfach oder Weiterleitung anlegen)

if ($_SERVER['REQUEST_METHOD'] !== 'POST') { header('Location: /kontakt/'); exit; }
if (!empty($_POST['website'])) { header('Location: /danke/'); exit; }   // Spam-Schutz

function feld($k, $max = 2000) {
  $v = isset($_POST[$k]) ? trim((string)$_POST[$k]) : '';
  $v = str_replace(["\r", "\0"], '', $v);
  return mb_substr($v, 0, $max);
}

$vorname   = feld('vorname', 60);
$nachname  = feld('nachname', 60);
$tel       = feld('tel', 40);
$email     = feld('email', 120);
$kurs      = feld('kurs', 120);
$nachricht = feld('nachricht', 4000);
$seite     = feld('seite', 290);
// Aktion: nur bekannte Kennungen zählen (das Pop-up der Startseite schickt „startangebot-2027" mit)
$aktionen  = ['startangebot-2027' => 'Startangebot 2027 (Pop-up der Startseite)'];
$aktion    = feld('aktion', 40);
$aktion_name = isset($aktionen[$aktion]) ? $aktionen[$aktion] : '';
if ($aktion_name === '') $aktion = '';
$ds        = isset($_POST['datenschutz']);

if (mb_strlen($vorname) < 2 || $nachname === '' || $tel === '' || !filter_var($email, FILTER_VALIDATE_EMAIL) || !$ds) {
  header('Location: /fehler/'); exit;
}

// ---------- 1. CRM ----------
$herkunft = [];
foreach (['utm_source','utm_medium','utm_campaign','utm_content','fbclid','gclid'] as $k) {
  $w = feld($k, 200);
  if ($w !== '') $herkunft[$k] = $w;
}
// Anfrage aus einer Aktion: im CRM als Kampagne sichtbar – kam der Besucher schon über eine Anzeige
// mit eigener Kampagne, bleibt diese stehen und die Aktion steht im Inhalt.
if ($aktion !== '') {
  if (!isset($herkunft['utm_campaign'])) $herkunft['utm_campaign'] = $aktion;
  elseif (!isset($herkunft['utm_content'])) $herkunft['utm_content'] = $aktion;
}
$daten = [
  'vorname' => $vorname, 'nachname' => $nachname, 'email' => $email,
  'vorwahl' => '+49', 'telefon' => $tel, 'datenschutz' => true,
  'seite' => $seite !== '' ? $seite : 'https://p1-pforzheim.de/kontakt/',
  'herkunft' => (object)$herkunft, 'website' => '',
  // Kurswunsch, Nachricht und Aktion stehen im CRM am Lead und in der Rückruf-Aufgabe.
  // 'fassung' nennt den Wortlaut des Datenschutz-Hakens dieser Website („Ich habe die Datenschutzerklärung gelesen
  // und stimme der Verarbeitung meiner Daten zu.“) – im CRM hinterlegt unter backend/kontaktformular.py
  // (DATENSCHUTZ_FASSUNGEN). Wer den Satz auf der Website ändert, vergibt dort und hier eine neue Fassung.
  'kurs' => mb_substr(trim(preg_replace('/\s+/u', ' ', $kurs)), 0, 120),
  'nachricht' => mb_substr($nachricht, 0, 2000),
  'aktion' => $aktion_name,
  'fassung' => 'website-2026-12a',
];
$crm_ok = false; $crm_info = '';
if (function_exists('curl_init')) {
  $ch = curl_init($crm_url);
  curl_setopt_array($ch, [
    CURLOPT_POST => true,
    CURLOPT_POSTFIELDS => json_encode($daten),
    CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_CONNECTTIMEOUT => 5,
    CURLOPT_TIMEOUT => 10,
  ]);
  $antwort = curl_exec($ch);
  $status  = curl_getinfo($ch, CURLINFO_HTTP_CODE);
  $fehler  = curl_error($ch);
  curl_close($ch);
  $crm_ok = ($status >= 200 && $status < 300);
  if (!$crm_ok) {
    $msg = '';
    $j = json_decode((string)$antwort, true);
    if (is_array($j) && isset($j['detail']) && is_string($j['detail'])) $msg = $j['detail'];
    $crm_info = "CRM-Fehler (HTTP $status) " . ($msg ?: $fehler);
    // Eingabefehler, die das CRM meldet (z. B. Telefonnummer), dem Besucher zeigen
    if ($status === 400) { header('Location: /fehler/'); exit; }
  }
} else {
  $crm_info = 'CRM nicht erreicht: PHP ohne cURL';
}

// ---------- 2. E-Mail ----------
$name = "$vorname $nachname";
$betreff = ($aktion !== '' ? 'Startangebot – ' : '') . 'Probetraining-Anfrage: ' . str_replace("\n", ' ', $kurs) . ' – ' . str_replace("\n", ' ', $name);
$text  = "Neue Anfrage über p1-pforzheim.de\n";
$text .= $crm_ok ? "Im CRM angelegt (Lead + Rückruf-Aufgabe).\n\n" : "ACHTUNG: NICHT im CRM angelegt – bitte von Hand eintragen. $crm_info\n\n";
if ($aktion !== '') $text .= "Aktion:   $aktion_name\n";
$text .= "Name:     $name\nTelefon:  $tel\nE-Mail:   $email\nKurs:     $kurs\n\nNachricht:\n$nachricht\n\n";
if ($herkunft) { foreach ($herkunft as $k => $w) $text .= "$k: $w\n"; $text .= "\n"; }
$text .= "Datenschutz-Einwilligung: ja\nGesendet am: " . date('d.m.Y H:i') . "\n";

$header  = "From: P1 Website <$absender>\r\n";
$header .= "Reply-To: " . str_replace("\n", '', $email) . "\r\n";
$header .= "Content-Type: text/plain; charset=UTF-8\r\n";
$mail_ok = mail($empfaenger, '=?UTF-8?B?' . base64_encode($betreff) . '?=', $text, $header, '-f' . $absender);

header('Location: ' . (($crm_ok || $mail_ok) ? '/danke/' : '/fehler/'));
exit;
