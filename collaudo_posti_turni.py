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
 10. la leva spenta: le date si vedono, la cassa non le guarda; il giro
     continua per chi ha gia' pagato.
CURE DELLA REVISIONE DELLA PROMOZIONE (18 dic 2026), ognuna con la sua
controprova:
 11. la fattura in euro lunga (giroconto, salvadanaio) tiene il posto
     finche' vive; all'incasso, una data piena, sparita o cominciata
     non diventa una vendita: rimborso;
 12. il rimborso riaccende solo l'annuncio che era in vetrina (non quello
     in revisione o rimosso), e solo quello va su Nostr;
 13. la data annullata con chi sta pagando in euro: chi ha gia' mandato
     gli euro resta, gli altri si chiudono con l'avviso «non pagare»;
 14. Nostr fuori dall'orologio: tetto di eventi per giro, un giro alla
     volta;
 15. si prenota solo un turno che la scheda mostra (60 giorni avanti,
     le settimane delle lezioni); il riconto non salva nessuno;
 16. i sats a chi organizza da soli: tre giorni dopo la FINE, con
     l'avviso il giorno prima; mai con disputa, annullo o pagamento in
     corso, mai senza turno; un pagamento solo con due giri insieme.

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
NOSTR_ANNUNCI = [] # annunci rimandati su Nostr (annuncio_su_nostr finto)
SBLOCCHI = []      # ordini pagati a chi organizza (_sblocca_sats finto)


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

    server._rimborsa_compratore_vero = server._rimborsa_compratore
    server._incassa_ordine_vero = server._incassa_ordine

    async def annullata_pagata_finta(ordine_id):
        RIMBORSI.append(("annullata", ordine_id))

    async def su_nostr_finto(aid, *a, **k):
        NOSTR_ANNUNCI.append(aid)

    server._rimborsa_annullata_pagata = annullata_pagata_finta
    server.annuncio_su_nostr = su_nostr_finto
    server.promo_venduto = zitta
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
        # il giro continua per chi ha gia' pagato (cura 7)
        chi(222)
        d40 = ts(g(40), "20:00")
        t40 = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?",
                                      (aid,)).fetchone()[0])
        t40["date"].append([g(40), "20:00"])
        vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t40), aid))
        vero.execute("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
                     "prezzo_sats, stato, creato, quantita, turno_il, turno_fine_il) "
                     "VALUES(?,?,?,?,?,?,1,?,?)",
                     (aid, 777, 222, 1000, "locked", adesso - 86400 * 3, d40,
                      d40 + 3 * 3600))
        vero.commit()
        AVVISI.clear()
        vero_ora = time.time
        SRV.time.time = lambda: d40 - 20 * 3600
        try:
            esegui(SRV.giro_turni())
        finally:
            SRV.time.time = vero_ora
        prova("...ma il giro manda il promemoria a chi ha gia' pagato", True,
              any(t == 777 and "Domani" in x for t, x in AVVISI))
    finally:
        SRV.TURNI_PRENOTA_ATTIVO = True
    vero.execute("DELETE FROM ordini WHERE compratore_id=777")
    vero.commit()

    cure(vero, riga, liberi, ts, g, adesso, cena)
    tavoli(vero, riga, liberi, ts, g, adesso, cena)
    tavoli_due_ore(vero, liberi, ts, g, adesso, cena)

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0




