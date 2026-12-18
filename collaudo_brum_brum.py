# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI ₿RUM ₿RUM: le spedizioni a tappe su Nostr (13 dic 2026).

Il giro intero sul database vero e con firme Schnorr vere (BIP-340,
`schnorr_puro` dove coincurve non c'e', come nella CI): Verona → Bologna
→ Firenze → Roma con tre driver, e un secondo pacco che finisce a un
Punto di Barattolo. Le domande:

  · LE PARTI SI DIVIDONO PER KM e la somma e' il premio, al sat;
  · LA STRADA si trova fra le tratte, senza chi vende ne' chi compra ne'
    chi ha detto di no, e non c'e' quando manca un pezzo;
  · IL CANCELLO: leva spenta = 404 per tutti; solo admin = 404 agli altri;
  · LE FIRME: una chiave che non e' la tua, un tag sbagliato, un evento
    vecchio non passano; una pubkey non si registra su due account;
  · LA CAUZIONE: senza indirizzo Lightning non si accetta; pagata, il
    salto e' garantito; tutte pagate, il pacco puo' partire;
  · IL «NO» di un driver rende la cauzione e ridisegna la strada;
  · IL PASSAGGIO DI MANO: codice sbagliato, persona sbagliata, firma
    sbagliata = no; giusto = il primo e' la spedizione dell'ordine, gli
    altri pagano chi ha consegnato (parte + cauzione, UNA volta sola);
  · IL RITIRO lo firma solo chi ha comprato, e solo all'ultima tappa: da
    li' l'ordine e' consegnato (regola 5) e i conti tornano —
    `netto_ordine` e `importo_rimborso` senza la spedizione pagata;
  · LA RONDA: una proposta scaduta, un pacco perso (cauzione a chi
    vende, ordine in disputa);
  · I PUNTI con lo stesso protocollo: l'arrivo al punto rende il pacco
    ritirabile, e il ritiro lo firma chi compra davanti al titolare.

NON TOCCA NIENTE DI VERO: il `config` e' di cartone, LNbits non si
chiama mai (fatture finte, pagamenti finti), i relay sono simulati.

USO:  python collaudo_brum_brum.py
"""

import asyncio
import hashlib
import json
import os
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
DETTI = []          # (destinatario, testo)
ADMIN = []
PAGATI = []         # i rimborsi messi in coda dai gesti
USCITE = []         # (13 dic 2026) l'importo passato davvero a paga_venditore
FATTURE_PAGATE = set()

FINTI = (
    {"id": "da-gino", "nome": "Da Gino", "indirizzo": "Via Appia 5",
     "comune": "Roma (RM)", "orari": "lun-sab 9-19",
     "negozio": "neg40000"},
)


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}\n      avuto:  {avuto!r}")


def sezione(fn):
    global FALLITE
    print(f"\n— {fn.__doc__.strip().splitlines()[0]}")
    try:
        fn()
    except Exception as e:
        import traceback
        FALLITE += 1
        print(f"  ✗ la sezione «{fn.__name__}» e' ESPLOSA: "
              f"{type(e).__name__}: {e}")
        traceback.print_exc()


def come(tg_id):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "username": f"u{tg_id}",
        "admin": tg_id == 999}


def esegui(fn, *args, corpo=None):
    async def leggi(_req):
        return corpo or {}
    SRV.leggi_json = leggi
    return asyncio.run(fn(*args))


def rifiuto(fn, *args, corpo=None):
    try:
        esegui(fn, *args, corpo=corpo)
    except Exception as e:
        return (getattr(e, "status_code", None),
                str(getattr(e, "detail", e)))
    return (None, "")


# --- le chiavi e le firme --------------------------------------------
def sk_di(tg_id) -> bytes:
    """La privata con cui firma quell'account (14 dic 2026, «la chiave
    e' l'account»): per Telegram quella dell'account, dal seme che il
    server da' a `/api/brum/seme`; per chi entra con Nostr una chiave
    sua (il collaudo la scrive come npub d'accesso in `utenti`)."""
    if tg_id > 0:
        con = SRV.db()
        seme = SRV._brum_seme_conto(con, tg_id)
        con.commit()
        con.close()
        return bytes.fromhex(seme)
    return sk_fuori(tg_id)


def sk_fuori(n) -> bytes:
    """Una chiave che non e' di nessun account (le dodici parole di ieri,
    un estraneo, un nativo Nostr)."""
    return hashlib.sha256(f"brum-collaudo-{n}".encode()).digest()


def pub_di(tg_id) -> str:
    import schnorr_puro
    return schnorr_puro.pubblica(sk_di(tg_id)).hex()


def firma(tg_id, kind, tags, content="", quando=None, chi=None):
    return firma_sk(sk_di(tg_id), kind, tags, content, quando,
                    pub=pub_di(chi) if chi else None)


def firma_sk(sk, kind, tags, content="", quando=None, pub=None):
    import schnorr_puro
    pub = pub or schnorr_puro.pubblica(sk).hex()
    ev = SRV.evento_non_firmato(pub, kind, tags, content,
                                int(time.time()) if quando is None else quando)
    ev["sig"] = schnorr_puro.firma(sk, bytes.fromhex(ev["id"])).hex()
    return ev


def avvio():
    global SRV
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-brum-"), "brum.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    # il segreto dell'account (lo stesso del profilo P2P): senza, chi
    # entra da Telegram non puo' firmare in ₿rum ₿rum
    cfg.SEGRETI_PROFILO_P2P = {1: "collaudo-brum-" + "5e" * 16}
    cfg.SEGRETO_PROFILO_P2P_VIVA = 1
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def invoice_finta(sats, memo, expiry=None, cassaforte="",
                            hold=False):
        n = len(FATTURE_PAGATE) + 1000 + int(time.time() * 1000) % 100000
        return {"payment_hash": f"cauz{sats}x{n}",
                "payment_request": f"lnbc{sats}brum{n}",
                "cassaforte": "nodo", "hold": False}

    async def pagata(h, _cf=""):
        return h in FATTURE_PAGATE

    async def detta(chi, testo, *a, **k):
        DETTI.append((chi, testo))

    async def detta_ordine(chi, _oid, testo, *a, **k):
        DETTI.append((chi, testo))

    async def admin(testo, *a, **k):
        ADMIN.append(testo)

    async def ln_finta(_addr, sats):
        return f"lnbc{sats}uscita"

    async def paga_finta(_bolt11, _atteso, _diario=None, *, cassaforte="",
                         riga=()):
        USCITE.append((tuple(riga), int(_atteso)))
        return server.PAGATO

    # (14 dic 2026) `_sblocca_sats` vero chiede il cambio quando chiude
    # l'ordine: senza questo il banco bussava a CoinGecko
    async def cambio_finto():
        return 100_000.0

    vero = server._paga_rimborso

    def in_coda(rid):
        PAGATI.append(rid)
        return vero(rid)

    server.crea_invoice_escrow = invoice_finta
    server.invoice_pagata = pagata
    server.notifica = detta
    server.notifica_ordine = detta_ordine
    server.notifica_admin = admin
    server.invoice_da_ln_address = ln_finta
    server.paga_venditore = paga_finta
    server.cambio_btc_eur = cambio_finto
    server._paga_rimborso = in_coda
    server._PAGA_VERO = vero
    server.PUNTI_BARATTOLO = FINTI
    server.ID_PUNTI_BARATTOLO = tuple(p["id"] for p in FINTI)
    server._PUNTI = None
    server.BRUM_BRUM_SOLO_ADMIN = False
    con = server.db()
    for tg, nome, neg in ((222, "Vende", "neg22222"), (111, "Compra", ""),
                          (301, "Ada", ""), (302, "Bea", ""), (303, "Cico", ""),
                          (304, "Dino", ""), (400, "Gino", "neg40000"),
                          (999, "Admin", "")):
        # tutti al livello 3, «Mercante pratico»: i driver lo vogliono
        # (14 dic 2026), e la sezione «livello» prova chi non c'e'
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                    "negozio, registrato, ln_address, xp, vendite_ok) "
                    "VALUES(?,?,?,?,1,?,200,5)",
                    (tg, nome, nome.lower(), neg,
                     "" if tg == 303 else f"{nome.lower()}@wallet.test"))
    con.commit()
    con.close()
    return db


def nuovo_ordine(punto=""):
    con = SRV.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats) VALUES(222,'Lampada','desc',100000,'Altro',"
        "'Verona (VR)','attivo',1,'spedizione',1,'sats','buono',5000)")
    aid = cur.lastrowid
    ind = SRV._cifra_contenuto(json.dumps({
        "nome": "Mario Rossi", "via": "Via del Corso 1", "cap": "00186",
        "citta": "Roma", "provincia": "RM", "telefono": "333", "note": ""}))
    adesso = int(time.time())
    cur = con.execute(
        "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
        "prezzo_sats, stato, payment_hash, consegna_scelta, spedizione_sats, "
        "protezione_sats, cassaforte, indirizzo, via_punto, punto_barattolo, "
        "creato, aggiornato) VALUES(?,111,222,105000,'locked',?,"
        "'spedizione',5000,0,'nodo',?,?,?,?,?)",
        (aid, f"h{aid}", "" if punto else ind, 1 if punto else 0, punto,
         adesso, adesso))
    oid = cur.lastrowid
    con.commit()
    con.close()
    return oid


def riga(sql, *p):
    con = SRV.db()
    r = con.execute(sql, p).fetchone()
    con.close()
    return r


def tutte(sql, *p):
    con = SRV.db()
    r = con.execute(sql, p).fetchall()
    con.close()
    return r


# ------------------------------ LE SEZIONI ------------------------------

def puri():
    """I giudici puri: la divisione per km e la strada"""
    prova("5000 su 100/50/50 km: 2500/1250/1250",
          [2500, 1250, 1250], SRV.brum_dividi_premio(5000, [100, 50, 50]))
    prova("il resto va all'ultimo, la somma e' il premio",
          (1000, [333, 333, 334]),
          (sum(SRV.brum_dividi_premio(1000, [1, 1, 1])),
           SRV.brum_dividi_premio(1000, [1, 1, 1])))
    prova("senza km: parti uguali", [50, 50],
          SRV.brum_dividi_premio(100, [0, 0]))
    c = SRV.coordinate_da_zona
    t = [{"id": 1, "tg_id": 1, "km": 110, **_capi(c("Verona"), c("Bologna"))},
         {"id": 2, "tg_id": 2, "km": 80, **_capi(c("Bologna"), c("Firenze"))},
         {"id": 3, "tg_id": 3, "km": 230, **_capi(c("Firenze"), c("Roma"))}]
    s = SRV.brum_trova_strada(c("Verona"), c("Roma"), t, 15, 5)
    prova("Verona → Roma in tre salti", [1, 2, 3], [x["id"] for x in s or []])
    prova("senza Bologna → Firenze la strada non c'e'", None,
          SRV.brum_trova_strada(c("Verona"), c("Roma"), [t[0], t[2]], 15, 5))
    prova("con max 2 salti nemmeno", None,
          SRV.brum_trova_strada(c("Verona"), c("Roma"), t, 15, 2))
    t2 = [dict(x, tg_id=1) for x in t]
    prova("lo stesso driver non fa due salti della stessa strada", None,
          SRV.brum_trova_strada(c("Verona"), c("Roma"), t2, 15, 5))
    # IL MINIMO AL KM, come le fee di Lightning (13 dic 2026)
    prova("3 cent/km su 100 km col bitcoin a 100.000 €: 3000 sats", 3000,
          SRV.brum_minimo_sats(100, 3, 100_000))
    prova("senza cambio il minimo non si legge: 0", 0,
          SRV.brum_minimo_sats(100, 3, 0))
    prova("ognuno prende prima il suo minimo, il resto si divide per km",
          [1000 + 500, 3000 + 500], SRV.brum_dividi_premio(5000, [50, 50],
                                                          [1000, 3000]))
    prova("minimi che non ci stanno: si torna ai km", [2500, 2500],
          SRV.brum_dividi_premio(5000, [50, 50], [4000, 4000]))
    cari = [dict(x, minimo_sats=m) for x, m in zip(t, (1000, 1000, 9000))]
    prova("la strada che sfora la spedizione non c'e'", None,
          SRV.brum_trova_strada(c("Verona"), c("Roma"), cari, 15, 5,
                                budget=5000))
    prova("...e ci sta se la spedizione basta", [1, 2, 3],
          [x["id"] for x in SRV.brum_trova_strada(
              c("Verona"), c("Roma"), cari, 15, 5, budget=11000) or []])
    # un'altra strada Firenze → Roma, piu' lunga (passa da Perugia) ma
    # economica: la corta sfora e la lunga si trova lo stesso
    lunga = [{"id": 4, "tg_id": 4, "km": 150, "minimo_sats": 500,
              **_capi(c("Firenze"), c("Perugia"))},
             {"id": 5, "tg_id": 5, "km": 150, "minimo_sats": 500,
              **_capi(c("Perugia"), c("Roma"))}]
    prova("la corta che costa troppo lascia passare la lunga che ci sta",
          [1, 2, 4, 5], [x["id"] for x in SRV.brum_trova_strada(
              c("Verona"), c("Roma"), cari + lunga, 15, 5, budget=5000) or []])
    # LE ETICHETTE: a Firenze si arriva in due salti da due parti —
    # da Bologna (piu' corta, cara) e da Mantova (piu' lunga, economica).
    # Fino a Roma la cara ci sta, fino a Napoli no: la economica, che
    # arriva a Firenze dopo, non deve essere scartata dalla prima.
    k = lambda a, b: SRV.distanza_km(*c(a), *c(b))
    giro = [{"id": 11, "tg_id": 11, "km": k("Verona", "Bologna"),
             "minimo_sats": 3000, **_capi(c("Verona"), c("Bologna"))},
            {"id": 12, "tg_id": 12, "km": k("Bologna", "Firenze"),
             "minimo_sats": 500, **_capi(c("Bologna"), c("Firenze"))},
            {"id": 17, "tg_id": 17, "km": k("Verona", "Mantova"),
             "minimo_sats": 100, **_capi(c("Verona"), c("Mantova"))},
            {"id": 18, "tg_id": 18, "km": k("Mantova", "Firenze"),
             "minimo_sats": 100, **_capi(c("Mantova"), c("Firenze"))},
            {"id": 13, "tg_id": 13, "km": k("Firenze", "Roma"),
             "minimo_sats": 1000, **_capi(c("Firenze"), c("Roma"))},
            {"id": 19, "tg_id": 19, "km": k("Roma", "Napoli"),
             "minimo_sats": 1000, **_capi(c("Roma"), c("Napoli"))}]
    prova("la strada piu' economica arrivata dopo allo stesso salto vive",
          [17, 18, 13, 19], [x["id"] for x in SRV.brum_trova_strada(
              c("Verona"), c("Napoli"), giro, 15, 5, budget=5000) or []])
    prova("...e col budget largo vince la corta", [1, 2, 3],
          [x["id"] for x in SRV.brum_trova_strada(
              c("Verona"), c("Roma"), cari + lunga, 15, 5,
              budget=50000) or []])


def _capi(a, b):
    return {"da_lat": a[0], "da_lon": a[1], "a_lat": b[0], "a_lon": b[1]}


def cancello():
    """Il cancello: leva spenta, solo admin"""
    come(301)
    SRV.BRUM_BRUM_ATTIVO = False
    prova("leva spenta: 404 anche alla pagina del driver", 404,
          rifiuto(SRV.brum_stato)[0])
    prova("leva spenta: 404 anche al seme dell'account", 404,
          rifiuto(SRV.brum_seme)[0])
    SRV.BRUM_BRUM_ATTIVO = True
    SRV.BRUM_BRUM_SOLO_ADMIN = True
    prova("solo admin: 404 a chi non lo e'", 404, rifiuto(SRV.brum_stato)[0])
    come(999)
    prova("solo admin: il moderatore entra", True,
          esegui(SRV.brum_stato)["ok"])
    SRV.BRUM_BRUM_SOLO_ADMIN = False


def chiavi():
    """La chiave e' l'account: Telegram dal seme, Nostr dal suo profilo"""
    import json
    import schnorr_puro
    come(301)
    r = json.loads(esegui(SRV.brum_seme).body)
    prova("il seme dell'account fa la chiave che il server si aspetta",
          (r["chiave"], r["chiave"]),
          (schnorr_puro.pubblica(bytes.fromhex(r["seme"])).hex(),
           esegui(SRV.brum_stato)["chiave"]))
    prova("...e due volte e' lo stesso seme", r["seme"],
          json.loads(esegui(SRV.brum_seme).body)["seme"])
    prova("la pagina dice che non e' un profilo Nostr", False,
          esegui(SRV.brum_stato)["nostr"])
    con = SRV.db()
    sale = con.execute("SELECT sale, versione FROM p2p_semi WHERE tg_id=301"
                       ).fetchone()
    p2p = SRV._seme_profilo_p2p(SRV.SEGRETI_PROFILO_P2P[1], sale[0], 301,
                                sale[1])
    con.close()
    prova("la chiave ₿rum non e' quella del profilo P2P", True,
          bool(p2p) and p2p != r["seme"])
    come(308)
    prima = esegui(SRV.brum_stato)["chiave"]
    prova("la chiave che la pagina mostra e' quella con cui poi si firma",
          prima, json.loads(esegui(SRV.brum_seme).body)["chiave"])
    come(302)
    prova("un altro account, un'altra chiave", True,
          json.loads(esegui(SRV.brum_seme).body)["chiave"] != r["chiave"])
    # chi entra con Nostr: firma col suo profilo, niente seme
    pub_n = schnorr_puro.pubblica(sk_fuori(-60)).hex()
    con = SRV.db()
    con.execute("INSERT INTO utenti(tg_id, nome, npub_accesso) "
                "VALUES (-60, 'Nostr', ?)", (SRV.hex_to_npub(pub_n),))
    con.commit()
    con.close()
    come(-60)
    prova("chi entra con Nostr non ha un seme", 409,
          rifiuto(SRV.brum_seme)[0])
    con = SRV.db()
    prova("...e il giudice del seme non ne ricava uno per lui", "",
          SRV._brum_seme_conto(con, -60))
    con.close()
    st = esegui(SRV.brum_stato)
    prova("...firma col suo profilo Nostr", (pub_n, True),
          (st["chiave"], st["nostr"]))
    # senza il segreto del VPS chi entra da Telegram non firma
    segreti = SRV.SEGRETI_PROFILO_P2P
    SRV.SEGRETI_PROFILO_P2P = {}
    try:
        come(303)
        prova("senza segreto: niente seme", 409, rifiuto(SRV.brum_seme)[0])
        prova("...e la pagina non offre la firma", "",
              esegui(SRV.brum_stato)["chiave"])
    finally:
        SRV.SEGRETI_PROFILO_P2P = segreti
    # una riga delle dodici parole di ieri: la rifa' l'account
    vecchia = schnorr_puro.pubblica(sk_fuori(303)).hex()
    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO brum_chiavi(tg_id, pubkey, creato) "
                "VALUES (303, ?, 1)", (vecchia,))
    con.commit()
    prova("la chiave di ieri lascia il posto a quella dell'account",
          pub_di(303), SRV._brum_chiave_di(con, 303))
    con.commit()
    con.close()
    for tg in (304, 222, 400):
        pub_di(tg)
    semi = [sk_di(tg).hex() for tg in (301, 302, 303)]
    righe = [tuple(x) for x in SRV.db().execute("SELECT * FROM brum_chiavi")]
    prova("nessun seme in tabella, solo pubkey", False,
          any(sm in str(righe) for sm in semi))


def livello():
    """Driver solo dal livello 3 «Mercante pratico» (idea di Alan, 14 dic)"""
    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                "registrato, ln_address, xp, vendite_ok, acquisti_ok) "
                "VALUES(309, 'Ugo', 'ugo', 1, 'ugo@wallet.test', 120, 1, 2)")
    con.commit()
    con.close()
    come(309)
    g = esegui(SRV.brum_stato)["guida"]
    prova("livello 2: la pagina dice quale serve e quanto manca",
          (False, 3, "Mercante pratico", 80, 2),
          (g["ok"], g["serve"], g["nome"], g["xp_mancano"],
           g["affari_mancano"]))
    da_c, a_c = SRV.comune_da_zona("Verona"), SRV.comune_da_zona("Mantova")
    ev = firma(309, SRV.KIND_BRUM_TRATTA,
               [["d", f"{da_c}>{a_c}"], ["da", da_c], ["a", a_c],
                ["cent_km", "3"]])
    corpo = {"da": "Verona", "a": "Mantova", "evento": ev,
             "centesimi_km": 3}
    prova("...e una tratta non la puo' dichiarare", 403,
          rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo)[0])
    # una tratta di prima (o di chi e' sceso): non entra nelle strade
    con = SRV.db()
    con.execute("INSERT INTO brum_tratte(tg_id, da_comune, a_comune, attiva) "
                "VALUES(309, 'Verona (VR)', 'Mantova (MN)', 1)")
    prova("...e una sua tratta non porta pacchi", False,
          any(t["tg_id"] == 309 for t in
              SRV._brum_tratte_vive(con, "medio", 1000, set())))
    con.execute("UPDATE utenti SET xp=200, vendite_ok=3 WHERE tg_id=309")
    con.commit()
    prova("al livello 3 la tratta porta pacchi", True,
          any(t["tg_id"] == 309 for t in
              SRV._brum_tratte_vive(con, "medio", 1000, set())))
    con.execute("UPDATE brum_tratte SET attiva=0 WHERE tg_id=309")
    con.commit()
    con.close()
    prova("...e la pagina lo fa entrare", True,
          esegui(SRV.brum_stato)["guida"]["ok"])
    prova("...e la dichiara", "Mantova (MN)",
          esegui(SRV.brum_nuova_tratta, None, corpo=corpo)["tratta"]["a"])
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET attiva=0 WHERE tg_id=309")
    # sceso sotto il livello (o ci era prima): una proposta non la accetta
    con.execute("UPDATE utenti SET xp=10, vendite_ok=0 WHERE tg_id=309")
    sid = con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, "
                      "stato) VALUES(0, 1, 'driver', 309, 'proposto')"
                      ).lastrowid
    con.execute("UPDATE utenti SET xp=0, vendite_ok=0, acquisti_ok=0 "
                "WHERE tg_id=999")
    con.commit()
    prova("un moderatore passa a ogni livello (le prove)", True,
          SRV.brum_guida(con, 999)["ok"])
    prova("chi non ha una riga non guida", False,
          SRV.brum_guida(con, 12345)["ok"])
    con.close()
    prova("sotto il livello una proposta non si accetta", 403,
          rifiuto(SRV.brum_accetta, sid)[0])
    con = SRV.db()
    con.execute("DELETE FROM brum_salti WHERE id=?", (sid,))
    con.execute("UPDATE utenti SET xp=200, vendite_ok=5 WHERE tg_id=999")
    con.commit()
    con.close()


