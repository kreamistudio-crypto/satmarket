"""PASTI, TASSA DI SOGGIORNO E VINCOLI DEL B&B — il giro vero (cantiere
bnb-pasti-vincoli, 18 dic 2026 sera; richieste di Luca «Un tempo per te»
via Andrea, piano e testi approvati).

Qui gira il SERVER VERO (`pubblica`, `modifica_annuncio`,
`bnb_calendario`, `bnb_richiedi`, `bnb_accetta`, `preventivo`, `compra`,
`bnb_libere`, il content Nostr) su un database usa-e-getta, col cambio
finto a 100.000 €/BTC. E la PAGINA VERA: `bnbContoSoggiorno` ritagliata
da miniapp.html e fatta girare con node, contro lo stesso conto del
server.

  1. il payload si lima (mai un 400);
  2. il conto: colazione e cena a persona a notte (i neonati no, lo
     sconto lunghi soggiorni resta sulla camera), la tassa SEMPRE nel
     conto ma FUORI dal totale (si paga sul posto), i ragazzi esenti;
  3. la pagina fa lo STESSO conto del server, al centesimo;
  4. i vincoli: il preavviso sull'ora italiana, fin dove si prenota;
  5. pubblica, calendario, richiesta, cassa: i pasti nel totale
     dell'ordine, la tassa no, la fotografia alla richiesta;
  6. la ricerca per date rispetta i vincoli della casa;
  7. la riga per Nostr e la leva spenta.

USO:  python collaudo_pasti_bnb.py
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
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-pasti-bnb-"),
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


# LA PAGINA VERA: il conto, le righe e le frasi, ritagliati da miniapp.html
BANCO_PAGINA = r"""
const fs = require('fs');
const [pagina, dati] = process.argv.slice(2);
const src = fs.readFileSync(pagina, 'utf8');
const pezzo = (da, a) => { const i = src.indexOf(da), j = src.indexOf(a, i);
  if (i < 0 || j < i) throw new Error('non trovato: ' + da); return src.slice(i, j); };
globalThis.fmt = n => String(n); globalThis.fmtEur = x => x.toFixed(2).replace('.', ',');
globalThis.cifraChf = x => x.toFixed(2) + ' CHF';
globalThis.bnbNotteN = n => `${n} ${n === 1 ? 'notte' : 'notti'}`;
(0, eval)(pezzo('function bnbUnita(cifra, inSats){', '/* PURA: le notti fra arrivo')
          + pezzo('function bnbPersoneN(n){', '/* PURA: il totale di N notti')
          + ';globalThis.__p = {bnbContoSoggiorno, righeContoBnb, bnbTassaRiga, bnbPreavvisoFrase,'
          + ' bnbChiN, bnbPastiRiga, bnbExtraCosti};');
const P = globalThis.__p;
const casi = JSON.parse(fs.readFileSync(dati, 'utf8'));
const out = {conti: casi.map(c => P.bnbContoSoggiorno(...c))};
out.righe = P.righeContoBnb(out.conti[0], 'eur', 2, 1);
out.tassa = P.bnbTassaRiga(out.conti[0], 'eur');
out.preavvisi = [0, 3, 12, 24, 48, 168].map(P.bnbPreavvisoFrase);
out.chi = [P.bnbChiN({adulti: 2, ragazzi: 1, bambini: 1, neonati: 0, ospiti: 4}),
           P.bnbChiN({adulti: 1, ragazzi: 2, ospiti: 3}),
           P.bnbChiN({adulti: 2, bambini: 1, ospiti: 3})];
out.pasti = [P.bnbPastiRiga({colazione: true, cena: true}), P.bnbPastiRiga({cena: true}),
             P.bnbPastiRiga({})];
out.costi = [P.bnbExtraCosti({colazione: 'inclusa'}), P.bnbExtraCosti({tassa: 1.5}),
             P.bnbExtraCosti({colazione: 'a_parte', colazione_prezzo: 8}), P.bnbExtraCosti({cena: true})];
