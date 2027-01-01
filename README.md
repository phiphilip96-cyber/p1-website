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

## Ladezeit (seit 30.12.2026)

`werkzeug/tempo.py` läuft am Ende von `bauen.sh` über alle Seiten in `site/` (auch Danke-, Fehler- und 404-Seite):

- **Bilder:** Jedes `<img>` steht in einem `<picture>` mit kleineren Fassungen in AVIF und WebP
  (`site/assets/img/v/<Prüfsumme>/<name>-<breite>.avif|webp`). Der Browser holt nur die Größe, die das Gerät braucht
  (`srcset`/`sizes`, aus den gemessenen Darstellungsgrößen berechnet). Bilder unterhalb des ersten Bildschirms laden
  erst beim Scrollen (`loading="lazy"`), das große Bild oben bevorzugt (`fetchpriority="high"`). `width`/`height`
  halten den Platz frei. Die Originale unter `site/assets/img/` bleiben als Rückfall für alte Browser und für die
  Vorschau in sozialen Netzwerken.
- **Schriften:** zwei variable Dateien (Oswald, Source Sans 3) statt sechs einzelner, die `@font-face`-Regeln stehen im
  Kopf jeder Seite, beide Dateien werden vorgeladen. Die großen Zierwörter (`.gw`, `.g27`) erscheinen erst, wenn die
  Schrift geladen ist – sonst springt die Seite beim Schriftwechsel.
- **Zwischenspeicher:** Bildfassungen und Schriften tragen eine Prüfsumme im Pfad bzw. Namen und dürfen ein Jahr im
  Browser bleiben (`site/.htaccess`: Regel `P1_FEST`, dazu die Dateitypen AVIF/WebP).

Was das für Änderungen heißt:

- **Neues oder getauschtes Bild:** Original nach `site/assets/img/` legen, im Entwurf bzw. in der Seite als
  `<img src="/assets/img/…" style="…">` einbauen und `bauen.sh` laufen lassen. `tempo.py` misst die Darstellungsgröße
  neu (braucht Playwright/Chromium), erzeugt die Fassungen und schreibt die Angaben. Ohne neuen Bau zeigt die Seite das
  Bild trotzdem – dann eben als Original in voller Größe.
- **Nicht von Hand pflegen:** `<picture>`, `<source>`, `srcset`, `sizes`, `width`, `height`, `loading`, `decoding`,
  `fetchpriority` an Bildern aus `/assets/img/` sowie der Block `/*tempo*/ … /*tempo-ende*/` im Kopf. `tempo.py` nimmt
  das alles bei jedem Lauf heraus und setzt es neu.
- Ein Bild, das im `style` weder feste Breite noch feste Höhe hat (nur `max-width`/`max-height`, z. B. die Partner-Logos),
  bekommt keine Maße und lädt sofort: Seine Größe ergibt sich erst aus der Datei.
- Einstellungen (Qualität, Größenstufen) stehen oben in `tempo.py`. Wer die Qualität ändert, ändert `EINST` mit – der
  Wert steckt in der Prüfsumme des Ordners, damit Browser die neuen Dateien auch wirklich holen.

Gemessen am lokalen Nachbau des Servers (Lighthouse, Handy mit langsamem Mobilnetz, 29.12. → 30.12.2026):
Startseite 4,9 MB → 0,25 MB beim ersten Laden, größtes Bild sichtbar nach 12,2 s → 2,4 s; Countdown-Seite 352 KB → 92 KB,
3,0 s → 1,4 s.

Layout und Aussehen sind unverändert: `werkzeug/pruefung/tempo/layout_vergleich.py` vergleicht Lage und Größe aller Elemente
auf 13 Seiten in 14 Fenstern (Pixeldichte 1, 2, 2,625 und 3). Einzige Abweichung: Im Datenschutztext bricht eine
Überschrift bei 412 px Breite eine Zeile früher um – die variable Oswald ist bei Stärke 600 um Bruchteile eines Pixels
schmaler als die frühere Einzeldatei.

Geprüft ist das alles in Chromium (Chrome, Android, Edge). **Safari und Firefox ließen sich im Nachbau nicht prüfen** – nach
Änderungen an `tempo.py` die Seite auf einem iPhone ansehen.

## werkzeug/ – so entsteht `site/`

`site/` wird aus dem Entwurf gebaut (Claude-Artifact „P1 Performance Center – neue Website“; Stand der Entwurfsdateien
in `werkzeug/entwurf/`). Der Ordner wird nicht ausgeliefert (das `Dockerfile` kopiert nur `site/`).

- `build.py` – macht aus den Entwurfsdateien (`*.dc.html`) die statischen Seiten; `bauen.sh` ruft es auf und legt die von
  Hand gepflegten Dateien (`kontakt.php`, `.htaccess`, `stand.php`, Danke-/Fehlerseiten, Icons) wieder dazu
