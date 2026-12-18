"""I PREZZI PER PERSONA DEL B&B — il giro vero (cantiere prezzi-persona,
18 dic 2026, richiesta di Luca «Un tempo per te» via Andrea: la camera
matrimoniale da 3, base per la coppia, letto aggiunto secondo l'eta').

Qui gira il SERVER VERO (`pubblica`, `modifica_annuncio`,
`bnb_calendario`, `bnb_richiedi`, `bnb_accetta`, `preventivo`,
`compra`, il content Nostr) su un database usa-e-getta, col cambio
finto a 100.000 €/BTC. E la PAGINA VERA: `bnbContoSoggiorno` ritagliata
da miniapp.html e fatta girare con node, contro lo stesso conto del
server.

  1. le parti pure: il payload si lima (mai un 400), il conto di Luca
     (2 adulti + 1 bambino di 5 anni, 2 notti = 297,86 €), la persona
     sola, i neonati gratis di serie, i posti compresi prima agli
     adulti, lo sconto lunghi soggiorni, piu' camere;
  2. la pagina fa lo STESSO conto del server, al centesimo;
  3. pubblica e modifica: i prezzi si salvano, si tolgono, il
     calendario li porta;
  4. la richiesta: adulti/bambini/neonati e la fotografia dei prezzi,
     «Serve almeno un adulto», il client di ieri (solo «ospiti»);
  5. la cassa: preventivo == compra == il conto, e i supplementi
     cambiati DOPO la richiesta non toccano chi ha gia' chiesto;
  6. la riga per Nostr;
  7. la leva spenta: prezzi ignorati, il conto di sempre.

USO:  python collaudo_prezzi_bnb.py
"""
import asyncio
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import types
from datetime import timedelta

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
EVENTI = []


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
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-prezzi-bnb-"),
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
    cfg.SERVIZI_ATTIVI = False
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

    async def invoice_finta(sats, memo, expiry=None, cassaforte=""):
        return {"payment_hash": f"hash{len(memo)}{sats}{time.time_ns()}",
                "payment_request": f"lnbc{sats}collaudo"}

    async def cambio_finto():
        return 100_000.0

    async def mai_pagata(*a, **k):
        return False

    async def relay_finto(evento, relays=None):
        EVENTI.append(evento)
        return 1

    def firma_finta(kind, tags, content):
        return {"id": f"ev{len(EVENTI)}k{kind}", "kind": kind,
                "tags": tags, "content": content}

    server.moderazione_ai = zitta
    server.notifica = zitta
    server.notifica_ordine = zitta
    server.polso_ordini_admin = zitta
    server.crea_invoice_escrow = invoice_finta
    server.invoice_pagata = mai_pagata
    server.cambio_btc_eur = cambio_finto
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


def richiedi(aid, c):
    corpo(c)
    return esegui(SRV.bnb_richiedi(aid, None))


def compra(c):
    corpo(c)
    return esegui(SRV.compra(None))


def preventivo(c):
    corpo(c)
    return esegui(SRV.preventivo_ordine(None))


# LA PAGINA VERA: le funzioni pure del conto, ritagliate da miniapp.html
BANCO_PAGINA = r"""
const fs = require('fs');
const [pagina, dati] = process.argv.slice(2);
const src = fs.readFileSync(pagina, 'utf8');
const da = src.indexOf('function bnbUnita(cifra, inSats){');
const a = src.indexOf('/* una cifra in unita\' intere, nella valuta dell\'annuncio */');
if (da < 0 || a < da) { console.log(JSON.stringify({ERRORE: 'funzioni non trovate'})); process.exit(0); }
(0, eval)(src.slice(da, a) + ';globalThis.__c = bnbContoSoggiorno;');
const casi = JSON.parse(fs.readFileSync(dati, 'utf8'));
const out = casi.map(c => __c(...c));
// (revisione 18 dic) la ricerca per date: szTotaleCasa col conto della casa
const z = src.indexOf('const szTotaleCasa = (l, notti, cam, ospiti) => {');
const zf = src.indexOf('\n};', z);
globalThis.fmt = n => String(n); globalThis.fmtEur = x => x.toFixed(2).replace('.', ',');
globalThis.cifraChf = x => x.toFixed(2) + ' CHF';
globalThis.szTotale = (l, n) => 'SEMPRE:' + n;
(0, eval)(src.slice(da, src.indexOf('/* le righe del conto')) + src.slice(z, zf + 3) + ';globalThis.__z = szTotaleCasa;');
const LUCA = casi[0][0];
out.push({ricerca: [__z({valuta: 'eur', priceEur: 106, bnbPrezzi: LUCA}, 2, 1, 3),
                    __z({valuta: 'eur', priceEur: 106, bnbPrezzi: {}}, 2, 1, 3),
                    __z({valuta: 'sats', price: 50000, bnbPrezzi: {compresi: 2, letto: 10000}}, 2, 2, 5)]});
console.log(JSON.stringify(out));
"""


