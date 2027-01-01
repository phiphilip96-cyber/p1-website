#!/bin/sh
# Setzt die Arbeitsumgebung für bauen.sh neu auf, z. B. in einer frischen Sitzung: Die Skripte erwarten feste Pfade
# unter /home/claude (das Repo selbst unter /home/claude/p1-website).
#
# Danach: sh /home/claude/site/bauen.sh – ein unveränderter Bau muss bis auf stand.txt genau site/ ergeben:
#   diff -rq /home/claude/p1-website/site /home/claude/site/p1-website
# Vor einer Änderung am Entwurf außerdem prüfen, ob die Dateien in werkzeug/entwurf/ noch dem Artifact entsprechen
# (dort kann inzwischen von Hand etwas geändert worden sein).
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
HIER=/home/claude/site
ENTWURF=/home/claude/p1site/project
mkdir -p "$HIER" "$ENTWURF" /tmp/fonts
W="$REPO/werkzeug"
cp "$W/build.py" "$W/tempo.py" "$W/bilder_messen.py" "$W/bauen.sh" "$W/assets.txt" "$W/bilder_layout.json" "$HIER/"
cp -r "$W/schriften" "$HIER/"
cp "$W"/entwurf/*.dc.html "$W/entwurf/canvas.json" "$ENTWURF/"
# Bilder: build.py findet jede Bild-Kennung des Entwurfs über die Prüfsumme der Datei. Die Dateien selbst liegen im
# Repo unter site/assets/img (bilder.json sagt, welche Kennung welche Datei ist).
python3 - "$REPO" "$HIER/local_sha.txt" <<'PY'
import hashlib, json, os, sys
repo, ziel = sys.argv[1], sys.argv[2]
soll = dict(z.split() for z in open(f'{repo}/werkzeug/assets.txt').read().split('\n') if z.strip())
zeilen = []
for kennung, pfad in json.load(open(f'{repo}/werkzeug/bilder.json')).items():
    voll = os.path.join(repo, pfad)
    h = hashlib.sha256(open(voll, 'rb').read()).hexdigest()
    assert h == soll.get(kennung), f'Bild passt nicht zu assets.txt: {pfad}'
    zeilen.append(f"{h}  {os.path.relpath(voll, '/home/claude')}")
assert len(zeilen) == len(soll), 'assets.txt und bilder.json nennen nicht dieselben Bilder'
open(ziel, 'w').write('\n'.join(zeilen) + '\n')
print(len(zeilen), 'Bilder zugeordnet')
PY
# Die sechs Einzelschriften, die build.py zunächst einträgt (tempo.py ersetzt sie am Ende durch die zwei variablen Dateien)
cd /tmp/fonts
if ! ls -d fontsource-oswald-*/files >/dev/null 2>&1 || ! ls -d fontsource-source-sans-3-*/files >/dev/null 2>&1; then
  npm pack @fontsource/oswald @fontsource/source-sans-3 --silent >/dev/null
  for f in fontsource-*.tgz; do d="${f%.tgz}"; mkdir -p "$d"; tar -xzf "$f" -C "$d" --strip-components=1; done
fi
echo "Umgebung steht: $HIER (Skripte), $ENTWURF (Entwurf)"
