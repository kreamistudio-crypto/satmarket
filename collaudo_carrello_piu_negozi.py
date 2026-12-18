# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL CARRELLO CON PIU' NEGOZI (10 dic 2026).

Andrea, 9 dic: il carrello con piu' negozi si', ma SOLO con $₿aratto — un
pagamento solo, e il server lo divide in un ordine per negozio. 10 dic:
«lascia il limite di 3 negozi, ma leva il limite degli articoli».

Si fanno girare le rotte VERE (preventivo, compra, annulla, carrello
salvato), l'incasso vero e la vista del giroconto, su un database
usa-e-getta: due negozi (Anna e Bruno), un terzo e un quarto per i
tetti, e chi compra con la porta di $₿aratto aperta. Le domande:
  · il preventivo somma i negozi al sat, ognuno col suo conto;
  · UNA fattura per la cifra di Mostro, un ordine per negozio, legati
    dal capofila, con le quote che sommano la cifra (l'avanzo diviso in
    proporzione);
  · le cinture: senza $₿aratto, in sats, con un codice, oltre i 3
    negozi, con la cifra fuori misura — nessun ordine e nessuna fattura;
  · un negozio che cade a meta' annulla quelli gia' nati;
  · il giroconto vede il carrello intero sul capofila; l'incasso porta
    con se' i fratelli; l'annullo di uno annulla i fratelli;
  · il carrello salvato con piu' negozi, solo a chi lo puo' pagare.

NON TOCCA NIENTE DI VERO: il config si sostituisce PRIMA dell'import di
server, LNbits e' finto (le fatture si contano), le notifiche si
catturano in una lista.