def _tratta(tg, da, a, cent=3, **k):
    come(tg)
    da_c, a_c = SRV.comune_da_zona(da), SRV.comune_da_zona(a)
    ev = firma(tg, SRV.KIND_BRUM_TRATTA,
               [["d", f"{da_c}>{a_c}"], ["da", da_c], ["a", a_c],
                ["cent_km", str(cent)]])
    return esegui(SRV.brum_nuova_tratta, None,
                  corpo={"da": da, "a": a, "evento": ev, "misura": "medio",
                         "giorni": ["lun", "gio", "xxx"], "centesimi_km": cent,
                         **k})


def tratte():
    """Le tratte dei driver"""
    come(301)
    prova("un comune che non esiste: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None,
                  corpo={"da": "Paperopoli", "a": "Bologna"})[0])
    ev = firma(301, SRV.KIND_BRUM_TRATTA,
               [["d", "x>y"], ["da", "x"], ["a", "y"]])
    prova("firma per un'altra tratta: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None,
                  corpo={"da": "Verona", "a": "Bologna", "evento": ev})[0])
    ev = firma(301, SRV.KIND_BRUM_TRATTA,
               [["d", "Verona (VR)>Bologna (BO)"], ["da", "Verona (VR)"],
                ["a", "Bologna (BO)"], ["cent_km", "3"]])
    prova("il minimo al km firmato diverso da quello chiesto: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None,
                  corpo={"da": "Verona", "a": "Bologna", "evento": ev,
                         "centesimi_km": 1})[0])
    prova("un minimo fuori misura: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None,
                  corpo={"da": "Verona", "a": "Bologna", "evento": ev,
                         "centesimi_km": 500})[0])
    t = _tratta(301, "Verona", "Bologna")["tratta"]
    prova("la tratta Verona → Bologna c'e', coi giorni buoni e il minimo",
          (t["da"], t["a"], t["giorni"], t["centesimi_km"]),
          ("Verona (VR)", "Bologna (BO)", ["lun", "gio"], 3))
    _tratta(302, "Bologna", "Firenze")
    _tratta(303, "Firenze", "Roma")
    _tratta(304, "Verona", "Bologna")
    come(301)
    prova("la pagina del driver la mostra", 1,
          len(esegui(SRV.brum_stato)["tratte"]))


def strada_e_cauzioni():
    """La strada, le proposte, le cauzioni"""
    global OID, CODICE
    OID = nuovo_ordine()
    come(111)
    prova("chi compra non cerca la strada", 400,
          rifiuto(SRV.brum_strada, OID, None, corpo={})[0])
    come(222)
    r = esegui(SRV.brum_strada, OID, None, corpo={"parto_da": "Verona"})
    prova("anteprima: tre salti fino a Roma",
          ["Verona (VR)", "Bologna (BO)", "Firenze (FI)"],
          [s["da"] for s in r["strada"] or []])
    prova("anteprima: le parti fanno 5000", 5000,
          sum(s["quota_sats"] for s in r["strada"]))
    prova("anteprima: la cauzione e' il valore degli articoli", 100000,
          r["cauzione_sats"])
    prova("l'anteprima non crea niente", None,
          riga("SELECT id FROM brum_pacchi WHERE ordine_id=?", OID))
    # col bitcoin a 100.000 € i tre minimi (3 cent/km su ~360 km) fanno
    # ~10.800 sats: la spedizione da 5000 non basta, e lo si dice
    SRV._cambio_cache["valori"]["eur"] = 100_000.0
    SRV._cambio_cache["quando"] = time.time()
    r = esegui(SRV.brum_strada, OID, None, corpo={"parto_da": "Verona"})
    prova("spedizione sotto i minimi dei driver: niente strada, e il perche'",
          (None, True), (r["strada"], r.get("troppo_bassa")))
    SRV._cambio_cache["valori"]["eur"] = 0.0
    DETTI.clear()
    r = esegui(SRV.brum_strada, OID, None,
               corpo={"parto_da": "Verona", "crea": True})
    CODICE = r["codice"]
    prova("il pacco nasce col suo codice", True,
          bool(SRV.RE_BRUM_CODICE.fullmatch(CODICE)))
    salti = tutte("SELECT * FROM brum_salti ORDER BY n")
    prova("tre salti proposti", ["proposto"] * 3, [s["stato"] for s in salti])
    prova("ai tre driver e' arrivata la proposta", 3,
          sum(1 for chi, t in DETTI if "c'è un pacco sulla tua tratta" in t))
    prova("un secondo pacco sullo stesso ordine: no", 400,
          rifiuto(SRV.brum_strada, OID, None,
                  corpo={"parto_da": "Verona", "crea": True})[0])
    prova("segnare spedito a mano: no, viaggia con ₿rum", 400,
          rifiuto(SRV.segna_spedito, OID, None,
                  corpo={"corriere": "BRT", "tracking": "1"})[0])
    sid = {s["driver_id"]: s["id"] for s in salti}
    come(303)
    prova("senza indirizzo Lightning non si accetta", 400,
          rifiuto(SRV.brum_accetta, sid[303])[0])
    con = SRV.db()
    con.execute("UPDATE utenti SET ln_address='cico@wallet.test' "
                "WHERE tg_id=303")
    con.commit()
    con.close()
    come(302)
    prova("un salto non tuo: no", 400, rifiuto(SRV.brum_accetta, sid[303])[0])
    for tg in (301, 302, 303):
        come(tg)
        f = esegui(SRV.brum_accetta, sid[tg])
        prova(f"il driver {tg} riceve la fattura della cauzione", True,
              f["fattura"].startswith("lnbc100000"))
    come(301)
    prova("cauzione non ancora pagata: il salto resta accettato", "accettato",
          esegui(SRV.brum_cauzione, sid[301])["stato"])
    DETTI.clear()
    for tg in (301, 302, 303):
        FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                                sid[tg])["cauz_hash"])
        come(tg)
        esegui(SRV.brum_cauzione, sid[tg])
    prova("tutte pagate: il pacco puo' partire", "partenza",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", CODICE)["stato"])
    prova("chi vende e' avvisato", True,
          any(chi == 222 and "la strada è pronta" in t for chi, t in DETTI))


def il_no():
    """Il «no» di un driver dopo la cauzione"""
    s = riga("SELECT * FROM brum_salti WHERE driver_id=301")
    come(301)
    PAGATI.clear()
    esegui(SRV.brum_rifiuta, s["id"])
    prova("la cauzione di chi dice no torna (una riga, una volta)", 1,
          riga("SELECT COUNT(*) AS n FROM rimborsi_asta WHERE tg_id=301 AND "
               "motivo='brum_cauzione'")["n"])
    prova("...e parte da sola", 1, len(PAGATI))
    nuovo = riga("SELECT * FROM brum_salti WHERE driver_id=304")
    prova("la strada si ridisegna con l'altro driver Verona → Bologna",
          "proposto", nuovo and nuovo["stato"])
    prova("il pacco torna a cercare", "cerca",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", CODICE)["stato"])
    prova("chi ha detto no non torna sulla strada", 0,
          riga("SELECT COUNT(*) AS n FROM brum_salti WHERE driver_id=301 AND "
               "stato IN ('proposto','accettato','garantito')")["n"])
    prova("i salti dopo restano garantiti", ["garantito", "garantito"],
          [r["stato"] for r in tutte(
              "SELECT stato FROM brum_salti WHERE driver_id IN (302,303) "
              "ORDER BY n")])
    come(304)
    esegui(SRV.brum_accetta, nuovo["id"])
    FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                            nuovo["id"])["cauz_hash"])
    esegui(SRV.brum_cauzione, nuovo["id"])
    prova("di nuovo pronto a partire", "partenza",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", CODICE)["stato"])


def _consegno(tg, n, codice=None):
    come(tg)
    c = codice or CODICE
    ev = firma(tg, SRV.KIND_BRUM_PASSAGGIO,
               [["brum", SRV.brum_hash(c)], ["t", "consegna"], ["n", str(n)]])
    return esegui(SRV.brum_consegno, c, None, corpo={"evento": ev})


def _ricevo(tg, n, breve, codice=None, firma_di=None):
    come(tg)
    c = codice or CODICE
    ev = firma(firma_di or tg, SRV.KIND_BRUM_PASSAGGIO,
               [["brum", SRV.brum_hash(c)], ["t", "presa"], ["n", str(n)]],
               chi=firma_di or tg)
    return esegui(SRV.brum_ricevo, None,
                  corpo={"codice_passaggio": breve, "evento": ev})


def passaggi():
    """I passaggi di mano a due firme"""
    catena = tutte("SELECT * FROM brum_salti WHERE stato='garantito' "
                   "ORDER BY n")
    n1, n2, n3 = (s["n"] for s in catena)
    come(302)
    prova("chi non ha il pacco non lo consegna", 400,
          rifiuto(SRV.brum_consegno, CODICE, None, corpo={})[0])
    come(222)
    ev_male = firma(222, SRV.KIND_BRUM_PASSAGGIO,
                    [["brum", SRV.brum_hash(CODICE)], ["t", "consegna"],
                     ["n", str(n2)]])
    prova("firma col numero del salto sbagliato: no", 400,
          rifiuto(SRV.brum_consegno, CODICE, None,
                  corpo={"evento": ev_male})[0])
    r = _consegno(222, n1)
    breve = r["codice_passaggio"]
    prova("chi vende riceve il codice di sei segni per il primo driver",
          (True, "Dino"), (bool(SRV.RE_BRUM_BREVE.fullmatch(breve)),
                           r["a"]["nome"]))
    prova("codice giusto, persona sbagliata: no", 400,
          _rif_ricevo(302, n1, breve))
    prova("codice sbagliato: no", 400, _rif_ricevo(304, n1, "ZZZZZZ"))
    prova("firma di un altro: no", 400, _rif_ricevo(304, n1, breve, 303))
    DETTI.clear()
    _ricevo(304, n1, breve)
    o = riga("SELECT * FROM ordini WHERE id=?", OID)
    prova("il primo passaggio e' la spedizione dell'ordine",
          ("shipped", "₿rum ₿rum", CODICE), (o["stato"], o["corriere"],
                                             o["tracking"]))
    prova("il pacco e' in viaggio", "in_viaggio",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", CODICE)["stato"])
    prova("chi compra lo sa", True,
          any(chi == 111 and "partito con ₿rum ₿rum" in t for chi, t in DETTI))
    prova("lo stesso codice non vale due volte", 400,
          _rif_ricevo(304, n1, breve))
    # la cipolla: Bea vede chi glielo da' e a chi lo lascia, non chi vende
    come(302)
    inc = esegui(SRV.brum_stato)["incarichi"][0]
    prova("il driver di mezzo vede solo il salto prima e quello dopo",
          ("Dino", "Cico"), (inc["prima"]["nome"], inc["dopo"]["nome"]))
    prova("...e nessun indirizzo", None, inc["indirizzo"])
    PAGATI.clear()
    r = _consegno(304, n2)
    _ricevo(302, n2, r["codice_passaggio"])
    quota_dino = riga("SELECT quota_sats FROM brum_salti WHERE driver_id=304 "
                      "AND n=?", n1)["quota_sats"]
    prova("chi ha consegnato incassa la sua parte e la cauzione", 2,
          riga("SELECT COUNT(*) AS n FROM rimborsi_asta WHERE tg_id=304")["n"])
    prova("...partite da sole", 2, len(PAGATI))
    prova("sull'ordine resta scritto quanto e' uscito ai driver", quota_dino,
          riga("SELECT brum_pagato_sats FROM ordini WHERE id=?",
               OID)["brum_pagato_sats"])
    come(302)
    prova("a meta' strada il ritiro non si chiede (la sfida e' dell'ultimo)",
          400, rifiuto(SRV.brum_sfida, CODICE)[0])
    s_dino = riga("SELECT * FROM brum_salti WHERE driver_id=304 AND n=?", n1)
    con = SRV.db()
    doppia = SRV._brum_rendi_cauzione(con, s_dino, int(time.time()))
    con.commit()
    con.close()
    prova("la cauzione non esce due volte", (0, 1), (doppia, riga(
        "SELECT COUNT(*) AS n FROM rimborsi_asta WHERE tg_id=304 AND "
        "motivo='brum_cauzione'")["n"]))
    r = _consegno(302, n3)
    _ricevo(303, n3, r["codice_passaggio"])
    come(303)
    inc = [i for i in esegui(SRV.brum_stato)["incarichi"]
           if i["stato"] == "in_mano"][0]
    prova("l'ultimo driver, col pacco in mano, vede l'indirizzo",
          "Via del Corso 1", (inc["indirizzo"] or {}).get("via"))
    prova("...e sa di essere l'ultimo", True, inc["ultimo"])
    prova("l'ultimo non 'consegna' a un altro driver", 400,
          rifiuto(SRV.brum_consegno, CODICE, None, corpo={})[0])


def _rif_ricevo(tg, n, breve, firma_di=None):
    try:
        _ricevo(tg, n, breve, firma_di=firma_di)
    except Exception as e:
        return getattr(e, "status_code", None)
    return None


def ritiro():
    """Il ritiro firmato da chi compra"""
    come(302)
    prova("la sfida la chiede solo l'ultimo", 400,
          rifiuto(SRV.brum_sfida, CODICE)[0])
    come(303)
    sfida = esegui(SRV.brum_sfida, CODICE)["sfida"]
    come(111)
    ev = firma(111, SRV.KIND_BRUM_RITIRO,
               [["brum", SRV.brum_hash(CODICE)], ["sfida", sfida]])
    ieri = firma_sk(sk_fuori(111), SRV.KIND_BRUM_RITIRO,
                    [["brum", SRV.brum_hash(CODICE)], ["sfida", sfida]])
    prova("chi compra firma con l'account, non con un'altra chiave", 400,
          rifiuto(SRV.brum_ritiro, None,
                  corpo={"sfida": sfida, "evento": ieri})[0])
    come(303)
    prova("un altro non ritira al posto di chi compra", 400,
          rifiuto(SRV.brum_ritiro, None, corpo={"sfida": sfida, "evento": firma(
              303, SRV.KIND_BRUM_RITIRO,
              [["brum", SRV.brum_hash(CODICE)], ["sfida", sfida]])})[0])
    come(111)
    prova("una sfida sbagliata: no", 400,
          rifiuto(SRV.brum_ritiro, None, corpo={"sfida": "ZZZZZZ",
                                                "evento": ev})[0])
    PAGATI.clear()
    DETTI.clear()
    esegui(SRV.brum_ritiro, None, corpo={"sfida": sfida, "evento": ev})
    o = riga("SELECT * FROM ordini WHERE id=?", OID)
    prova("ritirato: l'ordine e' consegnato, col suo timbro",
          ("delivered", True), (o["stato"], o["consegnato"] > 0))
    prova("il pacco e' ritirato", "ritirato",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", CODICE)["stato"])
    prova("l'ultimo driver incassa parte e cauzione", 2, len(PAGATI))
    prova("ai driver sono usciti esattamente i 5000 della spedizione", 5000,
          o["brum_pagato_sats"])
    prova("le parti in tabella fanno 5000", 5000, riga(
        "SELECT SUM(importo_sats) AS s FROM rimborsi_asta WHERE "
        "motivo='brum_quota'")["s"])
    prova("chi vende incassera' gli articoli e basta", 100000,
          SRV.netto_ordine(o))
    prova("un rimborso dopo direbbe gli articoli e basta", 100000,
          SRV.importo_rimborso(o))
    prova("la cauzione di Dino, Bea, Cico (e quella di Ada) tornano",
          4, riga("SELECT COUNT(*) AS n FROM rimborsi_asta WHERE "
                  "motivo='brum_cauzione'")["n"])
    # una riga nuova di zecca (quelle del giro possono essere gia'
    # partite mentre il gesto finiva)
    con = SRV.db()
    rid = SRV._brum_riga_soldi(con, 303, 77, SRV.MOTIVO_BRUM_QUOTA, OID,
                               "nodo", int(time.time()))
    con.commit()
    con.close()
    DETTI.clear()
    asyncio.run(SRV._PAGA_VERO(rid))
    prova("la parte esce sul binario di sempre, con le sue parole",
          ("riscosso", True),
          (riga("SELECT stato FROM rimborsi_asta WHERE id=?", rid)["stato"],
           any("tratta ₿rum ₿rum" in t for _c, t in DETTI)))


def ronda():
    """La ronda: proposte scadute e pacco perso"""
    oid = nuovo_ordine()
    come(222)
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Verona", "crea": True})
    pid = riga("SELECT id FROM brum_pacchi WHERE codice=?", r["codice"])["id"]
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE pacco_id=? AND "
                "stato='proposto' AND driver_id=302", (int(time.time()) - 1,
                                                        pid))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("la proposta senza risposta scade", "scaduto",
          riga("SELECT stato FROM brum_salti WHERE pacco_id=? AND "
               "driver_id=302", pid)["stato"])
    prova("senza un altro Bologna → Firenze il pacco e' fermo", "fermo",
          riga("SELECT stato FROM brum_pacchi WHERE id=?", pid)["stato"])
    come(222)
    esegui(SRV.brum_annulla, oid)
    prova("chi vende annulla: il pacco e' annullato, i salti pure",
          ("annullato", 0),
          (riga("SELECT stato FROM brum_pacchi WHERE id=?", pid)["stato"],
           riga("SELECT COUNT(*) AS n FROM brum_salti WHERE pacco_id=? AND "
                "stato IN ('proposto','accettato','garantito')", pid)["n"]))
    # il pacco perso: un salto in mano da troppo
    oid = nuovo_ordine()
    con = SRV.db()
    adesso = int(time.time())
    # (16 dic 2026) le righe di prima stanno fuori dal conto qui sotto per
    # NUMERO, non per orologio: una cauzione resa a 304 da una scena
    # precedente nello STESSO secondo la contava (rossa una volta su tre)
    ultima_rimborso = con.execute(
        "SELECT COALESCE(MAX(id),0) FROM rimborsi_asta").fetchone()[0]
    con.execute("UPDATE ordini SET stato='shipped' WHERE id=?", (oid,))
    con.execute("INSERT INTO brum_pacchi(ordine_id, codice, venditore_id, "
                "compratore_id, da_comune, a_comune, premio_sats, valore_sats, "
                "stato, partito_il) VALUES(?, 'BRUM-PERS-0222', 222, 111, "
                "'Verona (VR)', 'Roma (RM)', 5000, 100000, 'in_viaggio', ?)",
                (oid, adesso))
    p = con.execute("SELECT id FROM brum_pacchi WHERE ordine_id=?",
                    (oid,)).fetchone()["id"]
    con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, "
                "da_comune, a_comune, quota_sats, cauzione_sats, "
                "cauz_pagata_il, cauz_cassaforte, stato, scade_il, preso_il) "
                "VALUES(?, 1, 'driver', 304, 'Verona (VR)', 'Roma (RM)', 5000, "
                "100000, ?, 'nodo', 'in_mano', ?, ?)",
                (p, adesso, adesso - 3600, adesso - 99 * 3600))
    con.commit()
    con.close()
    DETTI.clear()
    ADMIN.clear()
    asyncio.run(SRV._brum_ronda())
    prova("prima il ritardo: un avviso, il pacco no", ("in_mano", True),
          (riga("SELECT stato FROM brum_salti WHERE pacco_id=?", p)["stato"],
           any(chi == 304 and "in ritardo" in t for chi, t in DETTI)))
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE pacco_id=?",
                (adesso - (SRV.BRUM_ORE_GRAZIA + 1) * 3600, p))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("passata la grazia il pacco e' perso", "perso",
          riga("SELECT stato FROM brum_pacchi WHERE id=?", p)["stato"])
    prova("l'ordine passa ai moderatori", ("dispute", True),
          (riga("SELECT stato FROM ordini WHERE id=?", oid)["stato"],
           any("pacco perso" in t for t in ADMIN)))
    # (13 dic 2026, dalla revisione) la cauzione resta ferma: la muove
    # la decisione dei moderatori, non l'orologio
    prova("al «perso» la cauzione non si muove da sola", 0, riga(
        "SELECT COUNT(*) AS n FROM rimborsi_asta WHERE motivo IN "
        "('brum_cauzione_persa','brum_cauzione') AND importo_sats=100000 "
        "AND tg_id IN (222, 304) AND id>?", ultima_rimborso)["n"])
    asyncio.run(SRV._rimborsa_compratore(oid))
    prova("i moderatori rimborsano chi compra: la cauzione va a chi vende",
          (222, 100000), tuple(riga(
              "SELECT tg_id, importo_sats FROM rimborsi_asta WHERE "
              "motivo='brum_cauzione_persa'")))


def _in_viaggio(codice, driver=304, ordine="shipped", quota=5000,
                partito=True, tenuto=True):
    """Un ordine con un pacco partito e il suo unico salto in mano a
    `driver` (cauzione pagata): il banco delle cure della revisione."""
    oid = nuovo_ordine()
    con = SRV.db()
    adesso = int(time.time())
    con.execute("UPDATE ordini SET stato=? WHERE id=?", (ordine, oid))
    con.execute("INSERT INTO brum_pacchi(ordine_id, codice, venditore_id, "
                "compratore_id, da_comune, a_comune, premio_sats, valore_sats, "
                "stato, partito_il) VALUES(?, ?, 222, 111, 'Verona (VR)', "
                "'Roma (RM)', 5000, 100000, 'in_viaggio', ?)",
                (oid, codice, adesso if partito else 0))
    p = con.execute("SELECT id FROM brum_pacchi WHERE ordine_id=?",
                    (oid,)).fetchone()["id"]
    cur = con.execute(
        "INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, da_comune, "
        "a_comune, quota_sats, cauzione_sats, cauz_pagata_il, cauz_cassaforte, "
        "stato, scade_il, preso_il) VALUES(?, 1, 'driver', ?, 'Verona (VR)', "
        "'Roma (RM)', ?, 100000, ?, 'nodo', ?, ?, ?)",
        (p, driver, quota, adesso, "in_mano" if tenuto else "garantito",
         adesso + 3600, adesso))
    sid = cur.lastrowid
    con.commit()
    con.close()
    return oid, p, sid


