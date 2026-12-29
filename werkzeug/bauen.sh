#!/bin/sh
# Baut die statische Website neu. build.py leert den Ausgabeordner – die von Hand gepflegten Dateien
# (Formular-Skript, .htaccess, Danke-/Fehlerseiten, Icons) kommen danach aus dem Git-Repo zurück.
set -e
REPO=/home/claude/p1-website/site
OUT=/home/claude/site/p1-website
python3 /home/claude/site/build.py
for f in kontakt.php stand.php .htaccess robots.txt sitemap.xml 404.html apple-touch-icon.png; do cp "$REPO/$f" "$OUT/$f"; done
# Stand des Baus: /stand.php zeigt ihn an – so lässt sich prüfen, ob der Server die neueste Fassung ausliefert.
TZ=Europe/Berlin date "+%Y-%m-%d %H:%M Uhr" > "$OUT/stand.txt"
cp -r "$REPO/danke" "$REPO/fehler" "$OUT/"
cp "$REPO/assets/img/favicon.png" "$OUT/assets/img/favicon.png"
echo "fertig: $(find "$OUT" -type f | wc -l) Dateien"
