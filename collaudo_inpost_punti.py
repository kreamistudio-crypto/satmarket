"""I PUNTI INPOST VERI — il giro del server (cantiere inpost-punti-veri,
18 dic 2026, dal caso dell'ordine #328: un locker scritto a mano che non
esisteva; decisione di Andrea «Controllo vero con InPost», piano e testi
approvati).

Qui gira il SERVER VERO (`inpost_punto_reso`, `inpost_cerca`,
`inpost_punto_vero`, la rotta /api/punti-inpost/cerca, `compra` e
`indica_punto_ritiro`) su un database usa-e-getta. Finta e' solo la
porta verso fuori, `_inpost_chiedi`: l'elenco finto ha la FORMA di
quello vero (letto il 18 dic 2026 da api-it-points.easypack24.net:
`items` coi punti, `name`, `status`, `type`, `address.line1/line2`;
404 «point_not_found» per un codice che non c'e'). Niente esce dal
computer.

  1. le parti pure: il punto reso (solo «Operating», tipo dal `type`,
     testo composto da noi), i codici trovati nel testo;
  2. la ricerca: CAP o citta', solo punti accesi, il tetto, InPost giu';
  3. la rotta: 404 a leva spenta, 503 col testo approvato, il freno;
  4. il giudice: testo ricomposto, tipo vero, 400 per il punto che non
     c'e' o e' spento, InPost giu' = passa com'e', la memoria, al piu'
     tre codici, leva spenta = com'era;
  5. «Paga»: il locker inventato non fa nascere l'ordine, quello vero
     nasce col testo e il tipo di InPost; Poste non si controlla; lo
     stesso dal carrello di un negozio (`_compra_set`);
  6. «Salva il punto» dentro l'ordine: stesso giudice, e se intanto
     l'ordine e' partito il 409 (la condizione nella WHERE);
  7. le proposte di chi vende («Questo punto non va bene»): stesso
     giudice, ricomposte e senza doppioni, e lo stesso 409;
  8. la revisione della promozione: l'ultimo guasto ricordato, la
     domanda di prova senza codice, il tetto della memoria, il freno
     dei controlli, «altri» quando l'elenco si ferma a 20.

USO:  python collaudo_inpost_punti.py
"""
import asyncio
import os
import sys
import tempfile
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
CHIESTI = []        # (dove, params) di ogni domanda a InPost
INVOICES = []
GIU = {"si": False, "guasto": True}
DURANTE = []        # gesti da fare MENTRE si aspetta InPost (la corsa)
UTENTE = {"id": 111, "nome": "Compra", "username": "compra", "admin": False}


def punto(nome, *, status="Operating", tipo=("parcel_locker",),
          line1="Via Romualdo Ghisoni 3", line2="27100 Pavia"):
    return {"href": f"https://x/v1/points/{nome}", "country": "IT",
            "name": nome, "display_name": f"InPost Locker {nome}",
            "type": list(tipo), "status": status,
            "address": {"line1": line1, "line2": line2},
            "address_details": {"city": "Pavia", "post_code": "27100"}}


ELENCO = {
    "ITLPV01859P": punto("ITLPV01859P"),
    "ITPAV17184": punto("ITPAV17184", tipo=("pok", "pop"),
                        line1="Via Vigentina 29"),
    "ITLPV04085P": punto("ITLPV04085P", status="Created",
                         line1="Viale Cremona 185D"),
}


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def alza(nome, fn, codice=400, dentro=""):
    global PASSATE, FALLITE
    try:
        fn()
    except Exception as e:
        c = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        if c == codice and (not dentro or dentro.lower() in testo.lower()):
            PASSATE += 1
            print(f"  ✓ {nome}")
            return
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso {codice} con {dentro!r}"
              f"\n      avuto:  {c} {testo!r}")
        return
    FALLITE += 1
    print(f"  ✗ {nome}\n      atteso un rifiuto, non e' arrivato")