def _soldi(motivo, tg, ordine_id=None):
    sql = ("SELECT COALESCE(SUM(importo_sats),0) AS s FROM rimborsi_asta "
           "WHERE motivo=? AND tg_id=?")
    par = [motivo, tg]
    if ordine_id is not None:
        sql += " AND ordine_id=?"
        par.append(ordine_id)
    return riga(sql, *par)["s"]


def rilascio():
    """Il rilascio a chi vende toglie le parti dei driver"""
    # l'ordine del giro intero: ritirato con la firma, 5000 ai driver
    USCITE.clear()
    asyncio.run(SRV._sblocca_sats(OID))
    prova("a chi vende escono gli articoli, non anche la spedizione dei "
          "driver", [(("ordini", OID, "venditore"), 100000)], USCITE)
    o = riga("SELECT * FROM ordini WHERE id=?", OID)
    prova("l'ordine e' chiuso: chi vende ha i suoi sats",
          ("released", 100000 + 5000), (o["stato"], 100000
                                         + o["brum_pagato_sats"]))


def revisione():
    """Le cure della revisione: partito, conferma, perso, doppioni"""
    # 2) un pacco partito non e' mai «fermo» e non si annulla
    oid, p, sid = _in_viaggio("BRUM-PART-0222")
    con = SRV.db()
    # il salto finisce a Bolzano, dove nessun driver riparte per Roma
    con.execute("UPDATE brum_salti SET a_comune='Bolzano (BZ)' WHERE id=?",
                (sid,))
    ADMIN.clear()
    pacco = con.execute("SELECT * FROM brum_pacchi WHERE id=?", (p,)).fetchone()
    avvisi = SRV._brum_pianifica(con, pacco, 2)
    con.commit()
    con.close()
    prova("partito e senza strada per il resto: resta in viaggio, lo dice ai "
          "moderatori", ("in_viaggio", True),
          (riga("SELECT stato FROM brum_pacchi WHERE id=?", p)["stato"],
           any(a[0] == "admin" and "non trova la strada" in a[1]
               for a in avvisi)))
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET stato='fermo' WHERE id=?", (p,))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("la ronda non annulla un pacco partito (anche se segnato fermo)",
          ("fermo", "in_mano", 0),
          (riga("SELECT stato FROM brum_pacchi WHERE id=?", p)["stato"],
           riga("SELECT stato FROM brum_salti WHERE id=?", sid)["stato"],
           _soldi("brum_cauzione", 304, 0) - _soldi("brum_cauzione", 304, 0)
           + riga("SELECT cauz_rid FROM brum_salti WHERE id=?", sid)["cauz_rid"]))
    come(222)
    prova("chi vende non annulla un pacco partito", 400,
          rifiuto(SRV.brum_annulla, oid)[0])
    con = SRV.db()
    s = con.execute("SELECT * FROM brum_salti WHERE id=?", (sid,)).fetchone()
    prova("un salto in mano non si annulla mai (la cauzione resta)",
          ([], "in_mano", 0),
          (SRV._brum_annulla_salto(con, s, int(time.time())),
           con.execute("SELECT stato FROM brum_salti WHERE id=?",
                       (sid,)).fetchone()["stato"],
           con.execute("SELECT cauz_rid FROM brum_salti WHERE id=?",
                       (sid,)).fetchone()["cauz_rid"]))
    con.close()

    # 3) la «Conferma» normale chiude il salto in mano
    oid, p, sid = _in_viaggio("BRUM-CONF-0222", driver=302,
                              ordine="confirmed")
    USCITE.clear()
    asyncio.run(SRV._sblocca_sats(oid))
    prova("la conferma normale: il salto in mano e' consegnato, il pacco "
          "ritirato", ("consegnato", "ritirato"),
          (riga("SELECT stato FROM brum_salti WHERE id=?", sid)["stato"],
           riga("SELECT stato FROM brum_pacchi WHERE id=?", p)["stato"]))
    prova("...il driver ha la sua parte e la cauzione",
          (5000, 100000), (_soldi("brum_quota", 302, oid),
                           riga("SELECT importo_sats FROM rimborsi_asta "
                                "WHERE id=(SELECT cauz_rid FROM brum_salti "
                                "WHERE id=?)", sid)["importo_sats"]))
    prova("...e a chi vende escono gli articoli e basta",
          [(("ordini", oid, "venditore"), 100000)], USCITE)

    # 3) il «perso» e poi i sats a chi vende: la cauzione torna al driver
    oid, p, sid = _in_viaggio("BRUM-PERD-0222", driver=301)
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (int(time.time()) - (SRV.BRUM_ORE_GRAZIA + 2) * 3600, sid))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("perso: l'ordine e' in disputa, la cauzione ferma",
          ("perso", "dispute", 0),
          (riga("SELECT stato FROM brum_salti WHERE id=?", sid)["stato"],
           riga("SELECT stato FROM ordini WHERE id=?", oid)["stato"],
           riga("SELECT cauz_rid FROM brum_salti WHERE id=?", sid)["cauz_rid"]))
    asyncio.run(SRV._sblocca_sats(oid))
    prova("i moderatori danno i sats a chi vende: la cauzione torna al "
          "driver", (301, "brum_cauzione", 100000), tuple(riga(
              "SELECT tg_id, motivo, importo_sats FROM rimborsi_asta WHERE "
              "id=(SELECT cauz_rid FROM brum_salti WHERE id=?)", sid)))

    # 4) il salto si chiude una volta sola, anche con una riga vecchia
    oid, p, sid = _in_viaggio("BRUM-DOPP-0222", driver=303)
    con = SRV.db()
    s = con.execute("SELECT * FROM brum_salti WHERE id=?", (sid,)).fetchone()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    adesso = int(time.time())
    a1 = SRV._brum_chiudi_salto(con, s, o, adesso)
    a2 = SRV._brum_chiudi_salto(con, s, o, adesso)
    con.commit()
    con.close()
    prova("due chiusure con la stessa riga: la parte esce una volta",
          (2, 0, 5000, 5000), (len(a1), len(a2), _soldi("brum_quota", 303, oid),
                               riga("SELECT brum_pagato_sats FROM ordini "
                                    "WHERE id=?", oid)["brum_pagato_sats"]))
    oid, p, sid = _in_viaggio("BRUM-QUOT-0222", driver=303)
    con = SRV.db()
    s = con.execute("SELECT * FROM brum_salti WHERE id=?", (sid,)).fetchone()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    q1 = SRV._brum_paga_quota(con, s, o, adesso)
    q2 = SRV._brum_paga_quota(con, s, o, adesso)
    con.commit()
    con.close()
    prova("la quota con una riga vecchia: una mano sola", (True, 0, 5000),
          (q1 > 0, q2, riga("SELECT brum_pagato_sats FROM ordini WHERE id=?",
                            oid)["brum_pagato_sats"]))
    ok = SRV._lucchetti_ordine is not None and all(
        "async with _lucchetti_ordine[" in __import__("inspect").getsource(f)
        for f in (SRV.brum_ricevo, SRV.brum_ritiro))
    prova("ricevo e ritiro passano dal lucchetto dell'ordine", True, ok)


def _due_salti(codice, consegna_fa_min=None, prima=304, dopo=302):
    """Un pacco partito con due salti: il primo in mano a `prima` col tempo
    finito, il secondo garantito da `dopo` (cauzione pagata). Con
    `consegna_fa_min` chi ha il pacco ha premuto «Consegno» tanti minuti fa."""
    oid = nuovo_ordine()
    con = SRV.db()
    adesso = int(time.time())
    con.execute("UPDATE ordini SET stato='shipped' WHERE id=?", (oid,))
    con.execute("INSERT INTO brum_pacchi(ordine_id, codice, venditore_id, "
                "compratore_id, da_comune, a_comune, premio_sats, valore_sats, "
                "stato, partito_il) VALUES(?, ?, 222, 111, 'Verona (VR)', "
                "'Roma (RM)', 5000, 100000, 'in_viaggio', ?)",
                (oid, codice, adesso - 99 * 3600))
    p = con.execute("SELECT id FROM brum_pacchi WHERE ordine_id=?",
                    (oid,)).fetchone()["id"]
    s1 = con.execute(
        "INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, da_comune, "
        "a_comune, quota_sats, cauzione_sats, cauz_pagata_il, "
        "cauz_cassaforte, stato, scade_il, preso_il) VALUES(?, 1, 'driver', "
        "?, 'Verona (VR)', 'Bologna (BO)', 2500, 100000, ?, 'nodo', "
        "'in_mano', ?, ?)", (p, prima, adesso, adesso - 60,
                             adesso - 99 * 3600)).lastrowid
    chiesta = adesso - consegna_fa_min * 60 if consegna_fa_min else 0
    s2 = con.execute(
        "INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, da_comune, "
        "a_comune, quota_sats, cauzione_sats, cauz_pagata_il, "
        "cauz_cassaforte, cauz_hash, stato, consegna_chiesta_il, "
        "codice_passaggio) VALUES(?, 2, 'driver', ?, 'Bologna (BO)', "
        "'Roma (RM)', 2500, 100000, ?, 'nodo', ?, 'garantito', ?, ?)",
        (p, dopo, adesso, f"cauzmanc{codice}", chiesta,
         "ABCDEF" if chiesta else "")).lastrowid
    con.commit()
    con.close()
    return oid, p, s1, s2


def quattro():
    """Le quattro falle: punto senza chiave, leva spenta, chi non viene, cancellazione"""
    # 1) IL TITOLARE DEL PUNTO SENZA CHIAVE NON ENTRA IN STRADA
    con = SRV.db()
    prova("il titolare che firma firma per il punto", 400,
          SRV._brum_titolare(con, "da-gino"))
    # dal 14 dic la chiave e' l'account: a un titolare manca solo se il
    # suo account non puo' firmare (qui: finto, per lui solo)
    giudice = SRV._brum_chiave_di
    SRV._brum_chiave_di = lambda c, tg: "" if tg == 400 else giudice(c, tg)
    try:
        prova("...se non puo' firmare nessuno firma per lui", 0,
              SRV._brum_titolare(con, "da-gino"))
        con.close()
        oid = nuovo_ordine(punto="da-gino")
        come(222)
        r = esegui(SRV.brum_strada, oid, None, corpo={"parto_da": "Verona"})
        prova("un punto d'arrivo il cui titolare non firma: niente strada",
              None, r["strada"])
    finally:
        SRV._brum_chiave_di = giudice

    # 2) A LEVA SPENTA I PACCHI GIA' NATI ARRIVANO
    oid, p, sid = _in_viaggio("BRUM-LEVA-0222", driver=301)
    SRV.BRUM_BRUM_ATTIVO = False
    try:
        come(301)
        prova("leva spenta: chi ha il pacco in mano entra ancora", True,
              esegui(SRV.brum_stato)["ok"])
        come(111)
        import json
        prova("leva spenta: chi compra ha ancora il seme per il ritiro",
              pub_di(111), json.loads(esegui(SRV.brum_seme).body)["chiave"])
        come(999)
        prova("leva spenta: chi non c'entra resta fuori (anche un moderatore)", 404,
              rifiuto(SRV.brum_stato)[0])
        prova("la ronda gira anche a leva spenta", False,
              "BRUM_BRUM_ATTIVO" in __import__("inspect").getsource(
                  SRV._orologio_brum))
        # un pacco non ancora uscito di casa non cerca strade nuove
        oid2 = nuovo_ordine()
        con = SRV.db()
        con.execute("INSERT INTO brum_pacchi(ordine_id, codice, venditore_id, "
                    "compratore_id, da_comune, a_comune, premio_sats, "
                    "valore_sats, stato) VALUES(?, 'BRUM-LEVB-0222', 222, 111, "
                    "'Verona (VR)', 'Bologna (BO)', 5000, 100000, 'cerca')",
                    (oid2,))
        pacco = con.execute("SELECT * FROM brum_pacchi WHERE ordine_id=?",
                            (oid2,)).fetchone()
        SRV._brum_pianifica(con, pacco)
        con.commit()
        prova("leva spenta: il pacco non partito e' fermo, nessuna proposta",
              ("fermo", 0),
              (con.execute("SELECT stato FROM brum_pacchi WHERE id=?",
                           (pacco["id"],)).fetchone()["stato"],
               con.execute("SELECT COUNT(*) AS n FROM brum_salti WHERE "
                           "pacco_id=?", (pacco["id"],)).fetchone()["n"]))
        con.close()
    finally:
        SRV.BRUM_BRUM_ATTIVO = True

    # 3) CHI DOVEVA PRENDERE IL PACCO NON VIENE
    oid, p, s1, s2 = _due_salti("BRUM-MANC-0222", consegna_fa_min=45)
    DETTI.clear()
    ADMIN.clear()
    asyncio.run(SRV._brum_ronda())
    a, b = (riga("SELECT * FROM brum_salti WHERE id=?", x) for x in (s1, s2))
    # (revisione della promozione, 18 dic 2026) il codice era stato
    # mostrato: chi non l'ha usato puo' anche aver preso il pacco senza
    # firmare, e la sua cauzione resta ferma per i moderatori
    prova("chi non viene: il suo salto cade, la sua cauzione resta ferma (-3)",
          ("scaduto", -3), (b["stato"], b["cauz_rid"]))
    prova("...e i moderatori sanno come deciderla", True,
          any("non ha firmato il passaggio" in t and f"/brum {s2} venditore" in t
              for t in ADMIN))
    prova("...chi ha il pacco lo tiene, con le ore in piu'",
          ("in_mano", True, True, "in_viaggio"),
          (a["stato"], a["scade_il"] > time.time() + 70 * 3600,
           a["prorogato_il"] > 0,
           riga("SELECT stato FROM brum_pacchi WHERE id=?", p)["stato"]))
    prova("...e lo sa", True, any(chi == 304 and "non si è presentato" in t
                                  for chi, t in DETTI))
    prova("...l'ordine non va in disputa", "shipped",
          riga("SELECT stato FROM ordini WHERE id=?", oid)["stato"])
    # la seconda volta si va per la strada di sempre
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (int(time.time()) - (SRV.BRUM_ORE_GRAZIA + 1) * 3600, s1))
    # un altro driver garantito, e un altro «Consegno» a vuoto
    con.execute("UPDATE brum_salti SET stato='annullato' WHERE pacco_id=? "
                "AND n>1 AND stato IN ('proposto','accettato','garantito')",
                (p,))
    con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, "
                "da_comune, a_comune, stato, consegna_chiesta_il) VALUES(?, "
                "9, 'driver', 303, 'Bologna (BO)', 'Roma (RM)', 'garantito', "
                "?)", (p, int(time.time()) - 3600))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("una proroga sola: la seconda volta il pacco e' perso", "perso",
          riga("SELECT stato FROM brum_salti WHERE id=?", s1)["stato"])
    # controprove: niente «Consegno», o un codice ancora buono
    for cod, fa, nome in (("BRUM-MANN-0222", None, "senza «Consegno»"),
                          ("BRUM-MANF-0222", 5, "col codice ancora buono")):
        oid, p, s1, s2 = _due_salti(cod, consegna_fa_min=fa)
        DETTI.clear()
        asyncio.run(SRV._brum_ronda())
        prova(f"{nome}: niente proroga, il ritardo di sempre",
              ("garantito", 0, True),
              (riga("SELECT stato FROM brum_salti WHERE id=?", s2)["stato"],
               riga("SELECT prorogato_il FROM brum_salti WHERE id=?",
                    s1)["prorogato_il"],
               any(chi == 304 and "in ritardo" in t for chi, t in DETTI)))
    # all'ultima tappa chi ha comprato non firma il ritiro
    oid, p, sid = _in_viaggio("BRUM-ULTI-0222", driver=303)
    con = SRV.db()
    adesso = int(time.time())
    con.execute("UPDATE brum_salti SET scade_il=?, preso_il=? WHERE id=?",
                (adesso - 60, adesso - 99 * 3600, sid))
    con.execute("UPDATE brum_pacchi SET sfida='XYZ234', sfida_il=? WHERE id=?",
                (adesso - 3600, p))
    con.commit()
    con.close()
    ADMIN.clear()
    asyncio.run(SRV._brum_ronda())
    prova("ultima tappa, chi compra non ritira: ore in piu' e moderatori",
          ("in_mano", True, True),
          (riga("SELECT stato FROM brum_salti WHERE id=?", sid)["stato"],
           riga("SELECT prorogato_il FROM brum_salti WHERE id=?",
                sid)["prorogato_il"] > 0,
           any("non ha firmato il ritiro" in t for t in ADMIN)))

    # 3b) CHI HA IL PACCO SA QUANDO IL PROSSIMO E' PRONTO
    oid, p, s1, s2 = _due_salti("BRUM-PRON-0222")
    con = SRV.db()
    con.execute("UPDATE brum_salti SET stato='accettato', cauz_pagata_il=0, "
                "scade_il=? WHERE id=?", (int(time.time()) + 3600, s2))
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (int(time.time()) + 3600, s1))
    con.commit()
    con.close()
    FATTURE_PAGATE.add("cauzmancBRUM-PRON-0222")
    DETTI.clear()
    avvisi = asyncio.run(SRV._brum_guarda_cauzione(s2))
    con = SRV.db()
    pacco = con.execute("SELECT * FROM brum_pacchi WHERE id=?", (p,)).fetchone()
    ancora = SRV._brum_avvisa_pronto(con, pacco, int(time.time()))
    con.close()
    prova("il prossimo e' garantito: chi ha il pacco lo sa, una volta",
          (1, []), (sum(1 for x in avvisi if x[0] == 304
                        and "è pronto" in x[1]), ancora))

    # 1b) una strada ridisegnata che ripassa dallo stesso punto non
    #     riavvisa il titolare
    oid, p, sid = _in_viaggio("BRUM-PUNT-0222", driver=302)
    con = SRV.db()
    adesso = int(time.time())
    for st, avv in (("annullato", adesso - 600), ("garantito", 0)):
        con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, driver_id, "
                    "punto, da_comune, a_comune, stato, avvisato_il) VALUES"
                    "(?, 2, 'punto', 400, 'da-gino', 'Roma (RM)', 'Roma (RM)', "
                    "?, ?)", (p, st, avv))
    pacco = con.execute("SELECT * FROM brum_pacchi WHERE id=?", (p,)).fetchone()
    prima = SRV._brum_avvisa_punti(con, pacco, adesso)
    con.execute("UPDATE brum_salti SET avvisato_il=0 WHERE pacco_id=? AND "
                "tipo='punto'", (p,))
    dopo = SRV._brum_avvisa_punti(con, pacco, adesso)
    con.rollback()
    con.close()
    prova("il punto gia' avvisato per quel pacco non si riavvisa; mai "
          "avvisato si'", (0, 1), (len(prima), len(dopo)))

    # 4) LA CANCELLAZIONE DELL'ACCOUNT
    oid, p, s1, s2 = _due_salti("BRUM-CANC-0222", prima=305, dopo=306)
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (int(time.time()) + 3600, s1))
    con.commit()
    imp = SRV._impegni_cancellazione(con, 305)
    prova("col pacco in mano non si cancella l'account", True,
          any("affidato a te" in v for v in imp))
    con.execute("UPDATE brum_salti SET stato='perso' WHERE id=?", (s1,))
    con.commit()
    prova("con la cauzione ferma di un pacco perso nemmeno", True,
          any("decisione dei moderatori" in v
              for v in SRV._impegni_cancellazione(con, 305)))
    con.execute("UPDATE brum_salti SET stato='consegnato', cauz_rid=9 "
                "WHERE id=?", (s1,))
    con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, registrato) "
                "VALUES(305, 'Elio', 1)")
    con.execute("INSERT INTO brum_chiavi(tg_id, pubkey, creato) "
                "VALUES(305, ?, 1)", ("e5" * 32,))
    con.execute("INSERT INTO brum_tratte(tg_id, da_comune, a_comune, attiva) "
                "VALUES(305, 'Verona (VR)', 'Bologna (BO)', 1)")
    con.commit()
    prova("a pacco consegnato nessun impegno di ₿rum", False,
          any("₿rum" in v for v in SRV._impegni_cancellazione(con, 305)))
    con.close()
    esito = SRV.esegui_cancellazione(305)
    prova("cancellato: via la chiave e le tratte, il salto passa al fantasma",
          (None, None, esito["fantasma"]),
          (riga("SELECT 1 FROM brum_chiavi WHERE tg_id=305"),
           riga("SELECT 1 FROM brum_tratte WHERE tg_id=305"),
           riga("SELECT driver_id FROM brum_salti WHERE id=?", s1)["driver_id"]))


