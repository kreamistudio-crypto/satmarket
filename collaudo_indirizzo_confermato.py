# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELLA CONFERMA DELL'INDIRIZZO (13 ott 2026, cantiere
«indirizzo-giusto», primo push).

IL CASO: chi compra sbaglia l'indirizzo, il pacco torna indietro, e le
spese di spedizione restavano sempre a chi vende. Il primo passo e'
far dire a chi compra, prima di pagare, «Ho controllato l'indirizzo:
se è sbagliato, le spese di spedizione restano a mio carico» — e
conservare QUANDO l'ha detto, cosi' il moderatore lo legge in disputa.
Insieme, il nome: la via non e' piu' «a casa» ma «a un indirizzo».

`prove.py` difende la forma e fa girare i giudici della pagina. Questo
script fa girare la cosa VERA — database, rotte, fatture contate — e
risponde alle domande su cui il push si regge:

  · la conferma si SALVA con l'ordine (mono e carrello), come data;
  · NESSUNA VENDITA SI BLOCCA: una pagina rimasta aperta, che la
    casella non ce l'ha, compra lo stesso — e l'ordine dice «nessuna
    conferma», che e' la verita';
  · la conferma SEGUE L'INDIRIZZO: riscritto senza rispuntare torna a
    zero, dalla cassa (la ripresa) come dal campo dentro l'ordine;
  · solo `True` e solo CON un indirizzo: ne' una stringa, ne' la via
    punto, ne' il ritiro;
  · in disputa il moderatore riceve il FATTO e la data, nella nota e
    nella sua lista — e MAI l'indirizzo;
  · a ordine chiuso l'indirizzo si cancella e la conferma RESTA (e' un
    fatto, non un dato personale);
  · gli avvisi e i rifiuti dicono «a un indirizzo», mai «a casa».

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server, LNbits non viene mai chiamato (le fatture si
contano), le notifiche si registrano invece di partire. Gira senza
rete, ed e' cosi' che gira nella gabbia della CI.

USO:  python collaudo_indirizzo_confermato.py
"""

import asyncio
import os
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
INVOICES = []
DETTI = []      # (a chi, testo): le notifiche alle persone
ADMIN = []      # (testo, argomento): quel che arriva ai moderatori

CAMBIO = 100_000.0
UTENTE = {"id": 111, "nome": "Compra", "username": "compra", "admin": False}

CASA = {"nome": "Mario Rossi", "via": "Via Garibaldi 17", "cap": "27100",
        "citta": "Pavia", "provincia": "PV", "telefono": "3330000000"}
ALTRA = dict(CASA, via="Corso Cavour 3")


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def alza(nome, fn, dentro=""):
    global PASSATE, FALLITE
    try:
        fn()
    except Exception as e:
        codice = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        if codice == 400 and (not dentro or dentro.lower() in testo.lower()):
            PASSATE += 1
            print(f"  ✓ {nome}")
            return
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso 400 con {dentro!r}"
              f"\n      avuto:  {codice} {testo!r}")
        return
    FALLITE += 1
    print(f"  ✗ {nome}\n      atteso un rifiuto, non e' arrivato")


def avvio():
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-indirizzo-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    # i segnaposto del config d'esempio: lo scanner dei segreti in CI
    # cerca queste chiavi per NOME e lascia passare solo INCOLLA_QUI
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    # (18 dic 2026) i punti di ritiro di qui sono testi di prova: il
    # controllo dei punti InPost veri ha il suo (collaudo_inpost_punti)
    cfg.INPOST_PUNTI_ATTIVO = False
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    cfg.PROTEZIONE_PERCENTO = 0
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def invoice_finta(sats, memo, expiry=None, cassaforte=""):
        INVOICES.append(int(sats))
        return {"payment_hash": f"hash{len(INVOICES)}",
                "payment_request": f"lnbc{sats}collaudo{len(INVOICES)}"}

    async def cambio_finto():
        return CAMBIO

    async def zitta(*a, **k):
        return None

    async def mai_pagata(_hash, _cassaforte=""):
        return False

    async def detta(chi, testo, *a, **k):
        DETTI.append((chi, testo))

    async def ai_moderatori(testo, *a, **k):
        ADMIN.append((testo, k.get("argomento", "")))

    server.crea_invoice_escrow = invoice_finta
    server.invoice_pagata = mai_pagata
    server.cambio_btc_eur = cambio_finto
    server.notifica = detta
    server.notifica_admin = ai_moderatori
    server.premia_distintivi = zitta
    server.premia_xp = zitta
    server.polso_ordini_admin = zitta
    server.verifica_utente = lambda *a, **k: UTENTE
    return db


def come(tg_id, admin=False):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "username": f"u{tg_id}",
        "admin": admin}


def chiama(fn, corpo):
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi
    return asyncio.run(fn(None))


def esegui(fn, *args, corpo=None):
    if corpo is not None:
        async def leggi(_req):
            return corpo
        SRV.leggi_json = leggi
    return asyncio.run(fn(*args))


def semina():
    """Un venditore con InPost (cosi' la via punto c'e', e si prova che
    la conferma li' non entra) e tre annunci che si spediscono."""
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci"):
        con.execute(f"DELETE FROM {t}")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "spedizionieri,spedizioniere) "
                "VALUES(222,'Vende','neg22222',1,'|InPost|','InPost')")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato)"
                " VALUES(111,'Compra','neg11111',1)")
    ids = []
    for titolo, consegna in (("Cosa", "spedizione"), ("Altra", "spedizione"),
                             ("Terza", "entrambe")):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "spedizione_sats) VALUES(222,?,'desc',30000,'Altro',"
            "'Torino (TO)','attivo',1,?,9,'sats','buono',4000)",
            (titolo, consegna))
        ids.append(cur.lastrowid)
    con.commit()
    con.close()
    come(111)
    return ids