console.log(JSON.stringify(out));
"""


def pagina_gira(casi):
    node = shutil.which("node")
    if not node:
        return {"ERRORE": "node non c'e'"}
    cart = tempfile.mkdtemp(prefix="pasti_bnb_")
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


# (18 dic 2026 notte) LA REGOLA DI ANNULLAMENTO NELLE LINGUE: il traduttore
# vero della pagina col dizionario vero; prima usciva mezza italiana
BANCO_LINGUE = r"""
const fs = require('fs');
const [pagina, cartella, lang, dati] = process.argv.slice(2);
const src = fs.readFileSync(pagina, 'utf8');
require(cartella + '/lingua/' + lang + '.js');
const da = src.indexOf("let LINGUA = (typeof linguaApp === 'function')"), a = src.indexOf('function diChi(nome){');
globalThis.linguaApp = () => lang;
(0, eval)(src.slice(da, a) + '\n;globalThis.__t = {traduci, caricaDizionario, arma(){ traduttoreArmato = true; }};');
__t.caricaDizionario(BARATTOLO_LINGUE[lang]); __t.arma();
console.log(JSON.stringify(JSON.parse(fs.readFileSync(dati, 'utf8')).map(f => __t.traduci(f))));
"""


def traduci_pagina(lang, frasi):
    node = shutil.which("node")
    if not node:
        return None
    cart = tempfile.mkdtemp(prefix="lingue_bnb_")
    try:
        p = os.path.join(cart, "banco.js")
        d = os.path.join(cart, "dati.json")
        open(p, "w", encoding="utf-8").write(BANCO_LINGUE)
        open(d, "w", encoding="utf-8").write(json.dumps(frasi))
        r = subprocess.run([node, p, os.path.join(QUI, "miniapp.html"), QUI, lang, d],
                           capture_output=True, text=True, timeout=120, encoding="utf-8")
    finally:
        shutil.rmtree(cart, ignore_errors=True)
    if r.returncode or not r.stdout.strip():
        return {"ERRORE": (r.stderr or "")[-800:]}
    return json.loads(r.stdout.strip().splitlines()[-1])


LUCA = {"compresi": 2, "singola": 106, "letto": 53, "neonato_anni": 3,
        "neonato_sconto": 100, "bambino_anni": 10, "bambino_sconto": 19,
        "lungo_notti": 7, "lungo_sconto": 10}
PASTI = {"colazione": "a_parte", "colazione_prezzo": 8,
         "colazione_tipo": "100% vegetale, dolce; salata su richiesta",
         "cena": True, "cena_prezzo": 25, "cena_menu": "fisso",
         "cena_cucina": "100% vegetale",
         "cena_include": "3 portate con dolce, acqua, pane e coperto; bevande extra escluse",
         "tassa": 1.5, "tassa_notti": 10, "tassa_esenti": 14}


def main():
    print("=" * 58)
    print("  PASTI, TASSA E VINCOLI DEL B&B — il giro vero")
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

    # --- 1. il payload -------------------------------------------------
    print("\n— 1. il payload si lima")
    X = lambda v: json.loads(SRV.bnb_extra_da_payload(v) or "{}")
    prova("i pasti e la tassa di Luca si salvano come sono", PASTI, X(PASTI))
    prova("niente di scelto: niente da salvare", "", SRV.bnb_extra_da_payload({}))
    prova("un payload che non e' un oggetto: niente", "",
          SRV.bnb_extra_da_payload("colazione=inclusa"))
    prova("colazione inclusa: il prezzo non si tiene", {"colazione": "inclusa"},
          X({"colazione": "inclusa", "colazione_prezzo": 8}))
    prova("una colazione inventata non vale", {}, X({"colazione": "gratis"}))
    prova("la cena senza la spunta non c'e'", {}, X({"cena": "si", "cena_prezzo": 25}))
    prova("un menu inventato cade, la cena resta", {"cena": True, "cena_prezzo": 25.0},
          X({"cena": True, "cena_prezzo": "25,00", "cena_menu": "buffet"}))
    prova("i testi si accorciano (80 segni per il tipo di colazione)", 80,
          len(X({"colazione": "inclusa", "colazione_tipo": "x" * 500})["colazione_tipo"]))
    prova("le cifre storte o negative cadono", {"colazione": "a_parte"},
          X({"colazione": "a_parte", "colazione_prezzo": "-3"}))
    prova("le notti e le eta' della tassa senza la tassa cadono", {},
          X({"tassa": 0, "tassa_notti": 10, "tassa_esenti": 14}))
    prova("il preavviso solo fra quelli offerti, e quello di serie non si salva",
          ({"preavviso_ore": 48}, {}, {}),
          (X({"preavviso_ore": 48}), X({"preavviso_ore": 5}), X({"preavviso_ore": 0})))
    prova("(revisione) niente piu' 3 e 12 ore: per oggi vale la regola delle 12:00",
          ({}, {}), (X({"preavviso_ore": 3}), X({"preavviso_ore": 12})))
    prova("(revisione) la tassa in sats non si taglia a 1.000: 2.500 sats restano 2.500",
          2500, X({"tassa": 2500})["tassa"])
    prova("i mesi: 12 e' quello di serie, oltre 24 si limano a 24",
          ({}, {"mesi": 24}, {"mesi": 3}),
          (X({"mesi": 12}), X({"mesi": 99}), X({"mesi": "3"})))
    prova("un booleano non e' un numero", {}, X({"tassa": True, "mesi": True}))

    # --- 2. il conto -----------------------------------------------------
    print("\n— 2. il conto")
    C = SRV.bnb_conto_soggiorno
    c = C(LUCA, 10600, 2, 1, 2, 1, 0, False, PASTI, True, True)
    prova("Luca, 2 adulti + 1 bambino, 2 notti con colazione e cena: "
          "297,86 € + 3 × 2 × 8 € + 3 × 2 × 25 € = 495,86 €", 49586, c["totale"])
    prova("...le righe dei pasti: 3 persone (il bambino mangia)",
          [("colazione", 3, 6, 800), ("cena", 3, 6, 2500)],
          [(x["voce"], x["persone"], x["volte"], x["cifra"]) for x in c["righe"]
           if x["voce"] in ("colazione", "cena")])
    prova("...la tassa: 2 persone × 2 notti × 1,50 € = 6,00 €, sul posto, FUORI dal totale",
          ({"voce": "tassa", "persone": 2, "notti": 2, "volte": 4, "cifra": 150,
            "sul_posto": True}, 600),
          (c["righe"][-1], c["sul_posto"]))
    prova("i neonati non pagano i pasti", 2 * 2 * 800 + 21200,
          C(LUCA, 10600, 2, 1, 2, 0, 1, False, PASTI, True, False)["totale"])
    prova("lo sconto lunghi soggiorni resta sulla camera: 7 notti, 2 adulti, colazione",
          74200 - 7420 + 2 * 7 * 800,
          C(LUCA, 10600, 7, 1, 2, 0, 0, False, PASTI, True, False)["totale"])
    prova("senza pasti scelti il totale e' quello di ieri (la tassa non entra)", 29786,
          C(LUCA, 10600, 2, 1, 2, 1, 0, False, PASTI)["totale"])
    prova("la colazione inclusa non fa righe", ["base", "letto_bambino", "tassa"],
          [x["voce"] for x in C(LUCA, 10600, 2, 1, 2, 1, 0, False,
                                {**PASTI, "colazione": "inclusa"}, True, False)["righe"]
           if x["voce"] != "cena"])
    prova("la tassa al massimo per 10 notti: 12 notti, 2 adulti = 2 × 10 × 1,50 €", 3000,
          C(LUCA, 10600, 12, 1, 2, 0, 0, False, PASTI)["sul_posto"])
    r = C(LUCA, 10600, 2, 1, 2, 0, 0, False, PASTI, ragazzi=1)
    prova("un ragazzo (11-13 anni): paga il letto come un adulto, la tassa no",
          (("letto_ragazzo", 1, 5300), 2, 21200 + 2 * 5300),
          ([(x["voce"], x["persone"], x["cifra"]) for x in r["righe"]
            if x["voce"].startswith("letto")][0],
           [x for x in r["righe"] if x["voce"] == "tassa"][0]["persone"], r["totale"]))
    prova("...ma con colazione mangia come gli altri", 3,
          [x for x in C(LUCA, 10600, 2, 1, 2, 0, 0, False, PASTI, True, False, 1)["righe"]
           if x["voce"] == "colazione"][0]["persone"])
    senza_eta = {**PASTI}
    senza_eta.pop("tassa_esenti")
    prova("senza eta' di esenzione la tassa la paga ogni ospite", 4,
          [x for x in C(LUCA, 10600, 2, 1, 2, 1, 1, False, senza_eta)["righe"]
           if x["voce"] == "tassa"][0]["persone"])
    prova("esenti sotto i 4 anni: pagano anche i bambini (da 4 a 10), i neonati no", 3,
          [x for x in C(LUCA, 10600, 2, 1, 2, 1, 1, False, {**PASTI, "tassa_esenti": 4})["righe"]
           if x["voce"] == "tassa"][0]["persone"])
    prova("(revisione) esenti sotto gli 8: i bambini da 4 a 10 sono a cavallo e non si contano", 2,
          [x for x in C(LUCA, 10600, 2, 1, 2, 1, 1, False, {**PASTI, "tassa_esenti": 8})["righe"]
           if x["voce"] == "tassa"][0]["persone"])
    prova("...e coi neonati fino a 3 ed esenti sotto i 3, i neonati non pagano (partono da 0)", 3,
          [x for x in C(LUCA, 10600, 2, 1, 2, 1, 1, False, {**PASTI, "tassa_esenti": 3})["righe"]
           if x["voce"] == "tassa"][0]["persone"])
    xs = json.loads(SRV.bnb_extra_da_payload({"tassa": 2500, "tassa_esenti": 14}))
    prova("(revisione) la tassa di 2.500 sats dal payload al conto: 2 adulti × 2 notti = 10.000 sats",
          10000, C({}, 50000, 2, 1, 2, 0, 0, True, xs)["sul_posto"])
    prova("in sats: le cifre sono sats", 2 * 50000 + 2 * 2 * 1000,
          C({}, 50000, 2, 1, 2, 0, 0, True, {"cena": True, "cena_prezzo": 1000}, False, True)["totale"])
    prova("la fascia dei ragazzi: bambini fino a 10, esenti sotto i 14 → 11-13",
          ((11, 13), None, None),
          (SRV.bnb_ragazzi_fascia(LUCA, PASTI),
           SRV.bnb_ragazzi_fascia(LUCA, {**PASTI, "tassa_esenti": 11}),
           SRV.bnb_ragazzi_fascia(LUCA, {"tassa_esenti": 14})))
    prova("costi che cambiano il conto: pasti a pagamento o tassa, non la colazione inclusa",
          (False, True, True, False),
          (SRV.bnb_extra_costi({"colazione": "inclusa"}), SRV.bnb_extra_costi({"tassa": 1.5}),
           SRV.bnb_extra_costi({"colazione": "a_parte", "colazione_prezzo": 8}),
           SRV.bnb_extra_costi({"cena": True})))

    # --- 3. la pagina fa lo stesso conto ---------------------------------
    print("\n— 3. la pagina fa lo stesso conto")
    casi = [
        [LUCA, 10600, 2, 1, 2, 1, 0, False, PASTI, True, True, 0],
        [LUCA, 10600, 7, 1, 2, 0, 1, False, PASTI, True, False, 0],
        [LUCA, 10600, 12, 1, 2, 1, 0, False, PASTI, False, True, 1],
        [{}, 9999, 3, 2, 3, 0, 0, False, {"tassa": 2.33, "colazione": "a_parte",
                                          "colazione_prezzo": 7.77}, True, False, 0],
        [{"compresi": 2, "letto": 12345}, 77777, 5, 1, 2, 1, 1, True,
         {**PASTI, "colazione_prezzo": 3333, "cena_prezzo": 9999, "tassa": 1500}, True, True, 1],
        [LUCA, 10600, 2, 1, 2, 1, 1, False, senza_eta, False, False, 0],
        [LUCA, 10600, 3, 1, 2, 1, 1, False, {**PASTI, "tassa_esenti": 8}, False, False, 0],
        [LUCA, 10600, 3, 1, 2, 1, 1, False, {**PASTI, "tassa_esenti": 3}, False, False, 0],
        [LUCA, 10600, 2, 1, 2, 1, 0, False, {}, False, False, 0],
    ]
    pag = pagina_gira(casi)
    if "ERRORE" in pag:
        prova("la pagina gira con node", "", pag.get("ERRORE"))
    else:
        for i, (pp, ss) in enumerate(zip(pag["conti"], [C(*cc) for cc in casi])):
            prova(f"caso {i + 1}: righe, totale e tassa uguali al server "
                  f"({ss['totale']} + {ss['sul_posto']} sul posto)", ss, pp)
        prova("le righe dei pasti (testi approvati)", (True, True, False),
              ("<div>☕ Colazione: 3 persone × 2 notti × 8,00 €</div>" in pag["righe"],
               "<div>🍽 Cena: 3 persone × 2 notti × 25,00 €</div>" in pag["righe"],
               "Tassa" in pag["righe"]))
        prova("la riga della tassa, sotto il totale (testo approvato)",
              "<div>🏛 Tassa di soggiorno, da pagare sul posto: 2 persone × 2 notti × 1,50 € = 6,00 €</div>",
              pag["tassa"])
        prova("le frasi del preavviso, gemelle degli errori del server",
              ["", "", "",
               "Questa casa si prenota fino alle 23:59 di 1 giorno prima dell'arrivo.",
               "Questa casa si prenota fino alle 23:59 di 2 giorni prima dell'arrivo.",
               "Questa casa si prenota fino alle 23:59 di 7 giorni prima dell'arrivo."],
              pag["preavvisi"])
        prova("chi viene coi ragazzi, gemello del server",
              ["2 adulti, 1 ragazzo, 1 bambino", "1 adulto, 2 ragazzi", "2 adulti, 1 bambino"],
              pag["chi"])
        prova("...e il server dice lo stesso",
              ["2 adulti, 1 ragazzo, 1 bambino", "1 adulto, 2 ragazzi"],
              [SRV._bnb_chi_testo({"ospiti": 4, "adulti": 2, "ragazzi": 1, "bambini": 1, "neonati": 0}),
               SRV._bnb_chi_testo({"ospiti": 3, "adulti": 1, "ragazzi": 2, "bambini": 0, "neonati": 0})])
        prova("i pasti scelti sotto chi viene", ["☕ 🍽 Con colazione e cena", "🍽 Con cena", ""],
              pag["pasti"])
        prova("i costi della pagina come quelli del server", [False, True, True, False],
              pag["costi"])

    # --- 4. i vincoli ------------------------------------------------------
    print("\n— 4. i vincoli")
    oggi_s = oggi.isoformat()
    ts = lambda giorno, ora: SRV._bnb_ts(giorno, ora)
    PR = SRV.bnb_primo_arrivo
    prova("(revisione) di serie: alle 11:00 si arriva ancora oggi, alle 12:30 da domani",
          (oggi, oggi + timedelta(days=1)),
          (PR(ts(oggi_s, "11:00"), {}), PR(ts(oggi_s, "12:30"), {})))
    prova("2 giorni: alle 23:30 di oggi si arriva dopodomani, alle 00:30 di domani no",
          (oggi + timedelta(days=2), oggi + timedelta(days=3)),
          (PR(ts(oggi_s, "23:30"), {"preavviso_ore": 48}),
           PR(ts(g(1), "00:30"), {"preavviso_ore": 48})))
    UG = SRV.bnb_ultimo_giorno
    prova("fin dove: di serie 365 giorni, con 3 mesi tre mesi di calendario, con 24 due anni",
          (oggi + timedelta(days=365), True, True),
          (UG(oggi, {}),
           0 < (UG(oggi, {"mesi": 3}) - oggi).days <= 92,
           (UG(oggi, {"mesi": 24}) - oggi).days in (730, 731)))
    from datetime import date as _d
    prova("31 gennaio + 1 mese = 28 o 29 febbraio", _d(2027, 2, 28),
          UG(_d(2027, 1, 31), {"mesi": 1}))
    CD = lambda a, p, ex, quando=None: SRV.bnb_controlla_date(
        a, p, 2, 1, 4, quando or ts(oggi_s, "12:00"), ex)
    alza("2 giorni di preavviso: domani no, con la frase approvata",
         lambda: CD(g(1), g(3), {"preavviso_ore": 48}),
         dentro="Questa casa si prenota fino alle 23:59 di 2 giorni prima dell'arrivo.")
    # per oggi vale il giudice di sempre (BNB_PREAVVISO_ORE prima
    # dell'ora d'arrivo, le 12:00)
    prova("di serie: alle 10:00 si arriva ancora oggi", 1,
          len(CD(g(0), g(1), {}, ts(oggi_s, "10:00"))))
    alza("...alle 13:00 no (il giudice di sempre)",
         lambda: CD(g(0), g(1), {}, ts(oggi_s, "13:00")),
         dentro="troppo tardi")
    # (revisione) l'anno nelle date, quando non e' quello in corso
    prova("(revisione) le date con l'anno solo se non e' quello in corso",
          (False, True, True),
          (str(oggi.year) in SRV._bnb_quando(f"{oggi.year}-06-15"),
           SRV._bnb_quando(f"{oggi.year + 1}-06-15").endswith(f"giugno {oggi.year + 1}"),
           f"fino al 15 giugno {oggi.year + 1}" in SRV.bnb_frase_annullo(
               (10, 0, 0), _d(oggi.year + 1, 6, 25))))
    prova("(revisione) i giorni chiusi fino a 800: 24 mesi si chiudono tutti", 700,
          len(SRV.bnb_chiusi_da_payload([g(i) for i in range(700)], adesso).split(",")))
    # (oltre 800 non si arriva: la finestra tiene al piu' 733 giorni)
    prova("...dopodomani si", 2, len(CD(g(2), g(4), {"preavviso_ore": 48})))
    alza("3 mesi: un arrivo fra 4 mesi no, con la frase",
         lambda: CD(g(125), g(127), {"mesi": 3}), dentro="fino a 3 mesi avanti")
    prova("24 mesi: un arrivo fra 20 mesi si", 2, len(CD(g(600), g(602), {"mesi": 24})))
    alza("di serie un arrivo fra 400 giorni resta no", lambda: CD(g(400), g(402), {}),
         dentro="365 giorni")

    # --- 5. pubblica, calendario, richiesta, cassa -------------------------
    print("\n— 5. pubblica, calendario, richiesta, cassa")
    casa = {"titolo": "Matrimoniale con bagno privato", "descrizione": "Dro, vista Brenta",
            "valuta": "eur", "prezzo_eur": 106, "categoria": SRV.BNB_CATEGORIA,
            "sottocategoria": "", "zona": "Dro (TN)",
            "consegna": "servizio", "servizio_dove": "presenza",
            "bnb_notti_min": 1, "bnb_ospiti_max": 4, "bnb_prezzi": LUCA,
            "bnb_extra": {**PASTI, "mesi": 24}, "foto": ["foto-di-cartone"]}
    chi(222)
    aid = pubblica(casa)["id"]
    prova("pasti, tassa e mesi si salvano con la casa", {**PASTI, "mesi": 24},
          json.loads(vero.execute("SELECT bnb_extra FROM annunci WHERE id=?",
                                  (aid,)).fetchone()[0]))
    cal = SRV.bnb_calendario(aid)
    prova("il calendario porta pasti e tassa, la fascia dei ragazzi e l'ultimo giorno a 24 mesi",
          ({**PASTI, "mesi": 24}, [11, 13], True),
          (cal.get("extra"), cal.get("ragazzi"),
           (SRV._bnb_data(cal["ultimo"]) - oggi).days in (730, 731)))
    chi(111)
    prova("la vetrina porta pasti e tassa (la scheda li dice)", {**PASTI, "mesi": 24},
          json.loads(SRV.un_annuncio(aid).get("bnb_extra") or "{}"))
    chi(222)
    modifica(aid, {**casa, "bnb_extra": {}})
    prova("svuotati si tolgono", "",
          vero.execute("SELECT bnb_extra FROM annunci WHERE id=?", (aid,)).fetchone()[0])
    modifica(aid, casa)
    c2 = {k: v for k, v in casa.items() if k != "bnb_extra"}
    modifica(aid, c2)
    prova("una modifica senza la chiave (client di ieri) non li tocca", {**PASTI, "mesi": 24},
          json.loads(vero.execute("SELECT bnb_extra FROM annunci WHERE id=?",
                                  (aid,)).fetchone()[0]))
    pagina = open(os.path.join(QUI, "miniapp.html"), encoding="utf-8").read()
    cpn = pagina[pagina.index("function consegnaPayload(){"):]
    cpn = cpn[:cpn.index("\n}\n")]
    prova("la pagina: gli extra dal modulo al payload della casa (anche {} per toglierli)",
          (True, True, True),
          ("...(bnbLeve && bnbLeve.pasti ? {bnb_extra: extraVendi()} : {})," in pagina,
           "bnb_extra, bnb_camere, bnb_annullo} = consegnaForm();" in cpn,
           "...(bnb_extra ? {bnb_extra} : {})," in cpn))
    prova("la pagina: Modifica rimette gli extra nel modulo", True,
          "l.bnbPrezzi, l.bnbExtra);" in pagina)

    chi(111)
    p1 = richiedi(aid, {"arrivo": g(10), "partenza": g(12), "adulti": 2, "bambini": 1,
                        "neonati": 0, "colazione": True, "cena": True,
                        "pasti_visti": {"colazione_prezzo": 8, "cena_prezzo": 25}})["prenotazione"]
    alza("(revisione) i pasti piu' cari di quelli visti: 409, si rilegge",
         lambda: richiedi(aid, {"arrivo": g(10), "partenza": g(12), "adulti": 2, "bambini": 1,
                                "colazione": True, "cena": True,
                                "pasti_visti": {"colazione_prezzo": 8, "cena_prezzo": 20}}),
         codici=(409,), dentro="prezzi dei pasti")
    prova("la richiesta con colazione e cena: il conto 495,86 €, la tassa 6 € a parte",
          (True, True, 49586, 600),
          (p1.get("colazione"), p1.get("cena"), (p1.get("conto") or {}).get("totale"),
           (p1.get("conto") or {}).get("sul_posto")))
    foto = vero.execute("SELECT extra, colazione, cena FROM bnb_prenotazioni WHERE id=?",
                        (p1["id"],)).fetchone()
    prova("...con pasti e tassa fotografati (senza i vincoli)", (PASTI, 1, 1),
          (json.loads(foto["extra"]), foto["colazione"], foto["cena"]))
    prova("chi affitta legge «con colazione e cena» negli avvisi", True,
          "con colazione e cena" in SRV._bnb_soggiorno_testo(p1))
    chi(333)
    p2 = richiedi(aid, {"arrivo": g(20), "partenza": g(22), "adulti": 2, "ragazzi": 1,
                        "bambini": 0, "neonati": 0})["prenotazione"]
    prova("un ragazzo: letto pagato, tassa no, niente pasti", (1, 31800, 600, False, False),
          (p2.get("ragazzi"), (p2.get("conto") or {}).get("totale"),
           (p2.get("conto") or {}).get("sul_posto"), p2.get("colazione"), p2.get("cena")))
    alza("senza adulti, anche coi soli pasti e tassa: 400",
         lambda: richiedi(aid, {"arrivo": g(30), "partenza": g(32), "adulti": 0,
                                "bambini": 1}), dentro="Serve almeno un adulto")
    chi(444)
    p_ieri = richiedi(aid, {"arrivo": g(40), "partenza": g(42), "ospiti": 2})["prenotazione"]
    prova("il client di ieri (solo «ospiti»): 2 adulti, niente pasti, la tassa nel conto",
          (2, 21200, 600), (p_ieri.get("adulti"), (p_ieri.get("conto") or {}).get("totale"),
                            (p_ieri.get("conto") or {}).get("sul_posto")))

    # la cassa: chi affitta alza la cena DOPO la richiesta
    chi(222)
    esegui(SRV.bnb_accetta(p1["id"]))
    modifica(aid, {**casa, "bnb_extra": {**PASTI, "cena_prezzo": 40, "tassa": 3, "mesi": 24}})
    chi(111)
    pv = preventivo({"annuncio_id": aid, "quantita": 2, "prenotazione_id": p1["id"]})
    o = compra({"annuncio_id": aid, "prenotazione_id": p1["id"], "quantita": 1})
    ordine = vero.execute("SELECT * FROM ordini WHERE id=?", (o["ordine_id"],)).fetchone()
    prova("l'ordine e' camera + pasti, SENZA la tassa (495,86 € a 100.000 €/BTC)",
          495860, ordine["prezzo_sats"])
    prova("il preventivo dice gli stessi sats della cassa", ordine["prezzo_sats"],
          pv.get("prezzo_sats", pv.get("articolo_sats")))
    vista = SRV._bnb_vista(dict(vero.execute(
        "SELECT p.*, o.stato AS ordine_stato FROM bnb_prenotazioni p "
        "LEFT JOIN ordini o ON o.id=p.ordine_id WHERE p.id=?", (p1["id"],)).fetchone()), adesso)
    prova("la tassa resta quella fotografata (1,50 €), non quella di adesso", 600,
          (vista.get("conto") or {}).get("sul_posto"))

    # una casa coi vincoli: la richiesta troppo vicina si ferma
    chi(222)
    vicina = pubblica({**casa, "titolo": "Camera col preavviso",
                       "bnb_extra": {"preavviso_ore": 168}})["id"]
    chi(555)
    alza("7 giorni di preavviso: un arrivo fra 2 giorni no, con la frase",
         lambda: richiedi(vicina, {"arrivo": g(2), "partenza": g(4), "adulti": 2}),
         dentro="fino alle 23:59 di 7 giorni prima dell'arrivo")
    prova("...il calendario dice il primo arrivo possibile", True,
          SRV._bnb_data(SRV.bnb_calendario(vicina)["primo"]) >= oggi + timedelta(days=7))
    chi(222)
    corta = pubblica({**casa, "titolo": "Camera a 2 mesi", "bnb_extra": {"mesi": 2}})["id"]
    chi(555)
    alza("2 mesi: un arrivo fra 100 giorni no", lambda: richiedi(
        corta, {"arrivo": g(100), "partenza": g(102), "adulti": 2}), dentro="fino a 2 mesi avanti")

    # --- 6. la ricerca per date ---------------------------------------------
    print("\n— 6. la ricerca per date")
    chi(111)
    L = lambda a, p: SRV.bnb_libere(a, p, "2", "0")
    r = L(g(3), g(5))
    prova("fra 3 giorni: la casa col preavviso di 7 giorni non c'e', le altre si",
          (False, True), (vicina in r["liberi"], aid in r["liberi"]))
    r = L(g(500), g(502))
    prova("fra 500 giorni: solo la casa a 24 mesi", (True, False, False),
          (aid in r["liberi"], corta in r["liberi"], vicina in r["liberi"]))
    prova("la pagina: la ricerca arriva a 24 mesi (szMesiAvanti)", True,
          "function szMesiAvanti(){" in pagina and "szMesiAvanti() > 12 ? 731 : 365" in pagina)

    # --- 6b. le frasi nelle lingue ---------------------------------------------
    print("\n— 6b. la regola di annullamento nelle quattro lingue")
    frasi = ["Annulli gratis fino al 15 agosto 2027, con il 50% di rimborso fino al 20 agosto 2027, poi niente rimborso.",
             "Annulli gratis fino al 3 gennaio, poi niente rimborso.",
             "Annulli gratis fino a 1 giorno prima dell'arrivo, con il 50% di rimborso fino a 2 giorni prima, poi niente rimborso.",
             "Non paghi niente adesso. Chi affitta ha 24 ore per accettare; poi hai 12 ore per pagare, "
             "in sats o in euro con $₿aratto. Annulli gratis fino a 7 giorni prima dell'arrivo, poi niente rimborso."]
    attese = {"en": ["You cancel for free until 15 August 2027, with a 50% refund until 20 August 2027, then no refund.",
                     "You cancel for free until 3 January, then no refund.",
                     "You cancel for free up to 1 day(s) before arrival, with a 50% refund up to 2 day(s) before, then no refund.",
                     "You pay nothing now. The host has 24 hours to accept; then you have 12 hours to pay, "
                     "in sats or in euros with $₿aratto. You cancel for free up to 7 day(s) before arrival, then no refund."],
              "es": ["Anulas gratis hasta el 15 de agosto 2027, con un reembolso del 50% hasta el 20 de agosto 2027, luego sin reembolso.",
                     "Anulas gratis hasta el 3 de enero, luego sin reembolso.",
                     "Anulas gratis hasta 1 día(s) antes de la llegada, con un reembolso del 50% hasta 2 día(s) antes, luego sin reembolso.",
                     "No pagas nada ahora. Quien alquila tiene 24 horas para aceptar; luego tienes 12 horas para pagar, "
                     "en sats o en euros con $₿aratto. Anulas gratis hasta 7 día(s) antes de la llegada, luego sin reembolso."],
              "de": ["Kostenlose Stornierung bis zum 15. August 2027, mit 50 % Erstattung bis zum 20. August 2027, danach keine Erstattung.",
                     "Kostenlose Stornierung bis zum 3. Januar, danach keine Erstattung.",
                     "Kostenlose Stornierung bis 1 Tag(e) vor der Anreise, mit 50 % Erstattung bis 2 Tag(e) vorher, danach keine Erstattung.",
                     "Jetzt zahlst du nichts. Der Gastgeber hat 24 Stunden Zeit zum Annehmen; danach hast du 12 Stunden Zeit zum Zahlen, "
                     "in sats oder in Euro mit $₿aratto. Kostenlose Stornierung bis 7 Tag(e) vor der Anreise, danach keine Erstattung."],
              "fr": ["Tu annules gratuitement jusqu'au 15 août 2027, avec 50\u00a0% de remboursement jusqu'au 20 août 2027, puis plus de remboursement.",
                     "Tu annules gratuitement jusqu'au 3 janvier, puis plus de remboursement.",
                     "Tu annules gratuitement jusqu'à 1 jour(s) avant l'arrivée, avec 50\u00a0% de remboursement jusqu'à 2 jour(s) avant, puis plus de remboursement.",
                     "Tu ne paies rien maintenant. L'hôte a 24 heures pour accepter\u00a0; ensuite tu as 12 heures pour payer, "
                     "en sats ou en euros avec $₿aratto. Tu annules gratuitement jusqu'à 7 jour(s) avant l'arrivée, puis plus de remboursement."]}
    for lang in ("en", "es", "de", "fr"):
        r = traduci_pagina(lang, frasi)
        if r is None:
            print(f"  (salto {lang}: node non c'e')")
            continue
        prova(f"la regola di annullamento intera in {lang} (date con l'anno, giorni, percentuale, "
              f"e in coda al foglio del calendario)", attese[lang], r)

    # --- 7. Nostr e la leva spenta ------------------------------------------
    print("\n— 7. la riga per Nostr e la leva spenta")
    a = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    riga = SRV.bnb_extra_in_chiaro(a)
    prova("la riga dice colazione, cena e tassa sul posto", (True, True, True),
          ("☕ Colazione a parte, su richiesta: 8,00 € a persona" in riga,
           "🍽 Cena su prenotazione: 40,00 € a persona · menu fisso" in riga,
           "🏛 Tassa di soggiorno: 3,00 € a persona a notte (max 10 notti, esenti sotto i 14 anni), si paga sul posto" in riga))
    prova("la riga entra nel content dell'annuncio su Nostr", True,
          any("☕ Colazione a parte" in (e.get("content") or "") for e in EVENTI))
    SRV.BNB_PASTI_ATTIVO = False
    try:
        prova("leva spenta: calendario senza extra, niente ragazzi, niente riga",
              ({}, [], ""), (SRV.bnb_calendario(aid).get("extra"),
                             SRV.bnb_calendario(aid).get("ragazzi"), SRV.bnb_extra_in_chiaro(a)))
        chi(111)
        prova("...la vetrina non li porta", "", (SRV.un_annuncio(aid) or {}).get("bnb_extra"))
        chi(666)
        pl = richiedi(aid, {"arrivo": g(50), "partenza": g(52), "adulti": 2,
                            "colazione": True, "cena": True})["prenotazione"]
        prova("...la richiesta: niente pasti, niente tassa, il conto dei prezzi per persona",
              (False, False, 21200, 0), (pl.get("colazione"), pl.get("cena"),
                                         (pl.get("conto") or {}).get("totale"),
                                         (pl.get("conto") or {}).get("sul_posto")))
        chi(222)
        vicina2 = pubblica({**casa, "titolo": "Preavviso spento",
                            "bnb_extra": {"preavviso_ore": 168}})["id"]
        chi(555)
        prova("...e il preavviso non ferma piu'", "richiesta",
              richiedi(vicina2, {"arrivo": g(3), "partenza": g(5), "adulti": 2})["prenotazione"]["stato"])
        prova("i pasti salvati restano nella casa", True,
              bool(vero.execute("SELECT bnb_extra FROM annunci WHERE id=?", (aid,)).fetchone()[0]))
    finally:
        SRV.BNB_PASTI_ATTIVO = True

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
