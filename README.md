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
Für die Formulare: `crm=erreichbar` (der Server erreicht das CRM) und `crm_formularfelder=ja` (das CRM kennt Kurswunsch,
Nachricht und Aktion; `nein` heißt, es übergeht sie). Die zweite Probe schickt eine absichtlich unvollständige Anfrage,
die das CRM immer ablehnt – sie legt nichts an.
Nach dem 01.01.2027 können der Block in `.htaccess` und `stand.php` entfernt werden.

### Vorschau-Zugang vor der Umschaltung

- `https://p1-pforzheim.de/?vorschau=<Schlüssel>` setzt ein Cookie (`p1_vorschau`, nur für p1-pforzheim.de, drei Tage, nur über
  HTTPS) und führt auf die Startseite. Mit dem Cookie zeigt der Server schon vor dem 1.1. die ganze Website, auch die
  Formulare (`kontakt.php`). Ohne Cookie bleibt alles beim Countdown.
- In `site/.htaccess` steht nur die SHA-1-Prüfsumme des Schlüssels, an zwei Stellen (Eintritt und Countdown-Regel). Der
  Schlüssel selbst steht nirgends im Repo – aus dem Repo lässt sich der Zugang nicht ableiten.
- Neuer Schlüssel: zufälligen Wert aus `A–Z a–z 0–9 _ -` mit 20 bis 64 Zeichen erzeugen, `printf '%s' '<Schlüssel>' | sha1sum`,
  die Prüfsumme an beiden Stellen ersetzen.
- Schließen: die Eintritts-Regel und die `expr`-Bedingung der Countdown-Regel entfernen. Nach der Umschaltung wirkt der Zugang
  ohnehin nicht mehr; er fällt mit dem Countdown-Block weg.
- Prüfung am lokalen Apache: `werkzeug/pruefung/vorschau_pruefen.py` mit `werkzeug/pruefung/apache/` (vor und nach der
  Umschaltung, mit und ohne Zugang).

## Pop-up „Startangebot 2027“ (Startseite)

Auf der Startseite öffnet sich beim Einstieg ein Pop-up mit dem Startangebot und dem kurzen Formular
„Probetraining sichern“. Es geht wie das Kontaktformular an `site/kontakt.php` und von dort ins CRM, zusätzlich mit
`aktion=startangebot-2027` – im CRM steht das als Kampagne der Anfrage (kam der Besucher über eine Anzeige mit eigener
Kampagne, bleibt diese stehen und die Aktion steht im Inhalt); die E-Mail an info@ trägt „Startangebot“ im Betreff.

Von selbst öffnet es sich nur beim Einstieg auf die Startseite (auch direkt nach dem Countdown) – nicht beim Neuladen,
Zurückgehen oder nach einem Klick von einer eigenen Unterseite. Dort bleibt der Knopf „Startangebot 2027“ unten rechts.
Im Browser wird dafür nichts gespeichert.

Abschalten: in `werkzeug/build.py` den Aufruf `popup()` in der Seitenschleife entfernen und neu bauen – oder in
`site/index.html` den Block `<dialog id="startangebot">`, den Knopf `.pp-pille` und das zugehörige Skript löschen.

## werkzeug/ – so entsteht `site/`

`site/` wird aus dem Entwurf gebaut (Claude-Artifact „P1 Performance Center – neue Website“; Stand der Entwurfsdateien
in `werkzeug/entwurf/`). Der Ordner wird nicht ausgeliefert (das `Dockerfile` kopiert nur `site/`).

- `build.py` – macht aus den Entwurfsdateien (`*.dc.html`) die statischen Seiten; `bauen.sh` ruft es auf und legt die von
  Hand gepflegten Dateien (`kontakt.php`, `.htaccess`, `stand.php`, Danke-/Fehlerseiten, Icons) wieder dazu
- `gen_countdown.py`, `gen_popup.py` – erzeugen die Entwurfsdateien für Countdown und Pop-up
- `recht/` – Impressum und Datenschutzerklärung als Text, `build_legal.py` macht daraus die Entwurfsseiten
- `bilder.json` – welche Bild-Kennung des Entwurfs (`/_blob/<id>`) welche Datei unter `site/assets/img/` ist
- `pruefung/popup_pruefen.py` – Browser-Prüfung des Pop-ups gegen einen lokalen Server (schickt nichts ans echte CRM)
- `pruefung/naht_kontakt_pruefen.py` mit `crm_kontakt_lokal.py` – die drei Formulare (Pop-up, Kontaktseite, Startseite
  unten) im Browser gegen `kontakt.php` und den echten Kontakt-Endpunkt des CRM. Das CRM läuft dafür lokal aus dem
  CRM-Repo, mit einer Datenbank im Speicher; PHP mit den eingebauten Vorgaben wie im Container. Schickt nichts ans Live-CRM

Die Skripte tragen die Pfade der Arbeitsumgebung, in der sie zuletzt liefen (`/home/claude/…`), und müssen dafür
angepasst werden.

Änderungen: Dateien in `site/` anpassen (oder neu bauen) und auf `main` pushen. Coolify holt den Stand über die
GitHub-App; startet danach kein Deployment von selbst, in Coolify „Redeploy“ auslösen.
