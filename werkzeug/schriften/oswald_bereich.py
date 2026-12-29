#!/usr/bin/env python3
"""Oswald: Gewichtsbereich der variablen Datei auf 500–700 beschränken.

Die Datei von Fontsource (`quelle/oswald-latin-wght-normal.woff2`, @fontsource-variable/oswald 6.0.1) deckt die
Gewichte 200–700 ab. Die Website benutzt Oswald nur mit 600 und 700 (ohne Angabe gilt wie früher 500). Ohne die
leichten Gewichte ist die Datei rund ein Viertel kleiner – sie ist die erste, die der Browser für die Überschriften
braucht. Innerhalb von 500–700 sieht die Schrift genau gleich aus.

Einmalig auszuführen, wenn die Quelldatei erneuert wird (braucht fontTools und brotli):
    python3 oswald_bereich.py
Source Sans 3 bleibt, wie Fontsource sie liefert (dort bringt das Beschränken nichts).
"""
import os
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HIER = os.path.dirname(os.path.abspath(__file__))
# recalcTimestamp=False: gleiche Eingabe ergibt Byte für Byte dieselbe Datei (und damit dieselbe Prüfsumme im Namen)
schrift = TTFont(os.path.join(HIER, 'quelle', 'oswald-latin-wght-normal.woff2'), recalcTimestamp=False)
schrift = instancer.instantiateVariableFont(schrift, {'wght': (500, 700)})
schrift.flavor = 'woff2'
ziel = os.path.join(HIER, 'oswald-latin-wght500-700.woff2')
schrift.save(ziel)
print(os.path.basename(ziel), os.path.getsize(ziel), 'Bytes')