USO:  python collaudo_carrello_piu_negozi.py
"""

import asyncio
import os
import sqlite3
import sys
import tempfile
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
INVOICES = []       # (sats, expiry) di ogni fattura chiesta
NOTIFICHE = []      # (tg_id, testo)
CAMBIO = 100_000.0  # 1.000 sats = 1 €

COMPRA = {"id": 111, "nome": "Compra", "username": "compra", "admin": False}
ANNA, BRUNO, CARLA, DARIO = 222, 333, 444, 555
AMMESSO = [True]    # la porta di $₿aratto per chi compra
PAGATA = [True]     # cosa dice LNbits finto di ogni fattura
CHI = [COMPRA]


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def avvio():
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-collaudo-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    # (18 dic 2026) i punti di ritiro di qui sono testi di prova: il
    # controllo dei punti InPost veri ha il suo (collaudo_inpost_punti)
    cfg.INPOST_PUNTI_ATTIVO = False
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

    async def invoice_finta(sats, memo, expiry=None, cassaforte="", **k):
        INVOICES.append((int(sats), expiry, memo, cassaforte))
        return {"payment_hash": f"hash{len(INVOICES)}",
                "payment_request": f"lnbc{sats}collaudo{len(INVOICES)}"}

    async def cambio_finto():
        return CAMBIO

    async def pagata_finta(payment_hash, _cassaforte=""):
        return PAGATA[0]

    async def nota_finta(tg_id, testo, *a, **k):
        NOTIFICHE.append((tg_id, testo))

    async def nota_ordine_finta(tg_id, _ordine_id, testo, *a, **k):
        NOTIFICHE.append((tg_id, testo))

    async def zitto(*a, **k):
        return None

    server.crea_invoice_escrow = invoice_finta
    server.cambio_btc_eur = cambio_finto
    server.cambio_noto_ora = lambda valuta="eur": CAMBIO
    server.invoice_pagata = pagata_finta
    server.notifica = nota_finta
    server.notifica_ordine = nota_ordine_finta
    server.polso_ordini_admin = zitto
    server.annuncio_su_nostr = zitto
    server.promo_venduto = zitto
    server.verifica_utente = lambda *a, **k: CHI[0]
    # la porta del giroconto: aperta qui (i segreti veri non ci sono), e la
    # cassaforte del denaro nuovo e' il nodo, come in produzione
    server.giroconto_attivo = lambda: True
    server.via_euro_ammesso = lambda tg: AMMESSO[0]
    server.cassaforte_nuova = lambda: server.CASSAFORTE_NODO
    return db


def chiama(fn, corpo, chi=COMPRA, *args):
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi
    CHI[0] = chi
    return asyncio.run(fn(*args, None) if args else fn(None))


def errore(fn, corpo, chi=COMPRA, *args):
    try:
        return "OK", chiama(fn, corpo, chi, *args)
    except SRV.HTTPException as e:
        return e.status_code, e.detail


def semina():
    """Quattro negozi: Anna (due pezzi da 20.000, spedizione 5.000),
    Bruno (uno da 10.000, spedizione 3.000), Carla e Dario (uno a testa,
    per il tetto dei negozi)."""
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci", "carrello_salvato",
              "via_euro_scambi"):
        try:
            con.execute(f"DELETE FROM {t}")
        except sqlite3.OperationalError:
            pass
    for tg, nome in ((111, "Compra"), (ANNA, "Anna"), (BRUNO, "Bruno"),
                     (CARLA, "Carla"), (DARIO, "Dario")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                    "registrato) VALUES(?,?,?,1)", (tg, nome, f"neg{tg}xx"))
    ids = {}
    for vid, titolo, prezzo, sped in ((ANNA, "Maglietta", 20_000, 5_000),
                                      (ANNA, "Monstera", 20_000, 5_000),
                                      (BRUNO, "Vinile", 10_000, 3_000),
                                      (CARLA, "Lampada", 8_000, 2_000),
                                      (DARIO, "Tazza", 6_000, 2_000)):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,"
            "prezzo_sats,categoria,zona,stato,creato,consegna,quantita,"
            "valuta,condizione,spedizione_sats,foto) "
            "VALUES(?,?,'desc',?,'Altro','Torino (TO)','attivo',1,"
            "'spedizione',3,'sats','buono',?,'[\"cosa.jpg\"]')",
            (vid, titolo, prezzo, sped))
        ids[titolo] = cur.lastrowid
    con.commit()
    con.close()
    INVOICES.clear()
    NOTIFICHE.clear()
    AMMESSO[0] = True
    return ids


def righe(ids, *titoli):
    return [{"annuncio_id": ids[t], "quantita": 1} for t in titoli]


def ordini():
    con = SRV.db()
    con.row_factory = sqlite3.Row
    r = [dict(x) for x in con.execute(
        "SELECT id, venditore_id, prezzo_sats, stato, payment_hash, "
        "carrello_gruppo, fattura_scade, spedizione_sats FROM ordini "
        "ORDER BY id")]
    con.close()
    return r


def prove_pura():
    print("\n[1] LE QUOTE: l'avanzo di Mostro diviso in proporzione")
    q = SRV.quote_negozi
    prova("senza avanzo le quote sono i totali", [45_000, 13_000],
          q([45_000, 13_000], 58_000))
    prova("con 1.000 sats d'avanzo: 775 e 224, il resto al piu' grande",
          [45_776, 13_224], q([45_000, 13_000], 59_000))
    prova("la somma e' sempre la cifra pagata", 59_001,
          sum(q([45_000, 13_000, 1], 59_001)))
    try:
        q([45_000, 13_000], 57_999)
        prova("sotto i totali: ValueError", True, False)
    except ValueError:
        prova("sotto i totali: ValueError", True, True)


def prove_preventivo():
    print("\n[2] IL PREVENTIVO: la somma dei negozi, al sat")
    ids = semina()
    p = chiama(SRV.preventivo_ordine,
               {"righe": righe(ids, "Maglietta", "Monstera", "Vinile")})
    prova("e' il carrello con piu' negozi, una strada sola (a un indirizzo)",
          (True, ["casa"]), (p.get("carrello_negozi"),
                             [s["via"] for s in p["strade"]]))
    prova("i blocchi dei negozi: Anna 40.000 + 5.000, Bruno 10.000 + 3.000",
          [(ANNA, 40_000, 5_000, 45_000), (BRUNO, 10_000, 3_000, 13_000)],
          [(n["venditore_id"], n["articolo_sats"], n["spedizione_sats"],
            n["totale_sats"]) for n in p["negozi"]])
    prova("...e il totale e' la loro somma (3 pezzi)", (58_000, 3, 8_000),
          (p["strade"][0]["totale_sats"], p["quantita"],
           p["strade"][0]["spedizione_sats"]))
    # il negozio da solo (uno_ok) dice lo stesso conto del suo blocco
    solo = asyncio.run(SRV._preventivo_set(
        COMPRA, {"righe": righe(ids, "Vinile")}, uno_ok=True))
    prova("il blocco di Bruno e' il suo set da solo", 13_000,
          [s for s in solo["strade"] if s["via"] == "casa"][0]["totale_sats"])
    AMMESSO[0] = False
    prova("senza $₿aratto: «si paga solo con $₿aratto»",
          (400, SRV.MSG_NEGOZI_SOLO_SBARATTO),
          errore(SRV.preventivo_ordine,
                 {"righe": righe(ids, "Maglietta", "Vinile")}))
    AMMESSO[0] = True
    prova("con un negozio solo e' il set di sempre (niente chiave nuova)",
          None, chiama(SRV.preventivo_ordine,
                       {"righe": righe(ids, "Maglietta", "Monstera")}
                       ).get("carrello_negozi"))


def corpo(ids, *titoli, sats=59_000, **piu):
    return {"righe": righe(ids, *titoli), "consegna": "spedizione",
            "spedizione_via": "casa", "metodo": "giroconto",
            "sats_giroconto": sats, "p2p_ordine": "scambio-abc-123", **piu}


def prove_compra():
    print("\n[3] L'ACQUISTO: una fattura, un ordine per negozio")
    ids = semina()
    r = chiama(SRV.compra, corpo(ids, "Maglietta", "Monstera", "Vinile"))
    o = ordini()
    prova("UNA fattura, per la cifra di Mostro, lunga quanto il giroconto, "
          "sul nodo", [(59_000, SRV.GIROCONTO_FATTURA_SECONDI, "nodo")],
          [(s, e, c) for s, e, _m, c in INVOICES])
    prova("...col memo che orfani.py riconosce", True,
          INVOICES[0][2].startswith("Barattolo escrow set: "))
    prova("due ordini, uno per negozio", [ANNA, BRUNO],
          [x["venditore_id"] for x in o])
    capo = o[0]["id"]
    prova("legati dal capofila (il primo), stessa fattura, fattura lunga",
          True, all(x["carrello_gruppo"] == capo and x["payment_hash"] == "hash1"
                    and x["fattura_scade"] > 0 for x in o))
    prova("le quote: 45.776 ad Anna e 13.224 a Bruno (l'avanzo in "
          "proporzione), somma 59.000", [45_776, 13_224],
          [x["prezzo_sats"] for x in o])
    prova("la risposta parla del capofila e del totale", (capo, 59_000, True),
          (r["ordine_id"], r["prezzo_sats"], r.get("carrello_negozi")))
    prova("...e dice gli ordini nati", [x["id"] for x in o], r.get("ordini"))
    con = SRV.db()
    leg = con.execute("SELECT ordine FROM via_euro_scambi WHERE "
                      "ordine_p2p='scambio-abc-123'").fetchall()
    con.close()
    prova("lo scambio che salda si lega al capofila, una volta", [capo],
          [x[0] for x in leg])

    print("\n[4] IL GIROCONTO E L'INCASSO")
    con = SRV.db()
    con.row_factory = sqlite3.Row
    v = SRV._ordine_della_fattura(con, "hash1")
    con.close()
    prova("il giroconto vede il capofila col prezzo del carrello intero",
          (capo, 59_000, "creato"), (v["id"], v["prezzo_sats"], v["stato"]))
    # (la bolt11 finta non si legge: l'importo lo dice la fattura chiesta)
    leggi_vero = SRV.importo_bolt11
    SRV.importo_bolt11 = lambda b: INVOICES[0][0]
    try:
        prova("...e la fattura dice lo stesso importo: il verdetto e' si'", "",
              SRV._verdetto_giroconto(v, {"sats": 59_000}, 0))
        prova("...ma non coi sats di un negozio solo", "importo diverso dal deposito",
              SRV._verdetto_giroconto(v, {"sats": 45_776}, 0))
    finally:
        SRV.importo_bolt11 = leggi_vero
    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO carrello_salvato(tg_id,venditore_id,"
                "righe,aggiornato) VALUES(111,?,'[]',1)", (BRUNO,))
    con.commit()
    con.close()
    asyncio.run(SRV._incassa_ordine(capo))
    prova("l'incasso del capofila porta con se' il fratello", ["locked", "locked"],
          [x["stato"] for x in ordini()])
    con = SRV.db()
    resta = con.execute("SELECT COUNT(*) FROM carrello_salvato WHERE "
                        "tg_id=111").fetchone()[0]
    con.close()
    prova("...e il carrello salvato se ne va intero", 0, resta)
    vend = [t for tg, t in NOTIFICHE if tg == BRUNO]
    prova("a Bruno (una riga sola) «Hai venduto!», mai «un set di 1»", True,
          bool(vend) and "Hai venduto!" in vend[0] and "set di 1" not in vend[0])


def prove_cinture():
    print("\n[5] LE CINTURE: nessun ordine, nessuna fattura")
    ids = semina()
    casi = [
        ("in sats", {**corpo(ids, "Maglietta", "Vinile"), "metodo": ""},
         (400, SRV.MSG_NEGOZI_SOLO_SBARATTO)),
        ("con un codice sconto",
         corpo(ids, "Maglietta", "Vinile", codice_sconto="ANNA10"),
         (400, SRV.MSG_NEGOZI_SOLO_SBARATTO)),
        ("al punto di ritiro",
         corpo(ids, "Maglietta", "Vinile", spedizione_via="punto"),
         (400, "Il set non prevede questa modalità di consegna")),
        ("con la cifra sotto il conto",
         corpo(ids, "Maglietta", "Vinile", sats=37_999),
         (409, "Giroconto: cifra fuori misura")),
        ("oltre i 3 negozi",
         corpo(ids, "Maglietta", "Vinile", "Lampada", "Tazza", sats=80_000),
         (400, "Al massimo 3 negozi in un carrello")),
    ]
    for nome, c, atteso in casi:
        prova(f"{nome}: {atteso[1]}", atteso, errore(SRV.compra, c))
    AMMESSO[0] = False
    # (la porta di sempre del giroconto in compra() lo ferma per prima)
    prova("senza $₿aratto: no", (400, "Giroconto non disponibile"),
          errore(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000)))
    AMMESSO[0] = True
    prova("...e nessun ordine ne' fattura e' nato", (0, 0),
          (len(ordini()), len(INVOICES)))
    prova("tre negozi si': tre ordini", 3,
          len(chiama(SRV.compra, corpo(ids, "Maglietta", "Vinile", "Lampada",
                                       sats=48_500))["ordini"]))

    print("\n[6] UN NEGOZIO CHE CADE A META' annulla quelli gia' nati")
    ids = semina()
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='venduto', quantita=0 WHERE id=?",
                (ids["Vinile"],))
    con.commit()
    con.close()
    # il preventivo lo vede subito (il primo giro): 404 col nome
    st, det = errore(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000))
    prova("il pezzo sparito prima: no col nome, niente fattura", (404, True, 0),
          (st, "Vinile" in det, len(INVOICES)))
    # ...e dopo la fattura (lo stock se ne va fra i due giri): il primo
    # ordine nato si annulla
    ids = semina()
    vero = SRV._compra_set
    giri = []

    async def ladro(user, d, gruppo=None):
        giri.append(1)
        if len(giri) == 2:
            c2 = SRV.db()
            c2.execute("UPDATE annunci SET quantita=0, stato='venduto' "
                       "WHERE id=?", (ids["Vinile"],))
            c2.commit()
            c2.close()
        return await vero(user, d, gruppo)
    SRV._compra_set = ladro
    try:
        st, _det = errore(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000))
    finally:
        SRV._compra_set = vero
    prova("il secondo negozio cade: no, e il primo ordine e' annullato",
          (True, ["annullato"]), (st != "OK", [x["stato"] for x in ordini()]))


def prove_annullo():
    print("\n[7] L'ANNULLO DI UNO annulla i fratelli (la fattura e' una)")
    ids = semina()
    PAGATA[0] = False
    chiama(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000))
    o = ordini()
    chiama(SRV.annulla_ordine, {}, COMPRA, o[1]["id"])
    prova("annullato il secondo, cade anche il capofila",
          ["annullato", "annullato"], [x["stato"] for x in ordini()])
    ids = semina()
    chiama(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000))
    o = ordini()
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE id=?", (o[1]["id"],))
    con.commit()
    con.row_factory = sqlite3.Row
    v = SRV._ordine_della_fattura(con, o[0]["payment_hash"])
    con.close()
    prova("un fratello che non aspetta piu': il giroconto dice no",
          "ordine in stato annullato",
          SRV._verdetto_giroconto(v, {"sats": 59_000}, 0))
    ids = semina()
    chiama(SRV.compra, corpo(ids, "Maglietta", "Vinile", sats=38_000))
    o = ordini()
    con = SRV.db()
    con.execute("UPDATE ordini SET invoice='' WHERE id=?", (o[0]["id"],))
    con.commit()
    con.close()
    prova("«Paga ora» su un ordine del carrello: no (la fattura e' di tutti)",
          (400, 1), (errore(SRV.nuova_fattura_ordine, {}, COMPRA, o[0]["id"])[0],
                     len(INVOICES)))
    PAGATA[0] = True


def prove_salvato():
    print("\n[8] IL CARRELLO SALVATO con piu' negozi")
    ids = semina()
    corpo_s = {"tg_id": 111, "venditore_id": BRUNO,
               "righe": [{"annuncio_id": ids["Maglietta"], "quantita": 1},
                         {"annuncio_id": ids["Vinile"], "quantita": 2}]}
    r = chiama(SRV.salva_carrello, corpo_s)
    con = SRV.db()
    riga = con.execute("SELECT venditore_id FROM carrello_salvato WHERE "
                       "tg_id=111").fetchone()
    con.close()
    prova("chi ha $₿aratto salva due negozi; la colonna dice quello guardato",
          (True, BRUNO), (r.get("salvato"), riga[0] if riga else None))
    AMMESSO[0] = False
    prova("senza $₿aratto: un venditore alla volta, come sempre",
          (400, "Il carrello è di un venditore alla volta"),
          errore(SRV.salva_carrello, corpo_s))
    AMMESSO[0] = True
    quattro = {"tg_id": 111, "righe": [
        {"annuncio_id": ids[t], "quantita": 1}
        for t in ("Maglietta", "Vinile", "Lampada", "Tazza")]}
    prova("...e mai oltre i 3 negozi", 400,
          errore(SRV.salva_carrello, quattro)[0])
    prova("il tetto delle righe e' tecnico: 100", 100, SRV.MAX_RIGHE_SET)


def main():
    db = avvio()
    print(__doc__.strip().splitlines()[0])
    print(f"  database usa-e-getta: {db}")
    prove_pura()
    prove_preventivo()
    prove_compra()
    prove_cinture()
    prove_annullo()
    prove_salvato()
    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
