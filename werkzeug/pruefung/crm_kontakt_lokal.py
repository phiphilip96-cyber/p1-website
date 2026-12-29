"""Lokales CRM für die Naht „Formulare der Webseite ↔ Kontakt-Endpunkt im CRM“.

Der ECHTE Endpunkt (`backend/kontaktformular.py`, Stand des CRM-Repos auf der Platte) mit allem, was er anstößt
(Aufgaben-Kern, Zuständigkeit, Freigabe der WhatsApp-Bestätigung, Rate-Limit) — nur die Datenbank liegt im Speicher
(mongomock), und es gibt keine WhatsApp-Brücke. Aufbau wie `backend/tests/test_kontaktformular.py` (Fixture `welt`).

Aufruf: python crm_kontakt_lokal.py <port>
GET /_stand  zeigt, was angelegt wurde.   POST /_leeren  räumt alles ab.   Nur für lokale Prüfungen.
"""
import json
import os
import sys

sys.path.insert(0, "/home/claude/p1_crm/backend")
os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:1")
os.environ.setdefault("DB_NAME", "lokal")
os.environ.setdefault("JWT_SECRET", "nur-lokal")

import mongomock  # noqa: E402
import uvicorn  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

import aufgaben.kern  # noqa: E402,F401
import aufgaben.zustaendigkeit  # noqa: E402,F401
import automatiken.kern  # noqa: E402,F401
import database  # noqa: E402
import erreichbarkeit  # noqa: E402,F401
import freigaben.bestaetigung  # noqa: E402,F401
import freigaben.kern  # noqa: E402,F401
import freigaben.kontaktformular  # noqa: E402,F401
import kontaktformular as KF  # noqa: E402
import kontaktzuordnung  # noqa: E402,F401
import rate_limit  # noqa: E402,F401
import terminautomation  # noqa: E402,F401
from routes import mandanten_buchung, seitenaufrufe  # noqa: E402

sync = mongomock.MongoClient(tz_aware=True)["lokal"]
adb = AsyncMongoMockClient(mock_mongo_client=sync.client)[sync.name]
alt = database.db
for m in list(sys.modules.values()):
    if getattr(m, "db", None) is alt:
        setattr(m, "db", adb)
mandanten_buchung.leads_col = adb["mandanten_leads"]
database.sync_db = sync

TEAM = [{"user_id": "u_cagla", "name": "Cagla Vertrieb", "role": "agent", "active": True},
        {"user_id": "u_chef", "name": "Philip", "role": "admin", "active": True}]
sync.users.insert_many([dict(u) for u in TEAM])

# Eindeutige Teilindizes wie in Produktion: je offener Aufgabe ein dedupe_key (aufgaben.kern.richte_indizes_ein) und
# je Bestätigung ein eigener Bezug (funnels.aufgaben) — sonst entstünden hier Doppel, die es live nicht gibt.
from pymongo import ASCENDING  # noqa: E402

sync["aufgaben"].create_index([("dedupe_key", ASCENDING)], unique=True, name="dedupe_offen",
                              partialFilterExpression={"status": "offen", "dedupe_key": {"$type": "string"}})
sync["freigaben"].create_index([("bezug.buchung_id", ASCENDING)], unique=True, partialFilterExpression={
    "typ": "bestaetigung", "status": {"$in": ["offen", "zurueckgestellt", "freigegeben", "gesendet"]}})

app = FastAPI()
app.include_router(mandanten_buchung.router)        # wie server.py: der Mandanten-Router steht davor
app.include_router(KF.router)
app.include_router(seitenaufrufe.router)

SAMMLUNGEN = ("leads", "aufgaben", "activities", "freigaben", "rate_limit_hits", "mandanten_leads")


@app.get("/_stand")
def stand():
    return {**{n: json.loads(json.dumps(list(sync[n].find({}, {"_id": 0})), default=str)) for n in SAMMLUNGEN},
            "grenze": getattr(KF, "ANFRAGEN_JE_ADRESSE", 5)}       # vor dem 29.12.2026 stand die 5 fest im Aufruf


@app.post("/_leeren")
def leeren():
    for n in sync.list_collection_names():
        if n != "users":
            sync[n].delete_many({})
    return {"ok": True}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