def avvio():
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-inpost-"),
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
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def chiedi_finto(dove, params=None):
        CHIESTI.append((dove, dict(params or {})))
        while DURANTE:
            DURANTE.pop()()
        if GIU["si"]:
            raise (server.InpostGiu("ConnectTimeout") if GIU["guasto"]
                   else server.InpostGiu("http 400", False))
        if dove:
            return ELENCO.get(dove.lstrip("/"))
        p = params or {}
        righe = [x for x in ELENCO.values()
                 if (not p.get("status") or x["status"] == p["status"])
                 and (p.get("post_code") in (None, "27100"))
                 and (p.get("city") in (None, "Pavia"))]
        return {"count": len(righe), "items": righe}

    async def invoice_finta(sats, memo, expiry=None, cassaforte=""):
        INVOICES.append(int(sats))
        return {"payment_hash": f"hash{len(INVOICES)}",
                "payment_request": f"lnbc{sats}collaudo{len(INVOICES)}"}

    async def cambio_finto():
        return 100_000.0

    async def zitta(*a, **k):
        return None

    async def mai_pagata(_hash, _cassaforte=""):
        return False

    global CHIEDI_VERO
    CHIEDI_VERO = server._inpost_chiedi
    server._inpost_chiedi = chiedi_finto
    server.crea_invoice_escrow = invoice_finta
    server.invoice_pagata = mai_pagata
    server.cambio_btc_eur = cambio_finto
    server.notifica = zitta
    server.notifica_ordine = zitta
    server.polso_ordini_admin = lambda *a, **k: None
    server.verifica_utente = lambda *a, **k: UTENTE
    return db


def esegui(x):
    return asyncio.run(x) if asyncio.iscoroutine(x) else x


def chiama(fn, corpo, *args):
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi
    return asyncio.run(fn(*args, None) if args else fn(None))


def azzera():
    CHIESTI.clear()
    SRV._INPOST_LETTI.clear()
    SRV._INPOST_GIU_FINO[0] = 0.0
    GIU["si"] = False
    GIU["guasto"] = True
    DURANTE.clear()
    SRV.INPOST_PUNTI_ATTIVO = True


# ---------------------------------------------------------------
def prove_pure():
    print("\n── 1. LE PARTI PURE ──")
    r = SRV.inpost_punto_reso(ELENCO["ITLPV01859P"])
    prova("un locker acceso: codice, tipo, dove e testo composti da noi",
          {"codice": "ITLPV01859P", "tipo": "locker",
           "dove": "Via Romualdo Ghisoni 3, 27100 Pavia",
           "punto": "InPost Locker ITLPV01859P - Via Romualdo Ghisoni 3, "
                    "27100 Pavia"}, r)
    prova("un negozio (pok/pop) e' un punto col banco",
          ("banco", "InPost Punto ITPAV17184 - Via Vigentina 29, 27100 Pavia"),
          (SRV.inpost_punto_reso(ELENCO["ITPAV17184"])["tipo"],
           SRV.inpost_punto_reso(ELENCO["ITPAV17184"])["punto"]))
    prova("un punto «Created» (non ancora acceso) non si propone",
          {}, SRV.inpost_punto_reso(ELENCO["ITLPV04085P"]))
    prova("...ne' uno «Disabled»", {},
          SRV.inpost_punto_reso(punto("ITXX1", status="Disabled")))
    prova("...ne' uno senza indirizzo", {},
          SRV.inpost_punto_reso(punto("ITXX1", line1="", line2="")))
    prova("...ne' uno col codice strano", {},
          SRV.inpost_punto_reso(punto("<b>1</b>")))
    prova("...ne' una risposta che non e' un punto", {},
          SRV.inpost_punto_reso(["ITLPV01859P"]))
    prova("i codici nel testo: solo parole con lettere E cifre",
          ["ITLPV01859P"], SRV._INPOST_CODICE.findall(
              "INPOST LOCKER ITLPV01859P - VIA ROMA 1, 27100 PAVIA"))