- `tempo.py` – Nachbearbeitung für die Ladezeit (Bilder, Schriften; siehe oben); `bilder_messen.py` misst dafür die
  Darstellungsgrößen der Bilder im Browser, das Ergebnis liegt in `bilder_layout.json`; `schriften/` enthält die beiden
  variablen Schriftdateien mit ihren Lizenztexten (SIL Open Font License). Die Uhr des Mess-Browsers steht fest auf dem
  31.12.2026: Seit der Umschaltung leitet die Countdown-Seite von selbst zur Startseite weiter, gemessen würde sonst
  die falsche Seite (der Bau bricht dann mit „Messung passt nicht zur Seite“ ab)
- `umgebung.sh` – setzt die Arbeitsumgebung für `bauen.sh` in einer frischen Sitzung neu auf (Skripte, Entwurf,
  Zuordnung der Bilder, die Einzelschriften für `build.py`). Ein unveränderter Bau muss danach bis auf `stand.txt`
  genau `site/` ergeben
- `gen_countdown.py`, `gen_popup.py` – erzeugen die Entwurfsdateien für Countdown und Pop-up
- `recht/` – Impressum und Datenschutzerklärung als Text, `build_legal.py` macht daraus die Entwurfsseiten
- `bilder.json` – welche Bild-Kennung des Entwurfs (`/_blob/<id>`) welche Datei unter `site/assets/img/` ist
- `teamfotos/` – wie die Fotos der Teamkarten aus den gelieferten Bildern entstanden sind: `zuschnitt.py` (Giuseppe,
  Chris: nur Zuschnitt), `portrait.py` (Benjamin Hauser: Zuschnitt, Hintergrund weichgezeichnet und abgedunkelt, auf
  das Doppelte vergrößert – das gelieferte Bild war nur 800×800 Pixel groß), `elvan_bau.py` und `cagla_bau.py` (auf
  beiden Fotos stand eine zweite Person daneben; sie ist entfernt und der Hintergrund dort ergänzt, damit Elvan und
  Cagla mittig in der Karte sitzen – die beiden selbst sind unverändert; bei Elvan ist zusätzlich ein unscharfer
  Zuschauer hinter der Schulter abgedunkelt, Caglas kleines Bild ist auf das Doppelte vergrößert und ihr Hintergrund
  wie bei Benjamin weichgezeichnet und abgedunkelt). `mitte.py` enthält die gemeinsamen Bausteine, `freistellen.py`
  erzeugt die Personenmasken, `kartenprobe.py` zeigt ein Bild so, wie die Karte es in verschiedenen Breiten beschneidet.
  Die Masken und die gelieferten Originale liegen nicht im Repo.
- `pruefung/teamseite_groessen.py` – Teamseite des Baus in neun Fenstergrößen: kein Überlauf, keine fehlenden Bilder,
  keine Fehlermeldungen, und wo die Gesichter von Elvan und Cagla in der Karte sitzen (0,5 = Mitte)
- `pruefung/laufband_pruefen.py` – das orangene Laufband der Startseite (zwei Stellen): läuft von selbst, ohne
  sichtbare Naht, steht bei „Bewegung reduzieren“ still; dazu der Vergleich mit einem zweiten Stand, dass sich an
  Lage und Größe aller anderen Elemente der Startseite nichts geändert hat. Das Band besteht aus zwei gleichen
  Hälften nebeneinander (`.mq` in `Main.dc.html`); wer den Text ändert, ändert beide Hälften gleich
- `pruefung/popup_pruefen.py` – Browser-Prüfung des Pop-ups gegen einen lokalen Server (schickt nichts ans echte CRM)
- `pruefung/naht_kontakt_pruefen.py` mit `crm_kontakt_lokal.py` – die drei Formulare (Pop-up, Kontaktseite, Startseite
  unten) im Browser gegen `kontakt.php` und den echten Kontakt-Endpunkt des CRM. Das CRM läuft dafür lokal aus dem
  CRM-Repo, mit einer Datenbank im Speicher; PHP mit den eingebauten Vorgaben wie im Container. Schickt nichts ans Live-CRM

- `pruefung/tempo/` – Prüfungen zur Ladezeit, jeweils alte gegen neue Fassung an zwei lokalen Servern:
  `layout_vergleich.py` (Lage und Größe aller Elemente auf allen Seiten bei sieben Bildschirmbreiten),
  `bild_vergleich.py` (Bildschirmfotos über die ganze Seitenlänge), `bilder_pruefen.py` (welche Fassung welches Gerät
  lädt, ob alle Bilder kommen), `cls_langsam.py` (Laden bei gedrosseltem Netz), `lighthouse_messen.mjs`

Die Skripte tragen die Pfade der Arbeitsumgebung, in der sie zuletzt liefen (`/home/claude/…`), und müssen dafür
angepasst werden.

Änderungen: Dateien in `site/` anpassen (oder neu bauen) und auf `main` pushen. Coolify holt den Stand über die
GitHub-App; startet danach kein Deployment von selbst, in Coolify „Redeploy“ auslösen.
