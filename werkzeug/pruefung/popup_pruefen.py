"""Prüft das Pop-up „Startangebot" der Startseite im echten Browser gegen einen lokalen Server.

Der lokale Server ist eine Kopie der gebauten Seite; kontakt.php zeigt dort auf einen Platzhalter-Empfänger
(kein echtes CRM, keine echte Anfrage). Aufruf: python3 popup_pruefen.py
"""
import json, os, shutil, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from playwright.sync_api import sync_playwright

BAU = "/home/claude/site/p1-website"
ORT = "/tmp/pp-test"
SITE = "http://localhost:8766"
BILD = "/home/claude/pruefung"
empfangen = []


class Platzhalter(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        empfangen.append(json.loads(self.rfile.read(n) or b"{}"))
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def log_message(self, *a):
        pass


def vorbereiten():
    shutil.rmtree(ORT, ignore_errors=True); shutil.copytree(BAU, ORT)
    p = f"{ORT}/kontakt.php"; s = open(p).read()
    alt = "$crm_url    = 'https://crm.p1-pforzheim.de/api/public/p1/kontakt';"
    assert s.count(alt) == 1
    open(p, "w").write(s.replace(alt, "$crm_url    = 'http://127.0.0.1:8799/api/public/p1/kontakt';"))


def auf(seite):
    return seite.evaluate("() => document.getElementById('startangebot').open")


def main():
    vorbereiten()
    srv = HTTPServer(("127.0.0.1", 8799), Platzhalter); threading.Thread(target=srv.serve_forever, daemon=True).start()
    php = subprocess.Popen(["php", "-d", "sendmail_path=/bin/true", "-S", "127.0.0.1:8766", "-t", ORT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    ok = True

    def pruef(name, bedingung, info=""):
        nonlocal ok
        ok = ok and bool(bedingung)
        print(("ok   " if bedingung else "FEHLER ") + name, info)

    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for breite, hoehe in ((1440, 900), (390, 844), (360, 640), (1024, 700), (1366, 650), (375, 667)):
                s = b.new_context(viewport={"width": breite, "height": hoehe}).new_page()
                fehler = []
                s.on("pageerror", lambda e: fehler.append(str(e)))
                s.goto(SITE + "/"); s.wait_for_timeout(300)
                pruef(f"{breite}: erst zu, Knopf versteckt", not auf(s) and s.evaluate("() => document.querySelector('.pp-pille').hidden"))
                s.wait_for_timeout(1300)
                pruef(f"{breite}: öffnet sich von selbst", auf(s))
                m = s.evaluate("""() => { const p=document.querySelector('.pp').getBoundingClientRect();
                    return {x:p.x, y:p.y, w:p.width, h:p.height, sw:document.documentElement.scrollWidth,
                            schritt:document.querySelector('.pp').dataset.schritt,
                            formSichtbar: !!document.querySelector('.pp-f').offsetParent,
                            angebotSichtbar: !!document.querySelector('.pp-a').offsetParent,
                            ueberlauf: document.querySelector('.pp').scrollHeight - document.querySelector('.pp').clientHeight} }""")
                pruef(f"{breite}: Feld im Bild, nichts breiter", m["x"] >= 0 and m["y"] >= 0 and m["x"] + m["w"] <= breite + 0.5 and m["y"] + m["h"] <= hoehe + 0.5 and m["sw"] <= breite, m)
                s.screenshot(path=f"{BILD}/popup_{breite}_1.png")
                pruef(f"{breite}x{hoehe}: passt ohne Scrollen ins Feld", m["ueberlauf"] <= 1, m["ueberlauf"])
                if breite < 860:
                    pruef(f"{breite}: Schritt 1 zeigt nur das Angebot", m["angebotSichtbar"] and not m["formSichtbar"])
                    s.click("[data-pp=weiter]"); s.wait_for_timeout(250)
                    m2 = s.evaluate("() => ({f: !!document.querySelector('.pp-f').offsetParent, a: !!document.querySelector('.pp-a').offsetParent})")
                    pruef(f"{breite}: Schritt 2 zeigt das Formular", m2["f"] and not m2["a"])
                    s.screenshot(path=f"{BILD}/popup_{breite}_2.png")
                    s.click("[data-pp=zurueck]"); s.wait_for_timeout(150)
                    pruef(f"{breite}: zurück zum Angebot", s.evaluate("() => document.querySelector('.pp').dataset.schritt") == "1")
                else:
                    pruef(f"{breite}: Angebot und Formular nebeneinander", m["angebotSichtbar"] and m["formSichtbar"])
                # schließen: X, Esc, Klick daneben – danach Knopf unten rechts
                s.click(".pp-x"); s.wait_for_timeout(150)
                pruef(f"{breite}: X schließt, Knopf erscheint", not auf(s) and not s.evaluate("() => document.querySelector('.pp-pille').hidden"))
                s.screenshot(path=f"{BILD}/popup_{breite}_zu.png")
                s.click(".pp-pille"); s.wait_for_timeout(200)
                pruef(f"{breite}: Knopf öffnet wieder", auf(s))
                s.keyboard.press("Escape"); s.wait_for_timeout(150)
                pruef(f"{breite}: Esc schließt", not auf(s))
                s.click(".pp-pille"); s.wait_for_timeout(200)
                s.mouse.click(5, 5); s.wait_for_timeout(150)
                pruef(f"{breite}: Klick daneben schließt", not auf(s))
                # Klick im Feld schließt nicht
                s.click(".pp-pille"); s.wait_for_timeout(200)
                s.click(".pp-eb"); s.wait_for_timeout(100)
                pruef(f"{breite}: Klick im Feld lässt es offen", auf(s))
                s.keyboard.press("Escape")
                # Neu laden und zurück: nicht noch einmal von selbst
                s.reload(); s.wait_for_timeout(1500)
                pruef(f"{breite}: nach Neuladen nicht von selbst, Knopf da", not auf(s) and not s.evaluate("() => document.querySelector('.pp-pille').hidden"))
                s.goto(SITE + "/kurse/"); s.wait_for_timeout(200)
                pruef(f"{breite}: Unterseite ohne Pop-up", s.evaluate("() => !document.getElementById('startangebot') && !document.querySelector('.pp-pille')"))
                s.click("header a[aria-label='Zur Startseite']"); s.wait_for_timeout(1500)
                pruef(f"{breite}: von eigener Unterseite nicht von selbst", s.url.rstrip("/") == SITE and not auf(s))
                # nach dem Countdown (eigene Seite /countdown/) öffnet es sich
                s.goto(SITE + "/countdown/"); s.wait_for_timeout(200)
                s.evaluate("() => location.replace('/')"); s.wait_for_timeout(1700)
                pruef(f"{breite}: nach dem Countdown öffnet es sich", auf(s))
                pruef(f"{breite}: keine Skriptfehler", not fehler, fehler)
                s.context.close()

            # Absenden: Pflichtfelder, dann echte Übergabe an den Platzhalter
            s = b.new_context(viewport={"width": 390, "height": 844}).new_page()
            s.goto(SITE + "/?utm_source=instagram&utm_campaign=januar"); s.wait_for_timeout(1400)
            s.click("[data-pp=weiter]")
            s.click(".pp-form button[type=submit]"); s.wait_for_timeout(300)
            pruef("leer absenden bleibt im Formular", s.url.startswith(SITE + "/?") and not empfangen)
            s.fill(".pp-form [name=vorname]", "Test"); s.fill(".pp-form [name=nachname]", "Person")
            s.fill(".pp-form [name=tel]", "0170 0000000"); s.fill(".pp-form [name=email]", "absender@example.com")
            s.select_option(".pp-form [name=kurs]", index=2)
            s.click(".pp-form button[type=submit]"); s.wait_for_timeout(300)
            pruef("ohne Datenschutz-Haken bleibt im Formular", not empfangen)
            s.check(".pp-form [name=datenschutz]")
            s.click(".pp-form button[type=submit]"); s.wait_for_load_state("load"); s.wait_for_timeout(300)
            pruef("landet auf der Danke-Seite", s.url == SITE + "/danke/", s.url)
            d = empfangen[-1] if empfangen else {}
            pruef("Platzhalter hat die Anfrage", d.get("vorname") == "Test" and d.get("telefon") == "0170 0000000" and d.get("datenschutz") is True, d)
            pruef("Kampagne der Anzeige bleibt, Aktion im Inhalt", d.get("herkunft") == {"utm_source": "instagram", "utm_campaign": "januar", "utm_content": "startangebot-2027"}, d.get("herkunft"))
            pruef("Seite ist die Startseite", (d.get("seite") or "").startswith(SITE + "/"), d.get("seite"))
            pruef("Kurswunsch, Aktion und Fassung gehen mit", d.get("aktion") == "Startangebot 2027 (Pop-up der Startseite)" and d.get("fassung") == "website-2026-12a" and bool(d.get("kurs")) and d.get("nachricht") == "", {k: d.get(k) for k in ("kurs", "aktion", "fassung", "nachricht")})
            s.context.close()

            # ohne Anzeige: Aktion wird die Kampagne
            s = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
            s.goto(SITE + "/"); s.wait_for_timeout(1400)
            s.fill(".pp-form [name=vorname]", "Zwei"); s.fill(".pp-form [name=nachname]", "Person")
            s.fill(".pp-form [name=tel]", "0170 1111111"); s.fill(".pp-form [name=email]", "absender@example.com")
            s.check(".pp-form [name=datenschutz]")
            s.click(".pp-form button[type=submit]"); s.wait_for_load_state("load"); s.wait_for_timeout(300)
            d = empfangen[-1]
            pruef("ohne Anzeige: Aktion als Kampagne", s.url == SITE + "/danke/" and d.get("herkunft") == {"utm_campaign": "startangebot-2027"}, d.get("herkunft"))
            s.context.close()

            # das Kontaktformular der Kontaktseite bleibt ohne Aktion
            s = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
            s.goto(SITE + "/kontakt/"); s.wait_for_timeout(300)
            s.fill("form[aria-label=Kontaktformular] [name=vorname]", "Drei"); s.fill("form[aria-label=Kontaktformular] [name=nachname]", "Person")
            s.fill("form[aria-label=Kontaktformular] [name=tel]", "0170 2222222"); s.fill("form[aria-label=Kontaktformular] [name=email]", "absender@example.com")
            s.fill("form[aria-label=Kontaktformular] [name=nachricht]", "Zeile eins\nZeile zwei")
            s.check("form[aria-label=Kontaktformular] [name=datenschutz]")
            s.click("form[aria-label=Kontaktformular] button[type=submit]"); s.wait_for_load_state("load"); s.wait_for_timeout(300)
            d = empfangen[-1]
            pruef("Kontaktseite: keine Aktion", s.url == SITE + "/danke/" and d.get("vorname") == "Drei" and d.get("herkunft") == {} and d.get("aktion") == "", d.get("herkunft"))
            pruef("Kontaktseite: unberührtes Auswahlfeld = „Noch unsicher“, Nachricht geht mit", d.get("kurs") == "Noch unsicher – bitte beraten" and d.get("nachricht") == "Zeile eins\nZeile zwei" and d.get("fassung") == "website-2026-12a", {k: d.get(k) for k in ("kurs", "nachricht", "fassung")})
            s.context.close()
            b.close()
    finally:
        php.terminate(); srv.shutdown()
    print("ALLES OK" if ok else "ES GIBT FEHLER")
    sys.exit(0 if ok else 1)


main()