def prove_ricerca():
    print("\n── 2. LA RICERCA ──")
    azzera()
    punti, altri = esegui(SRV.inpost_cerca("27100"))
    prova("cinque cifre: si cerca per CAP, solo i punti accesi",
          ("", {"status": "Operating", "per_page": SRV.INPOST_MAX_RISULTATI,
                "post_code": "27100"}), CHIESTI[-1])
    prova("...e tornano i due accesi, il «Created» no",
          ["ITLPV01859P", "ITPAV17184"], [p["codice"] for p in punti])
    prova("...e non ce ne sono altri oltre il tetto", False, altri)
    tetto = SRV.INPOST_MAX_RISULTATI
    SRV.INPOST_MAX_RISULTATI = 1
    try:
        punti, altri = esegui(SRV.inpost_cerca("Pavia"))
    finally:
        SRV.INPOST_MAX_RISULTATI = tetto
    prova("oltre il tetto: si vede il tetto e si dice che ce ne sono "
          "altri (il «count» di InPost)", (1, True), (len(punti), altri))
    esegui(SRV.inpost_cerca("  Pavia "))
    prova("una parola: si cerca per citta', spazi tolti",
          "Pavia", CHIESTI[-1][1].get("city"))
    n = len(CHIESTI)
    prova("meno di due lettere: niente domanda a InPost",
          (([], False), n), (esegui(SRV.inpost_cerca("P")), len(CHIESTI)))
    GIU["si"] = True
    alza("InPost giu': la ricerca lo dice (InpostGiu)",
         lambda: esegui(SRV.inpost_cerca("Pavia")), codice=None)


def prove_rotta():
    print("\n── 3. LA ROTTA «🔎 Cerca» ──")
    azzera()
    r = chiama(SRV.cerca_punti_inpost, {"q": "Pavia"})
    prova("risponde coi punti, e «altri» spento", (2, False),
          (len(r["punti"]), r["altri"]))
    GIU["si"] = True
    alza("InPost giu': 503 col testo approvato",
         lambda: chiama(SRV.cerca_punti_inpost, {"q": "Pavia"}),
         codice=503, dentro=SRV.MSG_INPOST_GIU)
    GIU["si"] = False
    SRV.INPOST_PUNTI_ATTIVO = False
    alza("leva spenta: 404",
         lambda: chiama(SRV.cerca_punti_inpost, {"q": "Pavia"}), codice=404)
    SRV.INPOST_PUNTI_ATTIVO = True
    UTENTE["id"] = 4242
    tetto = SRV.FRENI["inpost_cerca"][0]
    for _ in range(tetto):
        chiama(SRV.cerca_punti_inpost, {"q": "Pavia"})
    alza(f"il freno: la ricerca numero {tetto + 1} dell'ora e' 429",
         lambda: chiama(SRV.cerca_punti_inpost, {"q": "Pavia"}), codice=429)
    UTENTE["id"] = 111


def prove_giudice():
    print("\n── 4. IL GIUDICE DEL PUNTO SCRITTO ──")
    azzera()
    vero = esegui(SRV.inpost_punto_vero("locker itlpv01859p, quello vicino"))
    prova("il codice anche minuscolo: testo e tipo dall'elenco",
          ("InPost Locker ITLPV01859P - Via Romualdo Ghisoni 3, 27100 Pavia",
           "locker"), vero)
    n = len(CHIESTI)
    esegui(SRV.inpost_punto_vero(vero[0]))
    prova("il testo ricomposto si ricontrolla dalla memoria, senza "
          "bussare", n, len(CHIESTI))
    prova("...e torna identico (la ripresa confronta il testo)",
          vero, esegui(SRV.inpost_punto_vero(vero[0])))
    alza("un locker senza codice (il caso #328) si rifiuta",
         lambda: esegui(SRV.inpost_punto_vero("Locker InPost Via Roma 1")),
         dentro=SRV.MSG_INPOST_NON_TROVATO)
    alza("un codice che InPost non conosce si rifiuta",
         lambda: esegui(SRV.inpost_punto_vero("ITNONC1")),
         dentro="Non troviamo questo punto InPost")
    alza("un punto non ancora acceso si rifiuta",
         lambda: esegui(SRV.inpost_punto_vero("ITLPV04085P")),
         dentro="Non troviamo")
    CHIESTI.clear()
    alza("al piu' tre codici provati per testo",
         lambda: esegui(SRV.inpost_punto_vero("AA1 BB2 CC3 DD4 EE5")))
    prova("...cioe' tre domande", 3, len(CHIESTI))
    SRV._INPOST_LETTI.clear()
    GIU["si"] = True
    prova("InPost giu': il punto passa com'e' (la strada di ieri)",
          ("ITLPV01859P vicino casa", ""),
          esegui(SRV.inpost_punto_vero("ITLPV01859P vicino casa")))
    GIU["si"] = False
    SRV.INPOST_PUNTI_ATTIVO = False
    CHIESTI.clear()
    prova("leva spenta: com'era, senza bussare",
          ("Locker di via Roma", "", 0),
          esegui(SRV.inpost_punto_vero("Locker di via Roma")) + (len(CHIESTI),))
    SRV.INPOST_PUNTI_ATTIVO = True


