# p1-pforzheim.de

Statische Website des P1 Performance Center (Eutingen), ausgeliefert von Apache/PHP im Container.

- `site/` – die Seiten (Startseite, Kurse, Kursplan, Team, Kontakt, Impressum, Datenschutz, Danke/Fehler/404)
- `site/kontakt.php` – Kontaktformular: legt die Anfrage im CRM an (`POST https://crm.p1-pforzheim.de/api/public/p1/kontakt`)
  und schickt zusätzlich eine E-Mail (nur, wenn der Server Mail verschicken kann)
- `Dockerfile` – wird von Coolify gebaut, Port 80; HTTPS übernimmt der Coolify-Proxy

Änderungen: Dateien in `site/` anpassen, auf `main` pushen – Coolify baut neu.