def a_indirizzo(aid, indirizzo=CASA, **extra):
    """L'acquisto verso un indirizzo. La conferma si passa esplicita:
    `indirizzo_confermato=True` e' la casella spuntata."""
    come(111)
    corpo = {"annuncio_id": aid, "quantita": 1, "consegna": "spedizione",
             "spedizione_via": "casa", "indirizzo": dict(indirizzo)}
    corpo.update(extra)
    return chiama(SRV.compra, corpo)


def riga(oid):
    con = SRV.db()
    r = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    con.close()
    return r


def tocca(oid, **campi):
    con = SRV.db()
    con.execute("UPDATE ordini SET " + ", ".join(f"{k}=?" for k in campi)
                + " WHERE id=?", tuple(campi.values()) + (oid,))
    con.commit()
    con.close()


def recente(ts):
    return bool(ts) and abs(int(time.time()) - int(ts)) < 120


# ---------------------------------------------------------------
def prove_cassa():
    print("\n── ALLA CASSA: la casella spuntata si salva con l'ordine ──")
    a1, a2, a3 = semina()
    r = a_indirizzo(a1, indirizzo_confermato=True)
    o = riga(r["ordine_id"])
    prova("l'ordine nasce, verso un indirizzo", ("spedizione", 0, True),
          (o["consegna_scelta"], o["via_punto"], bool(o["indirizzo"])))
    prova("...e porta la DATA della conferma", True,
          recente(o["indirizzo_confermato_il"]))

    # NESSUNA VENDITA SI BLOCCA: la pagina rimasta aperta da prima
    prima = len(INVOICES)
    r = a_indirizzo(a2)
    o = riga(r["ordine_id"])
    prova("senza la casella (una pagina di prima) si compra lo stesso",
          True, bool(r.get("ordine_id")) and len(INVOICES) == prima + 1)
    prova("...e l'ordine dice la verita': nessuna conferma", 0,
          o["indirizzo_confermato_il"])

    # solo True, solo il gesto
    semina()
    con = SRV.db()
    aid = con.execute("SELECT id FROM annunci ORDER BY id").fetchone()[0]
    con.close()
    for finto in ("true", 1, "si", {"ok": True}):
        r = a_indirizzo(aid, indirizzo_confermato=finto)
        prova(f"{finto!r} non e' una casella spuntata", 0,
              riga(r["ordine_id"])["indirizzo_confermato_il"])
        tocca(r["ordine_id"], stato="annullato")