def conto_pagina(casi):
    node = shutil.which("node")
    if not node:
        return {"ERRORE": "node non c'e'"}
    cart = tempfile.mkdtemp(prefix="prezzi_bnb_")
    try:
        p = os.path.join(cart, "banco.js")
        d = os.path.join(cart, "dati.json")
        open(p, "w", encoding="utf-8").write(BANCO_PAGINA)
        open(d, "w", encoding="utf-8").write(json.dumps(casi))
        r = subprocess.run([node, p, os.path.join(QUI, "miniapp.html"), d],
                           capture_output=True, text=True, timeout=120,
                           encoding="utf-8")
    finally:
        shutil.rmtree(cart, ignore_errors=True)
    if r.returncode or not r.stdout.strip():
        return {"ERRORE": (r.stderr or "")[-1500:]}
    return json.loads(r.stdout.strip().splitlines()[-1])


LUCA = {"compresi": 2, "singola": 106, "letto": 53, "neonato_anni": 3,
        "neonato_sconto": 100, "bambino_anni": 10, "bambino_sconto": 19,
        "lungo_notti": 7, "lungo_sconto": 10}


def main():
    print("=" * 58)
    print("  I PREZZI PER PERSONA DEL B&B — il giro vero")
    print("=" * 58)
    db = avvio()
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    con = sqlite3.connect(db)
    for tg in (111, 222, 333, 444, 555, 666):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username) "
                    "VALUES(?,?,?)", (tg, f"U{tg}", f"u{tg}"))
    con.commit()
    con.close()
    vero = sqlite3.connect(db)
    vero.row_factory = sqlite3.Row
    adesso = int(time.time())
    oggi = SRV._bnb_oggi(adesso)
    g = lambda n: (oggi + timedelta(days=n)).isoformat()

    # --- 1. le parti pure --------------------------------------------
    print("\n— 1. le parti pure")
    P = lambda v, m=3: json.loads(SRV.bnb_prezzi_da_payload(v, m) or "{}")
    prova("il payload di Luca si salva com'e'", LUCA, P(LUCA))
    prova("niente prezzi veri (solo eta'): niente da salvare", "",
          SRV.bnb_prezzi_da_payload({"neonato_anni": 3, "bambino_anni": 10}, 3))
    prova("un payload che non e' un oggetto: niente", "",
          SRV.bnb_prezzi_da_payload("compresi=2", 3))
    prova("le persone comprese non oltre gli ospiti", 3, P({"compresi": 9})["compresi"])
    prova("le cifre con la virgola, a due decimali", (42.93, 12.5),
          tuple(P({"singola": "42,931", "letto": "12.5"})[k] for k in ("singola", "letto")))
    prova("numeri storti e negativi si lasciano fuori, mai un 400",
          {"compresi": 2}, P({"compresi": 2, "letto": "abc", "singola": -5,
                              "bambino_sconto": True, "lungo_sconto": "nan"}))
    prova("gli sconti non oltre il 100%, il lungo non oltre il 90%",
          (100, 90), (P({"letto": 10, "bambino_sconto": 250})["bambino_sconto"],
                      P({"letto": 10, "lungo_notti": 7, "lungo_sconto": 99})["lungo_sconto"]))
    prova("lo sconto dei neonati si salva anche a zero (di serie e' 100)", 0,
          P({"letto": 10, "neonato_sconto": 0})["neonato_sconto"])
    prova("i bambini vengono dopo i neonati", 6,
          P({"letto": 10, "neonato_anni": 5, "bambino_anni": 2})["bambino_anni"])
    prova("lo sconto lunghi soggiorni vuole le notti E il percento", {"compresi": 2},
          P({"compresi": 2, "lungo_sconto": 10}))
    prova("i prezzi storti nel database non rompono niente", {},
          SRV.bnb_prezzi_letti("{non e' json"))

    C = SRV.bnb_conto_soggiorno
    luca = C(LUCA, 10600, 2, 1, 2, 1, 0, False)
    prova("Luca: 2 adulti + 1 bambino di 5 anni, 2 notti = 297,86 €", 29786, luca["totale"])
    prova("...a righe: la base per due e il letto col −19%",
          [("base", 2, 10600), ("letto_bambino", 2, 4293)],
          [(x["voce"], x["volte"], x["cifra"]) for x in luca["righe"]])
    prova("una persona sola, singola piu' bassa: la singola", (
        "singola", 9000), (C({**LUCA, "singola": 90}, 10600, 3, 1, 1, 0, 0, False)["righe"][0]["voce"],
                           C({**LUCA, "singola": 90}, 10600, 3, 1, 1, 0, 0, False)["righe"][0]["cifra"]))
    prova("...la singola uguale alla base (Luca, 106 €) non fa una riga in piu'",
          ["base"], [x["voce"] for x in C(LUCA, 10600, 2, 1, 1, 0, 0, False)["righe"]])
    prova("...e mai una singola piu' cara della base", 10600,
          C({**LUCA, "singola": 150}, 10600, 1, 1, 1, 0, 0, False)["totale"])
    prova("un neonato in piu': gratis di serie (chiave assente)", 21200,
          C({"compresi": 2, "letto": 53}, 10600, 2, 1, 2, 0, 1, False)["totale"])
    prova("...e la riga c'e' lo stesso, a zero", [("letto_neonato", 0)],
          [(x["voce"], x["cifra"]) for x in
           C({"compresi": 2, "letto": 53}, 10600, 2, 1, 2, 0, 1, False)["righe"][1:]])
    prova("un adulto in piu': il letto intero", 21200 + 2 * 5300,
          C(LUCA, 10600, 2, 1, 3, 0, 0, False)["totale"])
    prova("i posti compresi vanno prima agli adulti: 1 adulto + 2 bambini, "
          "paga un bambino", [("letto_bambino", 1)],
          [(x["voce"], x["persone"]) for x in C(LUCA, 10600, 2, 1, 1, 2, 0, False)["righe"][1:]])
    lungo = C(LUCA, 10600, 7, 1, 2, 0, 0, False)
    prova("7 notti: lo sconto lunghi soggiorni del 10% su tutto",
          (74200, -7420, 66780), (lungo["righe"][0]["volte"] * lungo["righe"][0]["cifra"],
                                  lungo["righe"][-1]["cifra"], lungo["totale"]))
    prova("...6 notti no", 63600, C(LUCA, 10600, 6, 1, 2, 0, 0, False)["totale"])
    prova("in sats: le cifre sono sats", 2 * 50000 + 2 * 8100,
          C({"compresi": 2, "letto": 10000, "bambino_sconto": 19}, 50000, 2, 1, 2, 1, 0, True)["totale"])
    prova("due camere: 4 posti compresi, il quinto paga il letto",
          2 * 2 * 10600 + 2 * 5300,
          C(LUCA, 10600, 2, 2, 5, 0, 0, False)["totale"])
    prova("...e con due camere la singola non vale", "base",
          C({**LUCA, "singola": 50}, 10600, 2, 2, 1, 0, 0, False)["righe"][0]["voce"])
    prova("le unita' a mezzo in su, come Math.round della pagina", (1501, 4293),
          (SRV.bnb_unita(1500.5, True), SRV.bnb_unita(42.93, False)))
    prova("le fasce d'eta' di serie: 3 e 10 anni", (3, 10), SRV.bnb_eta_fasce({}))

    # --- 2. la pagina fa lo stesso conto -------------------------------
    print("\n— 2. la pagina fa lo stesso conto")
    casi = [
        [LUCA, 10600, 2, 1, 2, 1, 0, False],
        [LUCA, 10600, 7, 1, 2, 1, 1, False],
        [LUCA, 10600, 1, 1, 1, 0, 0, False],
        [{**LUCA, "singola": 89.99}, 10600, 3, 1, 1, 0, 0, False],
        [{"compresi": 2, "letto": 53}, 10600, 2, 1, 2, 0, 1, False],
        [{"compresi": 1, "letto": 33.33, "bambino_sconto": 33, "neonato_sconto": 0},
         9999, 9, 2, 2, 3, 1, False],
        [{"compresi": 2, "letto": 12345, "bambino_sconto": 19, "lungo_notti": 3,
          "lungo_sconto": 7}, 77777, 5, 3, 4, 2, 0, True],
        [{"compresi": 2, "singola": 1500.5}, 2000, 2, 1, 1, 0, 0, True],
        [{"lungo_notti": 2, "lungo_sconto": 90}, 1, 30, 1, 0, 0, 0, True],
        # le divisioni per difetto, dove il mezzo in su darebbe un'unita' in piu'
        [{"compresi": 2, "letto": 12.37, "bambino_sconto": 19, "lungo_notti": 2,
          "lungo_sconto": 7}, 10601, 3, 1, 2, 1, 0, False],
        # le divisioni per difetto, dove il mezzo in su darebbe ununita
    ]
    pagina = conto_pagina(casi)
    ricerca = pagina.pop()["ricerca"] if isinstance(pagina, list) else None
    prova("la ricerca per date: 3 ospiti da Luca = il conto del calendario (318 €), "
          "una casa senza prezzi = il conto di sempre, in sats coi sats",
          ["318 €", "SEMPRE:2", "220000 sats"], ricerca)
    server = [C(*c) for c in casi]
    if isinstance(pagina, dict):
        prova("la pagina gira con node", "", pagina.get("ERRORE"))
    else:
        for i, (pp, ss) in enumerate(zip(pagina, server)):
            prova(f"caso {i + 1}: righe e totale uguali al server "
                  f"({ss['totale']})", ss, pp)

    # --- 3. pubblica e modifica ----------------------------------------
    print("\n— 3. pubblica e modifica")
    casa = {"titolo": "Matrimoniale con bagno privato", "descrizione": "Dro, vista Brenta",
            "valuta": "eur", "prezzo_eur": 106, "categoria": SRV.BNB_CATEGORIA,
            "sottocategoria": "", "zona": "Dro (TN)",
            "consegna": "servizio", "servizio_dove": "presenza",
            "bnb_notti_min": 1, "bnb_ospiti_max": 3, "bnb_prezzi": LUCA,
            "foto": ["foto-di-cartone"]}
    chi(222)
    aid = pubblica(casa)["id"]
    riga = vero.execute("SELECT bnb_prezzi, prezzo_eur FROM annunci WHERE id=?",
                        (aid,)).fetchone()
    prova("i prezzi per persona si salvano con la casa", (LUCA, 106.0),
          (json.loads(riga["bnb_prezzi"]), riga["prezzo_eur"]))
    cal = SRV.bnb_calendario(aid)
    prova("il calendario porta i prezzi e le fasce d'eta'", (LUCA, [3, 10]),
          (cal.get("prezzi"), cal.get("eta")))
    chi(111)
    prova("la vetrina porta i prezzi (la ricerca per date fa il conto della casa)",
          LUCA, json.loads(SRV.un_annuncio(aid).get("bnb_prezzi") or "{}"))
    chi(222)
    vecchio = pubblica({**casa, "titolo": "Camera senza supplementi", "bnb_prezzi": None})["id"]
    prova("una casa senza prezzi per persona: colonna vuota, calendario {}", ("", {}),
          (vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?", (vecchio,)).fetchone()[0],
           SRV.bnb_calendario(vecchio).get("prezzi")))
    sats = pubblica({**casa, "titolo": "Stanza in sats", "valuta": "sats",
                     "prezzo_sats": 50000, "bnb_ospiti_max": 4,
                     "bnb_prezzi": {"compresi": 2, "letto": 10000, "bambino_sconto": 19}})["id"]
    noncasa = pubblica({**casa, "titolo": "Lezione di sci", "bnb_notti_min": 0,
                        "categoria": "Lezioni e corsi", "condizione": "nuovo"})["id"]
    prova("i prezzi per persona solo sulle case", "",
          vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?", (noncasa,)).fetchone()[0])
    modifica(vecchio, {**casa, "titolo": "Camera senza supplementi"})
    prova("modifica coi prezzi: si salvano", 53,
          json.loads(vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?",
                                  (vecchio,)).fetchone()[0])["letto"])
    modifica(vecchio, {**casa, "titolo": "Camera senza supplementi", "bnb_prezzi": {}})
    prova("...e svuotati si tolgono", "",
          vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?", (vecchio,)).fetchone()[0])
    # la lezione del 14 dic: ogni chiave della casa passa da consegnaPayload
    pagina = open(os.path.join(QUI, "miniapp.html"), encoding="utf-8").read()
    cpn = pagina[pagina.index("function consegnaPayload(){"):]
    cpn = cpn[:cpn.index("\n}\n")]
    prova("la pagina: i prezzi dal modulo al payload della casa (anche {} per toglierli)",
          (True, True, True),
          ("...(bnbLeve && bnbLeve.prezzi_persona ? {bnb_prezzi: prezziVendi()} : {})," in pagina,
           "bnb_dettagli, bnb_prezzi,\n" in cpn,
           "...(bnb_prezzi ? {bnb_prezzi} : {})," in cpn))
    prova("la pagina: il letto aggiunto senza persone comprese ha il suo avviso",
          (True, True),
          ("id=\"sellBnbPrezziAvviso\"" in pagina,
           "&& !(parseInt(el('sellBnbCompresi')?.value, 10) > 0)) ? '' : 'none';" in pagina))
    c2 = {k: v for k, v in casa.items() if k != "bnb_prezzi"}
    modifica(aid, {**c2})
    prova("una modifica senza la chiave (client di ieri) non li tocca", LUCA,
          json.loads(vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?",
                                  (aid,)).fetchone()[0]))

    # --- 4. la richiesta -----------------------------------------------
    print("\n— 4. la richiesta")
    chi(111)
    alza("senza adulti: 400 con la frase",
         lambda: richiedi(aid, {"arrivo": g(10), "partenza": g(12),
                                "adulti": 0, "bambini": 1, "neonati": 0}),
         dentro="Serve almeno un adulto")
    alza("tutti insieme oltre gli ospiti della casa: 400",
         lambda: richiedi(aid, {"arrivo": g(10), "partenza": g(12),
                                "adulti": 2, "bambini": 1, "neonati": 1}),
         dentro="al massimo 3")
    p1 = richiedi(aid, {"arrivo": g(10), "partenza": g(12),
                        "adulti": 2, "bambini": 1, "neonati": 0})["prenotazione"]
    prova("la richiesta porta adulti, bambini, neonati e gli ospiti",
          (2, 1, 0, 3), (p1.get("adulti"), p1.get("bambini"), p1.get("neonati"),
                         p1.get("ospiti")))
    prova("...e il conto di Luca", 29786, (p1.get("conto") or {}).get("totale"))
    foto = vero.execute("SELECT prezzi FROM bnb_prenotazioni WHERE id=?",
                        (p1["id"],)).fetchone()[0]
    prova("...coi prezzi fotografati alla richiesta", LUCA, json.loads(foto))
    chi(333)
    p_ieri = richiedi(aid, {"arrivo": g(20), "partenza": g(22), "ospiti": 3})["prenotazione"]
    prova("il client di ieri (solo «ospiti»): tutti adulti, il terzo paga il letto",
          (3, 0, 0, 21200 + 2 * 5300),
          (p_ieri.get("adulti"), p_ieri.get("bambini"), p_ieri.get("neonati"),
           (p_ieri.get("conto") or {}).get("totale")))
    # (revisione 18 dic) chi affitta vede chi viene davvero: un adulto
    # dichiarato neonato paga meno, e lui deve poterlo vedere
    prova("chi affitta legge «2 adulti, 1 bambino» negli avvisi",
          True, "(2 notti, 2 adulti, 1 bambino)" in SRV._bnb_soggiorno_testo(p1))
    prova("...«1 adulto, 2 bambini, 1 neonato» col singolare giusto", True,
          "1 adulto, 2 bambini, 1 neonato" in SRV._bnb_soggiorno_testo(
              {**p1, "adulti": 1, "bambini": 2, "neonati": 1, "ospiti": 4}))
    prova("...«2 adulti, 1 neonato» senza bambini", True,
          "2 adulti, 1 neonato)" in SRV._bnb_soggiorno_testo(
              {**p1, "adulti": 2, "bambini": 0, "neonati": 1}))
    prova("...solo adulti, o il client di ieri: «3 persone» come prima", (True, True),
          ("3 persone" in SRV._bnb_soggiorno_testo(p_ieri),
           "3 persone" in SRV._bnb_soggiorno_testo(
               {k: v for k, v in p_ieri.items() if k not in ("adulti", "bambini", "neonati")})))
    pag = open(os.path.join(QUI, "miniapp.html"), encoding="utf-8").read()
    prova("la pagina: Ordini, «Accetti la prenotazione?» e «Il soggiorno» dicono chi viene",
          (3, 0), (pag.count("${bnbChiN(p)}"), pag.count("${bnbPersoneN(p.ospiti)}")))
    chi(444)
    p_v = richiedi(vecchio, {"arrivo": g(10), "partenza": g(12), "ospiti": 3})["prenotazione"]
    prova("una casa senza prezzi per persona: nessun conto, nessuna fotografia",
          (None, ""), (p_v.get("conto"), vero.execute(
              "SELECT prezzi FROM bnb_prenotazioni WHERE id=?", (p_v["id"],)).fetchone()[0]))

    # --- 5. la cassa -----------------------------------------------------
    print("\n— 5. la cassa")
    chi(222)
    esegui(SRV.bnb_accetta(p1["id"]))
    # chi affitta alza i supplementi DOPO la richiesta: chi ha chiesto
    # paga quelli che ha visto
    modifica(aid, {**casa, "bnb_prezzi": {**LUCA, "letto": 80, "bambino_sconto": 0}})
    chi(111)
    pv = preventivo({"annuncio_id": aid, "quantita": 2, "prenotazione_id": p1["id"]})
    o = compra({"annuncio_id": aid, "prenotazione_id": p1["id"], "quantita": 1})
    ordine = vero.execute("SELECT * FROM ordini WHERE id=?", (o["ordine_id"],)).fetchone()
    prova("l'ordine porta le notti", 2, ordine["quantita"])
    prova("il totale e' il conto del soggiorno (297,86 € a 100.000 €/BTC)",
          297860, ordine["prezzo_sats"])
    prova("...coi supplementi della richiesta, non quelli di adesso", True,
          ordine["prezzo_sats"] < 21200 * 10 + 2 * 8000 * 10)
    prova("il preventivo dice gli stessi sats della cassa", ordine["prezzo_sats"],
          pv.get("prezzo_sats", pv.get("articolo_sats")))
    chi(555)
    pv_altro = preventivo({"annuncio_id": aid, "quantita": 2, "prenotazione_id": p1["id"]})
    prova("la prenotazione di un altro non cambia il preventivo (il conto di sempre)",
          2 * 106000, pv_altro.get("prezzo_sats", pv_altro.get("articolo_sats")))
    # in sats, con lo sconto lunghi soggiorni da 3 notti
    chi(222)
    modifica(sats, {**casa, "titolo": "Stanza in sats", "valuta": "sats",
                    "prezzo_sats": 50000, "bnb_ospiti_max": 4,
                    "bnb_prezzi": {"compresi": 2, "letto": 10000, "bambino_sconto": 19,
                                   "lungo_notti": 3, "lungo_sconto": 10}})
    chi(666)
    ps = richiedi(sats, {"arrivo": g(30), "partenza": g(33),
                         "adulti": 2, "bambini": 1, "neonati": 1})["prenotazione"]
    atteso = (3 * 50000 + 3 * 8100) - (3 * 50000 + 3 * 8100) * 10 // 100
    chi(222)
    esegui(SRV.bnb_accetta(ps["id"]))
    chi(666)
    pvs = preventivo({"annuncio_id": sats, "quantita": 3, "prenotazione_id": ps["id"]})
    os_ = compra({"annuncio_id": sats, "prenotazione_id": ps["id"], "quantita": 1})
    ord_s = vero.execute("SELECT prezzo_sats, quantita FROM ordini WHERE id=?",
                         (os_["ordine_id"],)).fetchone()
    # il pezzo e' per difetto: al piu' notti-1 sats in meno, a favore di chi paga
    prova(f"in sats con lo sconto lunghi soggiorni: {atteso} sats, per difetto",
          (True, 3), (atteso - 2 <= ord_s["prezzo_sats"] <= atteso, ord_s["quantita"]))
    prova("...e il preventivo uguale", ord_s["prezzo_sats"],
          pvs.get("prezzo_sats", pvs.get("articolo_sats")))
    # la casa senza prezzi per persona: il conto di sempre
    chi(222)
    esegui(SRV.bnb_accetta(p_v["id"]))
    chi(444)
    ov = compra({"annuncio_id": vecchio, "prenotazione_id": p_v["id"], "quantita": 1})
    prova("senza prezzi per persona: notti × prezzo, come prima", 2 * 106000,
          vero.execute("SELECT prezzo_sats FROM ordini WHERE id=?",
                       (ov["ordine_id"],)).fetchone()[0])

    # --- 6. la riga per Nostr ------------------------------------------
    print("\n— 6. la riga per Nostr")
    a = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    riga = SRV.bnb_prezzi_in_chiaro(a)
    prova("la riga dice persone comprese, persona sola, letto e lungo soggiorno",
          (True, True, True, True),
          ("prezzo per 2 persone" in riga, "persona sola 106" in riga,
           "letto aggiunto 80" in riga, "−10% da 7 notti" in riga))
    prova("...i neonati gratis di serie, e niente bambini a sconto zero", (True, False),
          ("neonati fino a 3 anni −100%" in riga, "bambini" in riga))
    prova("una casa senza prezzi per persona: nessuna riga", "",
          SRV.bnb_prezzi_in_chiaro(vero.execute(
              "SELECT * FROM annunci WHERE id=?", (vecchio,)).fetchone()))
    prova("la riga entra nel content dell'annuncio pubblicato su Nostr", True,
          any("👥 prezzo per 2 persone" in (e.get("content") or "") for e in EVENTI))

    # --- 7. la leva spenta ---------------------------------------------
    print("\n— 7. la leva spenta")
    SRV.BNB_PREZZI_PERSONA_ATTIVO = False
    try:
        prova("il calendario non porta i prezzi", {}, SRV.bnb_calendario(aid).get("prezzi"))
        prova("niente riga per Nostr", "", SRV.bnb_prezzi_in_chiaro(a))
        chi(111)
        prova("la vetrina non porta i prezzi (la ricerca per date fa il conto di sempre)",
              "", (SRV.un_annuncio(aid) or {}).get("bnb_prezzi"))
        chi(555)
        pl = richiedi(aid, {"arrivo": g(40), "partenza": g(42), "ospiti": 3})["prenotazione"]
        prova("la richiesta senza fotografia e senza conto: il conto di sempre",
              ("", None), (vero.execute("SELECT prezzi FROM bnb_prenotazioni WHERE id=?",
                                        (pl["id"],)).fetchone()[0], pl.get("conto")))
        prova("i prezzi salvati restano nella casa", True,
              bool(vero.execute("SELECT bnb_prezzi FROM annunci WHERE id=?",
                                (aid,)).fetchone()[0]))
    finally:
        SRV.BNB_PREZZI_PERSONA_ATTIVO = True

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