def due():
    """Le ultime due: il rimborso col pacco in viaggio e /brum"""
    # il rimborso deciso col pacco in mano a un driver: al «perso» la
    # cauzione resta ferma, non va da sola a chi vende
    oid, p, sid = _in_viaggio("BRUM-RIMB-0222", driver=303)
    asyncio.run(SRV._rimborsa_compratore(oid))
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (int(time.time()) - (SRV.BRUM_ORE_GRAZIA + 2) * 3600, sid))
    con.commit()
    con.close()
    ADMIN.clear()
    asyncio.run(SRV._brum_ronda())
    prova("rimborso col pacco in viaggio, poi perso: la cauzione resta ferma",
          ("perso", 0, True),
          (riga("SELECT stato FROM brum_salti WHERE id=?", sid)["stato"],
           riga("SELECT cauz_rid FROM brum_salti WHERE id=?", sid)["cauz_rid"],
           any(f"/brum {sid} venditore" in t for t in ADMIN)))
    # /brum: chi non e' moderatore non lo vede; il moderatore elenca e decide
    detti = []

    async def bot_finto(metodo, dati=None, *a, **k):
        detti.append((metodo, (dati or {}).get("chat_id"),
                      (dati or {}).get("text", "")))
        return {"ok": True}

    vero_bot, vero_sc = SRV.bot_api, SRV._comando_sconosciuto

    async def sconosciuto(chat):
        detti.append(("sconosciuto", chat, ""))
    SRV.bot_api, SRV._comando_sconosciuto = bot_finto, sconosciuto
    try:
        asyncio.run(SRV.comando_brum({"id": 303}, f"/brum {sid} driver"))
        prova("/brum da chi non e' moderatore: comando sconosciuto, niente "
              "soldi", (("sconosciuto", 303, ""), 0),
              (detti[-1], riga("SELECT cauz_rid FROM brum_salti WHERE id=?",
                               sid)["cauz_rid"]))
        asyncio.run(SRV.comando_brum({"id": 999}, "/brum"))
        prova("/brum elenca le cauzioni ferme", True,
              f"#{sid}" in detti[-1][2])
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {sid} pippo"))
        prova("...una parola che non e' venditore o driver: l'aiuto, niente "
              "soldi", (True, 0), ("Per decidere" in detti[-1][2],
                                  riga("SELECT cauz_rid FROM brum_salti WHERE "
                                       "id=?", sid)["cauz_rid"]))
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {sid} driver"))
        prova("/brum <salto> driver: la cauzione torna al driver",
              (303, "brum_cauzione", 100000), tuple(riga(
                  "SELECT tg_id, motivo, importo_sats FROM rimborsi_asta "
                  "WHERE id=(SELECT cauz_rid FROM brum_salti WHERE id=?)",
                  sid)))
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {sid} venditore"))
        prova("...una volta sola: la seconda decisione non muove niente",
              (True, 1), ("❌" in detti[-1][2], riga(
                  "SELECT COUNT(*) AS n FROM rimborsi_asta WHERE motivo IN "
                  "('brum_cauzione','brum_cauzione_persa') AND importo_sats="
                  "100000 AND tg_id IN (222, 303) AND id>=(SELECT cauz_rid "
                  "FROM brum_salti WHERE id=?)", sid)["n"]))
        # l'altra decisione, su un altro perso
        oid, p, sid2 = _in_viaggio("BRUM-RIMC-0222", driver=301)
        con = SRV.db()
        con.execute("UPDATE brum_salti SET stato='perso' WHERE id=?", (sid2,))
        con.commit()
        con.close()
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {sid2} venditore"))
        prova("/brum <salto> venditore: la cauzione a chi vende",
              (222, "brum_cauzione_persa", 100000), tuple(riga(
                  "SELECT tg_id, motivo, importo_sats FROM rimborsi_asta "
                  "WHERE id=(SELECT cauz_rid FROM brum_salti WHERE id=?)",
                  sid2)))
    finally:
        SRV.bot_api, SRV._comando_sconosciuto = vero_bot, vero_sc
    # la statistica del negozio e il sollecito tolgono la parte dei driver
    import inspect
    prova("il sollecito d'incasso legge la parte dei driver (netto_ordine "
          "giusto)", True,
          "brum_pagato_sats" in inspect.getsource(SRV.sollecita_incassi))


def punto():
    """Il Punto di Barattolo con lo stesso protocollo"""
    SRV._PUNTI = None
    SRV.imposta_punti(["da-gino"])
    SRV._PUNTI = None
    oid = nuovo_ordine(punto="da-gino")
    con = SRV.db()
    con.execute("UPDATE ordini SET punto_ritiro='Da Gino' WHERE id=?", (oid,))
    con.commit()
    con.close()
    come(222)
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Verona", "crea": True})
    codice = r["codice"]
    DETTI.clear()
    pid = riga("SELECT id FROM brum_pacchi WHERE codice=?", codice)["id"]
    catena = tutte("SELECT * FROM brum_salti WHERE pacco_id=? AND stato IN "
                   "('proposto','garantito') ORDER BY n", pid)
    prova("in fondo alla strada c'e' il punto, gia' garantito",
          ("punto", "garantito", 400),
          (catena[-1]["tipo"], catena[-1]["stato"], catena[-1]["driver_id"]))
    come(400)
    prova("il punto d'ARRIVO (scelto da chi compra) non si rifiuta", 400,
          rifiuto(SRV.brum_rifiuta, catena[-1]["id"])[0])
    for s in catena[:-1]:
        come(s["driver_id"])
        esegui(SRV.brum_accetta, s["id"])
        FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                                s["id"])["cauz_hash"])
        esegui(SRV.brum_cauzione, s["id"])
    prova("pronto a partire", "partenza",
          riga("SELECT stato FROM brum_pacchi WHERE id=?", pid)["stato"])
    prova("il titolare del punto lo sa, una volta", 1,
          sum(1 for chi, t in DETTI if chi == 400 and "passerà dal tuo punto" in t))
    chi = 222
    for s in catena:
        r = _consegno(chi, s["n"], codice)
        _ricevo(s["driver_id"], s["n"], r["codice_passaggio"], codice)
        chi = s["driver_id"]
    prova("arrivato al punto: pronto per il ritiro", "pronto",
          riga("SELECT stato FROM brum_pacchi WHERE id=?", pid)["stato"])
    come(111)
    v = esegui(SRV.brum_ordine, oid)
    prova("chi compra vede dove ritirarlo", "Da Gino",
          ((v["pacco"] or {}).get("ritira") or {}).get("punto", {}).get("nome"))
    come(400)
    sfida = esegui(SRV.brum_sfida, codice)["sfida"]
    come(111)
    esegui(SRV.brum_ritiro, None, corpo={"sfida": sfida, "evento": firma(
        111, SRV.KIND_BRUM_RITIRO,
        [["brum", SRV.brum_hash(codice)], ["sfida", sfida]])})
    prova("ritirato al punto con la firma di chi compra",
          ("ritirato", "delivered"),
          (riga("SELECT stato FROM brum_pacchi WHERE id=?", pid)["stato"],
           riga("SELECT stato FROM ordini WHERE id=?", oid)["stato"]))


def libro_mastro():
    """Il libro mastro legge le colonne nuove"""
    import sqlite3
    # le righe che cominciano col punto sono comandi del sqlite3 a riga
    # di comando (`.mode column`), non SQL
    sql = "\n".join(r for r in open(os.path.join(QUI, "query_libro_mastro.sql"),
                                     encoding="utf-8").read().splitlines()
                     if not r.startswith("."))
    con = sqlite3.connect(SRV.DB)
    try:
        con.executescript(sql)
        esito = "ok"
    except sqlite3.Error as e:
        esito = str(e)
    con.close()
    prova("la query del libro mastro gira col database di ₿rum", "ok", esito)


def fusione():
    """L'unione Telegram + Nostr: tratte e pacchi seguono, la chiave e' l'account Telegram"""
    con = SRV.db()
    for nostr, tg in ((-55, 306), (-56, 307)):
        con.execute("INSERT INTO utenti(tg_id, nome, npub, npub_accesso) "
                    "VALUES (?, 'Nostr', ?, ?)",
                    (nostr, f"npub1prova{-nostr}", f"npub1prova{-nostr}"))
        con.execute("INSERT INTO utenti(tg_id, nome) VALUES (?, 'Tg')", (tg,))
        # una riga di ieri della meta' Nostr (le dodici parole)
        con.execute("INSERT INTO brum_chiavi(tg_id, pubkey, creato) "
                    "VALUES (?, ?, 1)", (nostr, f"{-nostr:02d}" * 32))
        con.execute("INSERT INTO brum_tratte(tg_id, da_comune, a_comune, "
                    "attiva) VALUES (?, 'Verona (VR)', 'Bologna (BO)', 1)",
                    (nostr,))
        # (dalla revisione dei viaggi) e un viaggio a date fisse
        con.execute("INSERT INTO brum_viaggi(tg_id, d, tappe, ultimo_giorno, "
                    "attivo) VALUES (?, ?, '[]', '2099-01-01', 1)",
                    (nostr, f"viaggio-{-nostr:016d}"))
    con.commit()
    con.close()
    esiti = [SRV.esegui_fusione(306, -55), SRV.esegui_fusione(307, -56)]
    prova("le due unioni passano", [False, False],
          [isinstance(e, str) for e in esiti])
    prova("la tratta passa all'account Telegram, spenta: la firmava la npub",
          (0, 0), (riga("SELECT attiva FROM brum_tratte WHERE tg_id=306")["attiva"],
                   riga("SELECT attiva FROM brum_tratte WHERE tg_id=307")["attiva"]))
    prova("anche il viaggio passa all'account Telegram, spento", (0, None),
          (riga("SELECT attivo FROM brum_viaggi WHERE tg_id=306")["attivo"],
           riga("SELECT 1 FROM brum_viaggi WHERE tg_id=-55")))
    prova("la riga di ieri della meta' Nostr se ne va", (None, None),
          (riga("SELECT 1 FROM brum_chiavi WHERE tg_id=-55"),
           riga("SELECT 1 FROM brum_chiavi WHERE tg_id=-56")))
    con = SRV.db()
    prova("dopo l'unione firma con la chiave dell'account", pub_di(306),
          SRV._brum_chiave_di(con, 306))
    con.close()


# --- «CERCO CHI LO PORTA» su Nostr (14 dic 2026) ----------------------
class _ChiaveCasa:
    """La chiave di Barattolo nel collaudo, senza coincurve: firma con
    `schnorr_puro`, come i driver."""
    def __init__(self, sk):
        self.sk = sk

    def sign_schnorr(self, msg):
        import schnorr_puro
        return schnorr_puro.firma(self.sk, msg)


def _ordine_napoli():
    con = SRV.db()
    for tg, nome, xp in ((310, "Vende2", 200), (311, "Compra2", 200),
                         (313, "Nuovo", 0)):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                    "registrato, ln_address, xp, vendite_ok) "
                    "VALUES(?,?,?,1,?,?,?)",
                    (tg, nome, nome.lower(), f"{nome.lower()}@wallet.test",
                     xp, 5 if xp else 0))
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats,foto,nostr_event_id) VALUES(310,'Il nome della rosa',"
        "'desc',83000,'Libri','Trento (TN)','attivo',1,'spedizione',1,"
        "'sats','buono',5000,'[\"rosa1.jpg\"]','e1')")
    aid = cur.lastrowid
    ind = SRV._cifra_contenuto(json.dumps({
        "nome": "Gennaro Esposito", "via": "Via Napoli 9", "cap": "80078",
        "citta": "Pozzuoli", "provincia": "NA", "telefono": "333",
        "note": ""}))
    adesso = int(time.time())
    cur = con.execute(
        "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
        "prezzo_sats, stato, payment_hash, consegna_scelta, spedizione_sats, "
        "protezione_sats, cassaforte, indirizzo, via_punto, punto_barattolo, "
        "creato, aggiornato) VALUES(?,311,310,88000,'locked',?,"
        "'spedizione',5000,0,'nodo',?,0,'',?,?)",
        (aid, f"hn{aid}", ind, adesso, adesso))
    oid = cur.lastrowid
    con.commit()
    con.close()
    return oid, aid


def _offerta(tg, a_ref, fino="", cent=3, d=None, firma_fino=None, **k):
    come(tg)
    pacco = riga("SELECT * FROM brum_pacchi WHERE ordine_id=?", RICH["oid"])
    fino_c = SRV.comune_da_zona(fino) if fino else ""
    ev = firma(tg, SRV.KIND_BRUM_OFFERTA,
               [["a", a_ref], ["da", pacco["da_comune"]],
                ["fino", firma_fino or fino_c or "arrivo"],
                ["cent_km", str(cent)]], "🙋 Lo porto io")
    return (d or RICH["d"]), {"fino": fino, "centesimi_km": cent,
                              "evento": ev, **k}


RICH = {}


def richiesta():
    """«Cerco chi lo porta» su Nostr e «Lo porto io»"""
    import schnorr_puro
    sk_casa = hashlib.sha256(b"brum-casa-collaudo").digest()
    pub_casa = schnorr_puro.pubblica(sk_casa).hex()
    prima = (SRV._NOSTR, SRV._brum_pubblica, SRV._spedisci_ai_relay,
             SRV._brum_richieste_pubblica)
    SRV._NOSTR = (_ChiaveCasa(sk_casa), pub_casa)
    # in casa: gli eventi del protocollo (la risposta 7773)
    SRV._brum_pubblica = lambda ev: CASA.append(ev)
    # in piazza: quel che arriva ai relay, e quanti lo prendono
    async def spedisci(ev, relays=None):
        USCITI.append((ev, list(relays or [])))
        return RELAY["presi"] if RELAY["presi"] is not None else len(relays or [])
    SRV._spedisci_ai_relay = spedisci
    # i gesti mettono le richieste in coda; il collaudo le manda a mano
    SRV._brum_richieste_pubblica = lambda lista: CODA.extend(lista or [])
    SRV._cambio_cache["valori"]["eur"] = 0.0
    try:
        _richiesta(pub_casa)
    finally:
        (SRV._NOSTR, SRV._brum_pubblica, SRV._spedisci_ai_relay,
         SRV._brum_richieste_pubblica) = prima
        SRV.BRUM_BRUM_ATTIVO = True
        SRV.BRUM_FOTO_IN_PIAZZA = False


USCITI, CASA, CODA = [], [], []
RELAY = {"presi": None}


def _manda():
    lista = list(CODA)
    CODA.clear()
    asyncio.run(SRV._brum_richieste_manda(lista))


def _uscite(kind=None):
    kind = kind or SRV.KIND_BRUM_RICHIESTA
    return [e for e, r in USCITI if e.get("kind") == kind]


def _stato_ev(e):
    return next((t[1] for t in e["tags"] if t[0] == "stato"), "")


def _richiesta(pub_casa):
    # i giudici puri
    prova("la provincia: «Pozzuoli (NA)» → «provincia di Napoli (NA)»",
          "provincia di Napoli (NA)", SRV.brum_provincia("Pozzuoli (NA)"))
    prova("un comune del Ticino: «Canton Ticino (TI)»", "Canton Ticino (TI)",
          SRV.brum_provincia(SRV.comune_da_zona("Bellinzona")))
    prova("senza sigla nessuna provincia (mai il comune al suo posto)", "",
          SRV.brum_provincia("Pozzuoli"))
    prova("gli stati in piazza",
          ["aperta", "trovata", "trovata", "in_viaggio", "in_viaggio",
           "consegnata", "chiusa", "chiusa"],
          [SRV.brum_richiesta_stato(x) for x in (
              "fermo", "cerca", "partenza", "in_viaggio", "pronto",
              "ritirato", "annullato", "perso")])
    prova("la cauzione a fasce: 83.000 → fino a 100.000, 100.001 → 250.000",
          [100_000, 250_000, 10_000],
          [SRV.brum_fascia_cauzione(83_000),
           SRV.brum_fascia_cauzione(100_001), SRV.brum_fascia_cauzione(1)])
    kmb = [SRV._brum_richiesta_km({"da_comune": "Trento (TN)",
                                   "a_comune": SRV.comune_da_zona(c)})
           for c in ("Bolzano", "Vipiteno", "Brunico")]
    prova("i km vanno al centro della provincia: uguali per ogni comune "
          "d'arrivo (Bolzano, Vipiteno, Brunico), a fasce di 50",
          (True, True, True),
          (kmb[0] == kmb[1] == kmb[2], kmb[0] % 50 == 0, kmb[0] > 0))
    km = [SRV._brum_richiesta_km({"da_comune": "Trento (TN)",
                                  "a_comune": "Pozzuoli (NA)"})]
    prova("il d della richiesta non e' l'impronta dell'etichetta", True,
          SRV.brum_richiesta_d("BRUM-AAAA-BBBB")
          != SRV.brum_hash("BRUM-AAAA-BBBB")[:32])
    n = SRV.brum_naddr(30402, pub_casa, "barattolo-7")
    prova("la naddr si rilegge uguale",
          {"identificatore": "barattolo-7", "pubkey": pub_casa,
           "kind": 30402, "relays": []}, SRV.decodifica_naddr(n))
    con = SRV.db()
    prova("i pacchi senza «Chiedilo su Nostr» (tutti quelli di prima) non "
          "vanno mai in piazza", [], SRV._brum_richieste_in_pari(con))
    con.close()

    oid, aid = _ordine_napoli()
    RICH["oid"] = oid
    come(310)
    r = esegui(SRV.brum_strada, oid, None, corpo={"parto_da": "Trento"})
    pz = r.get("piazza") or {}
    prova("Trento → Pozzuoli: nessun driver passa, e chi vende legge prima "
          "quel che andrebbe in piazza",
          (None, "provincia di Napoli (NA)", 5000, 100_000, "Libri", ""),
          (r["strada"], pz.get("verso"), pz.get("ricompensa_sats"),
           pz.get("cauzione_max_sats"), pz.get("categoria"), pz.get("foto")))
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Trento", "crea": True})
    prova("crea senza «chiedi»: niente pacco, come prima", None,
          riga("SELECT id FROM brum_pacchi WHERE ordine_id=?", oid))
    DETTI.clear()
    USCITI.clear()
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Trento", "crea": True, "chiedi": True})
    pacco = riga("SELECT * FROM brum_pacchi WHERE ordine_id=?", oid)
    prova("«📣 Chiedilo su Nostr»: nasce il pacco fermo, segnato",
          ("fermo", "fermo", 1),
          (r["stato"], pacco and pacco["stato"], pacco["richiesta_pubblica"]))
    prova("chi vende non riceve «non c'è una strada» (l'ha appena chiesto), "
          "chi compra niente (non viaggia ancora)", 0,
          sum(1 for chi, t in DETTI if chi in (310, 311)))
    prova("la richiesta e' in coda, non ancora uscita", (1, 0, ""),
          (len(CODA), len(USCITI), riga("SELECT richiesta_stato FROM "
                                        "brum_pacchi WHERE id=?",
                                        pacco["id"])["richiesta_stato"]))
    _manda()
    ric = _uscite()
    prova("uscita, a TUTTI i relay degli annunci, e lo stato scritto",
          (1, list(SRV.RELAYS_VERIFICA), "aperta"),
          (len(ric), USCITI[0][1] if USCITI else None,
           riga("SELECT richiesta_stato FROM brum_pacchi WHERE id=?",
                pacco["id"])["richiesta_stato"]))
    ev = ric[0] if ric else {}
    tag = {t[0]: t[1:] for t in ev.get("tags", [])}
    prova("firmata da Barattolo, firma buona", (pub_casa, True),
          (ev.get("pubkey"), SRV._x_firma_valida(ev) if ev else False))
    prova("in piazza: da, provincia, misura, ricompensa, cauzione a fasce, "
          "stato, categoria",
          (["Trento (TN)"], ["provincia di Napoli (NA)"], ["medio"],
           ["5000", "sats"], ["100000", "sats"], ["aperta"], ["Libri"]),
          (tag.get("da"), tag.get("verso"), tag.get("misura"),
           tag.get("ricompensa"), tag.get("cauzione_max"), tag.get("stato"),
           tag.get("categoria")))
    prova("...i km del centro, il GIORNO entro cui partire, la scadenza",
          ([str(km[0])], True, True),
          (tag.get("km"), int((tag.get("entro") or [1])[0]) % 86400 == 0,
           int((tag.get("expiration") or [0])[0]) > time.time() + 86400))
    prova("porta il client come gli altri eventi di Barattolo", True,
          SRV.tag_client() in ev.get("tags", []))
    tutto = json.dumps(ev, ensure_ascii=False)
    prova("MAI foto, comune d'arrivo, chi compra, chi vende, titolo, link, "
          "cauzione esatta",
          [False] * 9, [x in tutto for x in (
              "Pozzuoli", "Gennaro", "Compra2", "Vende2", "nome della rosa",
              "/annuncio/", "rosa1", '"image"', "83000")])
    RICH["d"] = tag["d"][0]
    a_ref = f"{SRV.KIND_BRUM_RICHIESTA}:{pub_casa}:{RICH['d']}"
    con = SRV.db()
    prova("rimettere in pari subito dopo non ripubblica", [],
          SRV._brum_richieste_in_pari(con))
    con.close()

    # la foto e gli articoli per adulti (se un giorno la foto torna)
    SRV.BRUM_FOTO_IN_PIAZZA = True
    con = SRV.db()
    p_ = con.execute("SELECT * FROM brum_pacchi WHERE id=?",
                     (pacco["id"],)).fetchone()
    v1 = SRV.brum_richiesta_vista(p_, SRV._brum_articolo(con, p_), 0)
    con.execute("UPDATE annunci SET adulti=1 WHERE id=?", (aid,))
    v2 = SRV.brum_richiesta_vista(p_, SRV._brum_articolo(con, p_), 0)
    con.execute("UPDATE annunci SET adulti=0, nostr_event_id='' WHERE id=?",
                (aid,))
    v3 = SRV.brum_richiesta_vista(p_, SRV._brum_articolo(con, p_), 0)
    con.execute("UPDATE annunci SET nostr_event_id='e1' WHERE id=?", (aid,))
    con.commit()
    con.close()
    SRV.BRUM_FOTO_IN_PIAZZA = False
    prova("con la foto accesa: c'e'; 18+ o fuori da Nostr: ne' foto ne' "
          "categoria",
          (True, ("", ""), ("", "")),
          (v1["foto"].endswith("rosa1.jpg"), (v2["foto"], v2["categoria"]),
           (v3["foto"], v3["categoria"])))

    # la pagina del driver
    come(301)
    st = esegui(SRV.brum_stato)
    mie = [x for x in st["richieste"] if x["d"] == RICH["d"]]
    prova("il driver la vede, con l'indirizzo per rispondere e senza foto",
          (1, a_ref, "provincia di Napoli (NA)", ""),
          (len(mie), mie[0]["a"] if mie else "", mie[0]["verso"] if mie else "",
           mie[0]["foto"] if mie else None))
    prova("...e nemmeno lui legge il comune d'arrivo o la cauzione esatta",
          (False, None), ("Pozzuoli" in json.dumps(st["richieste"],
                                                   ensure_ascii=False),
                          mie[0].get("cauzione_sats") if mie else 0))
    for tg in (310, 311):
        come(tg)
        prova(f"{tg} (chi vende/compra) non la vede fra le richieste", 0,
              sum(1 for x in esegui(SRV.brum_stato)["richieste"]
                  if x["d"] == RICH["d"]))
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET richiesta_pubblica=0 WHERE id=?",
                (pacco["id"],))
    con.commit()
    con.close()
    come(301)
    prova("un pacco fermo NON chiesto su Nostr non e' fra le richieste", 0,
          sum(1 for x in esegui(SRV.brum_stato)["richieste"]
              if x["d"] == RICH["d"]))
    d, c = _offerta(301, a_ref)
    prova("...e non si puo' rispondere", 400,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET richiesta_pubblica=1 WHERE id=?",
                (pacco["id"],))
    con.commit()
    con.close()

    # i no
    come(301)
    prova("un d storto: no", 400,
          rifiuto(SRV.brum_lo_porto, "zz", None, corpo={})[0])
    d, c = _offerta(313, a_ref)
    prova("sotto il livello 3: no", 403,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])
    d, c = _offerta(311, a_ref)
    prova("chi compra non lo porta", 400,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])
    d, c = _offerta(301, a_ref.replace(RICH["d"], "0" * 32))
    prova("firma per un'altra richiesta: no", 400,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])
    d, c = _offerta(301, a_ref, firma_fino="Roma (RM)")
    prova("firma per un altro arrivo: no", 400,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])
    SRV._cambio_cache["valori"]["eur"] = 100_000.0
    SRV._cambio_cache["quando"] = time.time()
    d, c = _offerta(301, a_ref, cent=100)
    prova("un minimo al km sopra la ricompensa: no, e il perche'",
          (400, True), (lambda e: (e[0], "ricompensa" in e[1]))(
              rifiuto(SRV.brum_lo_porto, d, None, corpo=c)))
    SRV._cambio_cache["valori"]["eur"] = 0.0
    prova("nessun no ha lasciato tratte", 0,
          riga("SELECT COUNT(*) AS n FROM brum_tratte WHERE pacco_id=?",
               pacco["id"])["n"])

    # «Lo porto io» fino all'arrivo, con i relay che non rispondono
    DETTI.clear()
    USCITI.clear()
    CASA.clear()
    d, c = _offerta(301, a_ref)
    r = esegui(SRV.brum_lo_porto, d, None, corpo=c)
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=? AND stato='proposto'",
             pacco["id"])
    prova("fino all'arrivo: la strada c'e', al driver la proposta",
          (True, 301, "Pozzuoli (NA)", "cerca"),
          (r["trovata"], s and s["driver_id"], s and s["a_comune"],
           riga("SELECT stato FROM brum_pacchi WHERE id=?",
                pacco["id"])["stato"]))
    prova("...la sua parte e' tutta la ricompensa", 5000, s and s["quota_sats"])
    prova("...la risposta 7773 resta in casa", [SRV.KIND_BRUM_OFFERTA],
          [e.get("kind") for e in CASA])
    prova("...e chi compra sa che l'ordine viaggia con ₿rum ₿rum", 1,
          sum(1 for chi, t in DETTI if chi == 311 and "viaggerà" in t))
    RELAY["presi"] = 0
    _manda()
    prova("nessun relay prende «trovata»: lo stato resta «aperta»",
          "aperta", riga("SELECT richiesta_stato FROM brum_pacchi WHERE id=?",
                         pacco["id"])["richiesta_stato"])
    RELAY["presi"] = None
    USCITI.clear()
    asyncio.run(SRV._brum_ronda())
    prova("...e la ronda riprova: «trovata» esce e si scrive",
          (["trovata"], "trovata"),
          ([_stato_ev(e) for e in _uscite()],
           riga("SELECT richiesta_stato FROM brum_pacchi WHERE id=?",
                pacco["id"])["richiesta_stato"]))
    come(301)
    st = esegui(SRV.brum_stato)
    prova("l'offerta non e' fra le sue tratte", 1, len(st["tratte"]))
    con = SRV.db()
    prova("la tratta dell'offerta non serve agli altri pacchi", 0,
          sum(1 for t in SRV._brum_tratte_vive(con, "medio", 0, set())
              if t["pacco_id"]))
    con.close()
    inc = next(i for i in st["incarichi"] if i["id"] == s["id"])
    prova("prima del sì il driver non sa cosa porta", None, inc.get("articolo"))
    esegui(SRV.brum_accetta, s["id"])
    inc = next(i for i in esegui(SRV.brum_stato)["incarichi"]
               if i["id"] == s["id"])
    prova("dopo il sì lo sa: l'articolo, solo a lui", aid,
          (inc.get("articolo") or {}).get("id"))

    # il no del driver: la richiesta torna aperta e chi vende lo sa
    DETTI.clear()
    USCITI.clear()
    esegui(SRV.brum_rifiuta, s["id"])
    asyncio.run(SRV._brum_ronda())
    prova("dopo il no: pacco fermo, e alla ronda la richiesta di nuovo "
          "aperta",
          ("fermo", ["aperta"]),
          (riga("SELECT stato FROM brum_pacchi WHERE id=?",
                pacco["id"])["stato"], [_stato_ev(e) for e in _uscite()]))
    prova("chi vende e' avvisato che l'abbiamo chiesta su Nostr", 1,
          sum(1 for chi, t in DETTI if chi == 310 and "su Nostr" in t))
    d, c = _offerta(301, a_ref)
    prova("chi ha detto di no non si riofre", 400,
          rifiuto(SRV.brum_lo_porto, d, None, corpo=c)[0])

    # un'offerta a meta' strada resta, e serve quando arriva il resto;
    # in mezzo c'e' un Punto di Barattolo, che deve dire si'
    DETTI.clear()
    d, c = _offerta(302, a_ref, fino="Roma")
    r = esegui(SRV.brum_lo_porto, d, None, corpo=c)
    prova("fino a Roma: da sola non basta, il pacco resta fermo",
          (False, "fermo"), (r["trovata"], riga(
              "SELECT stato FROM brum_pacchi WHERE id=?", pacco["id"])["stato"]))
    prova("...e chi vende non viene riavvisato", 0,
          sum(1 for chi, t in DETTI if chi == 310))
    SRV._PUNTI = None
    SRV.imposta_punti(["da-gino"])
    SRV._PUNTI = None
    _tratta(304, "Roma", "Pozzuoli")
    DETTI.clear()
    d, c = _offerta(302, a_ref, fino="Roma")
    r = esegui(SRV.brum_lo_porto, d, None, corpo=c)
    proposti = tutte("SELECT * FROM brum_salti WHERE pacco_id=? AND "
                     "stato='proposto' ORDER BY n", pacco["id"])
    prova("arriva chi fa Roma → Pozzuoli: due driver e, a Roma, il punto "
          "come PROPOSTA (non piu' garantito da solo)",
          (True, [("driver", 302), ("punto", 400), ("driver", 304)]),
          (r["trovata"], [(x["tipo"], x["driver_id"]) for x in proposti]))
    prova("...il titolare lo sa e deve dire sì", 1,
          sum(1 for chi, t in DETTI if chi == 400 and "chiede di fermarsi" in t))
    prova("...chi compra non e' riavvisato", 0,
          sum(1 for chi, t in DETTI if chi == 311))
    prova("una offerta per pacco: la nuova ha preso il posto della vecchia", 1,
          riga("SELECT COUNT(*) AS n FROM brum_tratte WHERE tg_id=302 AND "
               "pacco_id=? AND attiva=1", pacco["id"])["n"])
    hub = next(x for x in proposti if x["tipo"] == "punto")
    come(400)
    esegui(SRV.brum_accetta, hub["id"])
    prova("il titolare dice sì: tappa garantita, senza cauzione",
          ("garantito", 0), (riga("SELECT stato FROM brum_salti WHERE id=?",
                                  hub["id"])["stato"], hub["cauzione_sats"]))
    esegui(SRV.brum_rifiuta, hub["id"])
    vivi = tutte("SELECT * FROM brum_salti WHERE pacco_id=? AND stato IN "
                 "('proposto','garantito') ORDER BY n", pacco["id"])
    con = SRV.db()
    lat, lon = SRV.coordinate_da_zona("Roma (RM)")
    prova("chi ha detto no non torna come tappa: il punto e' fuori per "
          "questo pacco", ("da-gino", {}),
          (SRV._brum_hub(con, lat, lon).get("id"),
           SRV._brum_hub(con, lat, lon, "", {400})))
    con.close()
    prova("ci ripensa: la strada si rifà SENZA il suo punto",
          [("driver", 302), ("driver", 304)],
          [(x["tipo"], x["driver_id"]) for x in vivi])

    # A LEVA SPENTA: niente di nuovo in piazza, le chiusure si'
    oid2, _ = _ordine_napoli()
    come(310)
    CODA.clear()
    esegui(SRV.brum_strada, oid2, None,
           corpo={"parto_da": "Trento", "crea": True, "chiedi": True})
    CODA.clear()        # mai uscita
    p2 = riga("SELECT id FROM brum_pacchi WHERE ordine_id=?", oid2)["id"]
    _manda()
    USCITI.clear()
    SRV.BRUM_BRUM_ATTIVO = False
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='shipped' WHERE id=?", (oid,))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    usciti = {e["tags"][0][1]: _stato_ev(e) for e in _uscite()}
    prova("leva spenta: la richiesta del pacco andato col corriere si chiude "
          "(e scade), quella mai uscita non esce",
          ({RICH["d"]: "chiusa"}, True),
          (usciti, all(any(t[0] == "expiration" for t in e["tags"])
                       for e in _uscite())))
    prova("...e la seconda resta senza stato", "",
          riga("SELECT richiesta_stato FROM brum_pacchi WHERE id=?",
               p2)["richiesta_stato"])
    SRV.BRUM_BRUM_ATTIVO = True