def prove_guasto():
    print("\n── 8. L'ULTIMO GUASTO E LA DOMANDA DI PROVA ──")
    azzera()
    alza("senza codice, InPost su: UNA domanda di prova e poi il 400",
         lambda: esegui(SRV.inpost_punto_vero("Locker di via Roma")),
         dentro=SRV.MSG_INPOST_NON_TROVATO)
    prova("...la domanda e' quella piccola (un punto solo)",
          [("", {"per_page": 1})], CHIESTI)
    CHIESTI.clear()
    GIU["si"] = True
    prova("senza codice, InPost giu': passa com'e' (la vendita non si "
          "ferma: il testo libero e' quel che la pagina ha appena chiesto)",
          ("Locker di via Roma", ""),
          esegui(SRV.inpost_punto_vero("Locker di via Roma")))
    GIU["si"] = False
    n = len(CHIESTI)
    prova("il guasto si ricorda: subito dopo passa senza bussare",
          (("Locker di via Po", ""), n),
          (esegui(SRV.inpost_punto_vero("Locker di via Po")), len(CHIESTI)))
    prova("...per cinque minuti, non di piu'", 300, SRV.INPOST_GUASTO_S)
    n = len(CHIESTI)
    prova("durante il ricordo nemmeno i codici si chiedono: passano "
          "com'erano", (("ITLPV01859P vicino", ""), n),
          (esegui(SRV.inpost_punto_vero("ITLPV01859P vicino")), len(CHIESTI)))
    esegui(SRV.inpost_cerca("Pavia"))
    alza("una risposta di InPost (la ricerca) spegne il ricordo: di "
         "nuovo il 400",
         lambda: esegui(SRV.inpost_punto_vero("Locker di via Po")),
         dentro=SRV.MSG_INPOST_NON_TROVATO)
    azzera()
    GIU["si"] = True
    try:
        esegui(SRV.inpost_cerca("Pavia"))
    except SRV.InpostGiu:
        pass
    GIU["si"] = False
    prova("anche la ricerca giu' accende il ricordo (la cassa mostra la "
          "casella libera)", ("Locker di via Po", ""),
          esegui(SRV.inpost_punto_vero("Locker di via Po")))
    azzera()
    adesso = SRV.time.time()
    for k in range(SRV.INPOST_MEMORIA_MAX):
        SRV._INPOST_LETTI[f"ZZ{k}"] = (adesso + 999, None)
    esegui(SRV.inpost_punto_vero("ITLPV01859P"))
    prova("il tetto della memoria: piena si svuota (resta solo l'ultimo)",
          ["ITLPV01859P"], list(SRV._INPOST_LETTI))


