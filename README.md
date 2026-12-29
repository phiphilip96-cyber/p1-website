# p1-pforzheim.de

Statische Website des P1 Performance Center (Eutingen), ausgeliefert von Apache/PHP im Container.

- `site/` – die Seiten (Startseite, Kurse, Kursplan, Team, Kontakt, Impressum, Datenschutz, Danke/Fehler/404)
- `site/kontakt.php` – Kontaktformular: legt die Anfrage im CRM an (`POST https://crm.p1-pforzheim.de/api/public/p1/kontakt`)
  und schickt zusätzlich eine E-Mail (nur, wenn der Server Mail verschicken kann)
- `Dockerfile` – wird von Coolify gebaut, Port 80; HTTPS übernimmt der Coolify-Proxy

- `site/countdown/` – Countdown bis 01.01.2027 mit Anmeldung zum Newsletter. Das Formular schickt der Browser direkt
  ans CRM (`POST https://crm.p1-pforzheim.de/api/public/p1/newsletter/formular`), das CRM leitet zurück auf
  `site/newsletter/danke/` bzw. `site/newsletter/fehler/` und verschickt die Bestätigungs-Mail (Double-Opt-in)
- `site/stand.php` – Prüfadresse: zeigt den Stand der Website und die Uhrzeit, mit der der Server umschaltet

## Countdown bis 01.01.2027, 00:00 Uhr

Bis dahin zeigt `p1-pforzheim.de` nur die Countdown-Seite (dazu Impressum, Datenschutz, Newsletter-Hinweisseiten);
jede andere Adresse leitet dorthin. Ab 00:00 Uhr (Europe/Berlin) liefert der Server von selbst die ganze Website aus,
und `/countdown/` führt auf die Startseite. Die Regeln stehen in `site/.htaccess` (Block „Countdown“), Apache läuft dafür
fest in UTC (`Dockerfile`). Über die Vorschau-Adresse des Servers ist immer die ganze Website zu sehen.

Prüfen: `https://p1-pforzheim.de/stand.php` muss `zeitzone=utc_ok` zeigen, vor der Umschaltung `modus=countdown`.
Nach dem 01.01.2027 können der Block in `.htaccess` und `stand.php` entfernt werden.

Änderungen: Dateien in `site/` anpassen, auf `main` pushen – in Coolify „Redeploy“ auslösen.