def prove_carrello_e_altre_vie():
    print("\n── IL CARRELLO, E LE VIE DOVE LA CONFERMA NON ENTRA ──")
    a1, a2, a3 = semina()
    come(111)
    r = chiama(SRV.compra, {
        "righe": [{"annuncio_id": a1, "quantita": 1},
                  {"annuncio_id": a2, "quantita": 1}],
        "consegna": "spedizione", "spedizione_via": "casa",
        "indirizzo": dict(CASA), "indirizzo_confermato": True})
    prova("dal carrello la conferma si salva uguale", True,
          recente(riga(r["ordine_id"])["indirizzo_confermato_il"]))
    r = chiama(SRV.compra, {
        "righe": [{"annuncio_id": a1, "quantita": 1},
                  {"annuncio_id": a2, "quantita": 1}],
        "consegna": "spedizione", "spedizione_via": "casa",
        "indirizzo": dict(ALTRA)})
    prova("...e senza casella il carrello nasce lo stesso, a zero", 0,
          riga(r["ordine_id"])["indirizzo_confermato_il"])
    # la via PUNTO non ha un indirizzo da confermare
    r = chiama(SRV.compra, {
        "annuncio_id": a1, "quantita": 1, "consegna": "spedizione",
        "spedizione_via": "punto", "tipo_punto": "locker",
        "punto_ritiro": "Locker InPost Via Verdi 3",
        "indirizzo_confermato": True})
    o = riga(r["ordine_id"])
    prova("verso un punto di ritiro la conferma non entra", (1, 0),
          (o["via_punto"], o["indirizzo_confermato_il"]))
    # e nemmeno il ritiro in zona
    r = chiama(SRV.compra, {"annuncio_id": a3, "quantita": 1,
                            "consegna": "ritiro",
                            "indirizzo_confermato": True})
    prova("...e sul ritiro in zona nemmeno", 0,
          riga(r["ordine_id"])["indirizzo_confermato_il"])


def prove_ripresa():
    print("\n── LA RIPRESA: la conferma segue l'indirizzo che si riscrive ──")
    a1, _, _ = semina()
    prima = len(INVOICES)
    r1 = a_indirizzo(a1)                       # primo tocco, senza casella
    r2 = a_indirizzo(a1, indirizzo_confermato=True)   # poi la spunta
    prova("il secondo tocco su «Paga» riprende lo STESSO ordine",
          (r1["ordine_id"], 1), (r2["ordine_id"], len(INVOICES) - prima))
    prova("...e la spunta arrivata dopo si salva", True,
          recente(riga(r1["ordine_id"])["indirizzo_confermato_il"]))
    r3 = a_indirizzo(a1, indirizzo=ALTRA)      # corregge, non rispunta
    prova("corretto l'indirizzo senza rispuntare: la conferma torna a "
          "zero (parlava di un altro indirizzo)",
          (r1["ordine_id"], 0),
          (r3["ordine_id"],
           riga(r1["ordine_id"])["indirizzo_confermato_il"]))


def codice_di(fn):
    """Lo status di un rifiuto (409 compreso, che `alza` non conosce),
    o None se la chiamata passa."""
    try:
        fn()
    except Exception as e:
        return getattr(e, "status_code", None)
    return None


