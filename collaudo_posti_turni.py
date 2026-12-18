"""PRENOTI E PAGHI IL POSTO — il giro vero (cantiere sezioni-mangiare-
olistica, push 2, 18 dic 2026: la cena in casa di Luca «Un tempo per te»,
le lezioni di yoga della settimana).

Qui gira il SERVER VERO (`pubblica`, `modifica_annuncio`, `compra`,
`turni_annuncio`, `turni_annulla_posto`, `turni_annulla_data`,
`proponi_appuntamento`, `giro_turni`, `_perche_niente_vendita`) su un
database usa-e-getta. Le fatture, gli avvisi, i rimborsi e i relay sono
finti; il pagamento si fa scrivendo 'locked', come negli altri collaudi.

  1. la porta della cassa: senza data no, data finta no, data passata o
     fra meno di un'ora no, piu' persone dei posti no, on-chain e
     offerte no; il resto del mercatino non cambia;
  2. l'ordine nasce col turno, l'appuntamento GIA' CONCORDATO, la fine e
     la regola d'annullo fotografata; i posti liberi scendono, al
     completo non si compra; la ripresa solo sullo stesso turno;
  3. le lezioni della settimana: il turno di un giovedi' vero, non di un
     mercoledi'; la pausa;
  4. chi ha prenotato annulla: rimborso intero prima della regola, poi
     no; chi organizza non sposta la data;
  5. chi organizza annulla una data: rimborso a tutti, la data esce dal
     calendario, le fatture non pagate muoiono;
  6. la Modifica: coi posti presi si puo' (aggiungere date), ma una data
     prenotata non sparisce, e le date annullate restano annullate;
  7. il giro: promemoria il giorno prima (una volta), il «Tutto ok?»
     dopo la fine, il rimborso di un posto su una data sparita;
  8. Nostr: le date sono eventi 31923, la data annullata ha la sua
     cancellazione;
  9. la fattura annullata e pagata tardi: vendita solo col turno vivo;
 10. la leva spenta: le date si vedono, la cassa non le guarda.

USO:  python collaudo_posti_turni.py
"""
import asyncio
import json
import os
import sqlite3
import sys
import tempfile
import time
import types
from datetime import timedelta

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
AVVISI = []        # (tg_id, testo)
RIMBORSI = []      # ordini passati da _rimborsa_compratore
EVENTI = []        # eventi «spediti» ai relay finti


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}\n      avuto:  {avuto!r}")


def alza(nome, fn, codici=(400,), dentro=""):
    global PASSATE, FALLITE
    try:
        fn()
    except Exception as e:
        codice = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        if codice in codici and (not dentro or dentro.lower() in testo.lower()):
            PASSATE += 1
            print(f"  ✓ {nome}")
            return
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso {codici} con {dentro!r}"
              f"\n      avuto:  {codice} {testo!r}")
        return
    FALLITE += 1
    print(f"  ✗ {nome}\n      atteso un rifiuto, non e' arrivato")


def avvio():
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-posti-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.SERVIZI_ATTIVI = True
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server
    server.salva_foto = lambda aid, foto, versione="", indici=None: (
        indici.append(0) if indici is not None else None,
        ([f"a{aid}_0.jpg"], []))[1]

    async def zitta(*a, **k):
        return None

    async def avviso(tg_id, testo, *a, **k):
        AVVISI.append((tg_id, testo))

    async def avviso_ordine(tg_id, ordine_id, testo, *a, **k):
        AVVISI.append((tg_id, testo))

    async def invoice_finta(sats, memo, expiry=None, cassaforte=""):
        return {"payment_hash": f"hash{len(memo)}{sats}{time.time_ns()}",
                "payment_request": f"lnbc{sats}collaudo"}

    async def cambio_finto():
        return 100_000.0

    async def mai_pagata(*a, **k):
        return False

    async def rimborso_finto(ordine_id):
        RIMBORSI.append(ordine_id)
        return {"ok": False, "stato": "refund"}

    async def relay_finto(evento, relays=None):
        EVENTI.append(evento)
        return 1

    def firma_finta(kind, tags, content):
        return {"id": f"ev{len(EVENTI)}k{kind}", "kind": kind,
                "tags": tags, "content": content}

    server.moderazione_ai = zitta
    server.notifica = avviso
    server.notifica_ordine = avviso_ordine
    server.polso_ordini_admin = zitta
    server.crea_invoice_escrow = invoice_finta
    server.invoice_pagata = mai_pagata
    server.cambio_btc_eur = cambio_finto
    server._rimborsa_compratore = rimborso_finto
    server._spedisci_ai_relay = relay_finto
    server.firma_evento = firma_finta
    server._NOSTR = ("sk-finta", "a" * 64)
    if hasattr(server, "avvisa_admin_annuncio"):
        server.avvisa_admin_annuncio = zitta
    return db