# ------------------- I VIAGGI A DATE FISSE (14 dic 2026) -------------------

def _giorno(n):
    """Il giorno di Roma fra `n` giorni (anche negativo), YYYY-MM-DD."""
    from datetime import timedelta
    oggi = SRV._brum_data(SRV.brum_oggi())
    return (oggi + timedelta(days=n)).isoformat()


def _viaggio(tg, tappe, cent=3, d=None, tappe_firmate=None, scade=None,
             fisso_firmato=None, **k):
    """Firma e manda un viaggio: `tappe` = [(comune scritto, giorno)]."""
    come(tg)
    scritte = [{"comune": c, "giorno": g} for c, g in tappe]
    letto = [(SRV.comune_da_zona(c) or "", g) for c, g in tappe]
    d = d or "viaggio-" + os.urandom(8).hex()
    tags = [["d", d]]
    tags += [["tappa", c, g] for c, g in (tappe_firmate or letto)]
    if fisso_firmato is not None:
        tags.append(["fisso_cent", str(fisso_firmato)])
    tags += [["cent_km", str(cent)],
             ["expiration", str(scade if scade is not None
                                else SRV.brum_viaggio_scade(letto[-1][1]))]]
    ev = firma(tg, SRV.KIND_BRUM_TRATTA, tags)
    return {"tappe": scritte, "evento": ev, "misura": "medio",
            "centesimi_km": cent, **k}


def _nuovo_driver(tg, nome):
    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                "registrato, ln_address, xp, vendite_ok) "
                "VALUES(?,?,?,1,?,200,5)",
                (tg, nome, nome.lower(), f"{nome.lower()}@wallet.test"))
    con.commit()
    con.close()


def viaggi():
    """I viaggi a date fisse"""
    # ---- i giudici puri
    prova("«21 dic» e «sabato 19 dic»", ("21 dic", "sabato 19 dic"),
          (SRV.brum_giorno_breve("2026-12-21"),
           SRV.brum_giorno_lungo("2026-12-19")))
    prova("i giorni di un viaggio in breve",
          ["20 dic", "20-22 dic", "30 dic-2 gen"],
          [SRV.brum_giorni_viaggio("2026-12-20", "2026-12-20"),
           SRV.brum_giorni_viaggio("2026-12-20", "2026-12-22"),
           SRV.brum_giorni_viaggio("2026-12-30", "2027-01-02")])
    oggi = SRV.brum_oggi()
    err = SRV.brum_viaggio_errore
    prova("i no del viaggio, coi testi approvati", [
        "Servono almeno due città",
        "Al massimo 15 città in un viaggio",
        "Non riconosco il comune della tappa 2: scrivilo come «Verona» o "
        "«Bologna (BO)»",
        "Il giorno della tappa 1 è già passato",
        "Le date vanno in ordine: la tappa 3 viene prima della tappa di prima",
        "Un viaggio si mette al massimo 60 giorni prima",
        ""], [
        err([("Verona (VR)", _giorno(1))], oggi),
        err([("Verona (VR)", _giorno(1))] * 16, oggi),
        err([("Verona (VR)", _giorno(1)), ("", _giorno(1))], oggi),
        err([("Verona (VR)", _giorno(-1)), ("Roma (RM)", _giorno(1))], oggi),
        err([("Verona (VR)", _giorno(1)), ("Bologna (BO)", _giorno(3)),
             ("Roma (RM)", _giorno(2))], oggi),
        err([("Verona (VR)", _giorno(1)), ("Roma (RM)", _giorno(61))], oggi),
        err([("Verona (VR)", _giorno(0)), ("Roma (RM)", _giorno(60))], oggi)])
    prova("due volte la stessa città: no",
          "La tappa 3 è la stessa città di un'altra tappa",
          err([("Verona (VR)", _giorno(1)), ("Bologna (BO)", _giorno(1)),
               ("Verona (VR)", _giorno(2))], oggi))
    prova("scade la mezzanotte del giorno dopo l'ultima tappa",
          SRV.brum_mezzanotte(_giorno(3)), SRV.brum_viaggio_scade(_giorno(2)))

    # la strada coi giorni: quattro capi a 111 km l'uno dall'altro
    A, B, C, D = (45.0, 11.0), (46.0, 11.0), (47.0, 11.0), (48.0, 11.0)
    d0, d1, d2 = _giorno(1), _giorno(2), _giorno(3)

    def tr(i, tg, da, a, km=100, g_da="", g_a=""):
        return {"id": i, "tg_id": tg, "da_lat": da[0], "da_lon": da[1],
                "a_lat": a[0], "a_lon": a[1], "km": km, "minimo_sats": 0,
                "giorno_da": g_da, "giorno_a": g_a}
    strada = SRV.brum_trova_strada
    ab = tr(1, 1, A, B, g_da=d1, g_a=d1)
    prova("un ritiro datato prima della consegna di prima: niente strada",
          None, strada(A, C, [ab, tr(2, 2, B, C, g_da=d0, g_a=d0)]))
    prova("...lo stesso giorno o dopo: la strada c'e'", [1, 2],
          [t["id"] for t in strada(A, C, [ab, tr(2, 2, B, C, g_da=d1,
                                                g_a=d2)]) or []])
    prova("una tratta di sempre dopo un viaggio passa ogni giorno", [1, 2],
          [t["id"] for t in strada(A, C, [ab, tr(2, 2, B, C)]) or []])
    prova("il primo ritiro dopo il «spedisci entro»: niente strada", None,
          strada(A, B, [ab], entro=d0))
    prova("...entro quel giorno: si'", [1],
          [t["id"] for t in strada(A, B, [ab], entro=d1) or []])
    prova("il pacco gia' arrivato al giorno dopo non prende un ritiro di "
          "prima", None, strada(A, B, [ab], dal_giorno=d2))
    lontano = tr(2, 2, B, C, g_da=_giorno(2 + 8), g_a=_giorno(2 + 8))
    vicino = tr(2, 2, B, C, g_da=_giorno(2 + 7), g_a=_giorno(2 + 7))
    prova("piu' di 7 giorni di attesa fra due salti: niente strada", None,
          strada(A, C, [ab, lontano], oggi=oggi))
    prova("...7 giorni si'", [1, 2],
          [t["id"] for t in strada(A, C, [ab, vicino], oggi=oggi) or []])
    prova("anche dal primo: un ritiro fra 8 giorni non si propone oggi", None,
          strada(B, C, [lontano], oggi=oggi))
    prova("col limite del ponte nessuna consegna dopo quel giorno", None,
          strada(A, B, [ab], fino=d0))
    # arrivare prima non e' mai peggio: la strada piu' cara ma in tempo
    # non la scarta quella piu' corta che arriva tardi
    presto = tr(11, 1, A, B, km=130, g_da=d0, g_a=d0)
    tardi = tr(12, 2, A, B, km=100, g_da=d0, g_a=d2)
    mezzo = tr(13, 3, B, C)
    dopo = tr(14, 4, C, D, g_da=d1, g_a=d1)
    prova("il giorno sta nell'etichetta: passa la strada in tempo", [11, 13, 14],
          [t["id"] for t in strada(A, D, [tardi, presto, mezzo, dopo],
                                   max_salti=5) or []])

    # ---- il viaggio vero, da capo: le altre tratte spente
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET attiva=0")
    con.commit()
    con.close()
    _nuovo_driver(305, "Elio")
    _nuovo_driver(306, "Fede")
    oid = nuovo_ordine()
    con = SRV.db()
    entro = SRV.brum_entro_giorno(con, oid)
    con.close()
    prova("l'ordine ha un giorno entro cui spedire (serve alle prove)", True,
          entro >= _giorno(1))
    tappe = [("Verona", _giorno(1)), ("Bologna", _giorno(1)),
             ("Firenze", _giorno(2)), ("Roma", _giorno(3))]
    come(305)
    r = esegui(SRV.brum_comuni, None, corpo={"tappe": [
        {"comune": c, "giorno": g} for c, g in tappe]})
    prova("le tappe lette come le scrive Barattolo, e quando scade",
          (["Verona (VR)", "Roma (RM)"], SRV.brum_viaggio_scade(_giorno(3))),
          ([r["tappe"][0][0], r["tappe"][-1][0]], r["scade"]))
    prova("il controllo delle date anche lì", (400, "Il giorno della tappa 1 "
          "è già passato"), rifiuto(SRV.brum_comuni, None, corpo={"tappe": [
              {"comune": "Verona", "giorno": _giorno(-1)},
              {"comune": "Roma", "giorno": _giorno(1)}]}))
    prova("tappe firmate diverse da quelle mandate: no", 400,
          rifiuto(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
              305, tappe, tappe_firmate=[("Verona (VR)", _giorno(1)),
                                         ("Roma (RM)", _giorno(3))]))[0])
    prova("un d che non e' di un viaggio: no", 400,
          rifiuto(SRV.brum_nuovo_viaggio, None,
                  corpo=_viaggio(305, tappe, d="Verona (VR)>Roma (RM)"))[0])
    prova("una scadenza diversa: no", 400,
          rifiuto(SRV.brum_nuovo_viaggio, None,
                  corpo=_viaggio(305, tappe, scade=1))[0])
    prova("un giorno passato: no, col perché", (400, "Il giorno della tappa "
          "1 è già passato"), rifiuto(SRV.brum_nuovo_viaggio, None,
                                       corpo=_viaggio(305, [
                                           ("Verona", _giorno(-1)),
                                           ("Roma", _giorno(1))])))
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(305, tappe))
    prova("il viaggio c'e', coi giorni in breve", (4, SRV.brum_giorni_viaggio(
        _giorno(1), _giorno(3))), (len(v["viaggio"]["tappe"]),
                                   v["viaggio"]["giorni"]))
    righe = tutte("SELECT * FROM brum_tratte WHERE tg_id=305 AND attiva=1 "
                  "ORDER BY id")
    prova("una tratta per ogni coppia di città in ordine, coi giorni", 6,
          len(righe))
    vr = next(t for t in righe if t["da_comune"] == "Verona (VR)"
              and t["a_comune"] == "Roma (RM)")
    prova("Verona → Roma: ritiro il primo giorno, consegna l'ultimo",
          (_giorno(1), _giorno(3)), (vr["giorno_da"], vr["giorno_a"]))
    st = esegui(SRV.brum_stato)
    prova("la pagina del driver: il viaggio, e non sei tratte", (1, 0),
          (len(st["viaggi"]), len(st["tratte"])))
    tetto = SRV.BRUM_MAX_TRATTE
    SRV.BRUM_MAX_TRATTE = 1
    prova("un viaggio conta come una tratta nel tetto", 400,
          rifiuto(SRV.brum_nuovo_viaggio, None,
                  corpo=_viaggio(305, tappe[:2]))[0])
    prova("...e una tratta nuova lo sa", 400,
          rifiuto(SRV.brum_nuova_tratta, None, corpo={
              "da": "Pisa", "a": "Lucca"})[0])
    SRV.BRUM_MAX_TRATTE = tetto
    prova("una tratta del viaggio non si toglie da sola", 400,
          rifiuto(SRV.brum_togli_tratta, vr["id"])[0])

    # ---- chi vende: la strada passa dal viaggio, coi giorni
    come(222)
    r = esegui(SRV.brum_strada, oid, None, corpo={"parto_da": "Verona"})
    prova("anteprima: Verona → Roma con Elio, un salto solo, col giorno",
          [("Verona (VR)", "Roma (RM)", SRV.brum_giorno_breve(_giorno(1)))],
          [(s["da"], s["a"], s["giorno_da"]) for s in r["strada"] or []])
    DETTI.clear()
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Verona", "crea": True})
    codice = r["codice"]
    prova("la proposta dice i giorni", True, any(
        chi == 305 and "Un pacco per il tuo viaggio:</b> lo prendi a Verona "
        f"il {SRV.brum_giorno_breve(_giorno(1))} e lo lasci a Roma il "
        f"{SRV.brum_giorno_breve(_giorno(3))}" in t for chi, t in DETTI))
    s = riga("SELECT * FROM brum_salti WHERE driver_id=305 AND stato="
             "'proposto'")
    come(305)
    inc = next(i for i in esegui(SRV.brum_stato)["incarichi"]
               if i["id"] == s["id"])
    prova("l'incarico ha i giorni", (SRV.brum_giorno_breve(_giorno(1)),
                                     SRV.brum_giorno_breve(_giorno(3))),
          (inc["giorno_da"], inc["giorno_a"]))
    esegui(SRV.brum_accetta, s["id"])
    FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                            s["id"])["cauz_hash"])
    esegui(SRV.brum_cauzione, s["id"])
    come(222)
    o = riga("SELECT * FROM ordini WHERE id=?", oid)
    con = SRV.db()
    vista = SRV._brum_vista_ordine(con, o, 222)
    con.close()
    prova("chi vende sa quando passano a prenderlo",
          ("partenza", SRV.brum_giorno_lungo(_giorno(1))),
          (vista["pacco"]["stato"], vista["pacco"].get("ritiro_giorno")))

    # ---- il giorno passa e il pacco non e' partito
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET giorno_da=? WHERE id=?",
                (_giorno(-1), s["tratta_id"]))
    con.commit()
    con.close()
    DETTI.clear()
    PAGATI.clear()
    asyncio.run(SRV._brum_ronda())
    prova("la ronda: il salto cade, la cauzione torna",
          ("scaduto", 1), (riga("SELECT stato FROM brum_salti WHERE id=?",
                                s["id"])["stato"], len(PAGATI)))
    prova("il driver lo sa", True, any(
        chi == 305 and "Il giorno del passaggio è finito e il pacco non è "
        "partito:</b> l'abbiamo tolto dal tuo viaggio. La cauzione" in t
        for chi, t in DETTI))
    prova("chi vende lo sa, col giorno", True, any(
        chi == 222 and f"Chi doveva passare il "
        f"{SRV.brum_giorno_breve(_giorno(-1))} non l'ha preso:</b> cerchiamo "
        "un'altra strada" in t for chi, t in DETTI))
    prova("niente altra strada: il pacco e' fermo", "fermo",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", codice)["stato"])

    # ---- la piazza: un pacco fermo sul viaggio di un altro driver
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET richiesta_pubblica=1 WHERE codice=?",
                (codice,))
    con.commit()
    con.close()
    esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        306, [("Verona", _giorno(2)), ("Milano", _giorno(2))]))
    come(306)
    mia = [x for x in esegui(SRV.brum_stato)["richieste"]
           if x["da"] == "Verona (VR)"]
    prova("«Sul tuo viaggio»: il giorno in cui passa di lì",
          [SRV.brum_giorno_breve(_giorno(2))],
          [x["viaggio_giorno"] for x in mia])
    # «🙋 Lo porto io» da li': la tratta tiene il viaggio e i giorni
    import schnorr_puro
    sk_casa = hashlib.sha256(b"brum-casa-collaudo").digest()
    prima = (SRV._NOSTR, SRV._brum_pubblica, SRV._brum_richieste_pubblica)
    SRV._NOSTR = (_ChiaveCasa(sk_casa), schnorr_puro.pubblica(sk_casa).hex())
    SRV._brum_pubblica = lambda ev: None
    SRV._brum_richieste_pubblica = lambda lista: None
    try:
        p1 = riga("SELECT * FROM brum_pacchi WHERE codice=?", codice)
        d = p1["richiesta_d"] or SRV.brum_richiesta_d(codice)
        a_ref = f"{SRV.KIND_BRUM_RICHIESTA}:{SRV._NOSTR[1]}:{d}"
        ev = firma(306, SRV.KIND_BRUM_OFFERTA,
                   [["a", a_ref], ["da", p1["da_comune"]], ["fino", "arrivo"],
                    ["cent_km", "3"]], "🙋 Lo porto io")
        DETTI.clear()
        come(306)
        esegui(SRV.brum_lo_porto, d, None,
               corpo={"fino": "", "centesimi_km": 3, "evento": ev})
    finally:
        SRV._NOSTR, SRV._brum_pubblica, SRV._brum_richieste_pubblica = prima
    t306 = riga("SELECT * FROM brum_tratte WHERE tg_id=306 AND pacco_id=?",
                p1["id"])
    v306 = riga("SELECT id FROM brum_viaggi WHERE tg_id=306 AND attivo=1")
    prova("«Lo porto io» da un viaggio: la tratta e' del viaggio, coi giorni",
          (v306["id"], _giorno(2), _giorno(2)),
          (t306["viaggio_id"], t306["giorno_da"], t306["giorno_a"]))
    prova("...e la proposta dice il giorno", True, any(
        chi == 306 and "Un pacco per il tuo viaggio" in t for chi, t in DETTI))

    con = SRV.db()
    con.execute("UPDATE brum_tratte SET giorno_da=? WHERE tg_id=306",
                (_giorno(-1),))
    con.commit()
    vive = SRV._brum_tratte_vive(con, "medio", 0, set())
    con.close()
    prova("un ritiro di ieri non e' piu' una strada", 0,
          sum(1 for t in vive if t["tg_id"] == 306))

    # ---- un altro pacco: preso il primo giorno, le ore dall'arrivo
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET giorno_da=? WHERE id=?",
                (_giorno(1), s["tratta_id"]))
    con.commit()
    con.close()
    oid2 = nuovo_ordine()
    come(222)
    r = esegui(SRV.brum_strada, oid2, None,
               corpo={"parto_da": "Verona", "crea": True})
    codice2 = r["codice"]
    s = riga("SELECT * FROM brum_salti WHERE driver_id=305 AND stato="
             "'proposto'")
    come(305)
    esegui(SRV.brum_accetta, s["id"])
    FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                            s["id"])["cauz_hash"])
    esegui(SRV.brum_cauzione, s["id"])
    r = _consegno(222, s["n"], codice2)
    _ricevo(305, s["n"], r["codice_passaggio"], codice2)
    prova("le ore per lasciarlo partono dal giorno dell'arrivo",
          SRV.brum_mezzanotte(_giorno(3)) + int(SRV.BRUM_ORE_TRATTA) * 3600,
          riga("SELECT scade_il FROM brum_salti WHERE id=?",
               s["id"])["scade_il"])

    # ---- il viaggio finito si spegne da solo
    con = SRV.db()
    con.execute("UPDATE brum_viaggi SET ultimo_giorno=? WHERE tg_id=306",
                (_giorno(-1),))
    con.commit()
    con.close()
    asyncio.run(SRV._brum_ronda())
    prova("la ronda spegne il viaggio finito e le sue tratte", (0, 0),
          (riga("SELECT COUNT(*) AS n FROM brum_viaggi WHERE tg_id=306 AND "
                "attivo=1")["n"],
           riga("SELECT COUNT(*) AS n FROM brum_tratte WHERE tg_id=306 AND "
                "attiva=1")["n"]))
    come(305)
    vid = esegui(SRV.brum_stato)["viaggi"][0]["id"]
    esegui(SRV.brum_togli_viaggio, vid)
    prova("«Togli il viaggio»: via lui e le sue tratte", (0, 0),
          (len(esegui(SRV.brum_stato)["viaggi"]),
           riga("SELECT COUNT(*) AS n FROM brum_tratte WHERE tg_id=305 AND "
                "attiva=1")["n"]))
    prova("un viaggio non tuo non si toglie", 400,
          rifiuto(SRV.brum_togli_viaggio, vid)[0])


