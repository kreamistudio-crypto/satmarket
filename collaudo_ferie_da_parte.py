# -*- coding: utf-8 -*-
"""
«📌 METTIMELO DA PARTE» CONTRO IL SERVER VERO (14 dic 2026, richiesta di
un negozio inoltrata da Andrea: «si potesse prenotare fintanto che il
negozio è in ferie, così una volta aperto chi ha prenotato può
finalizzare l'ordine»).

Il server vero su un database usa-e-getta, col TestClient: niente rete,
niente chiavi. Si guarda:

  1. a negozio aperto non si prenota;
  2. in ferie si mette da parte, al massimo i pezzi liberi; i pezzi sono
     di chi li ha presi (`_riservati`), non di chi li ha prenotati;
  3. l'interruttore di chi vende e la leva;
  4. il «domani riapri» conta i pezzi messi da parte;
  5. la riapertura: 48 ore, l'avviso, gli altri fermi alla cassa;
  6. comprato: niente doppio conto, poi «comprata»;
  7. il promemoria, il pagamento in volo, la scadenza;
  8. dalla seconda scaduta nello stesso negozio, niente piu' li';
  9. «Togli», l'annuncio tolto, il negozio che richiude.

USO:  python collaudo_ferie_da_parte.py
"""

import asyncio
import os
import sqlite3
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
CLIENT = None
DETTO = []
COMPRA, VENDE, ADMIN, ALTRO = 111, 222, 999, 333
GIORNO = 86400


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}\n      avuto:  {avuto!r}")


def avvio():
    """Il config finto PRIMA di importare server."""
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-da-parte-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [ADMIN]
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def notifica_finta(chi, testo, *a, **k):
        DETTO.append((chi, testo))

    async def notifica_ordine_finta(chi, oid, testo, *a, **k):
        DETTO.append((chi, testo))

    async def zitto(*a, **k):
        return None

    server.notifica = notifica_finta
    server.notifica_ordine = notifica_ordine_finta
    server.notifica_admin = zitto
    # (17 dic 2026) col ₿rum in citta' aperto a tutti il preventivo chiede
    # il cambio: in gabbia e' finto, niente CoinGecko
    async def cambio_finto(*a, **k):
        return 60000.0
    server.cambio_btc_eur = cambio_finto
    return db


def chiedi(chi, percorso, corpo=None, metodo="POST"):
    CLIENT.cookies.clear()
    h = {"X-Tg-Init-Data": f"collaudo:{chi}:U{chi}"}
    if corpo is not None:
        r = CLIENT.request(metodo, percorso, json=corpo, headers=h)
    else:
        r = CLIENT.request(metodo, percorso, headers=h)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, None


def sql(q, *p):
    con = SRV.db()
    cur = con.execute(q, p)
    righe = cur.fetchall()
    con.commit()
    con.close()
    return righe


def semina():
    con = SRV.db()
    for tg, nome in ((COMPRA, "Compra"), (VENDE, "Vende"), (ADMIN, "Admin"), (ALTRO, "Altro")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                    "ln_address) VALUES(?,?,?,1,'')", (tg, nome, f"neg{tg}"))
    con.commit()
    con.close()


def annuncio(titolo, **campi):
    con = SRV.db()
    a = {"venditore_id": VENDE, "titolo": titolo, "descrizione": "una cosa vera",
         "prezzo_sats": 50000, "categoria": "Altro", "zona": "Pavia (PV)",
         "stato": "attivo", "creato": int(time.time()) - 7200,
         "consegna": "spedizione", "foto": "[]", "quantita": 1,
         "quantita_max": 1}
    a.update(campi)
    aid = con.execute(
        f"INSERT INTO annunci({','.join(a)}) VALUES({','.join('?' * len(a))})",
        tuple(a.values())).lastrowid
    con.commit()
    con.close()
    return aid


def ordine_locked(aid):
    con = SRV.db()
    adesso = int(time.time())
    oid = con.execute(
        "INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,prezzo_sats,"
        "stato,payment_hash,creato,aggiornato,consegna_scelta) "
        "VALUES(?,?,?,50000,'locked',?,?,?,'spedizione')",
        (aid, COMPRA, VENDE, f"hash{aid}{adesso}", adesso - 3600,
         adesso - 3600)).lastrowid
    con.commit()
    con.close()
    return oid