def cure(vero, riga, liberi, ts, g, adesso, cena):
    """Le cure della revisione della promozione (18 dic 2026)."""
    vero_ora = time.time
    chi(222)
    aid = pubblica({**cena, "titolo": "Cena delle cure",
                    "turni": {**cena["turni"], "posti": 8,
                              "date": [[g(5), "20:00"], [g(6), "20:00"],
                                       [g(70), "20:00"]]}})["id"]
    d5, d6, d70 = ts(g(5), "20:00"), ts(g(6), "20:00"), ts(g(70), "20:00")

    # --- 11. la fattura lunga e l'incasso --------------------------------
    print("\n— 11. la fattura in euro lunga tiene il posto")
    chi(111)
    oa = compra({"annuncio_id": aid, "quantita": 8, "turno_il": d5})
    oa = oa.get("ordine_id", oa.get("id"))
    # Anna paga in euro: la fattura vive 4 ore, e ne e' passata piu' di una
    vero.execute("UPDATE ordini SET creato=?, fattura_scade=? WHERE id=?",
                 (adesso - 2 * 3600, adesso + 2 * 3600, oa))
    vero.commit()
    prova("dopo un'ora la fattura in euro viva tiene ancora gli 8 posti", 0,
          liberi(aid, d5))
    chi(333)
    alza("...e Bruno non li puo' prendere", lambda: compra({
         "annuncio_id": aid, "quantita": 8, "turno_il": d5}),
         codici=(409,), dentro="non ci sono più posti")
    vero.execute("UPDATE ordini SET fattura_scade=0 WHERE id=?", (oa,))
    vero.commit()
    prova("controprova: senza fattura lunga, dopo un'ora i posti tornano", 8,
          liberi(aid, d5))
    vero.execute("UPDATE ordini SET fattura_scade=? WHERE id=?",
                 (adesso + 2 * 3600, oa))
    vero.commit()
    # Bruno ha pagato gli 8 posti per altre vie (un ordine scritto a mano):
    # all'incasso di Anna la data e' piena
    vero.execute("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
                 "prezzo_sats, stato, creato, quantita, turno_il, turno_fine_il) "
                 "VALUES(?,?,?,?,?,?,8,?,?)",
                 (aid, 333, 222, 240000, "locked", adesso, d5, d5 + 3 * 3600))
    vero.commit()
    RIMBORSI.clear()
    esegui(SRV._incassa_ordine_vero(oa))
    prova("all'incasso la data e' piena: niente vendita, rimborso intero",
          ("refund", [("annullata", oa)]), (riga(oa)["stato"], RIMBORSI))
    vero.execute("DELETE FROM ordini WHERE compratore_id=333 AND annuncio_id=?",
                 (aid,))
    vero.commit()
    chi(444)
    ob = compra({"annuncio_id": aid, "quantita": 2, "turno_il": d6})
    ob = ob.get("ordine_id", ob.get("id"))
    RIMBORSI.clear()
    esegui(SRV._incassa_ordine_vero(ob))
    prova("controprova: coi posti liberi l'incasso e' una vendita", ("locked", []),
          (riga(ob)["stato"], RIMBORSI))
    chi(555)
    oc = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d6})
    oc = oc.get("ordine_id", oc.get("id"))
    t = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?", (aid,)).fetchone()[0])
    t["tolti"] = [d6]
    vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t), aid))
    vero.commit()
    RIMBORSI.clear()
    esegui(SRV._incassa_ordine_vero(oc))
    prova("una data annullata nel frattempo: rimborso", ("refund", [("annullata", oc)]),
          (riga(oc)["stato"], RIMBORSI))
    t["tolti"] = []
    vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t), aid))
    vero.execute("UPDATE ordini SET stato='creato' WHERE id=?", (oc,))
    vero.commit()
    SRV.time.time = lambda: d6 + 600
    try:
        RIMBORSI.clear()
        esegui(SRV._incassa_ordine_vero(oc))
    finally:
        SRV.time.time = vero_ora
    prova("una data gia' cominciata: rimborso", ("refund", [("annullata", oc)]),
          (riga(oc)["stato"], RIMBORSI))

    # --- 12. il rimborso non riaccende chi non era in vetrina -------------
    print("\n— 12. il rimborso riaccende solo chi era in vetrina")
    for stato_prima, atteso_stato, atteso_nostr in (
            ("revisione", "revisione", []), ("rimosso", "rimosso", []),
            ("venduto", "attivo", True)):
        vero.execute("UPDATE annunci SET stato=? WHERE id=?", (stato_prima, aid))
        vero.execute("UPDATE ordini SET stato='refund', payout_stato='uscito' "
                     "WHERE id=?", (ob,))
        vero.commit()
        NOSTR_ANNUNCI.clear()

        async def un_giro():
            r = await SRV._rimborsa_compratore_vero(ob)
            await asyncio.sleep(0.05)
            return r
        esegui(un_giro())
        st = vero.execute("SELECT stato FROM annunci WHERE id=?", (aid,)).fetchone()[0]
        prova(f"un annuncio «{stato_prima}» dopo il rimborso: {atteso_stato}"
              + ("" if atteso_nostr is True else ", e niente Nostr"),
              (atteso_stato, atteso_nostr if atteso_nostr is not True else [aid]),
              (st, NOSTR_ANNUNCI))
    vero.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (aid,))
    vero.commit()

    # --- 13. la data annullata con chi sta pagando in euro -----------------
    print("\n— 13. annullo di una data con chi paga in euro")
    chi(111)
    pe = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d5})
    pe = pe.get("ordine_id", pe.get("id"))
    chi(666)
    pf = compra({"annuncio_id": aid, "quantita": 1, "turno_il": d5})
    pf = pf.get("ordine_id", pf.get("id"))
    ferma = SRV.salvadanaio_ferma_annullo
    SRV.salvadanaio_ferma_annullo = lambda con, oid: oid == pe
    AVVISI.clear()
    try:
        chi(222)
        corpo({"il": d5})
        esegui(SRV.turni_annulla_data(aid, None))
    finally:
        SRV.salvadanaio_ferma_annullo = ferma
    prova("chi ha gia' mandato gli euro resta in pagamento, avvisato",
          ("creato", True), (riga(pe)["stato"], any(
              t == 111 and "arrivano lo stesso" in x for t, x in AVVISI)))
    prova("controprova: chi non li ha mandati si chiude, con «non pagare»",
          ("annullato", True), (riga(pf)["stato"], any(
              t == 666 and "Non pagare" in x for t, x in AVVISI)))
    RIMBORSI.clear()
    esegui(SRV._incassa_ordine_vero(pe))
    prova("...e se i sats arrivano, si rimborsano", ("refund", [("annullata", pe)]),
          (riga(pe)["stato"], RIMBORSI))

    # --- 14. Nostr fuori dall'orologio --------------------------------------
    print("\n— 14. Nostr: tetto e un giro alla volta")
    vero.execute("UPDATE annunci SET nostr_event_id='ev-a', turni_nostr='' WHERE id=?",
                 (aid,))
    vero.execute("UPDATE annunci SET turni_nostr='' WHERE id!=?", (aid,))
    vero.commit()
    EVENTI.clear()
    esegui(SRV._turni_nostr_in_pari(int(time.time()), tetto=1))
    prova("col tetto a 1, un evento per giro", 1, len(EVENTI))
    EVENTI.clear()
    SRV._TURNI_NOSTR_GIRO["in_corso"] = True
    try:
        esegui(SRV._turni_nostr_giro(int(time.time())))
    finally:
        SRV._TURNI_NOSTR_GIRO["in_corso"] = False
    prova("con un giro gia' in corso, il secondo non parte", 0, len(EVENTI))
    esegui(SRV._turni_nostr_giro(int(time.time())))
    prova("controprova: senza giro in corso, parte", True, len(EVENTI) > 0)

    # --- 15. solo i turni che la scheda mostra; il riconto ------------------
    print("\n— 15. solo i turni della scheda")
    prova("una data fra 70 giorni non si vede ancora", False,
          any(x["il"] == d70 for x in SRV.turni_annuncio(aid)["turni"]))
    chi(444)
    alza("...e non si prenota (60 giorni avanti, come i servizi)", lambda: compra({
         "annuncio_id": aid, "quantita": 1, "turno_il": d70}), codici=(409,))
    SRV.SERVIZIO_MAX_GIORNI = 90
    try:
        prova("controprova: con 90 giorni la data c'e'", True,
              any(x["il"] == d70 for x in SRV.turni_annuncio(aid)["turni"]))
    finally:
        SRV.SERVIZIO_MAX_GIORNI = 60
    chi(555)
    pg = compra({"annuncio_id": aid, "quantita": 8, "turno_il": ts(g(5), "20:00")}) \
        if False else None
    # il riconto dopo la fattura non salva nessuno: la fattura viva dello
    # stesso compratore conta
    t = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?", (aid,)).fetchone()[0])
    t["date"].append([g(8), "20:00"])
    vero.execute("UPDATE annunci SET turni=? WHERE id=?", (json.dumps(t), aid))
    vero.commit()
    d8 = ts(g(8), "20:00")
    chi(555)
    ph = compra({"annuncio_id": aid, "quantita": 8, "turno_il": d8})
    a_row = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    x8 = SRV.turno_esiste(SRV.turni_letti(a_row), d8)
    prova("il riconto conta anche la fattura viva di chi ricompra", False,
          SRV.turni_ricontrolla(vero, a_row, x8, 1, 555))
    prova("controprova: la porta di prima lo salva (la ripresa)", 8 - 0,
          x8["posti"] - SRV._turni_presi_di(vero, aid, d8, int(time.time()), 555))

    # --- 16. i sats a chi organizza da soli ---------------------------------
    print("\n— 16. i sats a chi organizza, tre giorni dopo la fine")
    blocchi = {}

    async def sblocca_finto(oid, automatico=False, solo_se=None):
        # il calco di _sblocca_sats: lucchetto dell'ordine, riga fresca, la
        # domanda di chi chiama, poi il pagamento (con un await in mezzo)
        async with SRV._lucchetti_ordine[oid]:
            o = vero.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
            if o["stato"] in ("released", "refunded", "refund"):
                return {"ok": False}
            if solo_se is not None and not solo_se(o):
                return {"ok": False, "fermo": True}
            await asyncio.sleep(0.01)
            vero.execute("UPDATE ordini SET stato='released' WHERE id=?", (oid,))
            vero.commit()
            SBLOCCHI.append((oid, automatico))
            return {"ok": True}
    SRV._sblocca_sats = sblocca_finto
    fine = adesso - 3 * 86400 - 3600      # finita tre giorni e un'ora fa

    def ordine(**k):
        v = dict(stato="locked", turno_il=fine - 3 * 3600, turno_fine_il=fine,
                 turno_congedo_il=fine, payout_stato="", disputata=0)
        v.update(k)
        cur = vero.execute(
            "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, prezzo_sats, "
            "stato, creato, quantita, turno_il, turno_fine_il, turno_congedo_il, "
            "payout_stato, disputata, annullato_compratore_il) "
            "VALUES(?,?,?,?,?,?,1,?,?,?,?,?,?)",
            (aid, 444, 222, 30000, v["stato"], adesso - 10 * 86400, v["turno_il"],
             v["turno_fine_il"], v["turno_congedo_il"], v["payout_stato"],
             v["disputata"], v.get("annullato", 0)))
        vero.commit()
        return cur.lastrowid
    buono = ordine()
    disputa = ordine(stato="dispute", disputata=1)
    in_volo = ordine(payout_stato="in_volo")
    annullato = ordine(annullato=adesso)
    senza_turno = ordine(turno_il=0)
    presto = ordine(turno_fine_il=adesso - 86400, turno_il=adesso - 86400 - 3600)
    AVVISI.clear()
    SBLOCCHI.clear()
    esegui(SRV.giro_turni())
    prova("primo giro: l'avviso a chi ha prenotato, niente sats ancora",
          (True, []), (any(t == 444 and "Domani i sats" in x for t, x in AVVISI),
                       SBLOCCHI))
    prova("...l'avviso solo a chi e' a un giorno dai sats (non a chi ha finito ieri)",
          (True, 0), (riga(buono)["turno_avviso_rilascio_il"] > 0,
                      riga(presto)["turno_avviso_rilascio_il"]))
    SRV.time.time = lambda: adesso + 21 * 3600
    try:
        async def due_giri():
            await asyncio.gather(SRV.giro_turni(), SRV.giro_turni())
        esegui(due_giri())
    finally:
        SRV.time.time = vero_ora
    prova("21 ore dopo l'avviso: i sats a chi organizza, UNA volta sola con due "
          "giri insieme", [(buono, True)], [x for x in SBLOCCHI if x[0] == buono])
    prova("mai con una disputa, un pagamento in volo, un annullo, senza turno",
          [], [x for x in SBLOCCHI if x[0] in (disputa, in_volo, annullato, senza_turno)])
    prova("...e chi ha finito ieri aspetta ancora", [],
          [x for x in SBLOCCHI if x[0] == presto])
    # controprove della domanda sotto il lucchetto
    o_b = riga(buono)
    prova("controprova: la domanda dice si' sulla riga buona di prima", True,
          SRV._turno_rilasciabile({**dict(o_b), "stato": "locked"}))
    prova("...e no se nel frattempo si e' aperta una disputa", False,
          SRV._turno_rilasciabile({**dict(o_b), "stato": "dispute", "disputata": 1}))
    prova("...e no senza l'avviso", False,
          SRV._turno_rilasciabile({**dict(o_b), "stato": "locked",
                                   "turno_avviso_rilascio_il": 0}))
    prova("...e no su una disputa chiusa che ha rimesso l'ordine in «locked»", False,
          SRV._turno_rilasciabile({**dict(o_b), "stato": "locked", "disputata": 1}))
    prova("...e no con un pagamento gia' segnato", False,
          SRV._turno_rilasciabile({**dict(o_b), "stato": "locked",
                                   "payout_stato": "uscito"}))


