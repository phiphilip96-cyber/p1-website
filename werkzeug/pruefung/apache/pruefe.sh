#!/bin/bash
# Startet den lokalen Apache mit einer vorgegebenen Uhrzeit (UTC) und Zeitzone und fragt Adressen ab.
# Aufruf: pruefe.sh "<Zeit in UTC>|echt" "<TZ für Apache>" -- danach Zeilen "HOST PFAD [METHODE]" auf der Standardeingabe
ZEIT="$1"; ZONE="${2:-UTC}"
CONF=/home/claude/pruefung/apache/httpd.conf
[ -f /home/claude/pruefung/apache/httpd.pid ] && kill "$(cat /home/claude/pruefung/apache/httpd.pid)" 2>/dev/null && sleep 1
if [ "$ZEIT" = "echt" ]; then
  TZ="$ZONE" apache2 -f "$CONF" -k start
else
  # faketime rechnet die Angabe in der Zeitzone des Aufrufers um: hier UTC. Apache selbst läuft danach mit $ZONE.
  VERSATZ=$(( $(TZ=UTC date -d "$ZEIT" +%s) - $(date +%s) ))
  # Der faketime-Aufruf kehrt erst zurück, wenn Apache endet: im Hintergrund starten.
  TZ="$ZONE" FAKETIME_DONT_FAKE_MONOTONIC=1 faketime -f "+${VERSATZ}s" apache2 -f "$CONF" -k start >/dev/null 2>&1 &
fi
sleep 1.5
while read -r HOST PFAD METH; do
  [ -z "$HOST" ] && continue
  METH="${METH:-GET}"
  R=$(curl -s --noproxy 127.0.0.1 -o /tmp/apache_body.txt -D /tmp/apache_kopf.txt -X "$METH" $([ "$METH" = HEAD ] && echo "-I") \
      -H "Host: $HOST" -H "X-Forwarded-Proto: https" -w "%{http_code}" "http://127.0.0.1:8780$PFAD")
  LOC=$(grep -i "^location:" /tmp/apache_kopf.txt | tr -d '\r' | cut -d' ' -f2)
  CC=$(grep -i "^cache-control:" /tmp/apache_kopf.txt | tr -d '\r' | cut -d' ' -f2-)
  DATUM=$(grep -i "^date:" /tmp/apache_kopf.txt | tr -d '\r' | cut -d' ' -f2-)
  TITEL=$(grep -o "<title>[^<]*</title>" /tmp/apache_body.txt 2>/dev/null | head -1 | cut -c8-60)
  printf '%-34s %-5s %-28s %s  %s%s  [%s]\n' "$HOST" "$METH" "$PFAD" "$R" "${LOC:+-> $LOC  }" "${TITEL}" "${CC:-–}"
  case "$PFAD" in /stand.php*) sed 's/^/      | /' /tmp/apache_body.txt;; esac
done
echo "Serverzeit laut Antwortkopf: $DATUM"
kill "$(cat /home/claude/pruefung/apache/httpd.pid)" 2>/dev/null; sleep 0.5
