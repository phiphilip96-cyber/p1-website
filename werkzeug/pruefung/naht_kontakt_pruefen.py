"""Naht „Formulare der Webseite ↔ Kontakt-Endpunkt im CRM“: echter Browser, die ausgelieferten Seiten, das echte
kontakt.php und der echte CRM-Endpunkt (lokal, Datenbank im Speicher — siehe crm_kontakt_lokal.py).

PHP läuft dabei mit den eingebauten Vorgaben, wie im Live-Container (php:8.3-apache ohne php.ini): Warnungen würden
in die Antwort geschrieben und die Weiterleitung zerstören. Ein Mailprogramm gibt es hier wie dort nicht.

Es geht keine Anfrage an das Live-CRM. Aufruf: python3 naht_kontakt_pruefen.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

QUELLE = "/home/claude/p1-website/site"          # das, was der Server ausliefert
ORT = "/tmp/naht-test"
SITE = "http://127.0.0.1:8768"
CRM = "http://127.0.0.1:8799"
LIVE_URL = "$crm_url    = 'https://crm.p1-pforzheim.de/api/public/p1/kontakt';"
ok = True


def pruef(name, bedingung, info=""):
    global ok
    ok = ok and bool(bedingung)
    print(("ok     " if bedingung else "FEHLER ") + name, ("· " + str(info)) if info != "" else "")


def stand():
    return json.load(urllib.request.urlopen(CRM + "/_stand"))


def leeren():
    urllib.request.urlopen(urllib.request.Request(CRM + "/_leeren", method="POST")).read()


class OhneWeiterleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def roh(felder=None, methode="POST"):
    """Anfrage an kontakt.php ohne Browser: Status, Ziel der Weiterleitung und Antworttext, so wie sie der Server schickt."""
    daten = urllib.parse.urlencode(felder or {}).encode() if methode == "POST" else None
    anfrage = urllib.request.Request(SITE + "/kontakt.php", data=daten, method=methode)
    try:
        r = urllib.request.build_opener(OhneWeiterleitung).open(anfrage, timeout=30)
        return r.status, r.headers.get("Location"), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location"), e.read().decode("utf-8", "replace")


def fuellen(s, wurzel, d):
    s.fill(f'{wurzel} input[name="vorname"]', d["vorname"])
    s.fill(f'{wurzel} input[name="nachname"]', d["nachname"])
    s.fill(f'{wurzel} input[name="tel"]', d["tel"])
    s.fill(f'{wurzel} input[name="email"]', d["email"])
    if "kurs" in d:
        s.select_option(f'{wurzel} select[name="kurs"]', label=d["kurs"])
    if "nachricht" in d:
        s.fill(f'{wurzel} textarea[name="nachricht"]', d["nachricht"])
    s.check(f'{wurzel} input[name="datenschutz"]')


def senden(s, wurzel):
    s.click(f'{wurzel} button[type="submit"]')
    s.wait_for_url(re.compile(r"/(danke|fehler)/"), timeout=20000)
    return "danke" if "/danke/" in s.url else "fehler"


def lead_mit(st, ziffern):
    return next((l for l in st["leads"] if str(l.get("phone", "")).replace(" ", "").endswith(ziffern)), None)


def main():
    shutil.rmtree(ORT, ignore_errors=True)
    shutil.copytree(QUELLE, ORT)
    p = f"{ORT}/kontakt.php"
    text = open(p, encoding="utf-8").read()
    assert text.count(LIVE_URL) == 1, "Adresse des CRM in kontakt.php nicht gefunden"
    open(p, "w", encoding="utf-8").write(text.replace(LIVE_URL, f"$crm_url    = '{CRM}/api/public/p1/kontakt';"))

    crm = subprocess.Popen(["/home/claude/venv_crm/bin/python", "/home/claude/pruefung/crm_kontakt_lokal.py", "8799"],
                           cwd="/tmp", stdout=open("/tmp/naht-crm.log", "w"), stderr=subprocess.STDOUT)
    # -n: ohne php.ini, also die eingebauten Vorgaben wie im Container; curl und mbstring sind dort fest eingebaut
    php = subprocess.Popen(["php", "-n", "-d", "extension=curl", "-d", "extension=mbstring", "-S", "127.0.0.1:8768", "-t", ORT],
                           cwd="/tmp", stdout=open("/tmp/naht-php.log", "w"), stderr=subprocess.STDOUT,
                           env={**os.environ, "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"})
    try:
        for _ in range(120):
            try:
                stand()
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise SystemExit("lokales CRM startet nicht: " + open("/tmp/naht-crm.log").read()[-1500:])
        time.sleep(0.5)

        antworten = []
        with sync_playwright() as pw:
            b = pw.chromium.launch()

            def seite(breite=1440, hoehe=900):
                s = b.new_context(viewport={"width": breite, "height": hoehe}).new_page()
                s.on("response", lambda r: r.url.endswith("/kontakt.php") and antworten.append((r.status, r.headers.get("location"))))
                return s

            # A — Pop-up der Startseite, Besucher kam über eine Anzeige
            s = seite()
            s.goto(SITE + "/?utm_source=instagram&utm_campaign=januar")
            s.wait_for_function("() => document.getElementById('startangebot').open", timeout=5000)
            fuellen(s, "#startangebot form.pp-form", {"vorname": "Mia", "nachname": "Probe", "tel": "0176 5550101",
                                                      "email": "Mia.Probe@Example.com", "kurs": "MMA"})
            pruef("A Pop-up: Dankeseite", senden(s, "#startangebot form.pp-form") == "danke", s.url)

            # B — Kontaktseite mit Kurswunsch und mehrzeiliger Nachricht
            s = seite(390, 844)
            s.goto(SITE + "/kontakt/")
            nachricht = "Hallo,\nich würde gern mit meiner Tochter (8) vorbeikommen.\n\nGeht das samstags? 🙂"
            fuellen(s, 'form[aria-label="Kontaktformular"]', {"vorname": "Jörg", "nachname": "Weiß", "tel": "+49 176 5550102",
                                                              "email": "joerg@example.com", "kurs": "Kickboxen Beginner",
                                                              "nachricht": nachricht})
            pruef("B Kontaktseite: Dankeseite", senden(s, 'form[aria-label="Kontaktformular"]') == "danke", s.url)

            # C — Formular unten auf der Startseite (Pop-up vorher schließen)
            s = seite()
            s.goto(SITE + "/")
            s.wait_for_function("() => document.getElementById('startangebot').open", timeout=5000)
            s.keyboard.press("Escape")
            fuellen(s, 'form[aria-label="Kontaktformular"]', {"vorname": "Timo", "nachname": "Unten", "tel": "01765550103",
                                                              "email": "timo@example.com"})
            pruef("C Startseite unten: Dankeseite", senden(s, 'form[aria-label="Kontaktformular"]') == "danke", s.url)

            # D — dieselbe Person wie A noch einmal, Nummer anders geschrieben
            s = seite()
            s.goto(SITE + "/")
            s.wait_for_function("() => document.getElementById('startangebot').open", timeout=5000)
            fuellen(s, "#startangebot form.pp-form", {"vorname": "Mia", "nachname": "Probe", "tel": "0176-555 01 01",
                                                      "email": "mia.probe@example.com", "kurs": "BJJ"})
            pruef("D gleiche Nummer erneut: Dankeseite", senden(s, "#startangebot form.pp-form") == "danke", s.url)

            # E — Telefonnummer, die das CRM ablehnt
            s = seite()
            s.goto(SITE + "/kontakt/")
            fuellen(s, 'form[aria-label="Kontaktformular"]', {"vorname": "Kurz", "nachname": "Nummer", "tel": "12",
                                                              "email": "kurz@example.com"})
            pruef("E ungültige Nummer: Fehlerseite", senden(s, 'form[aria-label="Kontaktformular"]') == "fehler", s.url)

            # F — fünfte und sechste angenommene Anfrage innerhalb von 10 Minuten. Alle kommen vom Server der Webseite,
            # für das CRM also von EINER Adresse: Mit der alten Grenze (5) ging die sechste verloren.
            grenze = stand()["grenze"]
            ergebnisse = []
            for n, nr in ((1, "0176 5550104"), (2, "0176 5550105")):
                s = seite()
                s.goto(SITE + "/kontakt/")
                fuellen(s, 'form[aria-label="Kontaktformular"]', {"vorname": f"Gast{n}", "nachname": "Grenze", "tel": nr,
                                                                  "email": f"gast{n}@example.com"})
                ergebnisse.append(senden(s, 'form[aria-label="Kontaktformular"]'))
            pruef("F fünfte Anfrage in 10 Minuten: Dankeseite", ergebnisse[0] == "danke")
            pruef(f"F sechste Anfrage in 10 Minuten: {'Dankeseite' if grenze > 5 else 'Fehlerseite'} (Grenze des CRM: {grenze})",
                  ergebnisse[1] == ("danke" if grenze > 5 else "fehler"))
            b.close()

        pruef("kontakt.php antwortet jedes Mal mit einer sauberen Weiterleitung",
              len(antworten) == 7 and all(st == 302 and ziel in ("/danke/", "/fehler/") for st, ziel in antworten), antworten)
        sechste = grenze > 5

        st = stand()
        a, bb, c = lead_mit(st, "1765550101"), lead_mit(st, "1765550102"), lead_mit(st, "1765550103")
        pruef("im CRM: Leads für A, B, C und die fünfte Anfrage, keiner für E" + (", auch für die sechste" if sechste else ", keiner für die sechste"),
              len(st["leads"]) == (5 if sechste else 4) and lead_mit(st, "1765550104") and bool(lead_mit(st, "1765550105")) == sechste,
              [l.get("name") for l in st["leads"]])
        pruef("nie in der Mandanten-Leadliste", st["mandanten_leads"] == [])
        pruef("Grenze: jede angenommene Anfrage ist gezählt", len(st["rate_limit_hits"]) == (6 if sechste else 5), len(st["rate_limit_hits"]))

        pruef("A Lead: Name, E-Mail klein, Stufe, Quelle",
              a and a["name"] == "Mia Probe" and a["email"] == "mia.probe@example.com" and a["stage"] == "neuer_lead"
              and a["source"] == "kontaktformular", a and (a["name"], a["email"], a["phone"]))
        pruef("A Notiz nennt Aktion und Kurswunsch",
              a and "Aktion: Startangebot 2027 (Pop-up der Startseite)" in a["notes"] and "Kurswunsch: MMA" in a["notes"], a and a["notes"])
        pruef("A Felder am Lead", a and a["custom_fields"].get("kurswunsch") == "MMA"
              and a["custom_fields"].get("aktion") == "Startangebot 2027 (Pop-up der Startseite)", a and a["custom_fields"])
        h = (a or {}).get("herkunft", {})
        pruef("A Herkunft: Anzeige bleibt, Aktion steht im Inhalt",
              (h.get("quelle"), h.get("kampagne"), h.get("inhalt")) == ("instagram", "januar", "startangebot-2027"),
              {k: h.get(k) for k in ("kanal", "quelle", "medium", "kampagne", "inhalt")})
        n = (a or {}).get("datenschutz_kenntnis", {})
        pruef("A Nachweis: Wortlaut der neuen Webseite", n.get("fassung") == "website-2026-12a"
              and n.get("text") == "Ich habe die Datenschutzerklärung gelesen und stimme der Verarbeitung meiner Daten zu."
              and n.get("link") == "https://p1-pforzheim.de/datenschutz/", {k: n.get(k) for k in ("fassung", "text", "link")})
        auf_a = [x for x in st["aufgaben"] if (x.get("bezug") or {}).get("id") == (a or {}).get("id")]
        pruef("A genau eine Rückruf-Aufgabe (auch nach D): Prio hoch, bei Cagla, nennt Aktion und Kurswunsch",
              len(auf_a) == 1 and auf_a[0]["typ"] == "kontaktformular_rueckruf" and auf_a[0]["prio"] == "hoch"
              and auf_a[0]["owner"] == "u_cagla" and "Aktion: Startangebot 2027" in auf_a[0]["beschreibung"]
              and "Kurswunsch: MMA" in auf_a[0]["beschreibung"], auf_a and (auf_a[0]["titel"], auf_a[0]["owner"]))
        verlauf_a = [x for x in st["activities"] if x.get("lead_id") == (a or {}).get("id")]
        pruef("D steht im Verlauf von A (kein zweiter Lead), mit dem neuen Kurswunsch",
              any("Kurswunsch: BJJ" in (x.get("notes") or "") for x in verlauf_a), [x.get("notes") for x in verlauf_a])

        pruef("B Lead: Umlaute, Nummer mit Vorwahl", bb and bb["name"] == "Jörg Weiß" and bb["phone"].replace(" ", "").endswith("1765550102"),
              bb and (bb["name"], bb["phone"]))
        pruef("B Notiz: Kurswunsch und die ganze Nachricht mit Zeilen",
              bb and "Kurswunsch: Kickboxen Beginner" in bb["notes"]
              and "Nachricht: Hallo,\nich würde gern mit meiner Tochter (8) vorbeikommen.\n\nGeht das samstags? 🙂" in bb["notes"], bb and bb["notes"])
        hb = (bb or {}).get("herkunft", {})
        pruef("B Herkunft: Webseite / Kontaktformular, keine Aktion",
              (hb.get("quelle"), hb.get("medium")) == ("webseite", "kontaktformular") and "aktion" not in (bb or {}).get("custom_fields", {}),
              {k: hb.get(k) for k in ("kanal", "quelle", "medium", "kampagne")})
        auf_b = [x for x in st["aufgaben"] if (x.get("bezug") or {}).get("id") == (bb or {}).get("id")]
        pruef("B Aufgabe sagt, wo die Nachricht steht, und enthält sie nicht",
              len(auf_b) == 1 and "sie steht in der Notiz am Lead" in auf_b[0]["beschreibung"] and "Tochter" not in auf_b[0]["beschreibung"],
              auf_b and auf_b[0]["beschreibung"][:160])
        pruef("C unberührtes Auswahlfeld kommt als „Noch unsicher“ an, nicht als Kickboxen",
              c and c["name"] == "Timo Unten" and c["custom_fields"].get("kurswunsch") == "Noch unsicher – bitte beraten"
              and "Kickboxen" not in c["notes"], c and c["notes"])
        wa = [f for f in st["freigaben"]]
        print("       WhatsApp-Bestätigungen als Freigabe:", len(wa), [(f.get("typ"), f.get("kanal"), f.get("status")) for f in wa][:6])

        # ── ohne Browser: was der Server wörtlich antwortet ──
        leeren()
        gut = {"vorname": "Roh", "nachname": "Probe", "tel": "0176 5550111", "email": "roh@example.com", "datenschutz": "on",
               "kurs": "MMA", "nachricht": "x" * 5000, "aktion": "startangebot-2027", "seite": SITE + "/"}
        status, ziel, body = roh(gut)
        pruef("roh: Erfolg = 302 nach /danke/, leerer Antworttext", (status, ziel, body) == (302, "/danke/", ""), (status, ziel, body[:200]))
        lang = lead_mit(stand(), "1765550111")
        pruef("roh: zu lange Nachricht wird gekürzt angenommen (2000 Zeichen)",
              lang and lang["notes"].count("x") == 2000, lang and len(lang["notes"]))
        status, ziel, body = roh({**gut, "tel": "0176 5550112", "aktion": "irgendwas-anderes"})
        fremd = lead_mit(stand(), "1765550112")
        pruef("roh: unbekannte Aktion zählt nicht", (status, ziel) == (302, "/danke/") and fremd and "aktion" not in fremd["custom_fields"]
              and "Aktion:" not in fremd["notes"], fremd and fremd["notes"][:80])
        status, ziel, body = roh({**gut, "tel": "0176 5550113", "website": "http://spam.example"})
        pruef("roh: Honeypot = Dankeseite, nichts im CRM", (status, ziel, body) == (302, "/danke/", "") and not lead_mit(stand(), "1765550113"))
        ohne = {k: v for k, v in gut.items() if k != "datenschutz"}
        status, ziel, body = roh({**ohne, "tel": "0176 5550114"})
        pruef("roh: ohne Datenschutz-Haken = Fehlerseite, nichts im CRM", (status, ziel, body) == (302, "/fehler/", "") and not lead_mit(stand(), "1765550114"))
        status, ziel, body = roh(methode="GET")
        pruef("roh: Aufruf ohne Formular führt zur Kontaktseite", (status, ziel, body) == (302, "/kontakt/", ""), (status, ziel, body[:200]))

        # Flut: bis zur Grenze geht alles durch, die nächste Anfrage bekommt die Fehlerseite (bisher gezählt: zwei)
        ziele = [roh({**gut, "tel": f"0176 55502{n:02d}"})[1] for n in range(grenze - 2)]
        pruef(f"Flut: {grenze} Anfragen in 10 Minuten gehen durch", ziele.count("/danke/") == grenze - 2 and len(stand()["rate_limit_hits"]) == grenze,
              (ziele.count("/danke/"), len(stand()["rate_limit_hits"])))
        status, ziel, body = roh({**gut, "tel": "0176 5550299"})
        pruef(f"Flut: die {grenze + 1}. bekommt die Fehlerseite, nichts im CRM", (status, ziel, body) == (302, "/fehler/", "")
              and not lead_mit(stand(), "1765550299"), (status, ziel))

        crm.terminate()
        crm.wait(timeout=10)
        status, ziel, body = roh({**gut, "tel": "0176 5550115"})
        pruef("roh: CRM nicht erreichbar = Fehlerseite, leerer Antworttext (keine PHP-Meldung)",
              (status, ziel, body) == (302, "/fehler/", ""), (status, ziel, body[:300]))
        meldungen = [z for z in open("/tmp/naht-php.log", errors="replace").read().splitlines()
                     if re.search(r"Warning|Notice|Deprecated|Fatal|Parse error", z)]
        pruef("PHP meldet in keinem Fall eine Warnung", not meldungen, meldungen[:5])
    finally:
        for prozess in (php, crm):
            if prozess.poll() is None:
                prozess.terminate()
                try:
                    prozess.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    prozess.kill()
    print("\nALLES OK" if ok else "\nES GIBT FEHLER")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