def prove_dall_ordine():
    print("\n── DENTRO L'ORDINE: il primo si scrive, il cambio si CHIEDE ──")
    # (2 dic 2026, richiesta di Andrea) un indirizzo gia' scritto non si
    # riscrive piu' da solo: chi compra chiede, chi vende accetta o
    # rifiuta — se il pacco e' gia' partito, un cambio muto e' un pacco
    # perso.
    a1, _, _ = semina()
    oid = a_indirizzo(a1, indirizzo_confermato=True)["ordine_id"]
    tocca(oid, stato="locked", indirizzo_confermato_il=1000)
    come(111)
    alza("riscrivere dalla rotta di prima si rifiuta, e indica la strada",
         lambda: esegui(SRV.indica_indirizzo, oid, None, "", "",
                        corpo={"indirizzo": dict(ALTRA),
                               "indirizzo_confermato": True}),
         "chiedi al venditore")
    DETTI.clear()
    r = esegui(SRV.chiedi_cambio_indirizzo, oid, None, "", "",
               corpo={"indirizzo": dict(ALTRA),
                      "indirizzo_confermato": True})
    o = riga(oid)
    prova("la richiesta nasce, e l'indirizzo NON cambia", (True, 1000, 0),
          (recente(o["indirizzo_proposto_il"]), o["indirizzo_confermato_il"],
           o["indirizzo_correzioni"]))
    prova("...cifrata come l'indirizzo (il trasporto di casa)", True,
          o["indirizzo_proposto"].startswith(("plain:", "gAAAA")))
    prova("...e la risposta porta il quando alla pagina",
          o["indirizzo_proposto_il"], r.get("indirizzo_proposto_il"))
    prova("al venditore l'avviso dice «chiede» e «accetti», senza "
          "l'indirizzo", (True, True, False),
          (len(DETTI) == 1 and DETTI[0][0] == 222,
           "chiede di cambiare" in (DETTI[0][1] if DETTI else "")
           and "accetti" in (DETTI[0][1] if DETTI else ""),
           "Cavour" in (DETTI[0][1] if DETTI else "")))
    come(222)
    letto = esegui(SRV.leggi_indirizzo, oid, "", "")
    prova("chi vende legge il vecchio E il nuovo",
          ("Via Garibaldi 17", "Corso Cavour 3"),
          (letto["campi"]["via"], (letto.get("proposta") or {}).get("via")))
    come(999)
    prova("l'estraneo non risponde, e non impara niente", 400,
          codice_di(lambda: esegui(SRV.rispondi_cambio_indirizzo, oid, None,
                                   "", "", corpo={"accetta": True,
                                   "proposta_il": letto["proposta_il"]})))
    come(111)
    prova("...e nemmeno chi compra accetta da se'", 400,
          codice_di(lambda: esegui(SRV.rispondi_cambio_indirizzo, oid, None,
                                   "", "", corpo={"accetta": True,
                                   "proposta_il": letto["proposta_il"]})))
    # chi compra la corregge mentre chi vende sta leggendo
    esegui(SRV.chiedi_cambio_indirizzo, oid, None, "", "",
           corpo={"indirizzo": dict(ALTRA, cap="27011"),
                  "indirizzo_confermato": True})
    come(222)
    prova("il si' a una richiesta mai letta: 409, e niente cambia",
          (409, "Via Garibaldi 17"),
          (codice_di(lambda: esegui(SRV.rispondi_cambio_indirizzo, oid, None,
                                    "", "", corpo={"accetta": True,
                                    "proposta_il": letto["proposta_il"]})),
           esegui(SRV.leggi_indirizzo, oid, "", "")["campi"]["via"]))
    letto = esegui(SRV.leggi_indirizzo, oid, "", "")
    DETTI.clear()
    esegui(SRV.rispondi_cambio_indirizzo, oid, None, "", "",
           corpo={"accetta": True, "proposta_il": letto["proposta_il"]})
    o = riga(oid)
    nuovo = esegui(SRV.leggi_indirizzo, oid, "", "")
    prova("accettato: l'indirizzo e' il nuovo, la richiesta sparisce",
          ("Corso Cavour 3", "27011", 0, "", False),
          (nuovo["campi"]["via"], nuovo["campi"]["cap"],
           o["indirizzo_proposto_il"], o["indirizzo_proposto"],
           "proposta" in nuovo))
    prova("...la correzione si conta e timbra, la conferma e' quella "
          "della richiesta", (1, True, True),
          (o["indirizzo_correzioni"], recente(o["indirizzo_corretto_il"]),
           recente(o["indirizzo_confermato_il"])))
    prova("...e chi compra riceve l'avviso", True,
          len(DETTI) == 1 and DETTI[0][0] == 111
          and "accettato" in DETTI[0][1])
    # a pacco partito: la richiesta si puo' fare, il no resta possibile
    tocca(oid, stato="shipped")
    come(111)
    esegui(SRV.chiedi_cambio_indirizzo, oid, None, "", "",
           corpo={"indirizzo": dict(CASA), "indirizzo_confermato": True})
    prova("da 'shipped' si chiede ancora, e l'avviso lo dice", True,
          "già spedito" in DETTI[-1][1])
    come(222)
    letto = esegui(SRV.leggi_indirizzo, oid, "", "")
    DETTI.clear()
    esegui(SRV.rispondi_cambio_indirizzo, oid, None, "", "",
           corpo={"accetta": False, "proposta_il": letto["proposta_il"]})
    o = riga(oid)
    prova("rifiutato: resta l'indirizzo di prima, il no si conta",
          ("Corso Cavour 3", 1, 1, ""),
          (esegui(SRV.leggi_indirizzo, oid, "", "")["campi"]["via"],
           o["indirizzo_correzioni"], o["indirizzo_rifiuti"],
           o["indirizzo_proposto"]))
    prova("...e chi compra lo sa", True,
          len(DETTI) == 1 and DETTI[0][0] == 111
          and "non ha accettato" in DETTI[0][1])
    # a ordine chiuso la proposta appesa se ne va, resta il quando
    come(111)
    esegui(SRV.chiedi_cambio_indirizzo, oid, None, "", "",
           corpo={"indirizzo": dict(CASA), "indirizzo_confermato": True})
    tocca(oid, stato="delivered")
    SRV.pulisci_indirizzi()
    o = riga(oid)
    prova("consegnato: la scopa toglie la proposta, il quando resta",
          ("", True), (o["indirizzo_proposto"],
                       o["indirizzo_proposto_il"] > 0))
    alza("...e da li' non si chiede piu' niente",
         lambda: esegui(SRV.chiedi_cambio_indirizzo, oid, None, "", "",
                        corpo={"indirizzo": dict(CASA)}),
         "Operazione non permessa")
    # i rifiuti parlano col nome nuovo, sull'ordine ancora senza
    a1, a2, _ = semina()
    oid_v = a_indirizzo(a2, indirizzo={})["ordine_id"]
    tocca(oid_v, stato="locked")
    come(111)
    alza("un campo che manca si chiede col nome nuovo",
         lambda: esegui(SRV.indica_indirizzo, oid_v, None, "", "",
                        corpo={"indirizzo": dict(CASA, cap="")}),
         "Per la spedizione a un indirizzo serve anche")
    esegui(SRV.indica_indirizzo, oid_v, None, "", "",
           corpo={"indirizzo": dict(CASA)})
    prova("la PRIMA volta si scrive e basta (pagina di prima: conferma "
          "a zero)", (True, 0),
          (riga(oid_v)["indirizzo_il"] > 0,
           riga(oid_v)["indirizzo_confermato_il"]))
    oid_p = chiama(SRV.compra, {
        "annuncio_id": a1, "quantita": 1, "consegna": "spedizione",
        "spedizione_via": "punto", "tipo_punto": "locker",
        "punto_ritiro": "Locker InPost Via Verdi 3"})["ordine_id"]
    tocca(oid_p, stato="locked")
    alza("...e su un ordine verso un punto il rifiuto pure",
         lambda: esegui(SRV.indica_indirizzo, oid_p, None, "", "",
                        corpo={"indirizzo": dict(CASA)}),
         "non è una spedizione a un indirizzo")
    # DAL PUNTO DI RITIRO A CASA (4 dic 2026, dal campo): fino a ieri
    # qui c'era un 400 «non è una spedizione a un indirizzo» anche per
    # il cambio, ed era proprio il muro del caso vero — le due parti
    # d'accordo per la casa, e «Segna come spedito» che voleva InPost.
    # Adesso il cambio su un ordine col punto E' la richiesta di casa:
    # col si' di chi vende l'ordine diventa una spedizione a un
    # indirizzo, e il corriere torna libero.
    come(222)
    alza("dal punto: col corriere fuori rete chi vende e' fermato, e la "
         "frase gli dice cosa chiedere",
         lambda: esegui(SRV.segna_spedito, oid_p, None, "", "",
                        corpo={"corriere": "BRT", "tracking": "1234567890"}),
         "Preferisco riceverlo a un indirizzo")
    come(111)
    DETTI.clear()
    r = esegui(SRV.chiedi_cambio_indirizzo, oid_p, None, "", "",
               corpo={"indirizzo": dict(CASA), "indirizzo_confermato": True})
    o = riga(oid_p)
    prova("chi compra chiede la casa: la richiesta nasce, il punto resta",
          (True, 1, ""), (recente(r.get("indirizzo_proposto_il")),
                          o["via_punto"], o["indirizzo"]))
    prova("...e chi vende riceve l'avviso della casa, senza l'indirizzo",
          (True, True, False),
          (len(DETTI) == 1 and DETTI[0][0] == 222,
           "a un indirizzo invece che al punto" in (DETTI[0][1] if DETTI else ""),
           "Garibaldi" in (DETTI[0][1] if DETTI else "")))
    come(222)
    letto = esegui(SRV.leggi_indirizzo, oid_p, "", "")
    prova("chi vende legge la richiesta", "Via Garibaldi 17",
          (letto.get("proposta") or {}).get("via"))
    DETTI.clear()
    esegui(SRV.rispondi_cambio_indirizzo, oid_p, None, "", "",
           corpo={"accetta": True, "proposta_il": letto["proposta_il"]})
    o = riga(oid_p)
    prova("accettato: l'ordine e' una spedizione a un indirizzo, il punto "
          "resta scritto", (0, True, True, "Locker InPost Via Verdi 3"),
          (o["via_punto"], recente(o["indirizzo_il"]),
           recente(o["punto_a_casa_il"]), o["punto_ritiro"]))
    prova("...e chi compra lo sa", True,
          len(DETTI) == 1 and DETTI[0][0] == 111
          and "arriva all'indirizzo che hai indicato" in DETTI[0][1])
    esegui(SRV.segna_spedito, oid_p, None, "", "",
           corpo={"corriere": "BRT", "tracking": "1234567890"})
    o = riga(oid_p)
    prova("...e adesso «Segna come spedito» accetta il corriere vero",
          ("shipped", "BRT"), (o["stato"], o["corriere"]))
    prova("...e il pacco va a quell'indirizzo",
          "Via Garibaldi 17",
          esegui(SRV.leggi_indirizzo, oid_p, "", "")["campi"]["via"])


