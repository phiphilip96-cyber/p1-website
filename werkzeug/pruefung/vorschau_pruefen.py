"""Prüft den Vorschau-Zugang der Website (.htaccess) am lokalen Apache — vor und nach der Umschaltung.

Der Schlüssel wird aus einer lokalen Datei gelesen und nie ausgegeben; in der .htaccess steht nur seine Prüfsumme.
Aufruf: python3 vorschau_pruefen.py        (Apache-Prüfstand: apache/httpd.conf, DocumentRoot = gebaute Seite)
"""
import http.client
import os
import subprocess
import sys
import time
import urllib.parse

CONF = "/home/claude/pruefung/apache/httpd.conf"
PID = "/home/claude/pruefung/apache/httpd.pid"
LOG = "/home/claude/pruefung/apache/error.log"
SCHLUESSEL = open("/home/claude/pruefung/vorschau_schluessel.txt").read().strip()
FALSCH = ("x" if SCHLUESSEL[0] != "x" else "y") + SCHLUESSEL[1:]          # gleiche Länge, ein Zeichen anders
HOST = "p1-pforzheim.de"
ok = True


def pruef(name, bedingung, info=""):
    global ok
    ok = ok and bool(bedingung)
    print(("ok     " if bedingung else "FEHLER ") + name, ("· " + sicher(str(info))) if info != "" else "")


def stoppen():
    if os.path.exists(PID):
        try:
            os.kill(int(open(PID).read().strip()), 15)
        except (ProcessLookupError, ValueError):
            pass
        time.sleep(1.0)


def starten(zeit_utc):
    stoppen()
    versatz = int(subprocess.check_output(["date", "-d", zeit_utc, "+%s"], env={**os.environ, "TZ": "UTC"})) - int(time.time())
    subprocess.Popen(["faketime", "-f", f"+{versatz}s", "apache2", "-f", CONF, "-k", "start"],
                     env={**os.environ, "TZ": "UTC", "FAKETIME_DONT_FAKE_MONOTONIC": "1"},
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.8)


def abruf(pfad, cookie=None, methode="GET", host=HOST, felder=None):
    c = http.client.HTTPConnection("127.0.0.1", 8780, timeout=20)
    kopf = {"Host": host, "X-Forwarded-Proto": "https"}
    if cookie is not None:
        kopf["Cookie"] = cookie
    body = None
    if felder is not None:
        body = urllib.parse.urlencode(felder)
        kopf["Content-Type"] = "application/x-www-form-urlencoded"
    c.request(methode, pfad, body=body, headers=kopf)
    r = c.getresponse()
    text = r.read().decode("utf-8", "replace")
    setz = r.getheader("Set-Cookie") or ""
    c.close()
    return {"status": r.status, "ziel": r.getheader("Location"), "cookie": setz, "cc": r.getheader("Cache-Control") or "",
            "titel": text.split("<title>")[1].split("</title>")[0] if "<title>" in text else "", "text": text}


def sicher(s):
    """Ausgabe ohne den Schlüssel — auch nicht in Teilen (gekürzt, mit Anhang, ein Zeichen anders)."""
    for wert in (SCHLUESSEL, FALSCH, SCHLUESSEL[:-1], SCHLUESSEL[1:]):
        s = s.replace(wert, "<Schlüssel>")
    return s


