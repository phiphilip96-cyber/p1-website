#!/bin/sh
# Baut die statische Website neu. build.py leert den Ausgabeordner – die von Hand gepflegten Dateien
# (Formular-Skript, .htaccess, Danke-/Fehlerseiten, Icons) kommen danach aus dem Git-Repo zurück.
# Zum Schluss stellt tempo.py alle Seiten auf schnelle Schriften und Bilder um (siehe dort).
set -e
REPO=/home/claude/p1-website/site
OUT=/home/claude/site/p1-website
HIER=/home/claude/site
python3 "$HIER/build.py"
for f in kontakt.php stand.php .htaccess robots.txt sitemap.xml 404.html apple-touch-icon.png; do cp "$REPO/$f" "$OUT/$f"; done
# Stand des Baus: /stand.php zeigt ihn an – so lässt sich prüfen, ob der Server die neueste Fassung ausliefert.
TZ=Europe/Berlin date "+%Y-%m-%d %H:%M Uhr" > "$OUT/stand.txt"
cp -r "$REPO/danke" "$REPO/fehler" "$OUT/"
cp "$REPO/assets/img/favicon.png" "$OUT/assets/img/favicon.png"
# Schon erzeugte Bildfassungen aus dem Repo wiederverwenden (spart das erneute Kodieren)
mkdir -p "$HIER/bildcache"
[ -d "$REPO/assets/img/v" ] && cp -rn "$REPO/assets/img/v/." "$HIER/bildcache/" 2>/dev/null || true
/usr/bin/python3 "$HIER/tempo.py" "$OUT"
echo "fertig: $(find "$OUT" -type f | wc -l) Dateien"