def tavoli(vero, riga, liberi, ts, g, adesso, cena):
    """17. I TAVOLI DI UN LOCALE (18 dic 2026, scelta di Andrea: caparra in
    sats a persona): le fasce della settimana coi coperti, si prenota la
    fascia e si paga la caparra; niente eventi di calendario su Nostr."""
    print("\n— 17. i tavoli di un locale, con la caparra")
    oggi = SRV._bnb_oggi(adesso)
    # il primo venerdi' fra almeno due giorni (lontano dal preavviso)
    n = next(i for i in range(2, 9) if (oggi + timedelta(days=i)).weekday() == 4)
    ven = ts(g(n), "20:00")
    chi(222)
    loc = {**cena, "titolo": "Trattoria al Lago", "prezzo_sats": 5000,
           "turni": {"modo": "locale", "orari": "Mar-Dom 19-23", "annullo": 12,
                     "righe": [{"g": 4, "h": "20:00", "posti": 10},
                               {"g": 4, "h": "20:00", "posti": 3},
                               {"g": 5, "h": "21:30", "posti": 0},
                               {"g": 9, "h": "20:00", "posti": 5}]}}
    lid = pubblica(loc)["id"]
    t = json.loads(vero.execute("SELECT turni FROM annunci WHERE id=?",
                                (lid,)).fetchone()[0])
    prova("il locale tiene gli orari e le fasce pulite (doppione, zero coperti, "
          "giorno 9 fuori), tavolo da 120 minuti", (
              "locale", "Mar-Dom 19-23",
              [{"g": 4, "h": "20:00", "durata": 120, "tipo": "tavolo", "posti": 10}], 12),
          (t["modo"], t["orari"], t["righe"], t["annullo"]))
    tt = SRV.turni_annuncio(lid)["turni"]
    prova("la scheda srotola i venerdi' alle 20, 10 coperti liberi", (True, True, 10),
          (len(tt) >= 7, all(SRV._bnb_oggi(x["il"]).weekday() == 4 for x in tt),
           liberi(lid, ven)))
    prova("...ed e' un annuncio coi posti (niente offerta ne' carrello)", True,
          SRV.e_turni_vivi(SRV.db().execute("SELECT * FROM annunci WHERE id=?",
                                            (lid,)).fetchone()))
    chi(333)
    alza("senza fascia no", lambda: compra({"annuncio_id": lid, "quantita": 2}),
         dentro="Scegli il giorno")
    alza("piu' persone dei coperti no", lambda: compra({"annuncio_id": lid,
         "quantita": 11, "turno_il": ven}), codici=(409,))
    r = compra({"annuncio_id": lid, "quantita": 4, "turno_il": ven})
    o = riga(r.get("ordine_id", r.get("id")))
    prova("4 persone: la caparra e' 4 x 5.000, il tavolo tiene due ore, regola di 12 ore",
          (4, 20000, ven, ven + 7200, 12),
          (o["quantita"], o["prezzo_sats"], o["turno_il"], o["turno_fine_il"], o["turno_annullo"]))
    prova("...e i coperti liberi scendono a 6", 6, liberi(lid, ven))
    # controprova: lo stesso locale senza fasce non si prenota
    chi(222)
    nudo = pubblica({**loc, "titolo": "Bar senza tavoli",
                     "turni": {"modo": "locale", "orari": "Tutti i giorni"}})["id"]
    chi(333)
    alza("controprova: un locale senza fasce non ha turni da prenotare",
         lambda: compra({"annuncio_id": nudo, "quantita": 1, "turno_il": ven}),
         dentro="non ha date")
    # Nostr: i tavoli non sono eventi da calendario
    vero.execute("UPDATE annunci SET nostr_event_id='ev-loc', turni_nostr='' WHERE id=?",
                 (lid,))
    vero.commit()
    EVENTI.clear()
    esegui(SRV._turni_nostr_in_pari(int(time.time())))
    mio = f"barattolo-turno-{lid}-"
    prova("su Nostr nessun evento per i tavoli del locale", 0,
          sum(1 for e in EVENTI if any(x[0] == "d" and x[1].startswith(mio) for x in e["tags"])))
    t["modo"], t["righe"][0]["tipo"] = "settimana", "altro"
    vero.execute("UPDATE annunci SET turni=?, turni_nostr='' WHERE id=?", (json.dumps(t), lid))
    vero.commit()
    EVENTI.clear()
    esegui(SRV._turni_nostr_in_pari(int(time.time())))
    prova("controprova: le stesse righe come lezioni escono su Nostr", True,
          any(any(x[0] == "d" and x[1].startswith(mio) for x in e["tags"]) for e in EVENTI))


