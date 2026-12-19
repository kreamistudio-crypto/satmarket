"""LE PRENOTAZIONI DEL B&B — il giro vero (cantiere prenotazioni-bnb,
13 dic 2026).

Qui gira il SERVER VERO (`pubblica`, `modifica_annuncio`, le rotte
/api/bnb/..., `compra`, `fai_offerta`, `proponi_appuntamento`,
`miei_ordini`, `giro_prenotazioni_bnb`) su un database usa-e-getta, e si
cammina dall'annuncio della casa fino all'annullo col rimborso:

  1. una casa nasce anche coi servizi SPENTI (la sua leva e' un'altra),
     e un servizio qualunque coi servizi spenti resta senza modalita';
  2. la casa non si compra senza prenotazione, non si tratta, non va
     nel carrello; chi affitta non prenota la propria;
  3. le date: minimo di notti, ospiti massimi, notti prese (409), il
     giorno di partenza libero per l'arrivo di un altro, i giorni chiusi;
  4. una richiesta aperta per casa, solo l'host accetta o rifiuta, il
     rifiuto libera le notti;
  5. la cassa: prezzo alzato dopo la richiesta = 409; con la
     prenotazione l'ordine porta le NOTTI come quantita' (qualunque cosa
     dica il client) e l'appuntamento confermato alla partenza;
  6. pagata: le notti restano prese, l'appuntamento non si sposta, il
     soggiorno si legge negli Ordini;
  7. l'annullo: a 7+ giorni rimborso intero (ordine in 'refund', timbro
     dell'ospite), sotto i 7 giorni no;
  8. il giro: un avviso per scadenza, una volta; le notti pagate vanno
     su Nostr senza chi ha prenotato, e la cancellazione al rimborso;
  9. la leva spenta ferma richieste e cassa.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server; notifiche, invoice, rimborso, firma e relay sono
stub. Zero rete, zero chiavi, zero sats veri, nessun evento pubblicato.

USO:  python collaudo_prenotazioni_bnb.py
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
AVVISI = []        # (tg_id, testo) di ogni notifica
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
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-bnb-"),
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
    cfg.SERVIZI_ATTIVI = False       # la casa NON aspetta i servizi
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
        return {"payment_hash": f"hash{len(memo)}{sats}",
                "payment_request": f"lnbc{sats}collaudo"}

    async def cambio_finto():
        return 100_000.0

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
    server.crea_invoice_escrow = invoice_finta
    async def mai_pagata(*a, **k):
        return False

    server.invoice_pagata = mai_pagata
    server.cambio_btc_eur = cambio_finto
    server.polso_ordini_admin = zitta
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


def esegui(coro_o_val):
    return asyncio.run(coro_o_val) if asyncio.iscoroutine(coro_o_val) else coro_o_val


def pubblica(c):
    corpo(c)
    return esegui(SRV.pubblica(None))


def modifica(aid, c):
    corpo(c)
    return esegui(SRV.modifica_annuncio(aid, None))


def compra(c):
    corpo(c)
    return esegui(SRV.compra(None))


def annulla(pid, pct=100):
    """L'annullo di chi prenota, col percento che la pagina gli ha
    mostrato (revisione 15 dic 2026: il server lo confronta)."""
    corpo({"rimborso_pct": pct} if pct is not None else {})
    return esegui(SRV.bnb_annulla(pid, None))


def richiedi(aid, c):
    corpo(c)
    return esegui(SRV.bnb_richiedi(aid, None))


def main():
    print("=" * 58)
    print("  LE PRENOTAZIONI DEL B&B — il giro vero")
    print("=" * 58)
    db = avvio()
    # il giro intero a prenotazioni aperte a tutti; la leva dei moderatori
    # ha la sua scena in fondo (12)
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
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

    casa = {"titolo": "Casa sul lago", "descrizione": "due camere, vista lago",
            "prezzo_sats": 50000, "categoria": SRV.BNB_CATEGORIA,
            "sottocategoria": "", "zona": "Dro (TN)",
            "consegna": "servizio", "servizio_dove": "presenza",
            "bnb_notti_min": 2, "bnb_ospiti_max": 4,
            "foto": ["foto-di-cartone"]}

    # --- 1. la casa nasce coi servizi spenti --------------------------
    chi(222)
    aid = pubblica(casa)["id"]
    a = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    prova("la casa nasce servizio anche coi servizi spenti", "servizio", a["consegna"])
    prova("...con le sue due regole", (2, 4), (a["bnb_notti_min"], a["bnb_ospiti_max"]))
    prova("...e la quantita' al sentinel dei servizi", SRV.MAX_QUANTITA_ANNUNCIO, a["quantita"])
    altro = pubblica({**casa, "titolo": "Lezione di sci", "bnb_notti_min": 0,
                      "categoria": "Lezioni e corsi", "sottocategoria": "",
                      "condizione": "nuovo"})["id"]
    prova("un servizio qualunque coi servizi spenti resta senza modalita'", "",
          vero.execute("SELECT consegna FROM annunci WHERE id=?", (altro,)).fetchone()[0])
    fuori = pubblica({**casa, "titolo": "Notti fuori sezione", "categoria": "Lezioni e corsi",
                      "sottocategoria": "", "condizione": "nuovo"})["id"]
    prova("le notti fuori dalla sezione non fanno una casa", 0,
          vero.execute("SELECT bnb_notti_min FROM annunci WHERE id=?", (fuori,)).fetchone()[0])
    modifica(aid, {**casa, "titolo": "Casa sul lago di Cavedine"})
    a = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    prova("modifica col form intero: resta una casa", (2, "servizio"),
          (a["bnb_notti_min"], a["consegna"]))

    # --- 2. le porte chiuse --------------------------------------------
    chi(111)
    alza("compra senza prenotazione: 400, si prenota dal calendario",
         lambda: compra({"annuncio_id": aid, "quantita": 2}), dentro="calendario")
    alza("un'offerta su una casa: 400",
         lambda: (corpo({"importo": 1000, "quantita": 1}), esegui(SRV.fai_offerta(aid, None))),
         dentro="non si tratta")
    alza("la casa nel carrello: 400",
         lambda: compra({"righe": [{"annuncio_id": aid, "quantita": 2},
                                   {"annuncio_id": fuori, "quantita": 1}]}),
         codici=(400,), dentro="casa")
    chi(222)
    alza("chi affitta non prenota la propria casa",
         lambda: richiedi(aid, {"arrivo": g(20), "partenza": g(23), "ospiti": 2}),
         dentro="tua stessa casa")

    # --- 3. le date ------------------------------------------------------
    chi(111)
    alza("una notte sola sotto il minimo di 2: 400",
         lambda: richiedi(aid, {"arrivo": g(20), "partenza": g(21), "ospiti": 2}),
         dentro="almeno 2")
    alza("cinque ospiti dove ne stanno quattro: 400",
         lambda: richiedi(aid, {"arrivo": g(20), "partenza": g(23), "ospiti": 5}),
         dentro="al massimo 4")
    alza("la partenza prima dell'arrivo: 400",
         lambda: richiedi(aid, {"arrivo": g(23), "partenza": g(20), "ospiti": 2}))
    alza("una data scritta storta: 400",
         lambda: richiedi(aid, {"arrivo": "20-12-2026", "partenza": g(23), "ospiti": 2}))
    alza("oltre un anno avanti: 400",
         lambda: richiedi(aid, {"arrivo": g(400), "partenza": g(403), "ospiti": 2}))
    r1 = richiedi(aid, {"arrivo": g(20), "partenza": g(23), "ospiti": 2,
                        "nota": "arriviamo in treno"})
    p1 = r1["prenotazione"]
    prova("la richiesta valida nasce 'richiesta' con 3 notti", ("richiesta", 3),
          (p1["stato"], p1["notti"]))
    prova("...chi affitta e' avvisato", True,
          any(t == 222 and "Nuova richiesta" in x for t, x in AVVISI))
    prova("...la risposta entro 24 ore al piu'", True,
          p1["risposta_entro"] <= adesso + 24 * 3600 + 5)
    alza("una seconda richiesta per la stessa casa: 409",
         lambda: richiedi(aid, {"arrivo": g(40), "partenza": g(42), "ospiti": 2}),
         codici=(409,), dentro="già una richiesta")
    chi(333)
    alza("notti che si accavallano: 409",
         lambda: richiedi(aid, {"arrivo": g(22), "partenza": g(25), "ospiti": 2}),
         codici=(409,), dentro="non sono libere")
    p2 = richiedi(aid, {"arrivo": g(23), "partenza": g(25), "ospiti": 3})["prenotazione"]
    prova("il giorno di partenza di uno e' l'arrivo di un altro", "richiesta", p2["stato"])
    chi(222)
    corpo({"giorni": [g(30), g(31), "storto", g(30)]})
    ch = esegui(SRV.bnb_chiudi_giorni(aid, None))
    prova("i giorni chiusi: tenuti, senza doppioni e senza storti", [g(30), g(31)],
          ch.get("chiusi"))
    chi(333)
    corpo({"giorni": [g(50)]})
    alza("i giorni chiusi li tocca solo chi affitta",
         lambda: esegui(SRV.bnb_chiudi_giorni(aid, None)), codici=(403, 404, 400))
    chi(444)
    alza("una richiesta sui giorni chiusi: 409",
         lambda: richiedi(aid, {"arrivo": g(29), "partenza": g(31), "ospiti": 1}),
         codici=(409,))
    cal = SRV.bnb_calendario(aid)
    prova("il calendario pubblico: le notti prese", sorted([g(20), g(21), g(22), g(23), g(24)]),
          sorted(cal["occupate"]))
    prova("...senza nomi ne' note", True,
          "111" not in json.dumps(cal) and "treno" not in json.dumps(cal))
    # le case libere in quelle date (la pagina del B&B, «Libere questo weekend»)
    lib = lambda a, p, o="2": SRV.bnb_libere(g(a), g(p), o)
    prova("libere: una casa senza prenotazioni in quelle date c'e'", (True, True, 2),
          (lib(40, 42)["attivo"], aid in lib(40, 42)["liberi"], lib(40, 42)["notti"]))
    prova("...ma non se una notte e' gia' tenuta", False, aid in lib(21, 23)["liberi"])
    prova("...ne' se tocca l'ultima notte tenuta", False, aid in lib(24, 26)["liberi"])
    prova("...e il giorno della partenza altrui e' libero", True, aid in lib(25, 27)["liberi"])
    prova("...ne' sui giorni chiusi a mano", False, aid in lib(29, 31)["liberi"])
    prova("...ne' sotto il minimo di notti", False, aid in lib(40, 41)["liberi"])
    prova("...ne' oltre gli ospiti che accoglie", False, aid in lib(40, 42, "5")["liberi"])
    prova("...e solo le case: niente servizi qualunque", False,
          any(x in lib(40, 42)["liberi"] for x in (altro, fuori)))
    prova("...solo gli id e le date, niente nomi", True,
          set(lib(40, 42)) == {"attivo", "liberi", "notti", "date", "subito", "vicine"}
          and "U222" not in json.dumps(lib(40, 42)))
    alza("libere con le date al contrario: 400", lambda: lib(42, 40), dentro="dopo l'arrivo")
    alza("libere con una data storta: 400",
         lambda: SRV.bnb_libere("domani", g(3), "2"), dentro="Scegli")
    alza("libere con zero persone: 400", lambda: lib(40, 42, "0"), dentro="persone")

    # --- 4. risposte di chi affitta -----------------------------------
    chi(111)
    alza("solo chi affitta accetta: all'ospite 404",
         lambda: esegui(SRV.bnb_accetta(p1["id"])), codici=(404,))
    chi(222)
    acc = esegui(SRV.bnb_accetta(p1["id"]))
    prova("accettata, col tempo per pagare", ("accettata", True),
          (acc["prenotazione"]["stato"], acc["prenotazione"]["paga_entro"] > adesso))
    prova("...e l'ospite e' avvisato", True,
          any(t == 111 and "accettata" in x for t, x in AVVISI))
    esegui(SRV.bnb_rifiuta(p2["id"]))
    cal = SRV.bnb_calendario(aid)
    prova("il rifiuto libera le notti", False, g(23) in cal["occupate"])
    chi(222)
    mie = SRV.bnb_mie()
    prova("chi affitta vede le ricevute col nome dell'ospite e la nota",
          ("U111", "arriviamo in treno"),
          next(((p["chi"], p["nota"]) for p in mie["ricevute"] if p["id"] == p1["id"]), None))

    # --- 5. la cassa -----------------------------------------------------
    chi(333)
    alza("la prenotazione di un altro non si paga",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p1["id"]}))
    chi(222)
    modifica(aid, {**casa, "titolo": "Casa sul lago di Cavedine", "prezzo_sats": 60000})
    chi(111)
    alza("prezzo alzato dopo la richiesta: 409",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p1["id"]}),
         codici=(409,), dentro="prezzo a notte")
    chi(222)
    modifica(aid, {**casa, "titolo": "Casa sul lago di Cavedine", "prezzo_sats": 50000})
    chi(111)
    alza("on-chain su una casa: 400",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p1["id"], "metodo": "onchain"}))
    alza("una strada che la casa non ha: 400",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p1["id"],
                         "consegna": "spedizione"}))
    ordine = compra({"annuncio_id": aid, "prenotazione_id": p1["id"], "quantita": 1})
    oid = ordine["ordine_id"]
    o = vero.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    prova("l'ordine porta le NOTTI, non la quantita' del client", 3, o["quantita"])
    prova("...il totale e' tre notti", 150000, o["prezzo_sats"])
    prova("...la strada e' il servizio", "servizio",
          o["consegna_scelta"])
    prova("...l'appuntamento confermato alla partenza delle 10",
          (SRV._bnb_ts(g(23), "10:00"), True),
          (o["appuntamento_il"], bool(o["appuntamento_confermato_il"])))
    prova("...e la prenotazione porta l'ordine", oid,
          vero.execute("SELECT ordine_id FROM bnb_prenotazioni WHERE id=?",
                       (p1["id"],)).fetchone()[0])

    # --- 6. pagata -------------------------------------------------------
    vero.execute("UPDATE ordini SET stato='locked' WHERE id=?", (oid,))
    vero.commit()
    prova("pagata: lo stato vero", "pagata",
          next(p["stato"] for p in SRV.bnb_mie()["mie"] if p["id"] == p1["id"]))
    chi(555)
    alza("pagata: le notti restano prese per gli altri",
         lambda: richiedi(aid, {"arrivo": g(21), "partenza": g(23), "ospiti": 1}),
         codici=(409,))
    chi(222)
    corpo({"quando": adesso + 5 * 86400})
    alza("le date del soggiorno non si spostano dall'appuntamento",
         lambda: esegui(SRV.proponi_appuntamento(oid, None)), dentro="soggiorno")
    chi(111)
    righe = SRV.miei_ordini(0)
    riga_o = next((r for r in righe if r["id"] == oid), {})
    prova("negli Ordini l'ordine porta il soggiorno", (g(20), g(23), True),
          ((riga_o.get("prenotazione") or {}).get("arrivo"),
           (riga_o.get("prenotazione") or {}).get("partenza"),
           (riga_o.get("prenotazione") or {}).get("rimborsabile")))
    prova("l'avviso dell'incasso parla di soggiorno", True,
          "Prenotazione pagata" in SRV.bnb_hai_venduto(oid))
    prova("...e la ricevuta di chi ha prenotato pure", True,
          "soggiorno" in SRV.bnb_coda_ricevuta(oid))

    # --- 8. il giro: Nostr senza persone --------------------------------
    vero.execute("UPDATE annunci SET nostr_event_id='evcasa' WHERE id=?", (aid,))
    vero.commit()
    EVENTI.clear()
    esegui(SRV.giro_prenotazioni_bnb())
    ev = [e for e in EVENTI if e["kind"] == 31922]
    prova("le notti pagate vanno su Nostr (kind 31922, un evento)", 1, len(ev))
    if ev:
        testo = json.dumps(ev[0])
        prova("...con le date giuste", (g(20), g(23)),
              (next(t[1] for t in ev[0]["tags"] if t[0] == "start"),
               next(t[1] for t in ev[0]["tags"] if t[0] == "end")))
        prova("...legate alla casa", f"30402:{'a' * 64}:barattolo-{aid}",
              next(t[1] for t in ev[0]["tags"] if t[0] == "a"))
        prova("...e SENZA chi ha prenotato, la nota o gli ospiti", True,
              "111" not in testo and "treno" not in testo and "U111" not in testo
              and "ospiti" not in testo)
    EVENTI.clear()
    esegui(SRV.giro_prenotazioni_bnb())
    prova("al giro dopo non si ripubblica", 0, len(EVENTI))
    a_dict = dict(vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone())
    ev_casa = SRV.evento_annuncio(a_dict, "active")
    prezzo = next(t for t in ev_casa["tags"] if t[0] == "price")
    prova("la casa su Nostr: prezzo a notte (frequenza «day»)", "day", prezzo[-1])
    prova("...con l'hashtag bnb e le regole del calendario", (True, "2", "4"),
          (["t", "bnb"] in ev_casa["tags"],
           next(t[1] for t in ev_casa["tags"] if t[0] == "min_nights"),
           next(t[1] for t in ev_casa["tags"] if t[0] == "max_guests")))
    prova("...e il content senza il sentinel della quantita'", False,
          f"disponibili: {SRV.MAX_QUANTITA_ANNUNCIO}" in ev_casa["content"])

    # --- 7. l'annullo ------------------------------------------------------
    AVVISI.clear()
    chi(111)
    # la Mini App di ieri non manda il percento: sul rimborso intero passa
    # (revisione 15 dic 2026), sul parziale si ferma (sezione 19)
    r = annulla(p1["id"], None)
    o = vero.execute("SELECT stato, annullato_compratore_il, annullato_venditore_il "
                     "FROM ordini WHERE id=?", (oid,)).fetchone()
    prova("annullo a 20 giorni, dalla pagina di ieri: l'ordine va a rimborso, timbro dell'ospite",
          ("refund", True, 0), (o["stato"], bool(o["annullato_compratore_il"]),
                                o["annullato_venditore_il"] or 0))
    prova("...il rimborso parte", [oid], RIMBORSI)
    prova("...chi affitta e' avvisato", True,
          any(t == 222 and "ha annullato" in x for t, x in AVVISI))
    prova("...e le notti tornano libere", False, g(20) in SRV.bnb_calendario(aid)["occupate"])
    vero.execute("UPDATE ordini SET stato='refunded' WHERE id=?", (oid,))
    vero.commit()
    EVENTI.clear()
    esegui(SRV.giro_prenotazioni_bnb())
    prova("il giro ritira le notti da Nostr (kind 5)", [5], [e["kind"] for e in EVENTI])

    # sotto i 7 giorni niente rimborso
    chi(555)
    p5 = richiedi(aid, {"arrivo": g(3), "partenza": g(5), "ospiti": 1})["prenotazione"]
    chi(222)
    esegui(SRV.bnb_accetta(p5["id"]))
    chi(555)
    o5 = compra({"annuncio_id": aid, "prenotazione_id": p5["id"]})["ordine_id"]
    vero.execute("UPDATE ordini SET stato='locked' WHERE id=?", (o5,))
    vero.commit()
    alza("annullo a 3 giorni dall'arrivo: 400, niente rimborso",
         lambda: annulla(p5["id"]), dentro="meno di 7")
    prova("...e l'ordine resta pagato", "locked",
          vero.execute("SELECT stato FROM ordini WHERE id=?", (o5,)).fetchone()[0])

    # --- 8b. il giro: la richiesta scaduta, avvisata una volta -----------
    chi(444)
    p4 = richiedi(aid, {"arrivo": g(60), "partenza": g(62), "ospiti": 1})["prenotazione"]
    vero.execute("UPDATE bnb_prenotazioni SET risposta_entro=? WHERE id=?",
                 (adesso - 60, p4["id"]))
    vero.commit()
    AVVISI.clear()
    esegui(SRV.giro_prenotazioni_bnb())
    esegui(SRV.giro_prenotazioni_bnb())
    prova("la richiesta senza risposta: l'ospite avvisato UNA volta", 1,
          sum(1 for t, x in AVVISI if t == 444 and "nessuna risposta" in x))
    prova("...e le sue notti tornano libere", False,
          g(60) in SRV.bnb_calendario(aid)["occupate"])

    # --- 6b. (audit) dopo un «no» la stessa casa aspetta 24 ore ---------
    chi(333)
    alza("rifiutato poco fa: la stessa casa non si richiede subito",
         lambda: richiedi(aid, {"arrivo": g(80), "partenza": g(82), "ospiti": 1}),
         codici=(409,), dentro="appena chiesto")

    # --- 7b. annullo PRIMA di pagare, con la fattura gia' coniata --------
    chi(666)
    p6 = richiedi(aid, {"arrivo": g(80), "partenza": g(82), "ospiti": 1})["prenotazione"]
    chi(222)
    esegui(SRV.bnb_accetta(p6["id"]))
    chi(666)
    o6 = compra({"annuncio_id": aid, "prenotazione_id": p6["id"]})["ordine_id"]
    annulla(p6["id"])
    prova("annullo prima di pagare: la fattura muore con la liturgia di sempre",
          True, (vero.execute("SELECT stato FROM ordini WHERE id=?", (o6,)).fetchone()
                 or {"stato": "annullato"})["stato"] in ("annullato",))
    prova("...la prenotazione e' annullata e le notti libere", ("annullata", False),
          (vero.execute("SELECT stato FROM bnb_prenotazioni WHERE id=?",
                        (p6["id"],)).fetchone()[0],
           g(80) in SRV.bnb_calendario(aid)["occupate"]))
    alza("...e una prenotazione annullata non si paga piu'",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p6["id"]}))
    # (audit 2) LA FATTURA ANNULLATA PAGATA TARDI: su un annuncio a mille
    # pezzi lo stock la farebbe tornare una vendita — un soggiorno senza
    # date, o notti gia' date a un altro. Su una casa si rimborsa, salvo
    # che sia ancora LA fattura di una prenotazione accettata e libera.
    c4 = SRV.db()
    perche = lambda oid_: SRV._perche_niente_vendita(
        c4, c4.execute("SELECT * FROM ordini WHERE id=?", (oid_,)).fetchone())
    prova("pagata tardi dopo l'annullo: niente vendita, si rimborsa", "esaurito",
          perche(o6))
    chi(777)
    p6b = richiedi(aid, {"arrivo": g(84), "partenza": g(86), "ospiti": 1})["prenotazione"]
    chi(222)
    esegui(SRV.bnb_accetta(p6b["id"]))
    chi(777)
    o6b = compra({"annuncio_id": aid, "prenotazione_id": p6b["id"]})["ordine_id"]
    c4.execute("UPDATE ordini SET stato='annullato' WHERE id=?", (o6b,))
    c4.commit()
    prova("...ma la fattura di una prenotazione ancora accettata e libera e' una vendita", "",
          perche(o6b))
    vecchi_chiusi = c4.execute("SELECT bnb_chiusi FROM annunci WHERE id=?", (aid,)).fetchone()[0]
    c4.execute("UPDATE annunci SET bnb_chiusi=? WHERE id=?", (g(85), aid))
    c4.commit()
    prova("...e non lo e' piu' se nel frattempo una sua notte non e' libera", "esaurito",
          perche(o6b))
    c4.execute("UPDATE annunci SET bnb_chiusi=? WHERE id=?", (vecchi_chiusi, aid))
    c4.execute("UPDATE bnb_prenotazioni SET stato='annullata' WHERE id=?", (p6b["id"],))
    c4.commit()
    c4.close()

    # --- 10. le cure dell'audit ------------------------------------------
    # (una casa nuova: quella di prima ha un soggiorno pagato, e con un
    # affare in corso un annuncio non si modifica — la regola di sempre)
    chi(222)
    aid = pubblica({**casa, "titolo": "Baita in quota"})["id"]
    modifica(aid, {k: v for k, v in casa.items()
                   if k not in ("bnb_notti_min", "bnb_ospiti_max")})
    a = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    prova("modifica senza i campi del B&B: la casa resta una casa", (2, 4),
          (a["bnb_notti_min"], a["bnb_ospiti_max"]))
    chi(777)
    p7 = richiedi(aid, {"arrivo": g(90), "partenza": g(92), "ospiti": 1})["prenotazione"]
    chi(222)
    modifica(aid, {**casa, "prezzo_sats": 70000})
    alza("accettare dopo aver alzato il prezzo: 409",
         lambda: esegui(SRV.bnb_accetta(p7["id"])), codici=(409,), dentro="prezzo")
    modifica(aid, {**casa, "prezzo_sats": 50000})
    esegui(SRV.bnb_accetta(p7["id"]))
    # due «Paga» insieme: il secondo trova un ordine che non aveva letto
    vero.execute("UPDATE bnb_prenotazioni SET ordine_id=987654 WHERE id=?", (p7["id"],))
    vero.commit()
    c2 = SRV.db()
    alza("due pagamenti insieme: il secondo si ferma",
         lambda: SRV.bnb_lega_ordine(c2, {**SRV._bnb_righe(c2, "p.id=?", (p7["id"],))[0],
                                          "ordine_id": 0}, 1), codici=(409,),
         dentro="già un pagamento")
    c2.close()
    vero.execute("UPDATE bnb_prenotazioni SET ordine_id=0 WHERE id=?", (p7["id"],))
    vero.commit()
    chi(777)
    o7 = compra({"annuncio_id": aid, "prenotazione_id": p7["id"]})["ordine_id"]
    vero.execute("UPDATE ordini SET stato='dispute' WHERE id=?", (o7,))
    vero.execute("UPDATE bnb_prenotazioni SET arrivo=?, partenza=? WHERE id=?",
                 (g(-3), g(-1), p7["id"]))
    vero.commit()
    v7 = next(p for p in SRV.bnb_mie()["mie"] if p["id"] == p7["id"])
    prova("in disputa: niente tasto del rimborso", False, v7["rimborsabile"])
    AVVISI.clear()
    esegui(SRV.giro_prenotazioni_bnb())
    prova("...e il giro non chiede il «Tutto ok» a un soggiorno in disputa", 0,
          sum(1 for t, x in AVVISI if t == 777 and "Com'è andato" in x))
    alza("un id fuori misura: 404, non 500",
         lambda: SRV.bnb_calendario(2 ** 70), codici=(404,))
    chi(777)
    alza("...anche sulle prenotazioni", lambda: annulla(2 ** 70),
         codici=(404,))

    # --- 11. l'avviso a chi ha gia' un annuncio nel B&B --------------------
    chi(444)
    vecchio = pubblica({**casa, "titolo": "Stanza a Bologna", "bnb_notti_min": 0})["id"]
    c3 = SRV.db()
    dest = SRV.destinatari_avviso_bnb(c3)
    c3.close()
    prova("l'avviso va a chi ha una stanza nel B&B senza calendario", [(vecchio, "Stanza a Bologna")],
          dest.get(444))
    prova("...e non a chi le notti le ha gia' accese", False, 222 in dest)
    t = SRV.testo_avviso_bnb(["Stanza <a> Bologna"])
    prova("...col testo di Andrea, e il titolo passa da html.escape", (True, True, True),
          ("Si prenota a notti" in t, "&lt;a&gt;" in t, "24 ore per accettare" in t))
    prova("...in collaudo non parte mai", True,
          asyncio.run(SRV.avviso_bnb_prenotazioni()) is None)

    # --- 3b. il giudice delle date, puro ---------------------------------
    alle = lambda ora: SRV._bnb_ts(oggi.isoformat(), ora)
    alza("arrivo oggi a un'ora dall'arrivo: troppo tardi",
         lambda: SRV.bnb_controlla_date(oggi.isoformat(), g(2), 1, 1, 2, alle("14:30")),
         dentro="troppo tardi")
    prova("arrivo oggi la mattina presto: si puo'", 2,
          len(SRV.bnb_controlla_date(oggi.isoformat(), g(2), 1, 1, 2, alle("07:00"))))
    prova("le scadenze non vanno oltre l'ora d'arrivo", alle("15:00"),
          SRV._bnb_entro(alle("07:00"), 24, oggi.isoformat()))

    # --- 9. la leva ------------------------------------------------------
    SRV.PRENOTAZIONI_BNB = False
    chi(333)
    alza("leva spenta: niente richieste",
         lambda: richiedi(aid, {"arrivo": g(70), "partenza": g(72), "ospiti": 1}),
         dentro="ferme")
    alza("leva spenta: la casa non si paga",
         lambda: compra({"annuncio_id": aid, "prenotazione_id": p5["id"]}), dentro="ferme")
    prova("leva spenta: nessuna casa libera", (False, []),
          (SRV.bnb_libere(g(40), g(42), "2")["attivo"], SRV.bnb_libere(g(40), g(42), "2")["liberi"]))
    SRV.PRENOTAZIONI_BNB = True

    # --- 12. all'inizio solo i moderatori (Andrea, 13 dic sera) ---------
    chi(222)
    fresca = pubblica({**casa, "titolo": "Casa fresca"})["id"]
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = True
    prova("solo moderatori: il giudice", (False, False, True),
          (SRV.bnb_aperte_per(0), SRV.bnb_aperte_per(333), SRV.bnb_aperte_per(999)))
    chi(333)
    alza("chi non e' moderatore non richiede una casa",
         lambda: richiedi(aid, {"arrivo": g(100), "partenza": g(102), "ospiti": 1}),
         dentro="ferme")
    prova("...il suo calendario dice «ferme», le case libere niente", (False, False, []),
          (SRV.bnb_calendario(aid)["attivo"], SRV.bnb_libere(g(100), g(102), "1")["attivo"],
           SRV.bnb_libere(g(100), g(102), "1")["liberi"]))
    prova("...e le sue prenotazioni pure", False, SRV.bnb_mie()["attivo"])
    sua = pubblica({**casa, "titolo": "Stanza di un utente"})["id"]
    prova("...e se manda i campi della casa pubblica un servizio di sempre", 0,
          vero.execute("SELECT bnb_notti_min FROM annunci WHERE id=?", (sua,)).fetchone()[0])
    chi(222)
    modifica(fresca, {**casa, "titolo": "Casa fresca, ritoccata"})
    prova("...una casa gia' fatta resta una casa se la ritocca", 2,
          vero.execute("SELECT bnb_notti_min FROM annunci WHERE id=?", (fresca,)).fetchone()[0])
    chi(999)
    prova("il moderatore invece vede il calendario aperto", True,
          SRV.bnb_calendario(aid)["attivo"])
    mod = pubblica({**casa, "titolo": "Casa di prova del moderatore"})["id"]
    prova("...e mette una casa a notti", 2,
          vero.execute("SELECT bnb_notti_min FROM annunci WHERE id=?", (mod,)).fetchone()[0])
    prova("...e la richiede", "richiesta",
          richiedi(aid, {"arrivo": g(100), "partenza": g(102), "ospiti": 1})["prenotazione"]["stato"])
    prima = (SRV.MODALITA_COLLAUDO, SRV.PROVA_SOLO_IDS)
    SRV.MODALITA_COLLAUDO, SRV.PROVA_SOLO_IDS = False, set()
    prova("l'avviso del bot aspetta finche' sono dei moderatori", False,
          SRV._avviso_bnb_puo_partire())
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    prova("...e parte quando si aprono a tutti", True, SRV._avviso_bnb_puo_partire())
    SRV.MODALITA_COLLAUDO, SRV.PROVA_SOLO_IDS = prima
    prova("...mai in collaudo", (False, -1),
          (SRV._avviso_bnb_puo_partire(), asyncio.run(SRV.manda_avviso_bnb())))

    # --- 13. la ricerca per date e «⚡ Prenoti subito» (14 dic 2026) ------
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    chi(222)
    lampo = pubblica({**casa, "titolo": "Casa lampo", "bnb_subito": True})["id"]
    lenta = pubblica({**casa, "titolo": "Casa lenta"})["id"]
    riga = lambda i: vero.execute("SELECT bnb_subito FROM annunci WHERE id=?",
                                  (i,)).fetchone()[0]
    prova("Prenoti subito: la casa lo tiene, l'altra no", (1, 0), (riga(lampo), riga(lenta)))
    modifica(lampo, {**casa, "titolo": "Casa lampo, ritoccata"})
    prova("...un ritocco senza il campo non lo spegne", 1, riga(lampo))
    ieri = {k: v for k, v in casa.items() if not k.startswith("bnb_")}
    modifica(lampo, {**ieri, "titolo": "Casa lampo, da un'app di ieri"})
    prova("...nemmeno da un'app di ieri, che non sa niente delle notti", 1, riga(lampo))
    modifica(lampo, {**casa, "titolo": "Casa lampo", "bnb_subito": False})
    prova("...e lo spegne solo chi lo toglie", 0, riga(lampo))
    modifica(lampo, {**casa, "titolo": "Casa lampo", "bnb_subito": True})
    modifica(lenta, {**casa, "titolo": "Casa lenta", "bnb_subito": "si"})
    prova("...un valore storto non lo accende", 0, riga(lenta))
    senza = pubblica({**casa, "titolo": "Lezione lampo", "bnb_notti_min": 0,
                      "bnb_subito": True, "categoria": "Lezioni e corsi",
                      "sottocategoria": "", "condizione": "nuovo"})["id"]
    prova("...e senza notti non c'e'", 0, riga(senza))
    prova("il calendario lo dice a chi viene", (True, False),
          (SRV.bnb_calendario(lampo)["subito"], SRV.bnb_calendario(lenta)["subito"]))
    corpo({"giorni": [g(150)]})
    esegui(SRV.bnb_chiudi_giorni(lenta, None))
    l0 = SRV.bnb_libere(g(150), g(152), "2", "0")
    l1 = SRV.bnb_libere(g(150), g(152), "2", "1")
    prova("date esatte: la casa chiusa il primo giorno non c'e'", (True, False),
          (lampo in l0["liberi"], lenta in l0["liberi"]))
    prova("...con ± 1 giorno c'e', con le date spostate (prima dopo, poi prima)",
          (True, [g(151), g(153)]), (lenta in l1["liberi"], l1["date"].get(str(lenta))))
    prova("...e chi e' libera nelle date esatte non ha date spostate", False,
          str(lampo) in l1["date"])
    prova("subito: solo le libere con Prenoti subito", (True, False),
          (lampo in l0["subito"], lenta in l0["subito"]))
    prova("un ± che non e' 0, 1 o 3 vale «date esatte»", False,
          lenta in SRV.bnb_libere(g(150), g(152), "2", "7")["liberi"])
    prova("...e le date vicine solo quando non c'e' niente", None, l0["vicine"])
    # tutte le case chiuse il 160 e il 161: niente di libero, le vicine sì
    vero.execute("UPDATE annunci SET bnb_chiusi=? WHERE bnb_notti_min>0",
                 (",".join([g(160), g(161)]),))
    vero.commit()
    vu = SRV.bnb_libere(g(160), g(162), "1", "0")
    prova("tutto chiuso: niente libere, e le date vicine con quante case", (
        [], True), (vu["liberi"], bool(vu["vicine"]) and vu["vicine"]["n"] >= 2))
    v = vu["vicine"] or {}
    prova("...le vicine sono libere davvero e non toccano i giorni chiusi", True,
          bool(v) and len(SRV.bnb_libere(v["arrivo"], v["partenza"], "1", "0")["liberi"]) == v["n"]
          and not (v["arrivo"] <= g(161) and v["partenza"] > g(160)))
    vero.execute("UPDATE annunci SET bnb_chiusi='' WHERE bnb_notti_min>0")
    vero.commit()
    # la richiesta su una casa «Prenoti subito» nasce accettata
    AVVISI.clear()
    chi(555)
    pl = richiedi(lampo, {"arrivo": g(170), "partenza": g(172), "ospiti": 2})["prenotazione"]
    prova("Prenoti subito: la prenotazione nasce accettata, col tempo per pagare", (
        "accettata", True), (pl["stato"], bool(pl.get("paga_entro"))))
    prova("...chi affitta e' avvisato della prenotazione immediata", True,
          any(t == 222 and "Prenotazione immediata" in x for t, x in AVVISI))
    prova("...e le notti sono tenute", True, g(170) in SRV.bnb_calendario(lampo)["occupate"])
    ol = compra({"annuncio_id": lampo, "prenotazione_id": pl["id"], "quantita": 1})
    prova("...e si paga subito, dalla cassa di sempre: due notti", 2,
          vero.execute("SELECT quantita FROM ordini WHERE id=?", (ol["ordine_id"],)).fetchone()[0])
    pn = richiedi(lenta, {"arrivo": g(170), "partenza": g(172), "ospiti": 2})["prenotazione"]
    prova("la casa senza Prenoti subito resta una richiesta", "richiesta", pn["stato"])
    chi(555)
    alza("...e la cassa si apre solo per l'accettata",
         lambda: compra({"annuncio_id": lenta, "quantita": 2,
                         "prenotazione_id": pn["id"]}), codici=(400, 409))
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = True
    chi(333)
    sp = pubblica({**casa, "titolo": "Stanza lampo di un utente", "bnb_subito": True})["id"]
    prova("solo moderatori: chi non lo e' non accende Prenoti subito", 0, riga(sp))
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    # (audit 18 dic 2026) un pagamento aperto e lasciato li' non toglie
    # il «no» a chi affitta: l'ordine si annulla insieme al rifiuto
    chi(222)
    esegui(SRV.bnb_rifiuta(pl["id"]))
    prova("audit: chi affitta rifiuta un'accettata col pagamento aperto", (
        "annullato", "rifiutata"),
        (vero.execute("SELECT stato FROM ordini WHERE id=?",
                      (ol["ordine_id"],)).fetchone()[0],
         vero.execute("SELECT stato FROM bnb_prenotazioni WHERE id=?",
                      (pl["id"],)).fetchone()[0]))
    prova("...e le notti tornano libere", False,
          g(170) in SRV.bnb_calendario(lampo)["occupate"])
    # (revisione della promozione, 18 dic 2026) gli euro di $₿aratto gia'
    # per strada: il «no» di chi affitta non annulla l'ordine, e niente
    # «Non hai pagato niente» a chi ha appena mandato gli euro
    chi(557)
    pe = richiedi(lampo, {"arrivo": g(175), "partenza": g(177), "ospiti": 1})["prenotazione"]
    oe = compra({"annuncio_id": lampo, "prenotazione_id": pe["id"], "quantita": 1})
    tab = SRV.db()
    SRV._tabelle_salvadanaio(tab)       # il salvadanaio non nasce da solo qui
    tab.commit()
    tab.close()
    vero.execute("INSERT INTO salvadanaio_impegni(ordine_id, venditore_tg, "
                 "compratore_tg, sats, commissione, euro, metodo, recapito, "
                 "stato, creato) VALUES(?, 333, 557, 1000, 0, 100, 'SEPA', "
                 "'IT00', 'inviato', ?)", (oe["ordine_id"], int(time.time())))
    vero.commit()
    AVVISI.clear()
    chi(222)
    alza("audit: chi affitta non rifiuta mentre gli euro $₿aratto sono per strada",
         lambda: esegui(SRV.bnb_rifiuta(pe["id"])), codici=(409,),
         dentro="pagamento in euro")
    prova("...l'ordine resta da pagare, la prenotazione accettata, nessun avviso",
          ("creato", "accettata", False),
          (vero.execute("SELECT stato FROM ordini WHERE id=?",
                        (oe["ordine_id"],)).fetchone()[0],
           vero.execute("SELECT stato FROM bnb_prenotazioni WHERE id=?",
                        (pe["id"],)).fetchone()[0],
           any(t == 557 for t, _x in AVVISI)))
    vero.execute("UPDATE salvadanaio_impegni SET stato='attesa' WHERE ordine_id=?",
                 (oe["ordine_id"],))
    vero.commit()
    esegui(SRV.bnb_rifiuta(pe["id"]))
    prova("...prima di «Ho inviato» si': ordine annullato, i sats del "
          "salvadanaio liberati", ("annullato", "liberato"),
          (vero.execute("SELECT stato FROM ordini WHERE id=?",
                        (oe["ordine_id"],)).fetchone()[0],
           vero.execute("SELECT stato FROM salvadanaio_impegni WHERE ordine_id=?",
                        (oe["ordine_id"],)).fetchone()[0]))
    # (audit 18 dic 2026) un'accettata lasciata scadere vale come un «no»:
    # niente giostra di notti tenute su una casa «⚡ Prenoti subito»
    chi(556)
    pz = richiedi(lampo, {"arrivo": g(180), "partenza": g(182), "ospiti": 1})["prenotazione"]
    vero.execute("UPDATE bnb_prenotazioni SET paga_entro=? WHERE id=?",
                 (int(time.time()) - 60, pz["id"]))
    vero.commit()
    alza("audit: l'accettata lasciata scadere non si richiede subito",
         lambda: richiedi(lampo, {"arrivo": g(180), "partenza": g(182), "ospiti": 1}),
         codici=(409,), dentro="appena chiesto")
    vero.execute("UPDATE bnb_prenotazioni SET paga_entro=? WHERE id=?",
                 (int(time.time()) - SRV.BNB_PAUSA_RIFIUTO_S - 60, pz["id"]))
    vero.commit()
    prova("...passate le 24 ore, si richiede di nuovo", "accettata",
          richiedi(lampo, {"arrivo": g(180), "partenza": g(182),
                           "ospiti": 1})["prenotazione"]["stato"])

    # --- 14. l'unione Telegram + Nostr porta prenotazioni e gruppi -------
    # (14 dic 2026, dalla revisione della promozione: restavano sull'id Nostr)
    con = SRV.db()
    for nostr, tg in ((-71, 371), (-72, 372)):
        con.execute("INSERT INTO utenti(tg_id, nome, npub, npub_accesso) "
                    "VALUES (?, 'Nostr', ?, ?)",
                    (nostr, f"npub1prova{-nostr}", f"npub1prova{-nostr}"))
        con.execute("INSERT INTO utenti(tg_id, nome) VALUES (?, 'Tg')", (tg,))
    for ospite, host in ((-71, 222), (333, -71)):
        con.execute("INSERT INTO bnb_prenotazioni(annuncio_id, ospite_id, host_id, "
                    "arrivo, partenza, notti, stato) VALUES(?,?,?,?,?,?,?)",
                    (lampo, ospite, host, g(200), g(202), 2, "richiesta"))
    gid = con.execute("INSERT INTO gruppi(venditore_id, titolo) VALUES(-71, 'Olio')").lastrowid
    for chi_q in (-71, -72, 372):
        con.execute("INSERT INTO gruppo_quote(gruppo_id, compratore_id) VALUES(?,?)",
                    (gid, chi_q))
    con.execute("INSERT INTO gruppo_attese(venditore_id, tg_id, creato) VALUES(222, -71, 1)")
    con.commit()
    con.close()
    esiti = [SRV.esegui_fusione(371, -71), SRV.esegui_fusione(372, -72)]
    prova("unione: le due passano, anche con due quote nello stesso gruppo",
          [False, False], [isinstance(e, str) for e in esiti])
    q = lambda sql, *a: vero.execute(sql, a).fetchone()[0]
    prova("...le prenotazioni seguono la persona, dalle due parti", (1, 1, 0),
          (q("SELECT COUNT(*) FROM bnb_prenotazioni WHERE ospite_id=371"),
           q("SELECT COUNT(*) FROM bnb_prenotazioni WHERE host_id=371"),
           q("SELECT COUNT(*) FROM bnb_prenotazioni WHERE -71 IN (ospite_id, host_id)")))
    prova("...l'ordine di gruppo, la quota e l'attesa pure", (371, 1, 1),
          (q("SELECT venditore_id FROM gruppi WHERE id=?", gid),
           q("SELECT COUNT(*) FROM gruppo_quote WHERE compratore_id=371"),
           q("SELECT COUNT(*) FROM gruppo_attese WHERE tg_id=371")))
    prova("...e la quota doppia della meta' Nostr resta dov'e', senza perdersi", (1, 1),
          (q("SELECT COUNT(*) FROM gruppo_quote WHERE compratore_id=372"),
           q("SELECT COUNT(*) FROM gruppo_quote WHERE compratore_id=-72")))

    # --- 15. «Case e soggiorni», la categoria delle case (14 dic 2026) ---
    prova("la categoria delle case e' nel catalogo, senza condizione",
          ("Case e soggiorni", True, True),
          (SRV.BNB_CATEGORIA, SRV.BNB_CATEGORIA in SRV.CATEGORIE,
           SRV.senza_condizione(SRV.BNB_CATEGORIA)))
    chi(555)
    vecchia = {**casa, "titolo": "Casa dal client di ieri",
               "categoria": "Buoni ed esperienze",
               "sottocategoria": "soggiorni-esperienze"}
    ieri = pubblica(vecchia)["id"]
    r = vero.execute("SELECT categoria, sottocategoria, bnb_notti_min FROM annunci "
                     "WHERE id=?", (ieri,)).fetchone()
    prova("un client di ieri che pubblica una casa nei Buoni: finisce fra le case",
          ("Case e soggiorni", "", 2), tuple(r))
    buono = pubblica({"titolo": "Buono weekend in spa", "descrizione": "codice regalo",
                      "prezzo_sats": 30000, "categoria": "Buoni ed esperienze",
                      "sottocategoria": "soggiorni-esperienze", "consegna": "ritiro",
                      "zona": "Dro (TN)", "foto": ["foto-di-cartone"]})["id"]
    prova("...un buono per un weekend (la tessera, a mano) resta un buono",
          ("Buoni ed esperienze", "soggiorni-esperienze"),
          tuple(vero.execute("SELECT categoria, sottocategoria FROM annunci WHERE id=?",
                             (buono,)).fetchone()))
    modifica(ieri, {**vecchia, "titolo": "Casa dal client di ieri, ritoccata"})
    prova("...e la modifica da un client di ieri la tiene fra le case, con le notti",
          ("Case e soggiorni", 2),
          tuple(vero.execute("SELECT categoria, bnb_notti_min FROM annunci WHERE id=?",
                             (ieri,)).fetchone()))
    # l'esperienza venduta come servizio (revisione della promozione): un
    # servizio da solo non fa una casa
    esp = {"titolo": "Degustazione in cantina", "categoria": "Buoni ed esperienze",
           "sottocategoria": "soggiorni-esperienze", "consegna": "servizio"}
    SRV.bnb_categoria_dal_vecchio(esp)
    prova("...un'esperienza venduta come servizio, da un client di ieri, resta nei Buoni",
          ("Buoni ed esperienze", "soggiorni-esperienze"),
          (esp["categoria"], esp["sottocategoria"]))
    cantina = pubblica({"titolo": "Degustazione in cantina", "descrizione": "tre vini",
                        "prezzo_sats": 40000, "categoria": "Buoni ed esperienze",
                        "sottocategoria": "soggiorni-esperienze", "consegna": "ritiro",
                        "zona": "Dro (TN)", "foto": ["foto-di-cartone"]})["id"]
    # le case nate prima di oggi: l'avvio sposta quelle con le notti e,
    # una volta sola, quelle scelte; esperienze e buoni restano
    con = SRV.db()
    # (in produzione i servizi sono accesi: la stanza senza calendario e la
    # degustazione sono servizi)
    con.execute("UPDATE annunci SET categoria='Buoni ed esperienze', "
                "sottocategoria='soggiorni-esperienze' WHERE id IN (?,?)", (aid, vecchio))
    con.execute("UPDATE annunci SET categoria='Buoni ed esperienze', sottocategoria='' "
                "WHERE id=?", (cantina,))
    con.execute("UPDATE annunci SET consegna='servizio' WHERE id IN (?,?)", (vecchio, cantina))
    con.execute("DELETE FROM impostazioni WHERE chiave='migra:case_soggiorni_scelte'")
    con.commit()
    con.close()
    scelte_vere = SRV.CASE_SCELTE_14_DIC
    # la stanza e' «scelta»; la cantina compare col titolo sbagliato: stesso
    # numero, un altro annuncio (come su un altro database), resta dov'e'
    SRV.CASE_SCELTE_14_DIC = ((vecchio, "Stanza a Bologna"),
                              (cantina, "Villa con giardino- affitti brevi"))
    try:
        SRV.init_db()
        cat = lambda i: vero.execute("SELECT categoria FROM annunci WHERE id=?",
                                     (i,)).fetchone()[0]
        prova("all'avvio: la casa con le notti e quella scelta vanno in «Case e soggiorni»; "
              "il buono e l'esperienza-servizio (anche col numero di una scelta) no",
              ["Case e soggiorni", "Case e soggiorni", "Buoni ed esperienze",
               "Buoni ed esperienze"], [cat(i) for i in (aid, vecchio, buono, cantina)])
        sez = lambda i: vero.execute("SELECT " + SRV.SQL_SEZIONE_MACRO
                                     + " FROM annunci a WHERE a.id=?", (i,)).fetchone()[0]
        prova("...e la sezione: le case nel B&B, buono ed esperienza nelle Gift card",
              ["bnb", "bnb", "gift", "gift"], [sez(i) for i in (aid, vecchio, buono, cantina)])
        # la lista scelta e' di una volta sola: rimessa nei Buoni, la stanza
        # ci resta al prossimo avvio (e cosi' chi la sposta a mano non e'
        # contraddetto)
        con = SRV.db()
        con.execute("UPDATE annunci SET categoria='Buoni ed esperienze' WHERE id=?",
                    (vecchio,))
        con.commit()
        con.close()
        SRV.init_db()
        prova("...la lista scelta passa una volta sola (timbro)", "Buoni ed esperienze",
              cat(vecchio))
    finally:
        SRV.CASE_SCELTE_14_DIC = scelte_vere

    # --- 16. i giorni chiusi gia' nel modulo Vendi (14 dic 2026) ---------
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    chi(666)
    chiusi_q = lambda i: vero.execute("SELECT bnb_chiusi FROM annunci WHERE id=?",
                                      (i,)).fetchone()[0]
    n_annunci = lambda: vero.execute("SELECT COUNT(*) FROM annunci").fetchone()[0]
    nuova = pubblica({**casa, "titolo": "Baita coi giorni chiusi",
                      "bnb_chiusi": [g(9), g(3), g(3), "storto", g(800)]})["id"]
    prova("pubblicando una casa coi giorni chiusi del modulo, nascono con lei "
          "(in ordine, senza doppioni, solo quelli leggibili e dentro l'anno)",
          ",".join([g(3), g(9)]), chiusi_q(nuova))
    cal = esegui(SRV.bnb_calendario(nuova))
    prova("...e il calendario li mostra a chi viene come non disponibili", True,
          g(3) in (cal.get("chiusi") or []) or g(3) in (cal.get("occupate") or []))
    prima = n_annunci()
    alza("una lista storta (non una lista) e' un no, e non nasce niente a meta'",
         lambda: pubblica({**casa, "titolo": "Casa storta", "bnb_chiusi": "tutti"}))
    prova("...nessun annuncio in piu'", prima, n_annunci())
    modifica(nuova, {**casa, "titolo": "Baita coi giorni chiusi, ritoccata"})
    prova("una modifica che non parla dei giorni chiusi li lascia com'erano",
          ",".join([g(3), g(9)]), chiusi_q(nuova))
    modifica(nuova, {**casa, "titolo": "Baita coi giorni chiusi", "bnb_chiusi": [g(5)]})
    prova("...e una che li manda li sostituisce", g(5), chiusi_q(nuova))
    alza("...anche in modifica una lista storta e' un no",
         lambda: modifica(nuova, {**casa, "bnb_chiusi": "tutti"}))
    prova("...e non tocca niente", g(5), chiusi_q(nuova))
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = True
    chi(777)
    srv_ok = SRV.SERVIZI_ATTIVI
    SRV.SERVIZI_ATTIVI = True
    try:
        chiusa = pubblica({**casa, "titolo": "Casa di chi non ha le prenotazioni",
                           "bnb_chiusi": [g(4)]})["id"]
        prova("a prenotazioni solo dei moderatori, chi non lo e' non scrive giorni chiusi",
              (0, ""), tuple(vero.execute("SELECT bnb_notti_min, bnb_chiusi FROM annunci "
                                          "WHERE id=?", (chiusa,)).fetchone()))
        dd = {"bnb_notti_min": 2, "bnb_chiusi": [g(4)]}
        SRV.bnb_togli_se_chiuse(dd, 777)
        prova("...il giudice toglie anche la chiave dei giorni chiusi, non solo le notti",
              {}, dd)
    finally:
        SRV.SERVIZI_ATTIVI = srv_ok
        SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False

    # --- 17. com'e' fatta la casa, come Booking (14 dic 2026) -------------
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    chi(666)
    det_q = lambda i: json.loads(vero.execute("SELECT bnb_dettagli FROM annunci WHERE id=?",
                                              (i,)).fetchone()[0] or "{}")
    fatta = pubblica({**casa, "titolo": "Casa coi servizi",
                      "bnb_dettagli": {"mq": "65", "camere": 2, "letti": 3, "bagni": True,
                                       "servizi": ["tv", "wifi", "wifi", "eliporto", 7],
                                       "vista": "mare", "altro": "x"}})["id"]
    prova("i dettagli della casa nascono puliti: numeri nel tetto (un vero/falso no), "
          "servizi del catalogo in ordine e senza doppioni, la vista, niente chiavi in piu'",
          {"mq": 65, "camere": 2, "letti": 3, "servizi": ["wifi", "tv"], "vista": "mare"},
          det_q(fatta))
    prova("...un tetto superato si lascia fuori, non e' un no",
          "", SRV.bnb_dettagli_da_payload({"mq": 99999, "vista": "luna", "servizi": []}))
    # (revisione 14 dic 2026) un numero infinito dal JSON non fa 500
    prova("...un numero infinito si lascia fuori, non fa cadere la pubblicazione",
          "", SRV.bnb_dettagli_da_payload({"mq": float("inf"), "letti": float("-inf")}))
    modifica(fatta, {**casa, "titolo": "Casa coi servizi, ritoccata"})
    prova("una modifica che non ne parla li lascia com'erano", ["wifi", "tv"],
          det_q(fatta).get("servizi"))
    modifica(fatta, {**casa, "titolo": "Casa coi servizi", "bnb_dettagli": {"mq": 70}})
    prova("...una che li manda li sostituisce (anche togliendo i servizi)", {"mq": 70},
          det_q(fatta))
    riga = dict(vero.execute("SELECT * FROM annunci WHERE id=?", (fatta,)).fetchone())
    riga["bnb_dettagli"] = SRV.bnb_dettagli_da_payload(
        {"mq": 65, "camere": 1, "servizi": ["wifi", "cucina"], "vista": "lago"})
    ev = SRV.evento_annuncio(riga, "active")
    tag = [t for t in (ev or {}).get("tags", []) if t[0] in ("size_m2", "rooms", "amenity", "view")]
    prova("su Nostr: metri, camere, servizi e vista come tag, e in chiaro nel content",
          ([["size_m2", "65"], ["rooms", "1"], ["amenity", "wifi"], ["amenity", "cucina"],
            ["view", "lago"]], True),
          (tag, "65 m², 1 camera — Vista lago, Wi-Fi, Cucina" in (ev or {}).get("content", "")))
    dd = {"bnb_notti_min": 2, "bnb_dettagli": {"mq": 3}}
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = True
    SRV.bnb_togli_se_chiuse(dd, 777)
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    prova("a chi non puo' mettere una casa i dettagli non arrivano", {}, dd)

    # --- 18. piu' camere in un annuncio (15 dic 2026, Andrea) ------------
    for tg in (801, 802, 803, 804, 805, 806, 807):
        vero.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username) "
                     "VALUES(?,?,?)", (tg, f"U{tg}", f"u{tg}"))
    vero.commit()
    prova("le camere dal payload: una per lo storto, il tetto a 20",
          [1, 1, 1, 20, 3], [SRV.bnb_camere_da_payload(x)
                             for x in ("x", 0, True, 99, "3")])
    prova("...e quelle che servono si contano dagli ospiti (5 con 2 per camera = 3)",
          [1, 1, 2, 3], [SRV.bnb_camere_servono(o, 2) for o in (1, 2, 3, 5)])
    chi(666)
    bb = pubblica({**casa, "titolo": "B&B tre camere", "bnb_ospiti_max": 2,
                   "bnb_camere": 3})["id"]
    prova("il B&B nasce con 3 camere da 2 ospiti", (3, 2),
          tuple(vero.execute("SELECT bnb_camere, bnb_ospiti_max FROM annunci "
                             "WHERE id=?", (bb,)).fetchone()))
    modifica(bb, {**casa, "titolo": "B&B tre camere", "bnb_ospiti_max": 2})
    prova("una modifica che non parla di camere le lascia", 3,
          vero.execute("SELECT bnb_camere FROM annunci WHERE id=?", (bb,)).fetchone()[0])
    prova("...una casa di prima resta una camera sola", 1,
          SRV.bnb_camere(vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()))
    chi(801)
    q1 = richiedi(bb, {"arrivo": g(100), "partenza": g(102), "ospiti": 2})["prenotazione"]
    cal = SRV.bnb_calendario(bb)
    prova("una camera presa su tre: la notte non e' piena, e il calendario lo dice",
          ([], {g(100): 1, g(101): 1}, 3, 6, 2),
          (cal["occupate"], cal["prese"], cal["camere"], cal["ospiti_max"],
           cal["ospiti_camera"]))
    chi(802)
    q2 = richiedi(bb, {"arrivo": g(100), "partenza": g(102), "ospiti": 4})["prenotazione"]
    prova("4 ospiti tengono 2 camere, e la riga lo scrive", 2, q2["camere"])
    cal = SRV.bnb_calendario(bb)
    prova("...tre camere su tre: ora la notte e' piena", ([g(100), g(101)], {}),
          (sorted(cal["occupate"]), cal["prese"]))
    chi(803)
    alza("un ospite in piu' nelle notti piene: 409",
         lambda: richiedi(bb, {"arrivo": g(101), "partenza": g(103), "ospiti": 1}),
         codici=(409,), dentro="abbastanza camere")
    alza("7 ospiti dove ne stanno 6 (3 camere da 2): 400",
         lambda: richiedi(bb, {"arrivo": g(110), "partenza": g(112), "ospiti": 7}),
         dentro="al massimo 6")
    lib = lambda a, p, o="2": SRV.bnb_libere(g(a), g(p), o)
    prova("libere: la notte piena no, dopo si' anche per 6 ospiti", (False, True),
          (bb in lib(100, 102)["liberi"], bb in lib(102, 104, "6")["liberi"]))
    chi(804)
    q4 = richiedi(bb, {"arrivo": g(102), "partenza": g(104), "ospiti": 3})["prenotazione"]
    chi(805)
    prova("...con 2 camere prese resta posto per 2 ospiti, non per 3", (True, False),
          (bb in lib(102, 104, "2")["liberi"], bb in lib(102, 104, "3")["liberi"]))
    alza("...e la richiesta per 3 ospiti lo dice: 409",
         lambda: richiedi(bb, {"arrivo": g(102), "partenza": g(104), "ospiti": 3}),
         codici=(409,), dentro="abbastanza camere")
    chi(666)
    esegui(SRV.bnb_accetta(q2["id"]))
    chi(802)
    oq2 = compra({"annuncio_id": bb, "prenotazione_id": q2["id"], "quantita": 1})["ordine_id"]
    prova("la cassa: notti × camere (2 × 2), qualunque cosa dica il client", 4,
          vero.execute("SELECT quantita FROM ordini WHERE id=?", (oq2,)).fetchone()[0])
    prova("...e il soggiorno negli avvisi dice le camere", True,
          ", 2 camere)" in SRV._bnb_soggiorno_testo(q2))
    riga_bb = dict(vero.execute("SELECT * FROM annunci WHERE id=?", (bb,)).fetchone())
    ev = SRV.evento_annuncio(riga_bb, "active")
    prova("su Nostr: le camere come tag «units» e in chiaro", (True, True),
          (["units", "3"] in ev["tags"],
           "3 camere fino a 2 persone ciascuna" in ev["content"]))
    pq2 = vero.execute("SELECT * FROM bnb_prenotazioni WHERE id=?", (q2["id"],)).fetchone()
    prova("...e l'evento delle notti dice quante camere tiene", True,
          SRV.evento_notti_occupate(pq2, riga_bb)["tags"][1][1].startswith(
              "Occupate 2 camere su 3"))
    dd = {"bnb_notti_min": 2, "bnb_camere": 3, "bnb_annullo": {"intero": 9}}
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = True
    SRV.bnb_togli_se_chiuse(dd, 777)
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    prova("a chi non puo' mettere una casa camere e regola non arrivano", {}, dd)

    # --- 19. la regola di annullamento di chi affitta (15 dic 2026) ------
    da = SRV.bnb_annullo_da_payload
    prova("la regola dal payload: intera, limata, la parziale solo se sta in piedi",
          ["10,50,3", "10,0,0", "10,0,0", "1,0,0", "60,0,0", "", "7,0,0"],
          [da({"intero": 10, "pct": 50, "parziale": 3}),
           da({"intero": 10, "pct": 95, "parziale": 3}),
           da({"intero": 10, "pct": 50, "parziale": 10}),
           da({"intero": 0}), da({"intero": 100}), da("7,50,2"),
           da({"intero": True, "pct": "x"})])
    prova("...letta: vuota e' quella di sempre, 7 giorni e poi niente",
          [(7, 0, 0), (10, 50, 3), (7, 0, 0)],
          [SRV.bnb_annullo_letto(""), SRV.bnb_annullo_letto("10,50,3"),
           SRV.bnb_annullo_letto("x,y")])
    rp = SRV.bnb_rimborso_pct
    prova("il rimborso: intero fino a 10 giorni, 50% fino a 3, poi niente",
          [100, 100, 50, 50, 0, 0],
          [rp((10, 50, 3), 12), rp((10, 50, 3), 10), rp((10, 50, 3), 9),
           rp((10, 50, 3), 3), rp((10, 50, 3), 2), rp((7, 0, 0), 6)])
    prova("la parte che resta a chi affitta: il resto del percento per difetto, "
          "mai zero ne' il totale", [501, 0, 0],
          [SRV.bnb_parte_trattenuta(1001, 50), SRV.bnb_parte_trattenuta(100, 100),
           SRV.bnb_parte_trattenuta(1, 50)])
    chi(666)
    rg = pubblica({**casa, "titolo": "Casa con la sua regola", "bnb_notti_min": 1,
                   "bnb_annullo": {"intero": 10, "pct": 50, "parziale": 3}})["id"]
    prova("la casa scrive la sua regola, e il calendario la dice",
          ("10,50,3", {"intero": 10, "pct": 50, "parziale": 3}, 10),
          (vero.execute("SELECT bnb_annullo FROM annunci WHERE id=?", (rg,)).fetchone()[0],
           SRV.bnb_calendario(rg)["annullo"], SRV.bnb_calendario(rg)["annullo_giorni"]))
    chi(806)
    r6 = richiedi(rg, {"arrivo": g(6), "partenza": g(8), "ospiti": 2})["prenotazione"]
    chi(666)
    modifica(rg, {**casa, "titolo": "Casa con la sua regola", "bnb_notti_min": 1,
                  "bnb_annullo": {"intero": 5}})
    prova("chi affitta cambia la regola: la casa cambia, la prenotazione fatta no",
          ("5,0,0", "10,50,3"),
          (vero.execute("SELECT bnb_annullo FROM annunci WHERE id=?", (rg,)).fetchone()[0],
           vero.execute("SELECT annullo FROM bnb_prenotazioni WHERE id=?",
                        (r6["id"],)).fetchone()[0]))
    esegui(SRV.bnb_accetta(r6["id"]))
    chi(806)
    o6r = compra({"annuncio_id": rg, "prenotazione_id": r6["id"]})["ordine_id"]
    vero.execute("UPDATE ordini SET stato='locked' WHERE id=?", (o6r,))
    vero.commit()
    tot6 = vero.execute("SELECT prezzo_sats FROM ordini WHERE id=?", (o6r,)).fetchone()[0]
    vista = [v for v in SRV.bnb_mie()["mie"] if v["id"] == r6["id"]][0]
    prova("pagata a 6 giorni con la sua regola: rimborso del 50%, e la pagina lo sa",
          (50, True), (vista["rimborso_pct"], vista["rimborsabile"]))
    prova("...e la cifra che torna la fa il server (la conferma dice quella)",
          tot6 - (tot6 - tot6 * 50 // 100), vista["rimborso_sats"])
    # (revisione 15 dic 2026) il percento VISTO viaggia con l'annullo:
    # la pagina aperta ieri sera col 100% non annulla al 50% in silenzio
    alza("la pagina che dice un altro percento: si ferma, niente annullo",
         lambda: annulla(r6["id"], 100), codici=(409,), dentro="adesso ti torna il 50%")
    alza("...e una pagina di ieri che non lo dice: si ferma anche lei",
         lambda: annulla(r6["id"], None), codici=(409,), dentro="Ricontrolla")
    prova("...e l'ordine resta pagato", "locked",
          vero.execute("SELECT stato FROM ordini WHERE id=?", (o6r,)).fetchone()[0])
    AVVISI.clear()
    RIMBORSI.clear()
    esito = annulla(r6["id"], 50)
    trat = tot6 - tot6 * 50 // 100
    o = vero.execute("SELECT * FROM ordini WHERE id=?", (o6r,)).fetchone()
    prova("l'annullo parziale: ordine a rimborso col timbro dell'ospite, la parte "
          "di chi affitta trattenuta", ("refund", True, trat, 50),
          (o["stato"], bool(o["annullato_compratore_il"]), o["spese_rese_sats"],
           esito.get("rimborso_pct")))
    rr = vero.execute("SELECT * FROM rimborsi_asta WHERE ordine_id=?", (o6r,)).fetchall()
    prova("...la riga da riscuotere di chi affitta, con la stessa cifra",
          [(666, trat, SRV.MOTIVO_SPESE_RESE, "da_riscuotere")],
          [(x["tg_id"], x["importo_sats"], x["motivo"], x["stato"]) for x in rr])
    prova("...a chi annulla torna il resto, e parte", (tot6 - trat, [o6r]),
          (SRV.importo_rimborso(o), RIMBORSI))
    prova("...la prenotazione annullata ricorda la parte", ("annullata", trat),
          tuple(vero.execute("SELECT stato, trattenuto_sats FROM bnb_prenotazioni "
                             "WHERE id=?", (r6["id"],)).fetchone()))
    prova("...avvisati tutti e due con le cifre giuste", (True, True, True),
          (any(t == 806 and "il 50%" in x for t, x in AVVISI),
           any(t == 666 and "a te restano" in x for t, x in AVVISI),
           any(t == 666 and "soggiorno annullato da incassare" in x for t, x in AVVISI)))
    prova("...e le parole del binario sanno che e' un soggiorno", True,
          SRV._quota_e_soggiorno(vero, o6r))
    storti = []
    for nome, _perche, sql in SRV.CONTROLLI_LIBRO_MASTRO:
        if "spese" in nome:
            storti += [(nome, r[0]) for r in vero.execute(sql).fetchall() if r[0] == o6r]
    prova("...il libro mastro torna (spese rese, la riga, la scala)", [], storti)
    chi(807)
    r7 = richiedi(rg, {"arrivo": g(2), "partenza": g(3), "ospiti": 1})["prenotazione"]
    vero.execute("UPDATE bnb_prenotazioni SET annullo='10,50,3' WHERE id=?", (r7["id"],))
    vero.commit()
    chi(666)
    esegui(SRV.bnb_accetta(r7["id"]))
    chi(807)
    o7 = compra({"annuncio_id": rg, "prenotazione_id": r7["id"]})["ordine_id"]
    vero.execute("UPDATE ordini SET stato='locked' WHERE id=?", (o7,))
    vero.commit()
    alza("sotto la parte parziale (2 giorni, regola 10/50%/3): 400, niente rimborso",
         lambda: annulla(r7["id"]), dentro="meno di 3 giorni")

    # --- 20. le cure della revisione (15 dic 2026) ---------------------
    from datetime import date as _d
    prova("la parte di chi affitta si fa sul soggiorno: la protezione torna "
          "sempre a chi annulla; pochi sats non si dividono",
          [500, 0, 501],
          [SRV.bnb_parte_trattenuta_ordine({"prezzo_sats": 1100, "protezione_sats": 100}, 50),
           SRV.bnb_parte_trattenuta_ordine({"prezzo_sats": 1, "protezione_sats": 0}, 50),
           SRV.bnb_parte_trattenuta_ordine({"prezzo_sats": 1001}, 50)])
    # (revisione 18 dic 2026 sera) l'anno quando non e' quello in corso
    a27 = "" if SRV._bnb_oggi(int(time.time())).year == 2027 else " 2027"
    prova("la frase della regola, gemella della pagina, con le date vere",
          [f"Annulli gratis fino al 15 agosto{a27}, con il 50% di rimborso fino al "
           f"22 agosto{a27}, poi niente rimborso.",
           "Annulli gratis fino a 7 giorni prima dell'arrivo, poi niente rimborso."],
          [SRV.bnb_frase_annullo((10, 50, 3), _d(2027, 8, 25)),
           SRV.bnb_frase_annullo((7, 0, 0), None)])
    coda = SRV.bnb_coda_ricevuta(o7)
    prova("la ricevuta dice la regola FOTOGRAFATA, non «7 giorni»",
          (True, False), ("con il 50% di rimborso" in coda, "fino a 7" in coda))
    # la regola letta dal calendario viaggia con la richiesta
    chi(666)
    rq = pubblica({**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                   "bnb_ospiti_max": 2, "bnb_camere": 3,
                   "bnb_annullo": {"intero": 10}})["id"]
    vista_cal = SRV.bnb_calendario(rq)["annullo"]
    modifica(rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                  "bnb_ospiti_max": 2, "bnb_camere": 3, "bnb_annullo": {"intero": 2}})
    chi(805)
    alza("la regola cambiata mentre il calendario era aperto: 409, si rilegge",
         lambda: richiedi(rq, {"arrivo": g(20), "partenza": g(22), "ospiti": 2,
                               "annullo": vista_cal}), codici=(409,), dentro="regola")
    rq1 = richiedi(rq, {"arrivo": g(20), "partenza": g(22), "ospiti": 2,
                        "annullo": SRV.bnb_calendario(rq)["annullo"]})["prenotazione"]
    prova("...con quella giusta passa, e la fotografa", "2,0,0",
          vero.execute("SELECT annullo FROM bnb_prenotazioni WHERE id=?",
                       (rq1["id"],)).fetchone()[0])
    # camere e ospiti per camera non si stringono sotto una prenotazione viva
    chi(666)
    alza("meno camere con una richiesta viva: 409, niente cambia",
         lambda: modifica(rq, {**casa, "titolo": "Casa che cambia regola",
                               "bnb_notti_min": 1, "bnb_ospiti_max": 2,
                               "bnb_camere": 2}), codici=(409,), dentro="ridurre")
    alza("...e nemmeno meno ospiti per camera", lambda: modifica(
         rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
              "bnb_ospiti_max": 1, "bnb_camere": 3}), codici=(409,), dentro="ridurre")
    modifica(rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                  "bnb_ospiti_max": 3, "bnb_camere": 4})
    prova("...allargare si puo' sempre", (4, 3),
          tuple(vero.execute("SELECT bnb_camere, bnb_ospiti_max FROM annunci "
                             "WHERE id=?", (rq,)).fetchone()))
    chi(805)
    annulla(rq1["id"])
    chi(666)
    modifica(rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                  "bnb_ospiti_max": 1, "bnb_camere": 1})
    prova("...e finita la prenotazione si stringe", (1, 1),
          tuple(vero.execute("SELECT bnb_camere, bnb_ospiti_max FROM annunci "
                             "WHERE id=?", (rq,)).fetchone()))
    # la casa intera prenotata non si divide in camere sotto chi l'ha presa
    chi(809)
    rq2 = richiedi(rq, {"arrivo": g(30), "partenza": g(32), "ospiti": 1,
                        "annullo": SRV.bnb_calendario(rq)["annullo"]})["prenotazione"]
    chi(666)
    alza("la casa intera con una prenotazione viva non si divide in camere",
         lambda: modifica(rq, {**casa, "titolo": "Casa che cambia regola",
                               "bnb_notti_min": 1, "bnb_ospiti_max": 1,
                               "bnb_camere": 3}), codici=(409,), dentro="dividerla")
    modifica(rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                  "bnb_ospiti_max": 2, "bnb_camere": 1})
    prova("...gli ospiti della casa intera invece si allargano", (1, 2),
          tuple(vero.execute("SELECT bnb_camere, bnb_ospiti_max FROM annunci "
                             "WHERE id=?", (rq,)).fetchone()))
    chi(809)
    annulla(rq2["id"])
    chi(666)
    modifica(rq, {**casa, "titolo": "Casa che cambia regola", "bnb_notti_min": 1,
                  "bnb_ospiti_max": 2, "bnb_camere": 3})
    prova("...e finita la prenotazione si divide", (3, 2),
          tuple(vero.execute("SELECT bnb_camere, bnb_ospiti_max FROM annunci "
                             "WHERE id=?", (rq,)).fetchone()))

    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