def viaggi_cure():
    """I viaggi: le ore di chi aspetta e il driver che non viene"""
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET attiva=0")
    con.execute("UPDATE brum_viaggi SET attivo=0")
    con.commit()
    con.close()
    _tratta(301, "Verona", "Bologna")
    _nuovo_driver(307, "Gea")
    esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        307, [("Bologna", _giorno(5)), ("Roma", _giorno(6))]))
    oid = nuovo_ordine()
    come(222)
    r = esegui(SRV.brum_strada, oid, None,
               corpo={"parto_da": "Verona", "crea": True})
    codice = r["codice"]
    salti = tutte("SELECT * FROM brum_salti WHERE pacco_id=(SELECT id FROM "
                  "brum_pacchi WHERE codice=?) ORDER BY n", codice)
    prova("la strada: Ada fino a Bologna, poi il viaggio di Gea", [301, 307],
          [x["driver_id"] for x in salti])
    for x in salti:
        come(x["driver_id"])
        esegui(SRV.brum_accetta, x["id"])
        FATTURE_PAGATE.add(riga("SELECT cauz_hash FROM brum_salti WHERE id=?",
                                x["id"])["cauz_hash"])
        esegui(SRV.brum_cauzione, x["id"])
    s1, s2 = salti
    r = _consegno(222, s1["n"], codice)
    _ricevo(301, s1["n"], r["codice_passaggio"], codice)
    ore = int(SRV.BRUM_ORE_TRATTA) * 3600
    prova("chi aspetta col pacco il viaggio del giorno 5 ha le ore da quel "
          "giorno, non da oggi", SRV.brum_mezzanotte(_giorno(5)) + ore,
          riga("SELECT scade_il FROM brum_salti WHERE id=?",
               s1["id"])["scade_il"])
    # la strada davanti cambia: un salto nuovo piu' in la' allunga le ore
    con = SRV.db()
    con.execute("UPDATE brum_salti SET scade_il=1 WHERE id=?", (s1["id"],))
    SRV._brum_rinfresca_scadenze(con, riga(
        "SELECT pacco_id FROM brum_salti WHERE id=?", s1["id"])["pacco_id"])
    con.commit()
    con.close()
    prova("...e si ricalcolano quando la strada cambia",
          SRV.brum_mezzanotte(_giorno(5)) + ore,
          riga("SELECT scade_il FROM brum_salti WHERE id=?",
               s1["id"])["scade_il"])
    # CALENDARIO FINTO: il giorno di Gea e' passato senza che venisse, e il
    # tempo di Ada sarebbe finito da piu' della grazia
    adesso = int(time.time())
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET giorno_da=? WHERE id=?",
                (_giorno(-1), s2["tratta_id"]))
    con.execute("UPDATE brum_salti SET scade_il=? WHERE id=?",
                (adesso - (int(SRV.BRUM_ORE_GRAZIA) + 1) * 3600, s1["id"]))
    con.commit()
    con.close()
    DETTI.clear()
    asyncio.run(SRV._brum_ronda())
    ada = riga("SELECT * FROM brum_salti WHERE id=?", s1["id"])
    prova("chi non viene non fa perdere il pacco a chi lo ha: in mano, con "
          "le ore in piu'", ("in_mano", True),
          (ada["stato"], ada["scade_il"] >= adesso + ore - 60))
    prova("...e lo sa, col testo di sempre", True, any(
        chi == 301 and "non si è presentato.</b> Cerchiamo un altro driver"
        in t for chi, t in DETTI))
    prova("al driver del viaggio: il pacco non passa più da lui (non «non è "
          "partito»)", (True, False),
          (any(chi == 307 and "non passa più da te" in t for chi, t in DETTI),
           any(chi == 307 and "non è partito" in t for chi, t in DETTI)))
    prova("il pacco resta in viaggio", "in_viaggio",
          riga("SELECT stato FROM brum_pacchi WHERE codice=?", codice)["stato"])


def viaggio_lungo():
    """Il viaggio di Luca: 10 città (15 dic 2026, il tetto da 6 a 15)"""
    _nuovo_driver(321, "Luca")
    citta = ["Torino", "Novara", "Milano", "Bergamo", "Brescia",
             "Peschiera del Garda", "Affi", "Rovereto", "Arco", "Dro"]
    prova("il tetto delle città è 15", 15, SRV.BRUM_VIAGGIO_TAPPE)
    oggi = SRV.brum_oggi()
    finte = [(f"Citta{i} (XX)", _giorno(1)) for i in range(16)]
    prova("15 città vanno, la 16esima no",
          ("", "Al massimo 15 città in un viaggio"),
          (SRV.brum_viaggio_errore(finte[:15], oggi),
           SRV.brum_viaggio_errore(finte, oggi)))
    prova("il telefono ne legge 16, così sa dire il no", 16,
          len(SRV.brum_tappe_lette([{"comune": "Dro", "giorno": "x"}] * 20)))
    tappe = [(c, _giorno(1)) for c in citta]
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(321, tappe))
    prova("le 10 città di Luca, tutte riconosciute e in ordine",
          [SRV.comune_da_zona(c) for c in citta],
          [t["comune"] for t in v["viaggio"]["tappe"]])
    righe = tutte("SELECT * FROM brum_tratte WHERE tg_id=321 AND attiva=1")
    prova("una tratta per ogni coppia: 45", 45, len(righe))
    prova("Torino → Dro c'e', tutta in un giorno",
          1, sum(1 for t in righe if t["da_comune"] == "Torino (TO)"
                 and t["a_comune"] == "Dro (TN)"))
    st = esegui(SRV.brum_stato)
    prova("la pagina dice al telefono il tetto nuovo", 15,
          st["viaggio_tappe"])
    # (dalla revisione) il tetto delle RIGHE: 150 per driver
    quindici = ["Pisa", "Lucca", "Pistoia", "Prato", "Firenze", "Arezzo",
                "Siena", "Grosseto", "Livorno", "Massa", "Carrara",
                "La Spezia", "Genova", "Savona", "Imperia"]
    prova("un viaggio da 15 città fa 105 righe, uno da 10 ne fa 45",
          (105, 45), (SRV.brum_coppie(15), SRV.brum_coppie(10)))
    v2 = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        321, [(c, _giorno(2)) for c in quindici]))
    prova("45 + 105 = 150: ci sta, giusto giusto", 15,
          len(v2["viaggio"]["tappe"]))
    prova("una riga in più no, col perché",
          (400, "Troppe città nei tuoi viaggi: togline uno prima di "
                "aggiungerne un altro"),
          rifiuto(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
              321, [("Udine", _giorno(3)), ("Trieste", _giorno(3))])))


def strade_mappa():
    """Le strade di ₿rum ₿rum sulla mappa (15 dic 2026)"""
    _nuovo_driver(322, "Ivo")
    _nuovo_driver(323, "Lia")
    # un viaggio Aosta-Sondrio-Bolzano, e uno fra 20 giorni (fuori dai 14)
    esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(322, [
        ("Aosta", _giorno(2)), ("Sondrio", _giorno(3)),
        ("Bolzano", _giorno(3))], misura="piccolo"))
    esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(323, [
        ("Ancona", _giorno(20)), ("Pescara", _giorno(21))]))
    # la stessa tratta abituale da due driver, nei due versi
    _tratta(322, "Belluno", "Feltre", giorni=["lun"], misura="medio")
    _tratta(323, "Feltre", "Belluno", giorni=["sab"], misura="grande")
    # gli annunci: due da spedire a Sondrio, uno solo a mano (non conta),
    # uno da spedire a Bolzano, di uno che vende (324)
    _nuovo_driver(324, "Vende3")
    con = SRV.db()
    for zona, consegna in (("Sondrio (SO)", "spedizione"),
                           ("Sondrio (SO)", "entrambe"),
                           ("Sondrio (SO)", "ritiro"),
                           ("Bolzano (BZ)", "spedizione")):
        lat, lon = SRV._punto_del_comune(zona)
        con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "spedizione_sats,lat,lon) VALUES(324,'Sci','desc',50000,'Sport',"
            "?,'attivo',?,?,1,'sats','buono',5000,?,?)",
            (zona, int(time.time()), consegna, lat, lon))
    con.commit()
    con.close()

    SRV.BRUM_BRUM_SOLO_ADMIN = True
    prova("solo moderatori: chi guarda senza entrare non vede le strade",
          404, rifiuto(SRV.brum_strade_mappa, "", "")[0])
    come(999)
    prova("...il moderatore sì", True,
          esegui(SRV.brum_strade_mappa, "x", "")["ok"])
    SRV.BRUM_BRUM_SOLO_ADMIN = False
    r = esegui(SRV.brum_strade_mappa, "", "")
    prova("aperto a tutti: le strade anche senza entrare", True, r["ok"])
    v = [x for x in r["viaggi"] if x["tappe"][0][2] == "Aosta (AO)"]
    prova("il viaggio: tre città coi giorni, la misura, gli annunci da "
          "spedire delle sue città", (1, ["Aosta (AO)", "Sondrio (SO)",
          "Bolzano (BZ)"], [_giorno(2), _giorno(3), _giorno(3)], "piccolo", 3),
          (len(v), [t[2] for t in v[0]["tappe"]], [t[3] for t in v[0]["tappe"]],
           v[0]["misura"], v[0]["annunci"]))
    prova("i giorni del viaggio in breve", SRV.brum_giorni_viaggio(
        _giorno(2), _giorno(3)), v[0]["giorni"])
    prova("il viaggio fra 20 giorni non c'è",
          [], [x for x in r["viaggi"] if x["tappe"][0][2] == "Ancona (AN)"])
    a = [x for x in r["abituali"]
         if {x["da"][2], x["a"][2]} == {"Belluno (BL)", "Feltre (BL)"}]
    prova("due driver, stessa tratta: una linea sola coi giorni insieme e "
          "la misura più grande", (1, ["lun", "sab"], "grande"),
          (len(a), a[0]["giorni"], a[0]["misura"]))
    chiavi, testi = set(), []

    def gira(x):
        if isinstance(x, dict):
            for k, w in x.items():
                chiavi.add(k)
                gira(w)
        elif isinstance(x, list):
            for w in x:
                gira(w)
        elif isinstance(x, (str, int)) and not isinstance(x, bool):
            testi.append(str(x))
    gira(r)
    prova("mai un nome, un id o un minimo al km di chi guida: solo queste "
          "chiavi", {"ok", "viaggi", "abituali", "tappe", "giorni", "misura",
                     "annunci", "da", "a"}, chiavi)
    prova("...e nessun valore è un nome o l'id di un driver", [],
          [t for t in testi if t in ("Ivo", "Lia", "322", "323", "U322",
                                     "u323")])
    prova("i punti sono i centri dei comuni", list(map(
        lambda c: round(c, 4), SRV._punto_del_comune("Sondrio (SO)"))),
          v[0]["tappe"][1][:2])
    # la vetrina lungo la strada
    def lista(strada):
        r = asyncio.run(SRV.lista_annunci(
            strada=strada, x_tg_init_data="", barattolo_sessione=""))
        return (r if isinstance(r, list) else r["annunci"])
    giu = lista("Aosta (AO)|Sondrio (SO)|Bolzano (BZ)")
    prova("«Annunci lungo questa strada»: i tre da spedire, non quello a mano",
          (3, {"spedizione", "entrambe"}),
          (len(giu), {x["consegna"] for x in giu}))
    prova("una strada senza città riconosciute: vetrina vuota, mai un 400",
          [], lista("Atlantide|<b>"))
    SRV.BRUM_BRUM_SOLO_ADMIN = True
    prova("₿rum chiuso: la strada non filtra (la vetrina di sempre)", True,
          len(lista("Aosta (AO)|Sondrio (SO)|Bolzano (BZ)")) > 3)
    SRV.BRUM_BRUM_SOLO_ADMIN = False
    prova("i punti della strada: senza doppioni, al più il tetto delle città",
          (2, SRV.BRUM_VIAGGIO_TAPPE),
          (len(SRV.brum_punti_strada("Sondrio|Sondrio (SO)|Bolzano")),
           len(SRV.brum_punti_strada("|".join(
               ["Torino", "Novara", "Milano", "Bergamo", "Brescia", "Affi",
                "Rovereto", "Arco", "Dro", "Trento", "Verona", "Padova",
                "Venezia", "Treviso", "Udine", "Trieste", "Bologna"])))))


def viaggio_a_mano():
    """Il viaggio sugli annunci a mano di chi lo fa (16 dic 2026, Luca)"""
    _nuovo_driver(325, "Luca")
    _nuovo_driver(326, "Altro")
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(325, [
        ("Trento", _giorno(6)), ("Verona", _giorno(6)),
        ("Milano", _giorno(7))]))["viaggio"]
    prova("il viaggio nasce SPENTO sugli annunci a mano", False,
          v["sui_miei"])
    con = SRV.db()
    ids = {}
    for consegna in ("ritiro", "spedizione", "entrambe"):
        lat, lon = SRV._punto_del_comune("Dro (TN)")
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "spedizione_sats,lat,lon) VALUES(325,'Vegembert','desc',17900,"
            "'Alimenti e bevande','Dro (TN)','attivo',?,?,1,'sats','nuovo',"
            "0,?,?)", (int(time.time()), consegna, lat, lon))
        ids[consegna] = cur.lastrowid
    con.commit()
    con.close()

    def scheda(aid):
        return SRV.un_annuncio(aid, "", "")

    def strada_sua():
        r = esegui(SRV.brum_strade_mappa, "", "")
        return next(x for x in r["viaggi"]
                    if x["tappe"][0][2].startswith("Trento"))

    def lista(strada):
        r = asyncio.run(SRV.lista_annunci(
            strada=strada, x_tg_init_data="", barattolo_sessione=""))
        return {x["id"] for x in (r if isinstance(r, list)
                                  else r["annunci"])}
    nomi = "|".join(t[2] for t in strada_sua()["tappe"])
    prova("spento: la scheda a mano non dice niente, la strada non li "
          "conta né li elenca", ([], 0, set()),
          (scheda(ids["ritiro"]).get("viaggi_mano"),
           strada_sua()["annunci"], lista(nomi) & set(ids.values())))
    come(326)
    prova("solo chi fa il viaggio lo accende", 400,
          rifiuto(SRV.brum_viaggio_sui_miei, v["id"], None,
                  corpo={"si": True})[0])
    come(325)
    prova("...lui sì", True, esegui(SRV.brum_viaggio_sui_miei, v["id"],
                                    None, corpo={"si": True})["sui_miei"])
    prova("...e la sua pagina lo dice", True, next(
        x for x in esegui(SRV.brum_stato, "", "")["viaggi"]
        if x["id"] == v["id"])["sui_miei"])
    atteso = [{"giorni": SRV.brum_giorni_viaggio(_giorno(6), _giorno(7)),
               "citta": ["Trento", "Verona", "Milano"]}]
    prova("acceso: le schede a mano dicono giorni e città, mai un "
          "indirizzo", (atteso, atteso),
          (scheda(ids["ritiro"]).get("viaggi_mano"),
           scheda(ids["entrambe"]).get("viaggi_mano")))
    prova("...quella solo a spedizione no", False,
          "viaggi_mano" in scheda(ids["spedizione"]))
    prova("...la strada conta i due a mano (quello a spedizione sta a Dro, "
          "fuori dalle sue città)", 2, strada_sua()["annunci"])
    prova("...e «Annunci lungo questa strada» li elenca",
          {ids["ritiro"], ids["entrambe"]}, lista(nomi) & set(ids.values()))
    prova("...un'altra strada no", set(),
          lista("Trento (TN)|Verona (VR)") & set(ids.values()))
    SRV.BRUM_BRUM_SOLO_ADMIN = True
    prova("₿rum chiuso: la scheda non lo dice", False,
          "viaggi_mano" in scheda(ids["ritiro"]))
    SRV.BRUM_BRUM_SOLO_ADMIN = False
    esegui(SRV.brum_viaggio_sui_miei, v["id"], None, corpo={"si": False})
    prova("rispento: sparisce", ([], 0),
          (scheda(ids["ritiro"]).get("viaggi_mano"),
           strada_sua()["annunci"]))
    esegui(SRV.brum_viaggio_sui_miei, v["id"], None, corpo={"si": True})
    esegui(SRV.brum_togli_viaggio, v["id"], None)
    prova("un viaggio tolto non si mostra più, e non si riaccende",
          ([], 400), (scheda(ids["ritiro"]).get("viaggi_mano"),
                      rifiuto(SRV.brum_viaggio_sui_miei, v["id"], None,
                              corpo={"si": True})[0]))