def nota_disputa(oid):
    """Apre la disputa e rende la nota che arriva ai moderatori."""
    ADMIN.clear()
    come(111)
    esegui(SRV.apri_disputa, oid, "", "")
    return " || ".join(t for t, arg in ADMIN if arg == "dispute")


def prove_disputa():
    print("\n── IN DISPUTA: cosa legge il moderatore ──")
    a1, a2, _ = semina()
    oid = a_indirizzo(a1, indirizzo_confermato=True)["ordine_id"]
    tocca(oid, stato="shipped", corriere="BRT", tracking="123")
    nota = nota_disputa(oid)
    prova("la nota arriva ai moderatori", True, bool(nota))
    prova("...col nome nuovo della via", (True, False),
          ("Spedizione a un INDIRIZZO" in nota, "a CASA" in nota))
    prova("...e il FATTO della conferma, con la data", True,
          "L'acquirente lo ha CONFERMATO il " in nota)
    prova("...e le parole che ha sottoscritto", True,
          "le spese di spedizione restano a mio carico" in nota)
    prova("...ma MAI l'indirizzo", (False, False),
          ("Garibaldi" in nota, "27100" in nota))

    oid2 = a_indirizzo(a2)["ordine_id"]          # senza casella
    tocca(oid2, stato="shipped", corriere="BRT", tracking="456")
    # (2 dic 2026) un cambio chiesto e mai accettato: il moderatore lo
    # deve sapere, perche' e' proprio il caso del pacco «sbagliato»
    come(111)
    esegui(SRV.chiedi_cambio_indirizzo, oid2, None, "", "",
           corpo={"indirizzo": dict(ALTRA)})
    nota2 = nota_disputa(oid2)
    prova("il cambio chiesto e mai accettato arriva come FATTO", (True, False),
          ("richiesta di cambio dell'acquirente IN ATTESA" in nota2,
           "Cavour" in nota2))
    prova("senza conferma la nota lo dice, e dice perche' puo' mancare",
          (True, True),
          ("NESSUNA conferma dell'acquirente" in nota2,
           "non la chiedevano" in nota2))
    prova("...e non la inventa", False, "CONFERMATO" in nota2)

    come(999, admin=True)
    mio = {r["id"]: r for r in SRV.miei_ordini(0, "", "")}
    prova("nella sua lista l'admin trova la data della conferma", True,
          recente(mio.get(oid, {}).get("indirizzo_confermato_il")))
    prova("...e lo zero dell'ordine senza conferma", 0,
          mio.get(oid2, {}).get("indirizzo_confermato_il"))
    prova("...ma l'indirizzo non c'e', per nessuno dei due",
          (False, False),
          ("indirizzo" in mio.get(oid, {}), "indirizzo" in mio.get(oid2, {})))
    come(111)
    c = {r["id"]: r for r in SRV.miei_ordini(0, "", "")}
    prova("chi ha comprato riceve la sua data (la pagina la sa)", True,
          recente(c.get(oid, {}).get("indirizzo_confermato_il")))