def prove_porta_vera():
    print("\n── 8c. LA PORTA VERA: QUALI RISPOSTE SONO UN GUASTO ──")
    import httpx
    risposte = {}

    def risponde(req):
        cod, corpo = risposte[req.url.path.rsplit("/", 1)[-1]]
        return httpx.Response(cod, content=corpo,
                              headers={"Content-Type": "application/json"})

    vero = httpx.AsyncClient

    class Finto(vero):
        def __init__(self, **k):
            super().__init__(transport=httpx.MockTransport(risponde), **k)

    def esito(dove, cod, corpo=b"{}"):
        risposte[dove.lstrip("/") or "points"] = (cod, corpo)
        try:
            r = esegui(CHIEDI_VERO(dove))
            return ("risposta", r)
        except SRV.InpostGiu as e:
            return ("giu", str(e), e.guasto)

    SRV.httpx.AsyncClient = Finto
    try:
        prova("un codice che non c'e' (404 sul codice): None, nessun guasto",
              ("risposta", None), esito("/ITNONC1", 404))
        prova("l'ELENCO intero che risponde 404: guasto vero",
              ("giu", "http 404", True), esito("", 404))
        prova("un 400: un no di quella domanda, NON un guasto",
              ("giu", "http 400", False), esito("/ITX400", 400))
        prova("403, 429, 500, 503: guasti veri",
              [True] * 4, [esito(f"/ITX{c}", c)[2]
                           for c in (403, 429, 500, 503)])
        prova("un JSON rotto: non un guasto",
              ("giu", "json", False), esito("/ITXJ1", 200, b"<html>"))
    finally:
        SRV.httpx.AsyncClient = vero
    azzera()
    GIU.update(si=True, guasto=False)
    try:
        esegui(SRV.inpost_punto_vero("ITLPV01859P"))
    except Exception:
        pass
    prova("un no che non e' un guasto non accende il ricordo per tutti",
          False, SRV.inpost_giu_adesso())
    GIU.update(si=True, guasto=True)
    esegui(SRV.inpost_punto_vero("ITLPV01859P"))
    prova("...un guasto vero si'", True, SRV.inpost_giu_adesso())
    azzera()


def prove_proposte_giu():
    print("\n── 8d. «QUESTO PUNTO NON VA BENE» CON INPOST GIU' ──")
    azzera()
    aid = semina("|InPost|")
    r = compra(aid, {"punto_ritiro": "ITPAV17184"})
    oid = r["ordine_id"]
    stato(oid, "locked")
    SRV._INPOST_LETTI.clear()
    CHIESTI.clear()
    GIU["si"] = True
    UTENTE.update(id=222)
    try:
        d = chiama(SRV.obietta_punto,
                   {"motivo": "inesistente",
                    "proposte": ["AA1 BB2 CC3", "DD4 EE5 FF6", "GG7 HH8 II9"]},
                   oid)
    finally:
        UTENTE.update(id=111)
    prova("tre proposte da tre codici: UNA domanda sola, poi il ricordo "
          "del guasto (non nove attese da 6 secondi)", 1, len(CHIESTI))
    prova("...e le proposte passano com'erano (la strada di ieri)",
          ["AA1 BB2 CC3", "DD4 EE5 FF6", "GG7 HH8 II9"], d["proposte"])
    azzera()


def prove_freno_controlli():
    print("\n── 8b. IL FRENO DEI CONTROLLI ──")
    azzera()
    aid = semina("|InPost|")
    UTENTE["id"] = 4343
    tetto = SRV.FRENI["inpost_controlla"][0]
    for _ in range(tetto):
        try:
            compra(aid, {"punto_ritiro": "Locker InPost di via Po"})
        except Exception:
            pass
    n = len(CHIESTI)
    alza(f"il controllo numero {tetto + 1} dell'ora a «Paga» e' 429",
         lambda: compra(aid, {"punto_ritiro": "Locker InPost di via Po"}),
         codice=429)
    prova("...senza bussare a InPost", n, len(CHIESTI))
    UTENTE["id"] = 111


def semina(reti):
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci"):
        con.execute(f"DELETE FROM {t}")
    con.execute(
        "INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
        "spedizionieri,spedizioniere) VALUES(222,'Vende','neg22222',1,?,?)",
        (reti, [s for s in reti.split("|") if s][0]))
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato)"
                " VALUES(111,'Compra','neg11111',1)")
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats) VALUES(222,'Cosa','desc',30000,'Altro',"
        "'Torino (TO)','attivo',1,'spedizione',5,'sats','buono',1000)")
    con.commit()
    aid = cur.lastrowid
    con.close()
    return aid