def main():
    richtig = f"p1_vorschau={SCHLUESSEL}"
    fehler_vorher = os.path.getsize(LOG) if os.path.exists(LOG) else 0
    try:
        # ── vor der Umschaltung ──
        starten("2026-12-30 12:00:00")
        print("— vor der Umschaltung (30.12.2026, 12:00 UTC) —")
        for pfad in ("/", "/team/", "/kontakt/", "/kursplan/", "/kurse/", "/danke/", "/fehler/", "/gibt-es-nicht/"):
            r = abruf(pfad)
            pruef(f"ohne Zugang {pfad} → Countdown", (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/countdown/")
                  and "no-store" in r["cc"] and not r["cookie"], (r["status"], r["ziel"]))
        r = abruf("/kontakt.php", methode="POST", felder={"website": "x"})
        pruef("ohne Zugang POST /kontakt.php → Countdown", (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/countdown/"), (r["status"], r["ziel"]))
        for pfad in ("/countdown/", "/impressum/", "/datenschutz/", "/newsletter/danke/", "/stand.php", "/robots.txt"):
            r = abruf(pfad)
            pruef(f"ohne Zugang {pfad} bleibt erreichbar", r["status"] == 200, r["status"])

        r = abruf(f"/?vorschau={SCHLUESSEL}")
        pruef("Eintritt mit richtigem Schlüssel → Startseite, Cookie gesetzt",
              (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/") and r["cookie"].startswith(richtig + ";")
              and all(t in r["cookie"] for t in ("Path=/", "Max-Age=259200", "Secure", "HttpOnly", "SameSite=Lax"))
              and "omain" not in r["cookie"] and "no-store" in r["cc"], (r["status"], r["ziel"], sicher(r["cookie"])))
        r = abruf(f"/team/?utm_source=x&vorschau={SCHLUESSEL}&a=b")
        pruef("Eintritt auch mit weiteren Angaben in der Adresse", (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/")
              and r["cookie"].startswith(richtig + ";"), (r["status"], r["ziel"]))
        for name, wert in (("falscher Schlüssel", FALSCH), ("Schlüssel mit Anhang", SCHLUESSEL + "x"), ("Schlüssel gekürzt", SCHLUESSEL[:-1]),
                           ("leer", ""), ("Sonderzeichen", "a%27%29%7C%7Ctrue%7C%7C%28%27"), ("Prüfsumme statt Schlüssel", open("/home/claude/pruefung/vorschau_sha1.txt").read().strip())):
            r = abruf(f"/?vorschau={wert}")
            # die Countdown-Umleitung nimmt Angaben aus der Adresse wie bisher mit (z. B. utm_… für die Newsletter-Anmeldung)
            pruef(f"Eintritt abgewiesen: {name}", r["status"] == 302 and (r["ziel"] or "").startswith("https://p1-pforzheim.de/countdown/")
                  and not r["cookie"], (r["status"], bool(r["cookie"])))
        r = abruf(f"/?vorschau={SCHLUESSEL}", host="www.p1-pforzheim.de")
        pruef("www leitet mit dem Schlüssel auf die Hauptadresse weiter", r["status"] == 301
              and r["ziel"] == f"https://p1-pforzheim.de/?vorschau={SCHLUESSEL}" and not r["cookie"], (r["status"], sicher(r["ziel"] or "")))

        for pfad, titel in (("/", "P1"), ("/team/", "Team"), ("/kontakt/", "Kontakt"), ("/kursplan/", "Kursplan"), ("/kurse/", "Kurse"),
                            ("/danke/", ""), ("/fehler/", "")):
            r = abruf(pfad, cookie=richtig)
            pruef(f"mit Zugang {pfad} → Seite", r["status"] == 200 and titel in r["titel"] and not r["cookie"], (r["status"], r["titel"][:50]))
        r = abruf("/", cookie=f"a=b; {richtig}; c=d")
        pruef("mit Zugang, Cookie zwischen anderen", r["status"] == 200, r["status"])
        r = abruf("/", cookie=richtig)
        pruef("Startseite mit Zugang enthält das Pop-up", 'id="startangebot"' in r["text"])
        r = abruf("/kontakt.php", cookie=richtig, methode="POST", felder={"website": "x", "vorname": "Test"})
        pruef("mit Zugang POST /kontakt.php läuft (Honeypot → Dankeseite, kein CRM-Aufruf)", (r["status"], r["ziel"], r["text"]) == (302, "/danke/", ""),
              (r["status"], r["ziel"], r["text"][:120]))
        r = abruf("/kontakt.php", cookie=richtig)
        pruef("mit Zugang GET /kontakt.php → Kontaktseite", (r["status"], r["ziel"]) == (302, "/kontakt/"), (r["status"], r["ziel"]))
        r = abruf("/countdown/", cookie=richtig)
        pruef("mit Zugang bleibt die Countdown-Seite erreichbar", r["status"] == 200, r["status"])
        r = abruf("/gibt-es-nicht/", cookie=richtig)
        pruef("mit Zugang unbekannte Adresse → 404-Seite", r["status"] == 404, r["status"])
        for name, wert in (("falsches Cookie", f"p1_vorschau={FALSCH}"), ("leeres Cookie", "p1_vorschau="), ("Cookie mit Anhang", richtig + "x"),
                           ("anderer Cookie-Name", f"xp1_vorschau={SCHLUESSEL}"), ("Prüfsumme als Cookie", "p1_vorschau=" + open("/home/claude/pruefung/vorschau_sha1.txt").read().strip())):
            r = abruf("/", cookie=wert)
            pruef(f"kein Zugang: {name}", (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/countdown/"), (r["status"], r["ziel"]))
        r = abruf("/", host="localhost")
        pruef("andere Adresse des Servers unverändert (ganze Website)", r["status"] == 200, r["status"])

        # ── nach der Umschaltung ──
        starten("2026-12-31 23:00:05")
        print("— nach der Umschaltung (01.01.2027, 00:00:05 Berlin) —")
        for pfad in ("/", "/team/", "/kontakt/"):
            r = abruf(pfad)
            pruef(f"alle sehen {pfad}", r["status"] == 200 and not r["cookie"], r["status"])
        r = abruf("/countdown/")
        pruef("Countdown führt zur Startseite", (r["status"], r["ziel"]) == (302, "https://p1-pforzheim.de/"), (r["status"], r["ziel"]))
        r = abruf(f"/?vorschau={SCHLUESSEL}")
        pruef("der Vorschau-Link öffnet danach einfach die Startseite, ohne Cookie", r["status"] == 200 and not r["cookie"], (r["status"], bool(r["cookie"])))
        r = abruf("/", cookie=richtig)
        pruef("ein altes Vorschau-Cookie stört nicht", r["status"] == 200, r["status"])
        r = abruf("/kontakt.php", methode="POST", felder={"website": "x"})
        pruef("Formular-Adresse für alle offen", (r["status"], r["ziel"]) == (302, "/danke/"), (r["status"], r["ziel"]))
    finally:
        stoppen()
    neu = open(LOG, errors="replace").read()[fehler_vorher:] if os.path.exists(LOG) else ""
    meldungen = [z for z in neu.splitlines() if any(w in z for w in ("[core:alert]", "[rewrite:", ".htaccess", "AH0", "error]")) and "resuming normal operations" not in z
                 and "caught SIGTERM" not in z and "AH00163" not in z and "AH00094" not in z and "AH00169" not in z]
    pruef("Apache meldet keinen Fehler zur .htaccess", not meldungen, [sicher(m)[-200:] for m in meldungen[:4]])
    print("\nALLES OK" if ok else "\nES GIBT FEHLER")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
