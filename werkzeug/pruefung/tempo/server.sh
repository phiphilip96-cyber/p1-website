#!/bin/bash
# Lokalen Apache (Nachbau des Containers) mit echter Uhrzeit starten/stoppen. DocumentRoot per Umgebungsvariable.
# Aufruf: server.sh start [DocumentRoot] [Port] | stop [Port]
AKT="$1"; ROOT="${2:-/home/claude/site/p1-website}"; PORT="${3:-8780}"
DIR=/home/claude/tempo/apache-$PORT; mkdir -p "$DIR"
if [ "$AKT" = stop ]; then PORT="${2:-8780}"; DIR=/home/claude/tempo/apache-$PORT; [ -f "$DIR/httpd.pid" ] && kill "$(cat "$DIR/httpd.pid")" 2>/dev/null; exit 0; fi
[ -f "$DIR/httpd.pid" ] && kill "$(cat "$DIR/httpd.pid")" 2>/dev/null && sleep 1
sed -e "s|/home/claude/pruefung/apache|$DIR|g" -e "s|127.0.0.1:8780|127.0.0.1:$PORT|" -e "s|/home/claude/site/p1-website|$ROOT|g" /home/claude/pruefung/apache/httpd.conf > "$DIR/httpd.conf"
TZ=UTC apache2 -f "$DIR/httpd.conf" -k start && sleep 1 && echo "Apache läuft: http://127.0.0.1:$PORT  ($ROOT)"