def compra(aid, extra):
    corpo = {"annuncio_id": aid, "quantita": 1, "consegna": "spedizione",
             "spedizione_via": "punto", "tipo_punto": "banco"}
    corpo.update(extra)
    return chiama(SRV.compra, corpo)


def riga(oid):
    con = SRV.db()
    r = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    con.close()
    return r


def ordini_nati():
    con = SRV.db()
    n = con.execute("SELECT COUNT(*) FROM ordini").fetchone()[0]
    con.close()
    return n


def prove_paga():
    print("\n── 5. «PAGA» ──")
    azzera()
    aid = semina("|InPost|")
    alza("il locker inventato non passa",
         lambda: compra(aid, {"punto_ritiro": "Locker InPost Via Roma 1"}),
         dentro="Non troviamo questo punto InPost")
    prova("...e non nasce nessun ordine", 0, ordini_nati())
    r = compra(aid, {"punto_ritiro": "ITLPV01859P"})
    o = riga(r["ordine_id"])
    prova("il locker vero: l'ordine nasce col testo di InPost",
          "InPost Locker ITLPV01859P - Via Romualdo Ghisoni 3, 27100 Pavia",
          o["punto_ritiro"])
    prova("...e col tipo vero (locker), non con quello mandato (banco)",
          ("locker", "InPost"), (o["tipo_punto"], o["rete_punto"]))
    GIU["si"] = True
    SRV._INPOST_LETTI.clear()
    aid = semina("|InPost|")
    r = compra(aid, {"punto_ritiro": "ITLPV01859P accanto al bar"})
    prova("InPost giu': l'ordine nasce col testo scritto",
          ("ITLPV01859P accanto al bar", "banco"),
          (riga(r["ordine_id"])["punto_ritiro"],
           riga(r["ordine_id"])["tipo_punto"]))
    GIU["si"] = False
    CHIESTI.clear()
    aid = semina("|Poste Italiane|")
    r = compra(aid, {"punto_ritiro": "Ufficio postale di via Roma"})
    prova("Poste non si controlla: nessuna domanda a InPost",
          ("Ufficio postale di via Roma", 0),
          (riga(r["ordine_id"])["punto_ritiro"], len(CHIESTI)))


def prove_carrello():
    print("\n── 5b. «PAGA» COL CARRELLO DI UN NEGOZIO ──")
    azzera()
    aid = semina("|InPost|")
    con = SRV.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats) VALUES(222,'Altra','desc',20000,'Altro',"
        "'Torino (TO)','attivo',1,'spedizione',5,'sats','buono',1000)")
    con.commit()
    aid2 = cur.lastrowid
    con.close()
    corpo = {"righe": [{"annuncio_id": aid, "quantita": 1},
                       {"annuncio_id": aid2, "quantita": 1}],
             "consegna": "spedizione", "spedizione_via": "punto",
             "tipo_punto": "banco"}
    alza("il locker inventato non passa nemmeno dal carrello",
         lambda: chiama(SRV.compra, {**corpo,
                                     "punto_ritiro": "Locker di via Po"}),
         dentro="Non troviamo questo punto InPost")
    prova("...e non nasce nessun ordine", 0, ordini_nati())
    r = chiama(SRV.compra, {**corpo, "punto_ritiro": "itlpv01859p"})
    o = riga(r["ordine_id"])
    prova("il locker vero: l'ordine del carrello nasce col testo e il tipo "
          "di InPost",
          ("InPost Locker ITLPV01859P - Via Romualdo Ghisoni 3, 27100 Pavia",
           "locker"), (o["punto_ritiro"], o["tipo_punto"]))