def ferie_col_viaggio():
    """In ferie ma in viaggio: si compra solo a mano (16 dic 2026, Luca)"""
    _nuovo_driver(351, "Camper")
    _nuovo_driver(352, "Compra")
    con = SRV.db()
    con.execute("UPDATE utenti SET ferie_fino=?, ferie_dal=0 WHERE tg_id=351",
                (int(time.time()) + 10 * 86400,))
    ids = {}
    for consegna in ("ritiro", "entrambe", "spedizione"):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "spedizione_sats) VALUES(351,'Formaggio','desc',17900,"
            "'Alimenti e bevande','Dro (TN)','attivo',?,?,1,'sats','nuovo',"
            "0)", (int(time.time()), consegna))
        ids[consegna] = cur.lastrowid
    con.commit()
    con.close()

    def a_di(aid):
        con = SRV.db()
        r = con.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
        con.close()
        return r

    def guardia(aid, scelta, con_annuncio=True):
        """(codice, testo) della guardia, (None, '') se si passa"""
        con = SRV.db()
        try:
            SRV.guardia_ferie(con, 351, a_di(aid) if con_annuncio else None,
                              scelta)
            con.close()
            return (None, "")
        except Exception as e:
            return (getattr(e, "status_code", None),
                    str(getattr(e, "detail", e)))
    solo_mano = ("Il negozio è in ferie: questo articolo si compra solo a "
                 "mano, lungo il viaggio.")
    # senza viaggio: le ferie di sempre, su tutto
    prova("senza viaggio, in ferie non si compra niente, nemmeno a mano",
          (400, 400), (guardia(ids["ritiro"], "ritiro")[0],
                       guardia(ids["entrambe"], "ritiro")[0]))
    come(351)
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(351, [
        ("Trento", _giorno(6)), ("Verona", _giorno(6))]))["viaggio"]
    prova("un viaggio SPENTO sugli annunci a mano non apre niente", 400,
          guardia(ids["ritiro"], "ritiro")[0])
    esegui(SRV.brum_viaggio_sui_miei, v["id"], None, corpo={"si": True})
    prova("acceso: l'annuncio a mano si compra, a mano", (None, None),
          (guardia(ids["ritiro"], "ritiro")[0],
           guardia(ids["entrambe"], "ritiro")[0]))
    prova("...il preventivo (scelta che non c'è ancora) passa", None,
          guardia(ids["ritiro"], None)[0])
    prova("...ma con la spedizione no, e lo dice",
          (400, solo_mano), guardia(ids["entrambe"], "spedizione"))
    prova("...e senza dire come, il default (la spedizione) non passa",
          (400, solo_mano), guardia(ids["entrambe"], "")[0:2])
    prova("...il ritiro come unica strada vale anche senza dirlo", None,
          guardia(ids["ritiro"], "")[0])
    prova("l'annuncio solo a spedizione resta in ferie, col suo testo",
          (400, True), (lambda r: (r[0], "riapre" in r[1]))(
              guardia(ids["spedizione"], "spedizione")))
    prova("carrello, offerte, aste (la guardia senza annuncio): in ferie",
          400, guardia(ids["ritiro"], "ritiro", con_annuncio=False)[0])
    come(352)
    prova("l'offerta su un annuncio a mano resta chiusa", 400,
          rifiuto(SRV.fai_offerta, ids["ritiro"], None, "", "")[0])
    prova("compra con la spedizione: il no di «solo a mano»",
          (400, solo_mano), rifiuto(SRV.compra, None, "", "", corpo={
              "annuncio_id": ids["entrambe"], "consegna": "spedizione"}))
    r = rifiuto(SRV.compra, None, "", "", corpo={
        "annuncio_id": ids["entrambe"], "consegna": "ritiro"})
    prova("compra a mano: la guardia delle ferie non lo ferma", False,
          "in ferie" in r[1])
    # (18 dic 2026, revisione) la via «🚗 ₿rum ₿rum · oggi» e' una
    # spedizione anche se il corpo dice «ritiro»: in ferie no
    prova("compra con la via ₿rum (corpo «ritiro»): il no di «solo a mano»",
          (400, solo_mano), rifiuto(SRV.compra, None, "", "", corpo={
              "annuncio_id": ids["entrambe"], "consegna": "ritiro",
              "spedizione_via": "brum"}))
    SRV.BRUM_BRUM_SOLO_ADMIN = True
    prova("₿rum chiuso a tutti: torna in ferie", 400,
          guardia(ids["ritiro"], "ritiro")[0])
    SRV.BRUM_BRUM_SOLO_ADMIN = False
    come(351)
    esegui(SRV.brum_viaggio_sui_miei, v["id"], None, corpo={"si": False})
    prova("rispento: torna in ferie", 400,
          guardia(ids["ritiro"], "ritiro")[0])


def cosa_porti_con_te():
    """«🤝 Cosa porti con te» e le ferie che fermano solo la merce
    (18 dic 2026, Andrea: «ho con me KIMCHI e Vegembert ma non
    topinambur e Veguefort, devo poterlo dire»; «le prenotazioni devo
    poterle ricevere anche se il negozio è in ferie»)"""
    _nuovo_driver(361, "Luca")
    _nuovo_driver(362, "Compra")
    _nuovo_driver(363, "Altro")
    con = SRV.db()
    con.execute("UPDATE utenti SET ferie_fino=?, ferie_dal=0 WHERE tg_id=361",
                (int(time.time()) + 10 * 86400,))
    lat, lon = SRV._punto_del_comune("Dro (TN)")
    ids = {}
    for nome, consegna in (("Kimchi", "ritiro"), ("Vegembert", "entrambe"),
                           ("Topinambur", "ritiro"), ("Veguefort", "ritiro"),
                           ("Sciroppo", "spedizione"), ("Yoga", "servizio"),
                           ("Ebook", "digitale")):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "spedizione_sats,lat,lon) VALUES(361,?,'desc',17900,"
            "'Alimenti e bevande','Dro (TN)','attivo',?,?,1,'sats','nuovo',"
            "0,?,?)", (nome, int(time.time()), consegna, lat, lon))
        ids[nome] = cur.lastrowid
    # un annuncio a mano di un altro: non si spunta mai
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats) VALUES(363,'Di un altro','desc',100,'Altro',"
        "'Dro (TN)','attivo',?,'ritiro',1,'sats','nuovo',0)",
        (int(time.time()),))
    altrui = cur.lastrowid
    con.commit()
    con.close()

    def a_di(aid):
        con = SRV.db()
        r = con.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
        con.close()
        return r

    def guardia(aid, scelta, con_annuncio=True):
        con = SRV.db()
        try:
            SRV.guardia_ferie(con, 361, a_di(aid) if con_annuncio else None,
                              scelta)
            con.close()
            return None
        except Exception as e:
            return getattr(e, "status_code", None)

    def scheda(aid):
        return SRV.un_annuncio(aid, "", "").get("viaggi_mano")

    def lista(strada):
        r = asyncio.run(SRV.lista_annunci(
            strada=strada, x_tg_init_data="", barattolo_sessione=""))
        return {x["id"] for x in (r if isinstance(r, list)
                                  else r["annunci"])}

    # LE FERIE FERMANO SOLO LA MERCE
    prova("ferie_ferma: la merce sì, servizio e digitale no, nel dubbio sì",
          (True, True, True, False, False, True),
          (SRV.ferie_ferma({"consegna": "spedizione"}),
           SRV.ferie_ferma({"consegna": "ritiro"}),
           SRV.ferie_ferma({"consegna": "entrambe"}),
           SRV.ferie_ferma({"consegna": "servizio"}),
           SRV.ferie_ferma({"consegna": "digitale"}),
           SRV.ferie_ferma({})))
    prova("in ferie un servizio e un digitale passano la guardia",
          (None, None), (guardia(ids["Yoga"], "servizio"),
                         guardia(ids["Ebook"], "digitale")))
    prova("...la merce no, senza viaggio", (400, 400),
          (guardia(ids["Sciroppo"], "spedizione"),
           guardia(ids["Kimchi"], "ritiro")))
    prova("...e senza annuncio (carrello, offerte, aste) resta tutto chiuso",
          400, guardia(ids["Yoga"], "servizio", con_annuncio=False))
    come(362)
    r = rifiuto(SRV.compra, None, "", "", corpo={
        "annuncio_id": ids["Ebook"], "consegna": "digitale"})
    prova("compra un digitale col negozio in ferie: la guardia non lo "
          "ferma", False, "in ferie" in str(r[1]))
    r = rifiuto(SRV.compra, None, "", "", corpo={
        "annuncio_id": ids["Sciroppo"], "consegna": "spedizione"})
    prova("...lo sciroppo da spedire sì", (400, True),
          (r[0], "in ferie" in str(r[1])))

    # COSA PORTI CON TE
    come(361)
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(361, [
        ("Trento", _giorno(6)), ("Verona", _giorno(6))]))["viaggio"]
    st = esegui(SRV.brum_stato, "", "")
    prova("la pagina elenca i suoi annunci a mano, non lo sciroppo, non il "
          "servizio, non quelli degli altri",
          {ids["Kimchi"], ids["Vegembert"], ids["Topinambur"],
           ids["Veguefort"]},
          {x["id"] for x in st["miei_a_mano"]})
    prova("il viaggio nuovo non porta niente (porta = tutti, ma spento)",
          (False, None), (v["sui_miei"], v["porta"]))
    r = esegui(SRV.brum_viaggio_sui_miei, v["id"], None, corpo={
        "annunci": [ids["Kimchi"], ids["Vegembert"], ids["Sciroppo"],
                    altrui, "7", True, -3]})
    prova("salva solo i suoi a mano: Kimchi e Vegembert (né lo sciroppo, né "
          "l'altrui, né i valori storti)",
          (True, sorted([ids["Kimchi"], ids["Vegembert"]])),
          (r["sui_miei"], r["porta"]))
    citta = [t["comune"] for t in v["tappe"]]
    nomi = "|".join(citta)
    prova("la scheda del Kimchi dice il viaggio, quella del topinambur no",
          (1, []), (len(scheda(ids["Kimchi"]) or []),
                    scheda(ids["Topinambur"])))
    prova("«Annunci lungo questa strada»: Kimchi e Vegembert, non "
          "topinambur e Veguefort",
          {ids["Kimchi"], ids["Vegembert"]},
          lista(nomi) & {ids[n] for n in ("Kimchi", "Vegembert",
                                          "Topinambur", "Veguefort")})
    # (sulla stessa strada c'e' anche il viaggio spento di Camper: 0)
    prova("la mappa conta i due spuntati (non quattro)", 2, max(
        x["annunci"] for x in esegui(SRV.brum_strade_mappa, "", "")["viaggi"]
        if [t[2] for t in x["tappe"]] == citta))
    prova("in ferie: il Kimchi si compra a mano, il topinambur no",
          (None, 400), (guardia(ids["Kimchi"], "ritiro"),
                        guardia(ids["Topinambur"], "ritiro")))
    prova("la pagina ricorda le spunte", sorted([ids["Kimchi"],
                                                ids["Vegembert"]]),
          next(x for x in esegui(SRV.brum_stato, "", "")["viaggi"]
               if x["id"] == v["id"])["porta"])
    come(363)
    prova("le spunte le salva solo chi fa il viaggio", 400,
          rifiuto(SRV.brum_viaggio_sui_miei, v["id"], None,
                  corpo={"annunci": [altrui]})[0])
    come(361)
    prova("una lista che non è una lista: 400", 400,
          rifiuto(SRV.brum_viaggio_sui_miei, v["id"], None,
                  corpo={"annunci": "tutti"})[0])
    # il viaggio di prima (porta NULL, «sui miei» acceso): tutti
    con = SRV.db()
    con.execute("UPDATE brum_viaggi SET porta=NULL WHERE id=?", (v["id"],))
    con.commit()
    con.close()
    prova("un viaggio acceso prima del 18 dic porta tutti i suoi a mano",
          (None, None), (guardia(ids["Topinambur"], "ritiro"),
                         next(x for x in esegui(SRV.brum_stato, "", "")
                              ["viaggi"] if x["id"] == v["id"])["porta"]))
    r = esegui(SRV.brum_viaggio_sui_miei, v["id"], None,
               corpo={"annunci": []})
    prova("nessuna spunta: il viaggio si spegne", (False, []),
          (r["sui_miei"], r["porta"]))
    prova("...e il Kimchi torna in ferie", 400,
          guardia(ids["Kimchi"], "ritiro"))
    # la colonna rovinata vale «nessuno», mai «tutti»
    prova("porta letta: NULL tutti, lista, rovinata nessuno",
          (None, {3, 5}, set(), set()),
          (SRV.brum_porta_letta(None), SRV.brum_porta_letta("[3,5,true]"),
           SRV.brum_porta_letta("{"), SRV.brum_porta_letta('{"a":1}')))


def fisso_a_pacco():
    """Il fisso a pacco di Luca (15 dic 2026)"""
    # il minimo: fisso + km × cent/km, coi tre modi
    cambio = 100_000.0          # 1 € = 1.000 sats
    prova("solo km, solo fisso, tutti e due, niente",
          (3_000, 2_000, 5_000, 0),
          (SRV.brum_minimo_sats(100, 3, cambio),
           SRV.brum_minimo_sats(100, 0, cambio, 200),
           SRV.brum_minimo_sats(100, 3, cambio, 200),
           SRV.brum_minimo_sats(100, 0, cambio, 0)))
    prova("senza cambio il minimo non si legge (0), col fisso pure", 0,
          SRV.brum_minimo_sats(100, 3, 0, 200))
    _nuovo_driver(325, "Zeno")
    come(325)
    da_c, a_c = SRV.comune_da_zona("Rovereto"), SRV.comune_da_zona("Trento")

    def corpo(fisso_mandato, fisso_firmato):
        tags = [["d", f"{da_c}>{a_c}"], ["da", da_c], ["a", a_c],
                ["cent_km", "0"]]
        if fisso_firmato is not None:
            tags.append(["fisso_cent", str(fisso_firmato)])
        return {"da": "Rovereto", "a": "Trento", "misura": "medio",
                "centesimi_km": 0, "fisso_cent": fisso_mandato,
                "evento": firma(325, SRV.KIND_BRUM_TRATTA, tags)}
    prova("un fisso diverso da quello firmato: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo(200, 150))[0])
    prova("un fisso mandato ma non firmato: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo(200, None))[0])
    prova("un fisso firmato ma non mandato: no", 400,
          rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo(0, 200))[0])
    prova("fuori passo (0,30 €) o oltre 20 €: no", (400, 400),
          (rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo(30, 30))[0],
           rifiuto(SRV.brum_nuova_tratta, None, corpo=corpo(2050, 2050))[0]))
    t = esegui(SRV.brum_nuova_tratta, None, corpo=corpo(200, 200))["tratta"]
    prova("solo fisso: 2 € a pacco, 0 al km, nella pagina del driver",
          (200, 0), (t["fisso_cent"], t["centesimi_km"]))
    riga = tutte("SELECT fisso_cent FROM brum_tratte WHERE id=?", t["id"])
    prova("...e nella riga della ricerca", 200, riga[0]["fisso_cent"])
    # il viaggio: il fisso su ogni coppia di città
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        325, [("Verona", _giorno(2)), ("Mantova", _giorno(2)),
              ("Cremona", _giorno(3))], cent=2, fisso_cent=250,
        fisso_firmato=250))
    righe = tutte("SELECT fisso_cent FROM brum_tratte WHERE viaggio_id=?",
                  v["viaggio"]["id"])
    prova("il viaggio porta il fisso, e ogni sua coppia di città pure",
          (250, [250, 250, 250]),
          (v["viaggio"]["fisso_cent"], [r["fisso_cent"] for r in righe]))
    prova("il viaggio con un fisso non firmato: no", 400, rifiuto(
        SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
            325, [("Padova", _giorno(2)), ("Rovigo", _giorno(2))],
            fisso_cent=100))[0])
    # nella ricerca della strada il minimo conta il fisso (cambio fermo
    # a 1 € = 1.000 sats, rimesso com'era alla fine)
    vero = SRV.cambio_noto_ora
    SRV.cambio_noto_ora = lambda valuta="eur": cambio
    try:
        con = SRV.db()
        vive = SRV._brum_tratte_vive(con, "medio", 0, set())
        con.close()
    finally:
        SRV.cambio_noto_ora = vero
    mia = [x for x in vive if x["id"] == t["id"]]
    prova("nella strada il minimo della tratta solo fisso è il suo fisso",
          2_000, mia[0]["minimo_sats"] if mia else None)

# ----------- IN MEZZO A DUE TAPPE e «✏️ MODIFICA» (16 dic 2026) -----------

def in_mezzo():
    """Ritiro e consegna in mezzo a due tappe"""
    seg = SRV.brum_sul_segmento
    A, B = (45.0, 11.0), (46.0, 11.0)
    km, f = seg((45.5, 11.0), A, B)
    prova("a meta' della strada: 0 km e a meta'", (0, 0.5),
          (round(km, 3), round(f, 3)))
    km, f = seg((46.5, 11.0), A, B)
    prova("oltre la fine: la distanza dal capo, come prima", (True, 1.0),
          (abs(km - SRV.distanza_km(46.5, 11.0, *B)) < 1e-9, f))
    km, f = seg((44.9, 11.0), A, A)
    prova("un pezzo lungo zero: la distanza dal punto", (True, 0.0),
          (abs(km - SRV.distanza_km(44.9, 11.0, *A)) < 1e-9, f))
    tappe = [("A", "1"), ("B", "1"), ("C", "2"), ("D", "2")]
    prova("le tappe accanto ai capi di una coppia",
          [(1, 2), (None, None), (1, 1), (None, None)],
          [SRV.brum_via(tappe, "A", "1", "D", "2"),
           SRV.brum_via(tappe, "A", "1", "B", "1"),
           SRV.brum_via(tappe, "A", "1", "C", "2"),
           SRV.brum_via(tappe, "A", "1", "D", "9")])

    def tr(i, da, a, **k):
        return {"id": i, "tg_id": i, "da_lat": da[0], "da_lon": da[1],
                "a_lat": a[0], "a_lon": a[1], "km": 100, "minimo_sats": 0,
                "giorno_da": "", "giorno_a": "", **k}
    strada = SRV.brum_trova_strada
    ab = tr(1, A, B)
    meta = (45.5, 11.05)            # ~4 km dalla strada, 55 km dai capi
    prova("preso a meta' strada, lasciato alla fine", [1],
          [t["id"] for t in strada(meta, B, [ab]) or []])
    prova("preso all'inizio, lasciato a meta' strada", [1],
          [t["id"] for t in strada(A, meta, [ab]) or []])
    prova("all'indietro no: da meta' strada verso l'inizio", None,
          strada(meta, A, [ab]))
    prova("lontano dalla strada no", None, strada((45.5, 11.5), B, [ab]))
    prova("su un pezzo solo, preso e lasciato piu' avanti si'", [1],
          [t["id"] for t in strada((45.3, 11.0), (45.7, 11.0), [ab]) or []])
    prova("...piu' indietro no", None, strada((45.7, 11.0), (45.3, 11.0),
                                              [ab]))
    # una coppia di viaggio a L: A → B (in mezzo) → C. Il pezzo dritto
    # A–C non passa vicino; i due pezzi veri si'
    C = (46.0, 12.0)
    ac = tr(2, A, C, via_dopo=B, via_prima=B)
    sul_primo, sull_ultimo = (45.5, 11.02), (46.02, 11.5)
    prova("coppia di viaggio: presa sul primo pezzo, lasciata sull'ultimo",
          [2], [t["id"] for t in strada(sul_primo, sull_ultimo, [ac]) or []])
    prova("...senza le tappe in mezzo (la linea dritta) no", None,
          strada(sul_primo, sull_ultimo, [tr(2, A, C)]))
    # (dalla revisione) a meta' del primo pezzo solo se le sue due tappe
    # hanno lo stesso giorno: il salto porta il giorno della partenza
    d1, d3 = _giorno(1), _giorno(3)
    prova("a meta' di un pezzo fra due giorni diversi: no", None,
          strada(meta, B, [tr(3, A, B, giorno_da=d1, giorno_a=d3)]))
    prova("...stesso giorno: si'", [3], [t["id"] for t in strada(
        meta, B, [tr(3, A, B, giorno_da=d1, giorno_a=d1)]) or []])
    prova("...dalla tappa di partenza si' anche coi giorni diversi", [3],
          [t["id"] for t in strada(A, B, [tr(3, A, B, giorno_da=d1,
                                                 giorno_a=d3)]) or []])
    prova("...coppia lunga: conta il giorno della tappa in mezzo", None,
          strada(sul_primo, sull_ultimo, [tr(4, A, C, via_dopo=B,
                 via_prima=B, via_dopo_giorno=d3, giorno_da=d1,
                 giorno_a=d3)]))

    # il viaggio di Luca, coi comuni veri: Avio e Ala stanno fra Affi e
    # Rovereto, Nago fra Rovereto e Arco
    nomi = ("Affi", "Rovereto", "Arco", "Dro", "Avio", "Ala",
            "Nago-Torbole", "Mori")
    c = {n: SRV.comune_da_zona(n) for n in nomi}
    p = {n: SRV.coordinate_da_zona(c[n]) for n in nomi}
    prova("i comuni del viaggio ci sono tutti", True, all(c.values()))
    lontani = [n for n in ("Avio", "Ala")
               if min(SRV.distanza_km(*p[n], *p["Affi"]),
                      SRV.distanza_km(*p[n], *p["Rovereto"]))
               > SRV.BRUM_RAGGIO_KM]
    prova("Avio sta a piu' di 15 km da Affi e da Rovereto (prima: fuori)",
          ["Avio"], lontani)
    con = SRV.db()
    con.execute("UPDATE brum_tratte SET attiva=0")
    con.commit()
    con.close()
    _nuovo_driver(326, "Luca")
    g = _giorno(3)
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        326, [("Affi", g), ("Rovereto", g), ("Arco", g), ("Dro", g)]))
    vid = v["viaggio"]["id"]
    con = SRV.db()
    vive = SRV._brum_tratte_vive(con, "medio", 0, set())
    coppia = {(t["da_comune"], t["a_comune"]): t for t in vive
              if t["viaggio_id"] == vid}
    prova("la coppia Affi → Arco sa di Rovereto in mezzo",
          (p["Rovereto"], p["Rovereto"]),
          (coppia[(c["Affi"], c["Arco"])]["via_dopo"],
           coppia[(c["Affi"], c["Arco"])]["via_prima"]))
    prova("la coppia Affi → Rovereto non ha tappe in mezzo", (None, None),
          (coppia[(c["Affi"], c["Rovereto"])]["via_dopo"],
           coppia[(c["Affi"], c["Rovereto"])]["via_prima"]))
    s = strada(p["Avio"], p["Nago-Torbole"], vive)
    prova("un pacco da Avio a Nago trova il viaggio di Luca",
          [326], [t["tg_id"] for t in s or []])
    s = strada(p["Avio"], p["Ala"], vive)
    prova("da Avio ad Ala (stesso pezzo, avanti) pure", [326],
          [t["tg_id"] for t in s or []])
    prova("da Mori ad Avio (all'indietro) no", None,
          strada(p["Mori"], p["Avio"], vive))
    prova("«Sul tuo viaggio» vale anche fra due tappe: ritiro e consegna",
          (vid, g, g), SRV._brum_ritiro_sul_viaggio(
              con, 326, p["Avio"], p["Nago-Torbole"]))
    # (dalla revisione) il ritiro lontano dalla tappa prima ha il giorno
    # della tappa dopo: Trento il 20, Verona il 22 → a Verona il 22
    _nuovo_driver(329, "Olga")
    g1, g3 = _giorno(1), _giorno(3)
    v2 = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        329, [("Trento", g1), ("Verona", g3), ("Mantova", g3)]))
    vr = SRV.coordinate_da_zona(SRV.comune_da_zona("Verona"))
    tn = SRV.coordinate_da_zona(SRV.comune_da_zona("Trento"))
    prova("ritiro a Verona: il giorno di Verona, non di Trento",
          g3, SRV._brum_ritiro_sul_viaggio(con, 329, vr)[1])
    prova("...ritiro a Trento: il giorno di Trento", g1,
          SRV._brum_ritiro_sul_viaggio(con, 329, tn)[1])
    prova("...e il «spedisci entro» guarda quel giorno", 0,
          SRV._brum_ritiro_sul_viaggio(con, 329, vr, entro=g1)[0])
    con.close()
    esegui(SRV.brum_togli_viaggio, v2["viaggio"]["id"])
    come(326)
    esegui(SRV.brum_togli_viaggio, vid)