def chi(tg):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg, "nome": f"U{tg}", "first_name": f"U{tg}",
        "username": f"u{tg}"}


def corpo(c):
    async def leggi(_req):
        return c
    SRV.leggi_json = leggi


def esegui(x):
    return asyncio.run(x) if asyncio.iscoroutine(x) else x


def pubblica(c):
    corpo(c)
    return esegui(SRV.pubblica(None))


def modifica(aid, c):
    corpo(c)
    return esegui(SRV.modifica_annuncio(aid, None))


def compra(c):
    corpo(c)
    return esegui(SRV.compra(None))


def main():
    print("=" * 58)
    print("  PRENOTI E PAGHI IL POSTO — il giro vero")
    print("=" * 58)
    db = avvio()
    con = sqlite3.connect(db)
    for tg in (111, 222, 333, 444, 555, 666, 777):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username) "
                    "VALUES(?,?,?)", (tg, f"U{tg}", f"u{tg}"))
    con.commit()
    con.close()
    vero = sqlite3.connect(db)
    vero.row_factory = sqlite3.Row
    adesso = int(time.time())
    oggi = SRV._bnb_oggi(adesso)
    g = lambda n: (oggi + timedelta(days=n)).isoformat()
    ts = SRV._bnb_ts
    paga = lambda oid: (vero.execute("UPDATE ordini SET stato='locked' "
                                     "WHERE id=?", (oid,)), vero.commit())
    riga = lambda oid: vero.execute("SELECT * FROM ordini WHERE id=?",
                                    (oid,)).fetchone()
    liberi = lambda aid, il: next((t["liberi"] for t in
                                   SRV.turni_annuncio(aid)["turni"]
                                   if t["il"] == il), None)

    cena = {"titolo": "Cena trentina a casa di Luca", "descrizione": "Canederli e strudel",
            "valuta": "sats", "prezzo_sats": 30000, "categoria": "Cene e ristoranti",
            "sottocategoria": "", "zona": "Dro (TN)", "consegna": "servizio",
            "servizio_dove": "presenza", "durata_min": 180,
            "turni": {"modo": "date", "genere": "cena", "posti": 4, "durata": 180,
                      "annullo": 24, "date": [[g(3), "20:00"], [g(10), "20:00"],
                                              [g(20), "20:00"]]},
            "foto": ["foto-di-cartone"]}
    chi(222)
    aid = pubblica(cena)["id"]
    d3, d10, d20 = ts(g(3), "20:00"), ts(g(10), "20:00"), ts(g(20), "20:00")
    prova("la cena si pubblica coi suoi turni, 4 posti per data",
          [4, 4, 4], [t["liberi"] for t in SRV.turni_annuncio(aid)["turni"]])
    prova("la scheda sa se si prenota (la leva)", True,
          SRV.turni_annuncio(aid)["prenota"])

    # --- 1. la porta della cassa ---------------------------------------
    print("\n— 1. la porta della cassa")
    chi(111)
    alza("senza data no", lambda: compra({"annuncio_id": aid, "quantita": 2}),
         dentro="Scegli il giorno")
    alza("una data che non c'e' no", lambda: compra({"annuncio_id": aid,
         "quantita": 2, "turno_il": d3 + 60}), codici=(409,), dentro="non si prenota")
    alza("piu' persone dei posti no", lambda: compra({"annuncio_id": aid,
         "quantita": 5, "turno_il": d3}), codici=(409,), dentro="restano 4 posti")
    alza("on-chain no", lambda: compra({"annuncio_id": aid, "quantita": 1,
         "turno_il": d3, "metodo": "onchain"}))
    alza("un'offerta no", lambda: compra({"annuncio_id": aid, "quantita": 1,
         "turno_il": d3, "offerta_id": 7}), dentro="Lightning")
    chi(222)
    pizza = pubblica({**cena, "titolo": "Pizzeria da Gino",
                      "turni": {"modo": "locale", "orari": "Mar-Dom 19-23"}})["id"]
    chi(111)
    alza("un turno su un annuncio senza turni no", lambda: compra({
         "annuncio_id": pizza, "quantita": 1, "turno_il": d3}), dentro="non ha date")
    # una data fra meno di un'ora: si scrive a mano (il form le toglie solo se passate)
    vicino = adesso + 1800
    from datetime import datetime, timezone
    vr = SRV._bnb_oggi(vicino).isoformat()
    t_vic = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?",
                                    (aid,)).fetchone()[0])
    hh = SRV._bnb_alle(vicino).split(" alle ")[1]
    t_vic["date"].append([vr, hh])
    vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t_vic), aid))
    vero.commit()
    alza("una data fra mezz'ora no (un'ora di preavviso)", lambda: compra({
         "annuncio_id": aid, "quantita": 1, "turno_il": ts(vr, hh)}),
         codici=(409,), dentro="non si prenota")

    # --- 2. l'ordine col turno ------------------------------------------
    print("\n— 2. l'ordine nasce col turno")
    r1 = compra({"annuncio_id": aid, "quantita": 2, "turno_il": d3})
    o1 = r1["ordine_id"] if "ordine_id" in r1 else r1.get("id")
    o = riga(o1)
    prova("turno, inizio, appuntamento gia' concordato, regola fotografata",
          (d3, d3, 1, 24, d3 + 180 * 60, 2),
          (o["turno_il"], o["appuntamento_il"], int(o["appuntamento_confermato_il"] > 0),
           o["turno_annullo"], o["turno_fine_il"], o["quantita"]))
    prova("il prezzo e' a persona: 2 × 30.000", 60000,
          int(o["prezzo_sats"]) - int(o["protezione_sats"] or 0) - int(o["spedizione_sats"] or 0))
    prova("la fattura non pagata tiene i posti (un'ora)", 2, liberi(aid, d3))
    r1b = compra({"annuncio_id": aid, "quantita": 2, "turno_il": d3})
    prova("la ripresa: stesso turno, stessa fattura", o1,
          r1b.get("ordine_id", r1b.get("id")))
    r1c = compra({"annuncio_id": aid, "quantita": 2, "turno_il": d10})
    o1c = r1c.get("ordine_id", r1c.get("id"))
    prova("un altro turno: fattura nuova, la vecchia libera i suoi posti",
          (True, 4, 2), (o1c != o1, liberi(aid, d3), liberi(aid, d10)))
    paga(o1c)
    chi(333)
    o2 = compra({"annuncio_id": aid, "quantita": 2, "turno_il": d10})
    o2 = o2.get("ordine_id", o2.get("id"))
    paga(o2)
    prova("due prenotazioni pagate: la data e' al completo", 0, liberi(aid, d10))
    chi(444)
    alza("al completo non si compra", lambda: compra({"annuncio_id": aid,
         "quantita": 1, "turno_il": d10}), codici=(409,), dentro="non ci sono più posti")

    # --- 3. le lezioni della settimana ----------------------------------
    print("\n— 3. le lezioni della settimana")
    domani = oggi + timedelta(days=2)
    yoga = {**cena, "titolo": "Hatha yoga a Dro", "categoria": "Yoga e olistica",
            "prezzo_sats": 12000, "durata_min": 60,
            "turni": {"modo": "settimana", "annullo": 12, "pausa": [],
                      "righe": [{"g": domani.weekday(), "h": "18:30", "durata": 75,
                                 "tipo": "hatha", "posti": 6}]}}
    chi(222)
    yid = pubblica(yoga)["id"]
    lez = ts(domani.isoformat(), "18:30")
    lez_sbagliata = ts((domani + timedelta(days=1)).isoformat(), "18:30")
    chi(444)
    alza("il giorno dopo alla stessa ora non e' una lezione", lambda: compra({
         "annuncio_id": yid, "quantita": 1, "turno_il": lez_sbagliata}),
         codici=(409,))
    oy = compra({"annuncio_id": yid, "quantita": 1, "turno_il": lez})
    oy = oy.get("ordine_id", oy.get("id"))
    prova("la lezione vera si prenota: fine a 75 minuti, regola 12 ore",
          (lez, lez + 75 * 60, 12), (riga(oy)["turno_il"], riga(oy)["turno_fine_il"],
                                     riga(oy)["turno_annullo"]))
    paga(oy)
    prova("la settimana dopo ha di nuovo 6 posti", 6, liberi(yid, lez + 7 * 86400))

    # --- 4. chi ha prenotato annulla ------------------------------------
    print("\n— 4. chi ha prenotato annulla")
    chi(111)
    RIMBORSI.clear()
    esegui(SRV.turni_annulla_posto(o1c, None))
    prova("prima della regola: rimborso intero, posti di nuovo liberi",
          ("refund", [o1c], 2), (riga(o1c)["stato"], RIMBORSI, liberi(aid, d10)))
    chi(333)
    alza("solo chi ha prenotato", lambda: esegui(SRV.turni_annulla_posto(oy, None)))
    vero.execute("UPDATE ordini SET turno_annullo=300 WHERE id=?", (o2,))
    vero.commit()
    alza("dopo la regola no (fra 10 giorni, regola di 300 ore)",
         lambda: esegui(SRV.turni_annulla_posto(o2, None)), dentro="il rimborso non c'è più")
    vero.execute("UPDATE ordini SET turno_annullo=24 WHERE id=?", (o2,))
    vero.commit()
    chi(222)
    corpo({"quando": d10 + 3600})
    alza("chi organizza non sposta la data", lambda: esegui(
         SRV.proponi_appuntamento(o2, None)), dentro="scelti chi ha")

    # --- 5. chi organizza annulla una data ------------------------------
    print("\n— 5. chi organizza annulla una data")
    chi(555)
    op = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d10})
    op = op.get("ordine_id", op.get("id"))      # non pagata
    chi(111)
    corpo({"il": d10})
    alza("solo chi organizza", lambda: esegui(SRV.turni_annulla_data(aid, None)))
    chi(222)
    RIMBORSI.clear()
    corpo({"il": d10})
    r = esegui(SRV.turni_annulla_data(aid, None))
    prova("la data salta: chi aveva pagato e' rimborsato", (1, [o2], "refund"),
          (r["rimborsati"], RIMBORSI, riga(o2)["stato"]))
    prova("...la fattura non pagata muore (e se arriva pagata, si rimborsa)",
          ("annullato", True), (riga(op)["stato"], riga(op)["annullato_venditore_il"] > 0))
    prova("...e la data esce dal calendario", False,
          any(t["il"] == d10 for t in SRV.turni_annuncio(aid)["turni"]))
    corpo({"il": d10})
    alza("una data che non c'e' piu' non si annulla due volte",
         lambda: esegui(SRV.turni_annulla_data(aid, None)))
    # la lezione di una settimana sola
    corpo({"il": lez})
    esegui(SRV.turni_annulla_data(yid, None))
    prova("una lezione annullata: quel giorno no, la settimana dopo si'",
          (False, True), (any(t["il"] == lez for t in SRV.turni_annuncio(yid)["turni"]),
                          any(t["il"] == lez + 7 * 86400 for t in SRV.turni_annuncio(yid)["turni"])))

    # --- 6. la Modifica --------------------------------------------------
    print("\n— 6. la Modifica coi posti presi")
    chi(666)
    o3 = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d20})
    o3 = o3.get("ordine_id", o3.get("id"))
    paga(o3)
    chi(222)
    t_ora = {"modo": "date", "genere": "cena", "posti": 4, "durata": 180, "annullo": 24,
             "date": [[g(3), "20:00"], [g(20), "20:00"], [g(30), "20:00"]]}
    modifica(aid, {**cena, "turni": t_ora})
    prova("coi posti presi si aggiunge una data", True,
          any(t["giorno"] == g(30) for t in SRV.turni_annuncio(aid)["turni"]))
    alza("...ma una data prenotata non sparisce", lambda: modifica(
         aid, {**cena, "turni": {**t_ora, "date": [[g(3), "20:00"], [g(30), "20:00"]]}}),
         codici=(409,), dentro="Annulla questa data")
    prova("...la lezione annullata resta annullata dopo una Modifica", False,
          (modifica(yid, yoga), any(t["il"] == lez for t in SRV.turni_annuncio(yid)["turni"]))[1])
    vero.execute("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
                 "prezzo_sats, stato, creato, quantita) VALUES(?,?,?,?,?,?,1)",
                 (aid, 777, 222, 1000, "locked", adesso))
    vero.commit()
    alza("un ordine senza turno (di prima) ferma la Modifica come sempre",
         lambda: modifica(aid, {**cena, "turni": t_ora}), dentro="affare in corso")
    vero.execute("DELETE FROM ordini WHERE compratore_id=777")
    vero.commit()

    # --- 7. il giro -------------------------------------------------------
    print("\n— 7. il giro")
    AVVISI.clear()
    # la cena di o3 diventa domani (spostiamo l'orologio, non i dati)
    vero_ora = time.time
    SRV.time.time = lambda: d20 - 20 * 3600
    try:
        esegui(SRV.giro_turni())
        prova("il giorno prima: promemoria a chi ha prenotato e a chi organizza",
              {666, 222}, {t for t, x in AVVISI if "Domani" in x})
        AVVISI.clear()
        esegui(SRV.giro_turni())
        prova("...una volta sola", [], [x for _t, x in AVVISI if "Domani" in x])
        SRV.time.time = lambda: d20 + 4 * 3600
        esegui(SRV.giro_turni())
        prova("dopo la fine: il «Tutto ok?» a chi ha prenotato",
              [666], [t for t, x in AVVISI if "Com'è andata" in x])
    finally:
        SRV.time.time = vero_ora
    # una fattura pagata DOPO l'annullo della data: il giro la rimborsa
    chi(555)
    os_ = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d3})
    os_ = os_.get("ordine_id", os_.get("id"))
    paga(os_)
    t3 = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?", (aid,)).fetchone()[0])
    t3["date"] = [x for x in t3["date"] if x[0] != g(3)]
    vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t3), aid))
    vero.commit()
    RIMBORSI.clear()
    esegui(SRV.giro_turni())
    prova("un posto pagato su una data sparita: rimborsato dal giro",
          ([os_], "refund"), (RIMBORSI, riga(os_)["stato"]))

    # --- 8. Nostr ----------------------------------------------------------
    print("\n— 8. Nostr")
    # (il giro di sopra le ha gia' pubblicate: si riparte da zero)
    vero.execute("UPDATE annunci SET nostr_event_id='ev-annuncio', turni_nostr='' "
                 "WHERE id IN (?,?)", (aid, yid))
    vero.commit()
    EVENTI.clear()
    esegui(SRV._turni_nostr_in_pari(int(time.time())))
    k = [e for e in EVENTI if e["kind"] == 31923]
    prova("le date sono eventi 31923 legati all'annuncio (30402)", True,
          bool(k) and all(any(t[0] == "a" and t[1].startswith("30402:") for t in e["tags"])
                          for e in k))
    prova("...solo date e ore: nessun nome di chi prenota", False,
          any("U666" in json.dumps(e) or "u666" in json.dumps(e) for e in k))
    n1 = len(k)
    esegui(SRV._turni_nostr_in_pari(int(time.time())))
    prova("...una volta sola", n1, len([e for e in EVENTI if e["kind"] == 31923]))
    chi(222)
    corpo({"il": d20})
    esegui(SRV.turni_annulla_data(aid, None))
    esegui(SRV._turni_nostr_in_pari(int(time.time())))
    prova("la data annullata ha la sua cancellazione (kind 5)", True,
          any(e["kind"] == 5 and any(t[0] == "a" and t[1].endswith(f"-{aid}-{d20}")
                                     for t in e["tags"]) for e in EVENTI))

    # --- 9. la fattura annullata e pagata tardi ----------------------------
    print("\n— 9. la fattura annullata e pagata tardi")
    d30 = ts(g(30), "20:00")
    chi(444)
    ol = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d30})
    ol = ol.get("ordine_id", ol.get("id"))
    vero.execute("UPDATE ordini SET stato='annullato' WHERE id=?", (ol,))
    vero.commit()
    prova("turno vivo coi posti: torna una vendita", "",
          SRV._perche_niente_vendita(vero, riga(ol)))
    vero.execute("UPDATE ordini SET quantita=9 WHERE id=?", (ol,))
    vero.commit()
    prova("piu' persone dei posti liberi: rimborso", "esaurito",
          SRV._perche_niente_vendita(vero, riga(ol)))
    vero.execute("UPDATE ordini SET quantita=1, turno_il=? WHERE id=?", (d10, ol))
    vero.commit()
    prova("la data non c'e' piu': rimborso", "esaurito",
          SRV._perche_niente_vendita(vero, riga(ol)))

    # --- 10. la leva spenta ------------------------------------------------
    print("\n— 10. la leva spenta")
    SRV.TURNI_PRENOTA_ATTIVO = False
    try:
        prova("la scheda lo sa", False, SRV.turni_annuncio(aid)["prenota"])
        chi(666)
        r = compra({"annuncio_id": aid, "quantita": 1})
        prova("la cassa non guarda i turni (servizio di sempre)", 0,
              riga(r.get("ordine_id", r.get("id")))["turno_il"])
    finally:
        SRV.TURNI_PRENOTA_ATTIVO = True

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