def ordine(aid, chi, stato, quanti=1, creato=None):
    con = SRV.db()
    adesso = int(time.time())
    creato = adesso if creato is None else creato
    oid = con.execute(
        "INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,prezzo_sats,"
        "stato,payment_hash,creato,aggiornato,consegna_scelta,quantita) "
        "VALUES(?,?,?,50000,?,?,?,?,'spedizione',?)",
        (aid, chi, VENDE, stato, f"h{aid}{chi}{stato}{time.time_ns()}",
         creato, creato, quanti)).lastrowid
    con.commit()
    con.close()
    return oid


def ferie(chiuso=True):
    adesso = int(time.time())
    sql("UPDATE utenti SET ferie_fino=?, ferie_dal=0, ferie_avvisato=0 "
        "WHERE tg_id=?", adesso + 5 * GIORNO if chiuso else 0, VENDE)


def riservati(aid, per=0):
    con = SRV.db()
    try:
        return SRV._riservati(con, aid, per=per)
    finally:
        con.close()


def stato_di(aid, chi):
    r = sql("SELECT stato FROM ferie_da_parte WHERE annuncio_id=? AND "
            "compratore_id=? ORDER BY id DESC LIMIT 1", aid, chi)
    return r[0]["stato"] if r else None


def detto_a(chi):
    return [t for c, t in DETTO if c == chi]