def modifica():
    """«✏️ Modifica» una tratta o un viaggio"""
    _nuovo_driver(327, "Mara")
    _nuovo_driver(328, "Nino")
    t = _tratta(327, "Rovereto", "Trento", giorni=["lun"])["tratta"]
    come(327)
    st = esegui(SRV.brum_stato)
    prova("la tratta libera non e' occupata", [False],
          [x["occupata"] for x in st["tratte"]])
    # un altro non puo' modificarla
    prova("la tratta di un altro: no, e niente di nuovo", (400, 1),
          (rifiuto(SRV.brum_nuova_tratta, None, corpo={
              **_corpo_tratta(328, "Rovereto", "Bolzano"),
              "sostituisce": t["id"]})[0],
           len(tutte("SELECT id FROM brum_tratte WHERE tg_id=327 AND "
                     "attiva=1"))))
    prova("...e niente tratta nuova per chi ci ha provato", 0,
          len(tutte("SELECT id FROM brum_tratte WHERE tg_id=328 AND "
                    "attiva=1")))
    # al tetto si modifica lo stesso: la vecchia si spegne prima
    vero = SRV.BRUM_MAX_TRATTE
    SRV.BRUM_MAX_TRATTE = 1
    try:
        n = esegui(SRV.brum_nuova_tratta, None, corpo={
            **_corpo_tratta(327, "Rovereto", "Bolzano", cent=5),
            "giorni": ["mar", "ven"], "fisso_cent": 0,
            "sostituisce": t["id"]})["tratta"]
        prova("al tetto una tratta nuova no", 400, rifiuto(
            SRV.brum_nuova_tratta, None,
            corpo=_corpo_tratta(327, "Trento", "Bolzano"))[0])
    finally:
        SRV.BRUM_MAX_TRATTE = vero
    prova("modificata: comune, giorni e minimo nuovi",
          ("Bolzano (BZ)", ["mar", "ven"], 5),
          (n["a"], n["giorni"], n["centesimi_km"]))
    prova("...e la vecchia e' spenta", 0,
          riga("SELECT attiva FROM brum_tratte WHERE id=?", t["id"])["attiva"])
    prova("...la pagina ne mostra una sola, la nuova", [n["id"]],
          [x["id"] for x in esegui(SRV.brum_stato)["tratte"]])
    prova("la tratta gia' tolta non si modifica", 400, rifiuto(
        SRV.brum_nuova_tratta, None, corpo={
            **_corpo_tratta(327, "Rovereto", "Verona"),
            "sostituisce": t["id"]})[0])
    # un pacco sopra: niente modifica, e la tratta resta com'era
    con = SRV.db()
    con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, tratta_id, "
                "driver_id, stato) VALUES(990001, 1, 'driver', ?, 327, "
                "'accettato')", (n["id"],))
    con.commit()
    con.close()
    come(327)
    prova("con un pacco sopra la pagina la dice occupata", [True],
          [x["occupata"] for x in esegui(SRV.brum_stato)["tratte"]])
    prova("con un pacco sopra: no, col perché",
          (409, SRV.BRUM_MODIFICA_OCCUPATA),
          rifiuto(SRV.brum_nuova_tratta, None, corpo={
              **_corpo_tratta(327, "Rovereto", "Verona"),
              "sostituisce": n["id"]}))
    prova("...e la tratta resta accesa, senza doppioni", [n["id"]],
          [r["id"] for r in tutte("SELECT id FROM brum_tratte WHERE "
                                  "tg_id=327 AND attiva=1")])
    con = SRV.db()
    con.execute("UPDATE brum_salti SET stato='consegnato' WHERE "
                "pacco_id=990001")
    con.commit()
    con.close()
    come(327)
    prova("consegnato il pacco, si modifica", True, bool(esegui(
        SRV.brum_nuova_tratta, None, corpo={
            **_corpo_tratta(327, "Rovereto", "Verona"),
            "sostituisce": n["id"]})["ok"]))

    # il viaggio: comuni in piu', date e importi nuovi, lo stesso `d`
    g2, g3 = _giorno(2), _giorno(3)
    v = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        327, [("Affi", g2), ("Rovereto", g2), ("Dro", g3)]))["viaggio"]
    come(327)
    st = esegui(SRV.brum_stato)
    vista = [x for x in st["viaggi"] if x["id"] == v["id"]][0]
    prova("la pagina da' il `d` del viaggio e le tappe non passate",
          (True, [False] * 3),
          (vista["d"].startswith("viaggio-"),
           [x["passata"] for x in vista["tappe"]]))
    d = vista["d"]
    altro = esegui(SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
        328, [("Verona", g2), ("Mantova", g2)]))["viaggio"]
    prova("il viaggio di un altro: no", 400, rifiuto(
        SRV.brum_nuovo_viaggio, None, corpo={**_viaggio(
            327, [("Verona", g2), ("Mantova", g3)]),
            "sostituisce": altro["id"]})[0])
    con = SRV.db()
    con.execute("UPDATE brum_viaggi SET sui_miei=1 WHERE id=?", (v["id"],))
    con.commit()
    con.close()
    corpo = _viaggio(327, [("Affi", g2), ("Rovereto", g2), ("Arco", g3),
                           ("Dro", g3)], cent=4, d=d)
    nv = esegui(SRV.brum_nuovo_viaggio, None,
                corpo={**corpo, "sostituisce": v["id"]})["viaggio"]
    prova("modificato: una tappa in piu', il minimo nuovo, lo stesso `d`",
          (4, 4, 6, True),
          (len(nv["tappe"]), nv["centesimi_km"],
           len(tutte("SELECT id FROM brum_tratte WHERE viaggio_id=? AND "
                     "attiva=1", nv["id"])),
           riga("SELECT d FROM brum_viaggi WHERE id=?", nv["id"])["d"] == d))
    prova("...e resta «sui miei annunci a mano» com'era", True,
          nv["sui_miei"])
    prova("...il vecchio e le sue coppie sono spenti", (0, 0),
          (riga("SELECT attivo FROM brum_viaggi WHERE id=?", v["id"])
           ["attivo"],
           len(tutte("SELECT id FROM brum_tratte WHERE viaggio_id=? AND "
                     "attiva=1", v["id"]))))
    # (dalla revisione) una seconda modifica, e una terza: il viaggio
    # spento con lo stesso `d` non la blocca
    for volta in (2, 3):
        nv = esegui(SRV.brum_nuovo_viaggio, None, corpo={**_viaggio(
            327, [("Affi", g2), ("Rovereto", g2), ("Arco", g3),
                  ("Dro", g3)], cent=volta, d=d),
            "sostituisce": nv["id"]})["viaggio"]
        prova(f"modifica n. {volta} dello stesso viaggio: si'", volta,
              nv["centesimi_km"])
    prova("...un altro driver col `d` di quel viaggio: no", 400, rifiuto(
        SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
            328, [("Affi", g2), ("Dro", g3)], d=d))[0])
    prova("lo stesso `d` senza sostituire: no (come sempre)", 400, rifiuto(
        SRV.brum_nuovo_viaggio, None, corpo=_viaggio(
            327, [("Affi", g2), ("Dro", g3)], d=d))[0])
    coppia = riga("SELECT id FROM brum_tratte WHERE viaggio_id=? AND "
                  "attiva=1", nv["id"])["id"]
    con = SRV.db()
    con.execute("INSERT INTO brum_salti(pacco_id, n, tipo, tratta_id, "
                "driver_id, stato) VALUES(990002, 1, 'driver', ?, 327, "
                "'proposto')", (coppia,))
    con.commit()
    con.close()
    come(327)
    prova("il viaggio con un pacco proposto: occupato", True,
          [x for x in esegui(SRV.brum_stato)["viaggi"]
           if x["id"] == nv["id"]][0]["occupata"])
    prova("...e non si modifica", 409, rifiuto(
        SRV.brum_nuovo_viaggio, None, corpo={**_viaggio(
            327, [("Affi", g2), ("Dro", g3)], d=d),
            "sostituisce": nv["id"]})[0])
    prova("...resta acceso con tutte le sue coppie", (1, 6),
          (riga("SELECT attivo FROM brum_viaggi WHERE id=?", nv["id"])
           ["attivo"],
           len(tutte("SELECT id FROM brum_tratte WHERE viaggio_id=? AND "
                     "attiva=1", nv["id"]))))


def audit_18_dic():
    """Le cure dell'audit del 18 dic: «No grazie» dopo «Consegno», indirizzo, prestiti"""
    # 1) fra citta', «No grazie» DOPO il «Consegno» di chi ha il pacco: la
    #    cauzione non torna da sola, resta ferma per /brum
    oid, p, s1, s2 = _due_salti("BRUM-AUD1-0222", consegna_fa_min=2)
    PAGATI.clear()
    ADMIN.clear()
    DETTI.clear()
    prima = _soldi("brum_cauzione", 302)
    come(302)
    esegui(SRV.brum_rifiuta, s2)
    prova("...al driver arriva l'avviso dei sats fermi (solo quello)", (1, 0),
          (sum(1 for chi, t in DETTI if chi == 302
               and "resta ferma finché un moderatore controlla" in t),
           sum(1 for chi, t in DETTI if chi == 302
               and "resta ferma" not in t)))
    prova("«No grazie» dopo «Consegno»: niente cauzione da sola, ferma (-3)",
          ("rifiutato", -3, 0, 0),
          (riga("SELECT stato FROM brum_salti WHERE id=?", s2)["stato"],
           riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"],
           _soldi("brum_cauzione", 302) - prima, len(PAGATI)))
    prova("...e i moderatori sanno come deciderla", True,
          any(f"/brum {s2} venditore" in t and f"/brum {s2} driver" in t
              for t in ADMIN))
    detti = []

    async def bot_finto(metodo, dati=None, *a, **k):
        detti.append((metodo, (dati or {}).get("chat_id"),
                      (dati or {}).get("text", "")))
        return {"ok": True}
    vero_bot = SRV.bot_api
    SRV.bot_api = bot_finto
    try:
        asyncio.run(SRV.comando_brum({"id": 999}, "/brum"))
        prova("/brum la elenca", True, f"#{s2}" in detti[-1][2])
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {s2} venditore"))
        prova("/brum <salto> venditore: la cauzione a chi vende, una volta",
              (222, "brum_cauzione_persa", 100000), tuple(riga(
                  "SELECT tg_id, motivo, importo_sats FROM rimborsi_asta "
                  "WHERE id=(SELECT cauz_rid FROM brum_salti WHERE id=?)",
                  s2)))
        asyncio.run(SRV.comando_brum({"id": 999}, f"/brum {s2} driver"))
        prova("...la seconda decisione non muove niente", True,
              "❌" in detti[-1][2])
    finally:
        SRV.bot_api = vero_bot
    # (revisione della promozione) il codice mostrato e scaduto senza
    # firma: ferma come il «No grazie»; /brum la vede, e se l'ordine si
    # conferma (il pacco e' arrivato) torna da sola, una volta
    oid, p, s1, s2 = _due_salti("BRUM-AUD5-0222", consegna_fa_min=45)
    PAGATI.clear()
    ADMIN.clear()
    asyncio.run(SRV._brum_ronda())
    prova("codice scaduto senza firma: cauzione ferma, nessun pagamento",
          ("scaduto", -3, 0),
          (riga("SELECT stato FROM brum_salti WHERE id=?", s2)["stato"],
           riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"],
           len(PAGATI)))
    detti.clear()
    SRV.bot_api = bot_finto
    try:
        asyncio.run(SRV.comando_brum({"id": 999}, "/brum"))
        prova(".../brum la elenca", True, f"#{s2}" in detti[-1][2])
    finally:
        SRV.bot_api = vero_bot
    con = SRV.db()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    av = SRV._brum_alla_conferma(con, o, int(time.time()))
    av2 = SRV._brum_alla_conferma(con, o, int(time.time()))
    con.commit()
    con.close()
    prova("...l'ordine confermato: torna al driver, una volta sola",
          (True, 302, 0),
          (riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"] > 0,
           riga("SELECT tg_id FROM rimborsi_asta WHERE id=(SELECT cauz_rid "
                "FROM brum_salti WHERE id=?)", s2)["tg_id"],
           sum(1 for a in av2 if a[0] == "paga")))
    # (seconda rilettura della promozione) LA FERMA IN UN POSTO SOLO: un
    # ordine annullato o rimborsato prima della partenza, col codice gia'
    # mostrato da chi vende, non rende la cauzione da sola
    oid, p, s1, s2 = _due_salti("BRUM-AUD6-0222", consegna_fa_min=2)
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET partito_il=0, stato='partenza' "
                "WHERE id=?", (p,))
    con.execute("UPDATE brum_salti SET stato='annullato' WHERE id=?", (s1,))
    con.commit()
    pc = con.execute("SELECT * FROM brum_pacchi WHERE id=?", (p,)).fetchone()
    av = SRV._brum_annulla_pacco(con, pc, int(time.time()))
    con.commit()
    con.close()
    prova("ordine annullato col codice gia' mostrato: cauzione ferma, "
          "nessun pagamento, i moderatori avvisati", ("annullato", -3, 0, True),
          (riga("SELECT stato FROM brum_salti WHERE id=?", s2)["stato"],
           riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"],
           sum(1 for a in av if a[0] == "paga"),
           any(a[0] == "admin" and f"/brum {s2} venditore" in a[1] for a in av)))
    prova("...e il driver lo sa, coi sats fermi (testo approvato)", True,
          any(a[0] == 302 and "resta ferma finché un moderatore controlla"
              in a[1] and "100.000 sats" in a[1] for a in av))
    # il foglio «Lasci questo pacco?» sa prima se la cauzione si fermera'
    oid, p, s1, s2 = _due_salti("BRUM-AUD9-0222", consegna_fa_min=2)
    oid_b, p_b, s1_b, s2_b = _due_salti("BRUM-AUDA-0222")
    con = SRV.db()
    viste = [SRV._brum_incarico(con, con.execute(
        "SELECT * FROM brum_salti WHERE id=?", (x,)).fetchone())
        .get("ferma_se_lasci") for x in (s2, s2_b)]
    con.close()
    prova("la pagina sa se lasciando la cauzione si ferma: dopo «Consegno» "
          "si', prima no", [True, False], viste)
    # ...la conferma dell'ordine (il pacco e' arrivato) non la ferma
    oid, p, s1, s2 = _due_salti("BRUM-AUD7-0222", consegna_fa_min=2)
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET partito_il=0, stato='partenza' "
                "WHERE id=?", (p,))
    con.execute("UPDATE brum_salti SET stato='annullato' WHERE id=?", (s1,))
    con.commit()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    av = SRV._brum_alla_conferma(con, o, int(time.time()))
    con.commit()
    con.close()
    prova("la conferma dell'ordine: la cauzione torna subito, niente ferma",
          (True, 1), (riga("SELECT cauz_rid FROM brum_salti WHERE id=?",
                           s2)["cauz_rid"] > 0,
                      sum(1 for a in av if a[0] == "paga")))
    # ...e la ferma torna da sola anche quando il pacco e' gia' 'ritirato'
    # (il caso normale: chi compra ha firmato il ritiro, poi conferma)
    oid, p, s1, s2 = _due_salti("BRUM-AUD8-0222", consegna_fa_min=2)
    come(302)
    esegui(SRV.brum_rifiuta, s2)
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET stato='ritirato' WHERE id=?", (p,))
    con.commit()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    av = SRV._brum_alla_conferma(con, o, int(time.time()))
    av2 = SRV._brum_alla_conferma(con, o, int(time.time()))
    con.commit()
    con.close()
    prova("pacco gia' ritirato, ordine confermato: la cauzione ferma torna "
          "al driver, una volta sola", (True, 302, 1, 0),
          (riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"] > 0,
           riga("SELECT tg_id FROM rimborsi_asta WHERE id=(SELECT cauz_rid "
                "FROM brum_salti WHERE id=?)", s2)["tg_id"],
           sum(1 for a in av if a[0] == "paga"),
           sum(1 for a in av2 if a[0] == "paga")))
    # ...ma non da un pacco ANNULLATO (l'ordine e' arrivato per un'altra
    # strada): li' decide un moderatore
    oid, p, s1, s2 = _due_salti("BRUM-AUDB-0222", consegna_fa_min=2)
    come(302)
    esegui(SRV.brum_rifiuta, s2)
    con = SRV.db()
    con.execute("UPDATE brum_pacchi SET stato='annullato' WHERE id=?", (p,))
    con.commit()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    av = SRV._brum_alla_conferma(con, o, int(time.time()))
    con.commit()
    con.close()
    prova("pacco annullato, ordine confermato: la cauzione resta ferma per "
          "/brum", (-3, 0),
          (riga("SELECT cauz_rid FROM brum_salti WHERE id=?", s2)["cauz_rid"],
           sum(1 for a in av if a[0] == "paga")))
    # senza «Consegno» il «No grazie» resta com'era: la cauzione torna
    oid, p, s1, s2 = _due_salti("BRUM-AUD2-0222")
    prima = _soldi("brum_cauzione", 302)
    come(302)
    esegui(SRV.brum_rifiuta, s2)
    prova("«No grazie» prima di «Consegno»: la cauzione torna intera",
          100000, _soldi("brum_cauzione", 302) - prima)
    # chi consegna chiede «ha firmato?»: solo lui, e dice si' dopo la presa
    oid, p, s1, s2 = _due_salti("BRUM-AUD3-0222", consegna_fa_min=1)
    come(304)
    prova("chi consegna chiede: non ancora firmato", {"preso": False},
          esegui(SRV.brum_passaggio, s2))
    come(303)
    prova("un estraneo non lo chiede", 404,
          rifiuto(SRV.brum_passaggio, s2)[0])
    con = SRV.db()
    con.execute("UPDATE brum_salti SET stato='in_mano' WHERE id=?", (s2,))
    con.commit()
    con.close()
    come(222)
    prova("chi vende lo chiede: firmato", {"preso": True},
          esegui(SRV.brum_passaggio, s2))
    # 2) l'indirizzo di casa solo a chi arriva davvero da chi compra
    oid, p, s1, s2 = _due_salti("BRUM-AUD4-0222")
    con = SRV.db()
    con.execute("UPDATE brum_salti SET stato='rifiutato' WHERE id=?", (s2,))
    con.commit()
    s = con.execute("SELECT * FROM brum_salti WHERE id=?", (s1,)).fetchone()
    vista = SRV._brum_incarico(con, s)
    con.close()
    prova("in coda a una strada crollata a Bologna: niente indirizzo di "
          "chi compra a Roma", (True, None), (vista["ultimo"],
                                              vista["indirizzo"]))
    con = SRV.db()
    pc = con.execute("SELECT * FROM brum_pacchi WHERE id=?", (p,)).fetchone()
    s = con.execute("SELECT * FROM brum_salti WHERE id=?", (s1,)).fetchone()
    con.close()
    prova("il salto che arriva nel comune di chi compra: si'", (False, True),
          (SRV._brum_salto_arriva(s, pc),
           SRV._brum_salto_arriva({**dict(s), "a_comune": "Roma (RM)"}, pc)))
    # 3) i prestiti non viaggiano con ₿rum ₿rum
    prova("un prestito non viaggia con ₿rum ₿rum", True,
          "prestiti" in SRV._brum_ordine_adatto(
              {"consegna_scelta": "spedizione", "cassaforte": "nodo",
               "spedizione_sats": 3000, "prezzo_sats": 50000,
               "protezione_sats": 0, "via_punto": 0, "prestito": 1}))
    prova("la quota di chi presta non riconta la spedizione dei driver",
          (2000 + 1000, 0 + 1000), (
              SRV.quota_prestito({"prestito": 1, "consegna_scelta":
                                  "spedizione", "corriere": "₿rum ₿rum",
                                  "spedizione_sats": 2000,
                                  "brum_pagato_sats": 0,
                                  "prestito_costo_sats": 1000,
                                  "prezzo_sats": 50000}),
              SRV.quota_prestito({"prestito": 1, "consegna_scelta":
                                  "spedizione", "corriere": "₿rum ₿rum",
                                  "spedizione_sats": 2000,
                                  "brum_pagato_sats": 2000,
                                  "prestito_costo_sats": 1000,
                                  "prezzo_sats": 50000})))


def _corpo_tratta(tg, da, a, cent=3):
    da_c, a_c = SRV.comune_da_zona(da), SRV.comune_da_zona(a)
    come(tg)
    ev = firma(tg, SRV.KIND_BRUM_TRATTA,
               [["d", f"{da_c}>{a_c}"], ["da", da_c], ["a", a_c],
                ["cent_km", str(cent)]])
    return {"da": da, "a": a, "evento": ev, "misura": "medio",
            "centesimi_km": cent}


def main():
    avvio()
    print("🚗 IL COLLAUDO DI ₿RUM ₿RUM")
    for f in (puri, cancello, chiavi, livello, tratte, strada_e_cauzioni, il_no,
              passaggi, ritiro, rilascio, ronda, revisione, punto, quattro, due,
              fusione, libro_mastro, richiesta, viaggi, viaggi_cure,
              viaggio_lungo, strade_mappa, viaggio_a_mano,
              ferie_col_viaggio, cosa_porti_con_te,
              fisso_a_pacco, in_mezzo, modifica, audit_18_dic):
        sezione(f)
    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