def tavoli_due_ore(vero, liberi, ts, g, adesso, cena):
    """18. IL TAVOLO RESTA OCCUPATO DUE ORE (revisione della promozione del
    18 dic): 20 coperti con fasce 20:00, 20:30 e 21:00 non diventano 60
    caparre; il tavolo delle 22:00 resta libero. Piu' «Chiudi» di chi
    organizza su una data senza prenotazioni, la riga della caparra
    negli Ordini e il «solo on-chain» che non vale per i posti."""
    print("\n— 18. il tavolo tiene due ore, «Chiudi», caparra negli Ordini")
    oggi = SRV._bnb_oggi(adesso)
    n = next(i for i in range(2, 9) if (oggi + timedelta(days=i)).weekday() == 5)
    a20, a2030, a21, a22 = (ts(g(n), h) for h in ("20:00", "20:30", "21:00", "22:00"))
    prova("pura: con la finestra contano le persone a meno di 2 ore, senza solo l'inizio",
          (9, 4, 0), (SRV._turni_presi_vicini({a20: 4, a21: 5, a22 + 3600: 7}, a2030, 7200),
                      SRV._turni_presi_vicini({a20: 4, a21: 5}, a20, 0),
                      SRV._turni_presi_vicini({a20: 4}, a22, 7200)))
    chi(222)
    loc = {**cena, "titolo": "Pizzeria del Sabato", "prezzo_sats": 2000,
           "turni": {"modo": "locale", "orari": "Sab 19-24", "annullo": 12,
                     "righe": [{"g": 5, "h": h, "posti": 20}
                               for h in ("20:00", "20:30", "21:00", "22:00")]}}
    lid = pubblica(loc)["id"]
    chi(444)
    compra({"annuncio_id": lid, "quantita": 20, "turno_il": a20})
    prova("20 persone alle 20:00: pieno alle 20:00, 20:30 e 21:00, libero alle 22:00",
          (0, 0, 0, 20), tuple(liberi(lid, x) for x in (a20, a2030, a21, a22)))
    chi(555)
    alza("alle 21:00 non si vende un'altra caparra", lambda: compra(
         {"annuncio_id": lid, "quantita": 1, "turno_il": a21}), codici=(409,))
    r = compra({"annuncio_id": lid, "quantita": 2, "turno_il": a22})
    prova("alle 22:00 si prenota", True, bool(r.get("ordine_id", r.get("id"))))
    gia = SRV.TURNI_TAVOLO_DURATA
    try:
        SRV.TURNI_TAVOLO_DURATA = 0
        prova("controprova: senza la finestra le 21:00 tornano libere", 20,
              liberi(lid, a21))
    finally:
        SRV.TURNI_TAVOLO_DURATA = gia
    # gli Ordini dicono che e' un tavolo (la caparra si scala dal conto)
    chi(444)
    mio = [o for o in SRV.miei_ordini(0, "", "") if o["annuncio_id"] == lid]
    altri = [o for o in SRV.miei_ordini(0, "", "") if o.get("turno_il") and o["annuncio_id"] != lid]
    prova("negli Ordini il posto al tavolo porta turno_tavolo, la cena no, "
          "e il calendario dell'annuncio non esce", (True, 1, False, False),
          (bool(mio), mio[0]["turno_tavolo"] if mio else None,
           any(o["turno_tavolo"] for o in altri), any("turni" in o for o in mio)))
    # «Chiudi» di chi organizza: una data senza prenotazioni esce dal calendario
    chi(222)
    altra = next(x["il"] for x in SRV.turni_annuncio(lid)["turni"] if x["il"] > a22)
    corpo({"il": altra})
    r = esegui(SRV.turni_annulla_data(lid, None))
    prova("«Chiudi» una data vuota: nessun rimborso e la data sparisce", (0, False),
          (r.get("rimborsati"), any(x["il"] == altra for x in SRV.turni_annuncio(lid)["turni"])))
    # il «solo on-chain» sopra soglia non ferma un posto: si paga in Lightning
    chi(222)
    caro = pubblica({**loc, "titolo": "Cena di gala", "prezzo_sats": 900000})["id"]
    chi(555)
    vecchi = (SRV.onchain_ammesso, SRV.onchain_solo, SRV._onchain_porta_chiusa,
              SRV.onchain_sopra_il_tetto)
    try:
        SRV.onchain_ammesso = lambda *a, **k: True
        SRV.onchain_solo = lambda *a, **k: True
        SRV._onchain_porta_chiusa = lambda *a, **k: (None, "")
        SRV.onchain_sopra_il_tetto = lambda *a, **k: False
        r = compra({"annuncio_id": caro, "quantita": 1, "turno_il": a22})
        prova("sopra la soglia dell'on-chain un tavolo si paga lo stesso in Lightning",
              True, bool(r.get("ordine_id", r.get("id"))))
        chi(222)
        nudo = pubblica({k: v for k, v in loc.items() if k != "turni"}
                        | {"titolo": "Consulenza sul menu", "prezzo_sats": 900000})["id"]
        chi(555)
        alza("controprova: un servizio senza posti sopra soglia resta solo on-chain",
             lambda: compra({"annuncio_id": nudo, "quantita": 1}),
             codici=(409,), dentro="solo on-chain")
    finally:
        (SRV.onchain_ammesso, SRV.onchain_solo, SRV._onchain_porta_chiusa,
         SRV.onchain_sopra_il_tetto) = vecchi


if __name__ == "__main__":
    sys.exit(main())