def main():
    global CLIENT
    print("=" * 60)
    print("  «📌 METTIMELO DA PARTE» — il server vero, database usa-e-getta")
    print("=" * 60)
    avvio()
    semina()
    from fastapi.testclient import TestClient
    CLIENT = TestClient(SRV.app)
    giro = asyncio.new_event_loop()
    tre = annuncio("Tre barattoli di miele", quantita=3, quantita_max=3)
    uno = annuncio("Un pezzo solo", quantita=1)
    asta = annuncio("All'asta", asta_base_sats=1000,
                    asta_scadenza=int(time.time()) + 3 * GIORNO)

    # ============ 1) A NEGOZIO APERTO NON SI PRENOTA ============
    print("\n[1. a negozio aperto il tasto non c'e']")
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", metodo="GET")
    prova("aperto: lo stato arriva, il tasto no", (200, False),
          (c, d.get("puoi")))
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", {"quantita": 1})
    prova("...e la prenotazione e' rifiutata", 400, c)

    # ============ 2) IN FERIE SI METTE DA PARTE ============
    print("\n[2. in ferie: si mette da parte]")
    ferie(True)
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", metodo="GET")
    prova("chiuso: il tasto c'e', con 3 pezzi liberi", (200, True, 3),
          (c, d.get("puoi"), d.get("liberi")))
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", {"quantita": 2})
    prova("Compra mette da parte 2 pezzi", (200, 2, "prenotata"),
          (c, (d.get("mia") or {}).get("quantita"),
           (d.get("mia") or {}).get("stato")))
    prova("i suoi pezzi non lo fermano (per lui 3 liberi)", 0,
          riservati(tre, per=COMPRA))
    prova("per tutti gli altri sono presi", 2, riservati(tre))
    c, d = chiedi(ALTRO, f"/api/listings/{tre}/da-parte", metodo="GET")
    prova("Altro vede 1 libero e 2 tenuti", (1, 2),
          (d.get("liberi"), d.get("tenuti")))
    c, d = chiedi(ALTRO, f"/api/listings/{tre}/da-parte", {"quantita": 2})
    prova("Altro non puo' prenderne 2", (400, "Ne restano solo 1: scegli "
          "una quantità più piccola"), (c, (d or {}).get("detail")))
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", {"quantita": 3})
    prova("Compra ritocca a 3 (una riga sola)", (200, 3, 1),
          (c, (d.get("mia") or {}).get("quantita"),
           len(sql("SELECT 1 FROM ferie_da_parte WHERE annuncio_id=?", tre))))
    c, d = chiedi(COMPRA, f"/api/listings/{tre}/da-parte", {"quantita": 4})
    prova("...ma non oltre i pezzi che ci sono", 400, c)
    chiedi(COMPRA, f"/api/listings/{tre}/da-parte", {"quantita": 2})
    c, d = chiedi(VENDE, f"/api/listings/{tre}/da-parte", metodo="GET")
    prova("chi vende vede «2 messi da parte» da 1 persona", (2, 1, False),
          (d.get("messi"), d.get("persone"), d.get("puoi")))
    c, d = chiedi(VENDE, f"/api/listings/{tre}/quantita", {"quantita": 1})
    prova("chi vende non scende sotto i pezzi messi da parte", 400, c)
    c, d = chiedi(VENDE, f"/api/listings/{tre}/da-parte", {"quantita": 1})
    prova("il proprio annuncio non si mette da parte", 400, c)
    c, d = chiedi(COMPRA, f"/api/listings/{asta}/da-parte", {"quantita": 1})
    prova("un'asta non si mette da parte", 400, c)
    c, me = chiedi(COMPRA, "/api/me", metodo="GET")
    prova("/api/me: gli annunci dove ho messo da parte e la leva",
          ([tre], True, 48),
          (me.get("da_parte_mie"), (me.get("ferie_leve") or {}).get(
              "prenotazioni"), (me.get("ferie_leve") or {}).get("ore_pagare")))

    # ============ 3) L'INTERRUTTORE E LA LEVA ============
    print("\n[3. «Accetta prenotazioni» e la leva]")
    c, d = chiedi(VENDE, "/api/me/ferie/prenotazioni", {"si": False})
    prova("chi vende spegne «Accetta prenotazioni»", (200, 0),
          (c, d.get("ferie_prenotabile")))
    c, d = chiedi(ALTRO, f"/api/listings/{uno}/da-parte", {"quantita": 1})
    prova("...e nessuno prenota piu'", 400, c)
    prova("...ma la prenotazione di prima resta", "prenotata",
          stato_di(tre, COMPRA))
    chiedi(VENDE, "/api/me/ferie/prenotazioni", {"si": True})
    SRV.FERIE_PRENOTAZIONI = False
    try:
        c, d = chiedi(ALTRO, f"/api/listings/{uno}/da-parte", {"quantita": 1})
        prova("leva spenta: niente prenotazioni nuove", 400, c)
    finally:
        SRV.FERIE_PRENOTAZIONI = True
    c, d = chiedi(ALTRO, f"/api/listings/{uno}/da-parte", {"quantita": 1})
    prova("Altro mette da parte l'unico pezzo dell'altro annuncio", 200, c)

    # ============ 4) «DOMANI RIAPRI» ============
    print("\n[4. il «domani riapri» conta i pezzi messi da parte]")
    sql("UPDATE utenti SET ferie_fino=? WHERE tg_id=?",
        int(time.time()) + 3600, VENDE)
    DETTO.clear()
    giro.run_until_complete(SRV.avvisa_rientro_ferie())
    prova("la riga dei pezzi messi da parte", True,
          any(t.endswith("\n📌 Hai 3 pezzi messi da parte da 2 persone.")
              for t in detto_a(VENDE)))
    prova("la frase al singolare", "📌 Hai 1 pezzo messo da parte da 1 "
          "persona.", SRV.riga_da_parte_rientro(1, 1))
    prova("niente riga se non c'e' niente", "",
          SRV.riga_da_parte_rientro(0, 0))

    # ============ 5) LA RIAPERTURA ============
    print("\n[5. la riapertura: le ore per comprare]")
    ferie(False)
    DETTO.clear()
    prima = int(time.time())
    giro.run_until_complete(SRV.giro_da_parte())
    r = sql("SELECT stato, paga_entro FROM ferie_da_parte WHERE "
            "annuncio_id=? AND compratore_id=?", tre, COMPRA)[0]
    prova("riaperto: la prenotazione passa a «da pagare» per 48 ore",
          ("da_pagare", True), (r["stato"],
           prima + 48 * 3600 <= r["paga_entro"] <= int(time.time()) + 48 * 3600))
    prova("l'avviso di riapertura, parola per parola", True,
          "🌴 U222 ha riaperto: hai 48 ore per comprare «Tre barattoli di "
          "miele», ti abbiamo messo da parte 2 pezzi." in detto_a(COMPRA))
    prova("...e al singolare per l'altro", True,
          "🌴 U222 ha riaperto: hai 48 ore per comprare «Un pezzo solo», "
          "ti abbiamo messo da parte 1 pezzo." in detto_a(ALTRO))
    DETTO.clear()
    giro.run_until_complete(SRV.giro_da_parte())
    prova("un secondo giro non ripete niente", [], DETTO)
    prova("dopo la riapertura i pezzi restano suoi", (0, 2),
          (riservati(tre, per=COMPRA), riservati(tre, per=ALTRO)))
    c, d = chiedi(COMPRA, "/api/orders/preventivo",
                  {"annuncio_id": uno, "quantita": 1})
    prova("chi non ha prenotato trova «Tutto messo da parte»",
          (409, SRV.MSG_TUTTO_DA_PARTE), (c, (d or {}).get("detail")))
    c, d = chiedi(ALTRO, "/api/orders/preventivo",
                  {"annuncio_id": uno, "quantita": 1})
    prova("chi l'ha prenotato passa la cassa", 200, c)

    # ============ 6) COMPRATO ============
    print("\n[6. comprato]")
    oid = ordine(tre, COMPRA, "creato", 2)
    prova("la fattura viva non conta due volte", 2, riservati(tre))
    sql("UPDATE ordini SET stato='locked' WHERE id=?", oid)
    sql("UPDATE annunci SET quantita=1 WHERE id=?", tre)
    prova("pagato: i pezzi presi non contano piu' come messi da parte", 0,
          riservati(tre))
    giro.run_until_complete(SRV.giro_da_parte())
    prova("il giro la segna «comprata»", "comprata", stato_di(tre, COMPRA))

    # ============ 7) PROMEMORIA E SCADENZA ============
    print("\n[7. il promemoria e la scadenza]")
    adesso = int(time.time())
    sql("UPDATE ferie_da_parte SET paga_entro=? WHERE annuncio_id=? AND "
        "compratore_id=?", adesso + 11 * 3600, uno, ALTRO)
    DETTO.clear()
    giro.run_until_complete(SRV.giro_da_parte())
    giro.run_until_complete(SRV.giro_da_parte())
    prova("il promemoria delle ultime 12 ore, una volta", [
        "⏳ Ultime 12 ore per comprare «Un pezzo solo»: poi i pezzi messi "
        "da parte per te tornano liberi."], detto_a(ALTRO))
    # una fattura nata prima della fine: si aspetta
    adesso = int(time.time())
    ordine(uno, ALTRO, "creato", 1, creato=adesso - 3)
    sql("UPDATE ferie_da_parte SET paga_entro=?, creato=? WHERE "
        "annuncio_id=? AND compratore_id=?", adesso - 1, adesso - 100,
        uno, ALTRO)
    giro.run_until_complete(SRV.giro_da_parte())
    prova("un pagamento in volo si aspetta", "da_pagare",
          stato_di(uno, ALTRO))
    sql("DELETE FROM ordini WHERE annuncio_id=? AND compratore_id=?",
        uno, ALTRO)
    DETTO.clear()
    giro.run_until_complete(SRV.giro_da_parte())
    prova("finite le ore: scaduta", "scaduta", stato_di(uno, ALTRO))
    prova("...con l'avviso", ["📌 La tua prenotazione di «Un pezzo solo» è "
          "scaduta: i pezzi sono tornati liberi."], detto_a(ALTRO))
    prova("...e il pezzo torna libero", 0, riservati(uno))

    # ============ 8) LA PENALITA' ============
    print("\n[8. dalla seconda scaduta, niente piu' prenotazioni li']")
    ferie(True)
    c, d = chiedi(ALTRO, f"/api/listings/{uno}/da-parte", metodo="GET")
    prova("una scaduta: si puo' ancora", (False, True),
          (d.get("bloccato"), d.get("puoi")))
    sql("INSERT INTO ferie_da_parte(annuncio_id, venditore_id, compratore_id,"
        " quantita, stato) VALUES(?,?,?,1,'scaduta')", tre, VENDE, ALTRO)
    c, d = chiedi(ALTRO, f"/api/listings/{uno}/da-parte", {"quantita": 1})
    prova("due scadute: no, con la sua frase", (400, "Hai lasciato scadere "
          "due prenotazioni in questo negozio: qui non puoi più mettere da "
          "parte."), (c, (d or {}).get("detail")))

    # ============ 9) TOGLI, ANNUNCIO TOLTO, NEGOZIO RICHIUSO ============
    print("\n[9. «Togli», l'annuncio tolto, il negozio che richiude]")
    c, d = chiedi(COMPRA, f"/api/listings/{uno}/da-parte", {"quantita": 1})
    prova("Compra mette da parte", 200, c)
    c, d = chiedi(COMPRA, f"/api/listings/{uno}/da-parte", metodo="DELETE")
    prova("«Togli»: via, e il pezzo torna libero", ("tolta", 0, None),
          (stato_di(uno, COMPRA), riservati(uno), d.get("mia")))
    chiedi(COMPRA, f"/api/listings/{uno}/da-parte", {"quantita": 1})
    sql("UPDATE annunci SET stato='rimosso' WHERE id=?", uno)
    DETTO.clear()
    giro.run_until_complete(SRV.giro_da_parte())
    prova("annuncio tolto: la prenotazione decade, con l'avviso",
          ("decaduta", ["📌 «Un pezzo solo» non è più in vendita: la tua "
                        "prenotazione è annullata."]),
          (stato_di(uno, COMPRA), detto_a(COMPRA)))
    quattro = annuncio("Altri barattoli", quantita=4, quantita_max=4)
    chiedi(COMPRA, f"/api/listings/{quattro}/da-parte", {"quantita": 1})
    ferie(False)
    giro.run_until_complete(SRV.giro_da_parte())
    ferie(True)
    giro.run_until_complete(SRV.giro_da_parte())
    r = sql("SELECT stato, paga_entro FROM ferie_da_parte WHERE "
            "annuncio_id=? AND compratore_id=?", quattro, COMPRA)[0]
    prova("il negozio richiude nelle ore: si torna ad aspettare",
          ("prenotata", 0), (r["stato"], r["paga_entro"]))

    # ============ 10) LE PURE ============
    print("\n[10. chi si puo' mettere da parte]")
    con = SRV.db()
    righe = {n: con.execute("SELECT * FROM annunci WHERE id=?", (i,)).fetchone()
             for n, i in (("tre", tre), ("asta", asta), ("uno", uno))}
    con.close()
    prova("l'articolo si, l'asta no, il tolto no", (True, False, False),
          tuple(SRV.da_parte_possibile(righe[n]) for n in ("tre", "asta", "uno")))

    # ============ 11) LE CURE DELLA REVISIONE (14 dic 2026) ============
    print("\n[11. dalla revisione: palio, servizi, carrello, tetto, Libera]")
    sql("UPDATE ferie_da_parte SET stato='tolta' WHERE stato IN "
        "('prenotata','da_pagare')")
    ferie(True)
    adesso = int(time.time())
    # in palio: niente tasto, e la POST dice di no
    palio = annuncio("In palio", quantita=2, quantita_max=2)
    sql("INSERT INTO estrazioni(annuncio_id,venditore_id,modo,aperta_il,"
        "chiude_il,stato) VALUES(?,?,'inviti',?,?,'aperta')",
        palio, VENDE, adesso, adesso + GIORNO)
    c, d = chiedi(COMPRA, f"/api/listings/{palio}/da-parte", metodo="GET")
    c2, _ = chiedi(COMPRA, f"/api/listings/{palio}/da-parte", {"quantita": 1})
    prova("in palio: niente «Mettimelo da parte»", (False, 400),
          (d["puoi"], c2))
    # messo in palio DOPO la prenotazione: decade senza segno
    tardi = annuncio("Palio tardi", quantita=2, quantita_max=2)
    chiedi(ADMIN, f"/api/listings/{tardi}/da-parte", {"quantita": 1})
    sql("INSERT INTO estrazioni(annuncio_id,venditore_id,modo,aperta_il,"
        "chiude_il,stato) VALUES(?,?,'inviti',?,?,'aperta')",
        tardi, VENDE, adesso, adesso + GIORNO)
    giro.run_until_complete(SRV.giro_da_parte())
    prova("messo in palio dopo: decade (non scade)", "decaduta",
          stato_di(tardi, ADMIN))
    # servizi fuori
    serv = annuncio("Un massaggio", consegna="servizio", quantita=3,
                    quantita_max=3)
    c, d = chiedi(COMPRA, f"/api/listings/{serv}/da-parte", metodo="GET")
    prova("i servizi non si mettono da parte", False, d["puoi"])
    # il carrello: chi ha messo da parte il pezzo unico lo compra dal
    # carrello, e il giro lo riconosce
    car = annuncio("Pezzo per il carrello")
    chiedi(COMPRA, f"/api/listings/{car}/da-parte", {"quantita": 1})
    prova("dal carrello i suoi pezzi non lo fermano", (0, 1),
          (riservati(car, per=COMPRA), riservati(car, per=ALTRO)))
    con = SRV.db()
    testa = con.execute(
        "INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,"
        "prezzo_sats,stato,payment_hash,creato,aggiornato,consegna_scelta,"
        "quantita) VALUES(0,?,?,50000,'locked',?,?,?,'spedizione',1)",
        (COMPRA, VENDE, f"set{time.time_ns()}", adesso + 1,
         adesso + 1)).lastrowid
    con.execute("INSERT INTO ordine_righe(ordine_id,annuncio_id,quantita,"
                "unitario_sats,titolo) VALUES(?,?,1,50000,'x')", (testa, car))
    con.commit()
    con.close()
    prova("comprato dal carrello: non conta due volte", 0,
          SRV.da_parte_tenuti(SRV.db(), car))
    giro.run_until_complete(SRV.giro_da_parte())
    prova("...e il giro lo segna «comprata»", "comprata", stato_di(car, COMPRA))
    # il pagamento tardivo: i pezzi suoi non lo fanno rimborsare
    tard = annuncio("Saldo tardivo")
    chiedi(COMPRA, f"/api/listings/{tard}/da-parte", {"quantita": 1})
    lapide = ordine(tard, COMPRA, "annullato")
    con = SRV.db()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (lapide,)).fetchone()
    prova("il saldo tardivo di chi l'aveva messo da parte si vende", "",
          SRV._perche_niente_vendita(con, o))
    con.close()
    # il tetto: 3 pezzi a persona per negozio
    sql("UPDATE ferie_da_parte SET stato='tolta' WHERE stato IN "
        "('prenotata','da_pagare')")
    t1 = annuncio("Tetto uno", quantita=5, quantita_max=5)
    t2 = annuncio("Tetto due", quantita=5, quantita_max=5)
    c1, _ = chiedi(COMPRA, f"/api/listings/{t1}/da-parte", {"quantita": 2})
    c, d = chiedi(COMPRA, f"/api/listings/{t2}/da-parte", metodo="GET")
    c2, e2 = chiedi(COMPRA, f"/api/listings/{t2}/da-parte", {"quantita": 2})
    c3, _ = chiedi(COMPRA, f"/api/listings/{t2}/da-parte", {"quantita": 1})
    prova("tetto 3 a persona per negozio", (200, 1, 400, "In un negozio "
          "puoi mettere da parte al massimo 3 pezzi.", 200),
          (c1, d["tetto"], c2, (e2 or {}).get("detail"), c3))
    c4, _ = chiedi(COMPRA, f"/api/listings/{t1}/da-parte", {"quantita": 3})
    c5, _ = chiedi(COMPRA, f"/api/listings/{t1}/da-parte", {"quantita": 1})
    prova("ritoccare dentro il tetto si', oltre no", (400, 200), (c4, c5))
    # «Libera» di chi vende
    DETTO.clear()
    chiedi(ADMIN, f"/api/listings/{t1}/da-parte", {"quantita": 2})
    c6, _ = chiedi(ALTRO, f"/api/listings/{t1}/da-parte/libera", {})
    c7, d7 = chiedi(VENDE, f"/api/listings/{t1}/da-parte/libera", {})
    prova("«Libera»: solo chi vende, e i pezzi tornano liberi",
          (403, 200, 0, "liberata", "liberata"),
          (c6, c7, d7["messi"], stato_di(t1, COMPRA), stato_di(t1, ADMIN)))
    prova("...chi aveva prenotato riceve il messaggio, senza segno", (
          ["📌 Chi vende ha liberato i pezzi di «Tetto uno» che avevi messo "
           "da parte: la tua prenotazione è annullata."], 0),
          (detto_a(ADMIN), SRV._da_parte_scadute(SRV.db(), VENDE, ADMIN)))
    # la data nella scheda: «fino al 16 dicembre», «fino all'8 dicembre»
    mini = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "miniapp.html"), encoding="utf-8").read()
    prova("«Hai tempo fino al …» (non «fino il»)", True,
          "return `${conArticolo('al', ferieData(ts))} alle" in mini)
    # on-chain partito in tempo, finestra dell'indirizzo chiusa ma ancora
    # in attesa di conferma: in volo, non scaduta (revisione 14 dic)
    con = SRV.db()
    SRV._onchain_prepara_ordini(con)
    adesso = int(time.time())
    con.execute("INSERT INTO onchain_ordini(indirizzo_id,annuncio_id,"
                "compratore_id,venditore_id,quantita,prezzo_sats,margine_sats,"
                "importo_sats,incasso,rimborso,stato,scade,creato,aggiornato) "
                "VALUES(9901,?,?,?,1,50000,0,50000,'x','y','attesa',?,?,?)",
                (t2, COMPRA, VENDE, adesso - 60, adesso - 3000, adesso - 3000))
    con.commit()
    p = {"annuncio_id": t2, "compratore_id": COMPRA, "creato": adesso - 4000,
         "paga_entro": adesso - 30}
    prova("on-chain partito in tempo, finestra chiusa: ancora in volo", True,
          SRV._da_parte_in_volo(con, p, adesso))
    con.execute("UPDATE onchain_ordini SET stato='scaduto' WHERE "
                "indirizzo_id=9901")
    con.commit()
    prova("...e non piu' 'attesa': niente volo", False,
          SRV._da_parte_in_volo(con, p, adesso))
    con.close()
    # unione e cancellazione dell'account
    prova("la cancellazione toglie le sue e anonimizza quelle del negozio",
          (True, True),
          (("ferie_da_parte", "compratore_id") in SRV.CANCELLA_TOGLI,
           ("ferie_da_parte", "venditore_id") in SRV.CANCELLA_ANONIMIZZA))
    con = SRV.db()
    con.execute("INSERT INTO utenti(tg_id, nome, npub, npub_accesso) "
                "VALUES (-77, 'Nostr', 'npub1prova77', 'npub1prova77')")
    con.execute("INSERT INTO utenti(tg_id, nome) VALUES (377, 'Tg')")
    con.execute("INSERT INTO ferie_da_parte(annuncio_id,venditore_id,"
                "compratore_id,quantita,stato,creato) VALUES(?,?,-77,1,"
                "'scaduta',1)", (t2, VENDE))
    con.commit()
    con.close()
    esito = SRV.esegui_fusione(377, -77)
    prova("l'unione degli account porta con se' le prenotazioni",
          (False, 1, 0), (isinstance(esito, str),
           sql("SELECT COUNT(*) AS n FROM ferie_da_parte WHERE "
               "compratore_id=377")[0]["n"],
           sql("SELECT COUNT(*) AS n FROM ferie_da_parte WHERE "
               "compratore_id=-77")[0]["n"]))

    # ============ 12) L'AVVISO A CHI VENDE (14 dic 2026, Andrea) ============
    print("\n[12. chi vende sa quanti pezzi tenere via]")
    sql("UPDATE ferie_da_parte SET stato='tolta' WHERE stato IN "
        "('prenotata','da_pagare')")
    ferie(True)
    av = annuncio("Barattolo di miele", quantita=5, quantita_max=5)
    DETTO.clear()
    chiedi(COMPRA, f"/api/listings/{av}/da-parte", {"quantita": 2})
    chiedi(COMPRA, f"/api/listings/{av}/da-parte", {"quantita": 2})
    chiedi(ADMIN, f"/api/listings/{av}/da-parte", {"quantita": 1})
    chiedi(COMPRA, f"/api/listings/{av}/da-parte", metodo="DELETE")
    chiedi(COMPRA, f"/api/listings/{av}/da-parte", metodo="DELETE")
    chiedi(ADMIN, f"/api/listings/{av}/da-parte", metodo="DELETE")
    prova("a ogni gesto un avviso col totale (niente doppioni)", [
        "📌 U111 ha messo da parte 2 pezzi di «Barattolo di miele». In tutto "
        "su questo annuncio sono messi da parte 2 pezzi.",
        "📌 U999 ha messo da parte 1 pezzo di «Barattolo di miele». In tutto "
        "su questo annuncio sono messi da parte 3 pezzi.",
        "📌 U111 ha tolto i pezzi che aveva messo da parte di «Barattolo di "
        "miele». In tutto su questo annuncio è messo da parte 1 pezzo.",
        "📌 U999 ha tolto i pezzi che aveva messo da parte di «Barattolo di "
        "miele». Su questo annuncio non ci sono più pezzi messi da parte."],
        detto_a(VENDE))

    giro.close()
    print(f"\n{PASSATE} ok, {FALLITE} NO")
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