def prove_ordine():
    print("\n── 6. «SALVA IL PUNTO» DENTRO L'ORDINE ──")
    azzera()
    SRV.INPOST_PUNTI_ATTIVO = False
    aid = semina("|InPost|")
    r = compra(aid, {"punto_ritiro": "Un locker a caso"})
    oid = r["ordine_id"]
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='locked' WHERE id=?", (oid,))
    con.commit()
    con.close()
    SRV.INPOST_PUNTI_ATTIVO = True
    alza("correggere con un altro punto inventato non passa",
         lambda: chiama(SRV.indica_punto_ritiro,
                        {"punto_ritiro": "Locker InPost di via Po"}, oid),
         dentro="Non troviamo questo punto InPost")
    prova("...e il punto di prima resta", "Un locker a caso",
          riga(oid)["punto_ritiro"])
    d = chiama(SRV.indica_punto_ritiro,
               {"punto_ritiro": "ITPAV17184", "tipo_punto": "locker"}, oid)
    prova("un punto vero: testo e tipo di InPost nella risposta",
          ("InPost Punto ITPAV17184 - Via Vigentina 29, 27100 Pavia", "banco"),
          (d["punto_ritiro"], d["tipo_punto"]))
    prova("...e in colonna",
          ("InPost Punto ITPAV17184 - Via Vigentina 29, 27100 Pavia", "banco"),
          (riga(oid)["punto_ritiro"], riga(oid)["tipo_punto"]))
    # LA CORSA: mentre si aspetta InPost, chi vende segna «spedito»
    SRV._INPOST_LETTI.clear()
    DURANTE.append(lambda: stato(oid, "shipped"))
    alza("se intanto l'ordine e' partito: 409, il punto non si cambia",
         lambda: chiama(SRV.indica_punto_ritiro,
                        {"punto_ritiro": "ITLPV01859P"}, oid),
         codice=409, dentro="L'ordine è cambiato")
    prova("...e in colonna resta quello di prima",
          "InPost Punto ITPAV17184 - Via Vigentina 29, 27100 Pavia",
          riga(oid)["punto_ritiro"])


def stato(oid, s):
    con = SRV.db()
    con.execute("UPDATE ordini SET stato=? WHERE id=?", (s, oid))
    con.commit()
    con.close()


def prove_proposte():
    print("\n── 7. LE PROPOSTE DI CHI VENDE ──")
    azzera()
    aid = semina("|InPost|")
    r = compra(aid, {"punto_ritiro": "ITPAV17184"})
    oid = r["ordine_id"]
    stato(oid, "locked")
    UTENTE.update(id=222)
    try:
        def obietta(proposte):
            return chiama(SRV.obietta_punto,
                          {"motivo": "inesistente", "proposte": proposte},
                          oid)
        alza("una proposta inventata non passa",
             lambda: obietta(["Locker di via Po"]),
             dentro=SRV.MSG_INPOST_NON_TROVATO)
        prova("...e l'obiezione non si scrive", 0,
              riga(oid)["punto_obiettato_il"])
        d = obietta(["itlpv01859p", "ITLPV01859P vicino al bar"])
        vero = ("InPost Locker ITLPV01859P - Via Romualdo Ghisoni 3, "
                "27100 Pavia")
        prova("le proposte vere: ricomposte da InPost, senza doppioni",
              [vero], d["proposte"])
        prova("...e in colonna", [vero],
              SRV.json.loads(riga(oid)["punto_proposte"]))
        n = len(CHIESTI)
        d = obietta([])
        prova("senza proposte si segnala come sempre, senza bussare",
              (0, []), (len(CHIESTI) - n, d["proposte"]))
        SRV._INPOST_LETTI.clear()
        DURANTE.append(lambda: stato(oid, "shipped"))
        alza("se intanto l'ordine e' partito: 409",
             lambda: obietta(["ITPAV17184"]), codice=409,
             dentro="L'ordine è cambiato")
    finally:
        UTENTE.update(id=111)


def main():
    db = avvio()
    print("=" * 66)
    print("COLLAUDO DEI PUNTI INPOST VERI — database usa-e-getta, "
          "InPost finto")
    print("=" * 66)
    prove_pure()
    prove_ricerca()
    prove_rotta()
    prove_giudice()
    prove_paga()
    prove_carrello()
    prove_ordine()
    prove_proposte()
    prove_guasto()
    prove_porta_vera()
    prove_proposte_giu()
    prove_freno_controlli()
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