def prove_scopa():
    print("\n── A ORDINE CHIUSO: l'indirizzo si cancella, la conferma no ──")
    a1, _, _ = semina()
    oid = a_indirizzo(a1, indirizzo_confermato=True)["ordine_id"]
    conf = riga(oid)["indirizzo_confermato_il"]
    # chiuso da tempo: la scopa lo deve prendere
    vecchio = int(time.time()) - 400 * 86400
    tocca(oid, stato="released", aggiornato=vecchio)
    SRV.pulisci_indirizzi()
    o = riga(oid)
    prova("la scopa ha cancellato l'indirizzo", ("", True),
          (o["indirizzo"], o["indirizzo_purgato_il"] > 0))
    prova("...e la conferma e' rimasta: e' un fatto, non un dato "
          "personale", conf, o["indirizzo_confermato_il"])


def prove_avvisi():
    print("\n── GLI AVVISI AL VENDITORE: «a un indirizzo», mai «a casa» ──")
    a1, _, _ = semina()
    oid = a_indirizzo(a1, indirizzo_confermato=True)["ordine_id"]
    DETTI.clear()
    asyncio.run(SRV._incassa_ordine(oid))
    al_venditore = " || ".join(t for chi, t in DETTI if chi == 222)
    prova("il «Hai venduto!» dice la via col nome nuovo", (True, False),
          ("spedizione a un indirizzo" in al_venditore,
           "spedizione a casa" in al_venditore
           or "a\ncasa" in al_venditore))
    prova("...e l'indirizzo nel messaggio non c'e'", False,
          "Garibaldi" in al_venditore)
    prova("l'ordine e' pagato e la conferma e' ancora li'", ("locked", True),
          (riga(oid)["stato"],
           recente(riga(oid)["indirizzo_confermato_il"])))


def main():
    db = avvio()
    print("=" * 66)
    print("COLLAUDO DELLA CONFERMA DELL'INDIRIZZO — db usa-e-getta")
    print("=" * 66)
    prove_cassa()
    prove_carrello_e_altre_vie()
    prove_ripresa()
    prove_dall_ordine()
    prove_disputa()
    prove_scopa()
    prove_avvisi()
    print("\n" + "=" * 66)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 66)
    try:
        os.remove(db)
    except OSError:
        pass
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
