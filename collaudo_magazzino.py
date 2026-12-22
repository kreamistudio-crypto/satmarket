# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL MAGAZZINO PER GLI ALTRI (21 dic 2026, cantiere magazzino;
Andrea: «possibilità di fare da magazzino/stoccaggio per prodotti di
altri. Stile Amazon Hub», piano e testi approvati lo stesso giorno).

IL CASO: lo staff abilita un utente con `/magazzino`; lui scrive dove si
porta la merce; chi vende pubblica scegliendo «🏬 Dove sta la merce» e
l'annuncio aspetta fuori dalla vetrina; il magazzino conta i pezzi con la
foto e l'annuncio entra in vetrina coi pezzi contati; l'ordine pagato
arriva al magazzino, che segna lo spedito; i sats restano di chi vende.
«🔙 Riprendi la merce» chiude il giro all'indietro.

Qui gira la STORIA sul SERVER VERO, con un database usa-e-getta: rotte,
giudici, trigger e cassa veri. Di finto ci sono la fattura (un hash), il
cambio, la piazza Nostr e gli avvisi (registrati, per leggerli).

Le domande a cui risponde:
  1. i giudici puri e il link del tasto degli avvisi;
  2. /magazzino: solo lo staff, abilita, elenca, richiude (voci 1 e 2);
  3. «dove si porta la merce» e la tendina di Vendi (chi c'e', chi no);
  4. pubblicare in magazzino: fuori dalla vetrina, il «dove» a chi vende,
     i no del giudice (digitale, asta, varianti, se stesso);
  5. «✅ Ricevuta»: la foto obbligatoria, i pezzi contati, la vetrina,
     la foto privata, il secondo tocco;
  6. la card dice «Parte da», senza numeri d'account;
  7. i pezzi non si cambiano da chi vende (Rifornisci, Modifica);
  8. l'ordine pagato: il trigger, «Hai venduto» senza «spedisci», l'avviso
     al magazzino (voce 7), la scheda «Da spedire» con l'indirizzo e
     senza prezzo, lo spedito segnato dal magazzino, un estraneo no;
  9. il carrello misto si ferma;
 10. «🔙 Riprendi la merce»: con un ordine in corso no; in attesa
     annulla; in casa avvisa il magazzino (voce 8), «✅ Restituiti»;
 11. Modifica «Da me» → magazzino; la revisione che aspetta la merce;
 12. la leva spenta;
 13. le cure della revisione della promozione: l'annuncio tolto con la
     merce al magazzino, il rimborso prima e dopo la spedizione, il
     magazzino che non segna «a mano», il cassetto di chi e' richiuso.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. Nessuna rete, nessuna chiave.

USO:  python collaudo_magazzino.py
"""

import asyncio
import json
import os
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
DETTI = []      # (chi, testo, bottone) di ogni notifica
BOT = []        # (metodo, dati) delle risposte del bot
FOTO = "data:image/jpeg;base64,"

VENDE, COMPRA, MAGAZZ, ALTRO, ADMIN = 222, 111, 333, 444, 999


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def jpeg_vero(seme=0):
    """Una foto che non e' una tinta unita (il server scarta le vuote)."""
    import base64
    import io
    from PIL import Image
    img = Image.new("RGB", (240, 180))
    px = img.load()
    for y in range(180):
        for x in range(240):
            px[x, y] = ((x * 7 + seme) % 256, (y * 5) % 256,
                        (x + y + seme) % 256)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(
        out.getvalue()).decode()


def avvio():
    global SRV, FOTO
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    tmp = tempfile.mkdtemp(prefix="barattolo-magazzino-")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [ADMIN]
    cfg.MODALITA_COLLAUDO = True
    cfg.INPOST_PUNTI_ATTIVO = False
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = os.path.join(tmp, "usa-e-getta.db")
    # la leva NON si scrive qui apposta: deve nascere ACCESA dal codice
    sys.modules["config"] = cfg
    if "anthropic" not in sys.modules:
        finto = types.ModuleType("anthropic")
        finto.Anthropic = lambda **k: types.SimpleNamespace(messages=None)
        sys.modules["anthropic"] = finto
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server
    server.init_db()
    # foto e foto della merce in cartelle usa-e-getta, mai dentro il repo
    server.FOTO_DIR = os.path.join(tmp, "foto")
    os.makedirs(server.FOTO_DIR, exist_ok=True)
    server.CUSTODE_FOTO_DIR = os.path.join(tmp, "magazzino")
    os.makedirs(server.CUSTODE_FOTO_DIR, exist_ok=True)
    FOTO = jpeg_vero(7)

    async def zitto(*a, **k):
        return None

    async def detta(chi, testo, bottone=None):
        DETTI.append((chi, testo, bottone))

    async def cambio_finto():
        return 100_000.0

    async def ai_finta(*a, **k):
        return None

    async def lotto_finto(voci):
        return {}

    async def fattura_finta(sats, memo, expiry=None, cassaforte=""):
        return {"payment_hash": f"hash{time.time_ns()}",
                "payment_request": f"lnbc{sats}collaudo"}

    async def bot_finto(metodo, dati=None, *a, **k):
        BOT.append((metodo, dati or {}))
        return {"ok": True}

    server.cambio_btc_eur = cambio_finto
    server.crea_invoice_escrow = fattura_finta
    server.notifica = detta
    server.bot_api = bot_finto
    server.moderazione_ai = ai_finta
    server.moderazione_ai_lotto = lotto_finto
    for nome in ("notifica_admin", "annuncio_su_nostr", "premia_distintivi",
                 "premia_xp", "avvisa_contatto_mancante",
                 "polso_ordini_admin", "promo_venduto", "promo_rimuovi",
                 "ritira_da_nostr", "avvisa_revisione"):
        setattr(server, nome, zitto)
    server.accoda_promo = lambda *a, **k: None
    server.accoda_match = lambda *a, **k: None
    con = server.db()
    for chi, nome in ((COMPRA, "Marco"), (VENDE, "Lola"),
                      (MAGAZZ, "Bottega Rossi"), (ALTRO, "Piero"),
                      (ADMIN, "Staff")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username,"
                    "negozio,registrato,ln_address) VALUES(?,?,?,?,1,?)",
                    (chi, nome, f"u{chi}", f"neg{chi}00",
                     f"u{chi}@wallet.tld"))
    con.commit()
    con.close()


def come(tg_id):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "first_name": f"U{tg_id}",
        "username": f"u{tg_id}", "admin": tg_id == ADMIN}
    SRV.utente_se_autenticato = lambda *a, **k: SRV.verifica_utente()


def chiama(rotta, corpo, *argomenti):
    """La rotta VERA: torna (200, risposta) o (codice, detail)."""
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi

    async def giro():
        try:
            r = rotta(*argomenti)
            if asyncio.iscoroutine(r):
                r = await r
            await asyncio.sleep(0.02)
            return 200, r
        except SRV.HTTPException as e:
            return e.status_code, e.detail
    return asyncio.run(giro())


def uno(sql, *args):
    con = SRV.db()
    r = con.execute(sql, args).fetchone()
    con.close()
    return r


def esegui(sql, *args):
    con = SRV.db()
    con.execute(sql, args)
    con.commit()
    con.close()


def riga(aid):
    return dict(uno("SELECT * FROM annunci WHERE id=?", aid))


def detti_a(chi):
    return " || ".join(t for c, t, _b in DETTI if c == chi)


def bot_detto():
    return " || ".join(str(d.get("text", "")) for _m, d in BOT)


_n = [0]


def pubblica(extra, chi=VENDE):
    come(chi)
    _n[0] += 1
    corpo = {"titolo": f"Lampada di ottone {_n[0]}", "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Como (CO)",
             "descrizione": "Come nuova", "consegna": "entrambe",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             "foto": [FOTO], **extra}
    return chiama(SRV.pubblica, corpo, None)


def modifica(aid, extra, chi=VENDE):
    come(chi)
    a = riga(aid)
    corpo = {"titolo": a["titolo"], "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Como (CO)",
             "descrizione": "Come nuova", "consegna": "entrambe",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             **extra}
    return chiama(SRV.modifica_annuncio, corpo, aid, None)


def bot(testo, chi=ADMIN):
    BOT.clear()
    asyncio.run(SRV.comando_magazzino({"id": chi}, testo))
    return bot_detto()


def vetrina_ids(chi=ALTRO):
    come(chi)
    r = asyncio.run(SRV.lista_annunci(limit=100, x_tg_init_data="",
                                      barattolo_sessione=""))
    righe = r.get("annunci") if isinstance(r, dict) else r
    return {x["id"]: x for x in (righe or [])}


def mov_aperto(aid, tipo="deposito"):
    r = uno("SELECT id FROM custode_movimenti WHERE annuncio_id=? AND "
            "tipo=? AND stato='aperto'", aid, tipo)
    return r["id"] if r else 0


def compra_ritiro(aid, chi=COMPRA, quanti=1):
    come(chi)
    codice, r = chiama(SRV.compra, {"annuncio_id": aid, "quantita": quanti,
                                    "consegna": "ritiro"}, None)
    return codice, r


def compra_spedito(aid, chi=COMPRA):
    come(chi)
    return chiama(SRV.compra, {
        "annuncio_id": aid, "quantita": 1, "consegna": "spedizione",
        "spedizione_via": "casa",
        "indirizzo": {"nome": "Mario Rossi", "via": "Via Roma 1",
                      "cap": "27100", "citta": "Pavia"},
        "indirizzo_confermato": True}, None)


def incassa(oid):
    return asyncio.run(SRV._incassa_ordine(oid))


# ── 1 ─────────────────────────────────────────────────────────────────
def scena_giudici():
    print("\n── 1. I GIUDICI PURI E IL LINK DEGLI AVVISI ──")
    g = SRV.annuncio_da_magazzino
    prova("la merce da spedire va in magazzino", "",
          g({"consegna": "spedizione"}))
    prova("...anche quella a mano o tutte e due", ("", ""),
          (g({"consegna": "ritiro"}), g({"consegna": "entrambe"})))
    prova("il digitale no", SRV.MSG_MAGAZZINO_COSA,
          g({"consegna": "digitale"}))
    prova("il servizio no", SRV.MSG_MAGAZZINO_COSA,
          g({"consegna": "servizio"}))
    prova("l'asta no", SRV.MSG_MAGAZZINO_COSA,
          g({"consegna": "spedizione", "asta_base_sats": 5000}))
    prova("il prestito no", SRV.MSG_MAGAZZINO_COSA,
          g({"consegna": "spedizione", "prestito": 1}))
    prova("il tasto degli avvisi apre il magazzino", "magazzino",
          SRV._startapp_da_link(SRV.URL_PUBBLICO + "/?magazzino=1"))
    prova("la leva nasce accesa", True, SRV.MAGAZZINI_ATTIVO)


# ── 2 ─────────────────────────────────────────────────────────────────
def scena_comando():
    print("\n── 2. /magazzino: SOLO LO STAFF ──")
    BOT.clear()
    chiamati = []

    async def sconosciuto(chat):
        chiamati.append(chat)
    vero = SRV._comando_sconosciuto
    SRV._comando_sconosciuto = sconosciuto
    asyncio.run(SRV.comando_magazzino({"id": VENDE}, "/magazzino @u333"))
    SRV._comando_sconosciuto = vero
    prova("chi non e' staff riceve il comando sconosciuto", [VENDE],
          chiamati)
    prova("...e non abilita niente", 0,
          uno("SELECT custode_dal FROM utenti WHERE tg_id=?",
              MAGAZZ)["custode_dal"])
    t = bot("/magazzino")
    prova("l'elenco vuoto lo dice", True, "Nessuno fa da magazzino" in t)
    t = bot("/magazzino @u333")
    prova("voce 1: «✅ @u333 ora può fare da magazzino per altri "
          "venditori.»", True,
          "✅ @u333 ora può fare da magazzino per altri venditori." in t)
    prova("...ed e' abilitato, col nome di chi l'ha fatto", (True, ADMIN),
          (uno("SELECT custode_dal FROM utenti WHERE tg_id=?",
               MAGAZZ)["custode_dal"] > 0,
           uno("SELECT custode_da FROM utenti WHERE tg_id=?",
               MAGAZZ)["custode_da"]))
    t = bot("/magazzino togli @u444")
    prova("voce 2 anche su chi non lo era", True,
          "🚫 @u444 non fa più da magazzino. La merce che ha in casa resta "
          "sua da restituire." in t)
    t = bot("/magazzino")
    prova("l'elenco nomina chi c'e'", (True, False),
          ("@u333" in t, "@u444" in t))
    t = bot("/magazzino @nessuno")
    prova("un account che non c'e' dice il perche'", True, "❌" in t)


# ── 3 ─────────────────────────────────────────────────────────────────
def scena_dove():
    print("\n── 3. DOVE SI PORTA LA MERCE, E LA TENDINA DI VENDI ──")
    come(MAGAZZ)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("il cassetto si apre a chi e' abilitato", (200, True),
          (c, v["abilitato"]))
    come(ALTRO)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("...a un altro dice di no, senza errori", (200, False),
          (c, v["abilitato"]))
    c, r = chiama(SRV.magazzino_impostazioni, {"dove": "x"}, None)
    prova("...e non scrive le impostazioni", 400, c)
    come(VENDE)
    c, r = chiama(SRV.elenco_magazzini, None, None, None)
    prova("senza il «dove» il magazzino non e' nella tendina", [],
          r["magazzini"])
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_impostazioni,
                  {"dove": "Via Dottesio 23, Como — mar-ven 8-12.30",
                   "comune": "Como (CO)"}, None)
    prova("il magazzino scrive dove e il comune", (200, "Como (CO)"),
          (c, r.get("comune")))
    come(VENDE)
    c, r = chiama(SRV.elenco_magazzini, None, None, None)
    prova("adesso chi vende lo vede: codice, nome e comune, MAI il numero "
          "d'account ne' l'indirizzo",
          [{"codice": "neg33300", "nome": "Bottega Rossi",
            "comune": "Como (CO)"}], r["magazzini"])
    come(MAGAZZ)
    c, r = chiama(SRV.elenco_magazzini, None, None, None)
    prova("il magazzino non vede se stesso", [], r["magazzini"])


# ── 4 ─────────────────────────────────────────────────────────────────
def scena_pubblica():
    print("\n── 4. PUBBLICARE IN MAGAZZINO ──")
    c, r = pubblica({"magazzino": "neg33300", "quantita": 4})
    prova("pubblicato", 200, c)
    aid = r["id"]
    a = riga(aid)
    prova("fuori dalla vetrina, in attesa della merce, col suo magazzino",
          ("nascosto", "attesa", MAGAZZ),
          (a["stato"], a["custode_stato"], a["custode_id"]))
    prova("la risposta dice dove portarla (voce 11)",
          ("Bottega Rossi", "Via Dottesio 23, Como — mar-ven 8-12.30"),
          (r["magazzino"]["nome"], r["magazzino"]["dove"]))
    m = uno("SELECT * FROM custode_movimenti WHERE annuncio_id=?", aid)
    prova("il deposito e' aperto coi pezzi detti da chi vende",
          ("deposito", 4, "aperto"),
          (m["tipo"], m["pezzi_attesi"], m["stato"]))
    prova("in vetrina non c'e'", False, aid in vetrina_ids())
    come(VENDE)
    miei = SRV.miei_annunci(0, "", "", "")
    mio = [x for x in miei if x["id"] == aid][0]
    prova("in «I tuoi annunci» chi vende rilegge dove portarla",
          ("attesa", "Via Dottesio 23, Como — mar-ven 8-12.30"),
          (mio["custode_stato"], mio["custode"]["dove"]))
    prova("...e nessun numero d'account esce", False, "custode_id" in mio)
    come(VENDE)
    c, r = chiama(SRV.nascondi_annuncio, {"nascosto": 0}, aid, None)
    prova("chi vende non lo rimette in vetrina da solo",
          (400, SRV.MSG_MAGAZZINO_IN_VIAGGIO["attesa"]), (c, r))
    SRV.DIGITALE_MIN_VENDITE = 0     # il filtro di chi vende digitale
    c, r = pubblica({"magazzino": "neg33300", "consegna": "digitale"})
    SRV.DIGITALE_MIN_VENDITE = 1
    prova("il digitale non va in magazzino", (400, SRV.MSG_MAGAZZINO_COSA),
          (c, r))
    c, r = pubblica({"magazzino": "neg22200"})
    prova("chi vende non e' il magazzino di se stesso",
          (400, SRV.MSG_MAGAZZINO_NO), (c, r))
    c, r = pubblica({"magazzino": "neg44400"})
    prova("un non abilitato non e' un magazzino", (400, SRV.MSG_MAGAZZINO_NO),
          (c, r))
    c, r = pubblica({"magazzino": ""})
    prova("«Da me» pubblica come sempre", ("attivo", ""),
          (riga(r["id"])["stato"], riga(r["id"])["custode_stato"]))
    return aid


# ── 5 ─────────────────────────────────────────────────────────────────
def scena_ricevuta(aid):
    print("\n── 5. «✅ RICEVUTA»: LA FOTO, I PEZZI, LA VETRINA ──")
    mid = mov_aperto(aid)
    come(MAGAZZ)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("la merce e' «In arrivo» nel cassetto",
          [(mid, aid, 4, "@u222")],
          [(x["id"], x["annuncio_id"], x["pezzi_attesi"], x["venditore"])
           for x in v["in_arrivo"]])
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 3}, mid, None)
    prova("senza foto no (voce 6: la foto e' obbligatoria)", 400, c)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 0, "foto": FOTO},
                  mid, None)
    prova("zero pezzi no", 400, c)
    come(ALTRO)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 3, "foto": FOTO},
                  mid, None)
    prova("un altro no", 400, c)
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 3, "foto": FOTO},
                  mid, None)
    prova("ricevuti 3 pezzi (chi vende ne aveva detti 4)", (200, 3),
          (c, r.get("pezzi")))
    a = riga(aid)
    prova("in vetrina, coi pezzi CONTATI dal magazzino",
          ("attivo", "in_casa", 3), (a["stato"], a["custode_stato"],
                                     a["quantita"]))
    prova("...e c'e' davvero", True, aid in vetrina_ids())
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 9, "foto": FOTO},
                  mid, None)
    prova("il secondo tocco non riscrive i pezzi", (400, 3),
          (c, riga(aid)["quantita"]))
    m = uno("SELECT foto, pezzi FROM custode_movimenti WHERE id=?", mid)
    prova("la foto ha la forma della whitelist e sta sul disco",
          (True, True), (bool(SRV.NOME_FOTO_CUSTODE.match(m["foto"])),
                         os.path.exists(os.path.join(
                             SRV.CUSTODE_FOTO_DIR, m["foto"]))))
    prova("...e NON sta nella cartella pubblica delle foto", False,
          bool(SRV.NOME_FOTO.match(m["foto"])))
    for chi, atteso in ((MAGAZZ, 200), (VENDE, 200), (ADMIN, 200),
                        (COMPRA, 400)):
        come(chi)
        c, _r = chiama(SRV.magazzino_foto, None, mid, None, None)
        prova(f"la foto la legge {chi}: {atteso}", atteso, c)


# ── 6 ─────────────────────────────────────────────────────────────────
def scena_card(aid):
    print("\n── 6. LA CARD: «📦 PARTE DA» ──")
    x = vetrina_ids()[aid]
    prova("la card porta nome e comune del magazzino",
          {"codice": "neg33300", "nome": "Bottega Rossi",
           "comune": "Como (CO)"}, x.get("custode"))
    prova("...e niente numero d'account", False, "custode_id" in x)
    come(ALTRO)
    a = SRV.un_annuncio(aid, "", "")
    prova("anche la scheda singola", "Bottega Rossi",
          (a.get("custode") or {}).get("nome"))


# ── 7 ─────────────────────────────────────────────────────────────────
def scena_pezzi(aid):
    print("\n── 7. I PEZZI LI CONTA IL MAGAZZINO ──")
    come(VENDE)
    c, r = chiama(SRV.ricarica_quantita, {"quantita": 10}, aid, None)
    prova("«Rifornisci» no", (400, SRV.MSG_MAGAZZINO_PEZZI), (c, r))
    c, r = modifica(aid, {"quantita": 10, "magazzino": "neg33300"})
    prova("Modifica passa, ma i pezzi restano quelli contati", (200, 3),
          (c, riga(aid)["quantita"]))
    c, r = modifica(aid, {"magazzino": ""})
    prova("da Modifica il magazzino non si cambia (si riprende la merce)",
          (400, SRV.MSG_MAGAZZINO_PEZZI), (c, r))
    c, r = modifica(aid, {"consegna": "digitale"})
    prova("...ne' diventa digitale", 400, c)


# ── 8 ─────────────────────────────────────────────────────────────────
def scena_ordine(aid):
    print("\n── 8. L'ORDINE PAGATO VA AL MAGAZZINO ──")
    DETTI.clear()
    c, r = compra_spedito(aid)
    prova("si compra", 200, c)
    oid = r["ordine_id"]
    prova("il trigger scrive chi spedisce", MAGAZZ,
          uno("SELECT custode_id FROM ordini WHERE id=?",
              oid)["custode_id"])
    incassa(oid)
    prova("pagato: 'locked'", "locked",
          uno("SELECT stato FROM ordini WHERE id=?", oid)["stato"])
    hv = detti_a(VENDE)
    prova("«Hai venduto» dice chi spedisce (voce 14)", True,
          f"📦 Bottega Rossi spedisce per te l'ordine #{oid}." in hv)
    prova("...e non «Spedisci entro»", False, "Spedisci entro" in hv)
    am = detti_a(MAGAZZ)
    prova("al magazzino la voce 7", True,
          f"📦 Da spedire per @u222: ordine #{oid}, " in am
          and " ×1." in am)
    prova("...con la data entro cui spedire", True, "Spedisci entro" in am)
    bott = [b for chi, _t, b in DETTI if chi == MAGAZZ]
    prova("...e il tasto che apre il magazzino",
          ("🏬 Il mio magazzino", SRV.URL_PUBBLICO + "/?magazzino=1"),
          bott[-1] if bott else None)
    come(MAGAZZ)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    sp = [x for x in v["da_spedire"] if x["id"] == oid]
    prova("in «Da spedire», con l'indirizzo per il pacco",
          ("Mario Rossi", "Pavia"),
          (sp[0]["indirizzo"]["nome"], sp[0]["indirizzo"]["citta"])
          if sp else None)
    prova("...e senza prezzo", [], [k for k in (sp[0] if sp else {})
                                    if "sats" in k or "prezzo" in k])
    prova("«In casa» dice i pezzi rimasti", [(aid, 2)],
          [(x["annuncio_id"], x["pezzi"]) for x in v["in_casa"]])
    come(ALTRO)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Poste Italiane",
                                      "tracking": "AB123"}, oid, None)
    prova("un estraneo non segna lo spedito", 400, c)
    come(MAGAZZ)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Poste Italiane",
                                      "tracking": "AB123"}, oid, None)
    prova("il magazzino segna lo spedito", 200, c)
    o = uno("SELECT stato, tracking, venditore_id FROM ordini WHERE id=?",
            oid)
    prova("...l'ordine e' 'shipped' e resta di chi vende",
          ("shipped", "AB123", VENDE), tuple(o))
    return oid


# ── 9 ─────────────────────────────────────────────────────────────────
def scena_carrello(aid):
    print("\n── 9. IL CARRELLO MISTO SI FERMA ──")
    c, r = pubblica({"magazzino": ""})
    da_me = r["id"]
    come(COMPRA)
    c, r = chiama(SRV.compra, {"righe": [
        {"annuncio_id": aid, "quantita": 1},
        {"annuncio_id": da_me, "quantita": 1}], "consegna": "ritiro"}, None)
    prova("un pezzo dal magazzino e uno da chi vende: no",
          (400, SRV.MSG_MAGAZZINO_MISTO), (c, r))


# ── 10 ────────────────────────────────────────────────────────────────
def scena_riprendi(aid, oid):
    print("\n── 10. «🔙 RIPRENDI LA MERCE» ──")
    come(VENDE)
    c, r = chiama(SRV.riprendi_merce, None, aid, None, None)
    prova("con un ordine in corso no", 400, c)
    esegui("UPDATE ordini SET stato='released' WHERE id=?", oid)
    come(ALTRO)
    c, r = chiama(SRV.riprendi_merce, None, aid, None, None)
    prova("un altro no", 400, c)
    DETTI.clear()
    come(VENDE)
    c, r = chiama(SRV.riprendi_merce, None, aid, None, None)
    prova("chiesta indietro", (200, "ritiro"), (c, r.get("esito")))
    a = riga(aid)
    prova("fuori dalla vetrina, in viaggio verso chi vende",
          ("nascosto", "ritiro", 2),
          (a["stato"], a["custode_stato"], a["quantita"]))
    prova("al magazzino la voce 8", True,
          f"🔙 @u222 rivuole 2 pezzi di «{a['titolo']}»." in detti_a(MAGAZZ))
    c, r = chiama(SRV.nascondi_annuncio, {"nascosto": 0}, aid, None)
    prova("chi vende non lo rimette in vetrina finche' non torna",
          (400, SRV.MSG_MAGAZZINO_IN_VIAGGIO["ritiro"]), (c, r))
    mid = mov_aperto(aid, "ritiro")
    come(MAGAZZ)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("«Da restituire» nel cassetto", [(mid, 2)],
          [(x["id"], x["pezzi"]) for x in v["da_restituire"]])
    come(ALTRO)
    c, r = chiama(SRV.magazzino_restituiti, None, mid, None, None)
    prova("un altro non segna «Restituiti»", 400, c)
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_restituiti, None, mid, None, None)
    prova("«✅ Restituiti»", 200, c)
    a = riga(aid)
    prova("l'annuncio torna «Da me», nascosto, coi pezzi tornati",
          ("nascosto", "", 0, 2),
          (a["stato"], a["custode_stato"], a["custode_id"], a["quantita"]))
    come(VENDE)
    c, r = chiama(SRV.nascondi_annuncio, {"nascosto": 0}, aid, None)
    prova("...e chi vende lo rimette in vetrina quando vuole",
          (200, "attivo"), (c, riga(aid)["stato"]))
    # IN ATTESA: si annulla e basta
    c, r = pubblica({"magazzino": "neg33300"})
    a2 = r["id"]
    c, r = chiama(SRV.riprendi_merce, None, a2, None, None)
    prova("la merce mai arrivata: il deposito si annulla",
          (200, "annullato", "attivo", "", "annullato"),
          (c, r.get("esito"), riga(a2)["stato"], riga(a2)["custode_stato"],
           uno("SELECT stato FROM custode_movimenti WHERE annuncio_id=?",
               a2)["stato"]))


# ── 11 ────────────────────────────────────────────────────────────────
def scena_modifica_e_revisione():
    print("\n── 11. MODIFICA «DA ME» → MAGAZZINO, E LA REVISIONE ──")
    c, r = pubblica({"magazzino": ""})
    aid = r["id"]
    c, r = modifica(aid, {"magazzino": "neg33300", "quantita": 2})
    prova("da Modifica va in magazzino", (200, "Bottega Rossi"),
          (c, (r.get("magazzino") or {}).get("nome")))
    a = riga(aid)
    prova("...fuori dalla vetrina, in attesa",
          ("nascosto", "attesa"), (a["stato"], a["custode_stato"]))
    # la revisione che aspetta la merce
    c, r = pubblica({"magazzino": "neg33300"})
    rid = r["id"]
    esegui("UPDATE annunci SET stato='revisione' WHERE id=?", rid)
    DETTI.clear()
    ok, _t = asyncio.run(SRV.decidi_revisione(rid, "pubblica", ADMIN))
    prova("approvato mentre la merce arriva: resta fuori dalla vetrina",
          (True, "nascosto"), (ok, riga(rid)["stato"]))
    prova("...e chi vende sa perche'", True,
          "appena il magazzino conferma di aver ricevuto la merce"
          in detti_a(VENDE))


# ── 12 ────────────────────────────────────────────────────────────────
def scena_leva():
    print("\n── 12. LA LEVA SPENTA ──")
    SRV.MAGAZZINI_ATTIVO = False
    try:
        come(VENDE)
        c, r = chiama(SRV.elenco_magazzini, None, None, None)
        prova("la tendina e' vuota", [], r["magazzini"])
        c, r = pubblica({"magazzino": "neg33300"})
        prova("non si manda merce nuova", (400, SRV.MSG_MAGAZZINO_SPENTO),
              (c, r))
        come(MAGAZZ)
        c, v = chiama(SRV.il_mio_magazzino, None, None, None)
        prova("il cassetto non e' piu' «abilitato»", False, v["abilitato"])
        prova("...ma la merce in arrivo resta da contare (revisione della "
              "promozione)", True, len(v["in_arrivo"]) > 0)
    finally:
        SRV.MAGAZZINI_ATTIVO = True


# ── 13 ────────────────────────────────────────────────────────────────
def in_casa(pezzi=2):
    """Un annuncio nuovo con la merce gia' contata dal magazzino."""
    c, r = pubblica({"magazzino": "neg33300", "quantita": pezzi})
    aid = r["id"]
    come(MAGAZZ)
    chiama(SRV.magazzino_ricevuta, {"pezzi": pezzi, "foto": FOTO},
           mov_aperto(aid), None)
    return aid


def scena_cure_revisione():
    print("\n── 13. LE CURE DELLA REVISIONE DELLA PROMOZIONE ──")
    # a) l'annuncio eliminato con la merce IN ARRIVO: il deposito si chiude
    c, r = pubblica({"magazzino": "neg33300"})
    a1 = r["id"]
    mid = mov_aperto(a1)
    come(VENDE)
    c, r = chiama(SRV.rimuovi_annuncio, None, a1, None, None)
    a = riga(a1)
    prova("eliminato con la merce in arrivo: deposito annullato, "
          "l'annuncio lascia il magazzino",
          (200, "rimosso", "", 0, "annullato"),
          (c, a["stato"], a["custode_stato"], a["custode_id"],
           uno("SELECT stato FROM custode_movimenti WHERE id=?",
               mid)["stato"]))
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 2, "foto": FOTO},
                  mid, None)
    prova("...e «Ricevuta» non lo rimette in casa", (400, "rimosso", ""),
          (c, riga(a1)["stato"], riga(a1)["custode_stato"]))
    # b) eliminato da chi vende con la merce IN CASA: «Da restituire»
    a2 = in_casa(2)
    DETTI.clear()
    come(VENDE)
    c, r = chiama(SRV.rimuovi_annuncio, None, a2, None, None)
    a = riga(a2)
    prova("eliminato con la merce in casa: il magazzino la deve ridare",
          (200, "rimosso", "ritiro", MAGAZZ),
          (c, a["stato"], a["custode_stato"], a["custode_id"]))
    m2 = mov_aperto(a2, "ritiro")
    prova("...col movimento «Da restituire» coi pezzi che ha", 2,
          (uno("SELECT pezzi FROM custode_movimenti WHERE id=?", m2)
           or {"pezzi": 0})["pezzi"])
    prova("...e la voce 8 al magazzino", True,
          f"🔙 @u222 rivuole 2 pezzi di «{a['titolo']}»." in detti_a(MAGAZZ))
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_restituiti, None, m2, None, None)
    prova("...«✅ Restituiti» chiude il giro, l'annuncio resta rimosso",
          (200, "rimosso", "", 0),
          (c, riga(a2)["stato"], riga(a2)["custode_stato"],
           riga(a2)["custode_id"]))
    # c) rimosso dal moderatore con la merce in casa
    a3 = in_casa(1)
    DETTI.clear()
    come(ADMIN)
    c, r = chiama(SRV.rimuovi_annuncio_admin, None, a3, None, None)
    prova("rimosso dal moderatore: anche qui «Da restituire»",
          (200, "ritiro", True),
          (c, riga(a3)["custode_stato"], bool(mov_aperto(a3, "ritiro"))))
    prova("...con la frase del pezzo solo", True,
          "🔙 @u222 rivuole un pezzo di «" in detti_a(MAGAZZ))
    # d) rifiutato in revisione con la merce in casa
    a4 = in_casa(2)
    esegui("UPDATE annunci SET stato='revisione' WHERE id=?", a4)
    ok, _t = asyncio.run(SRV.decidi_revisione(a4, "rifiuta", ADMIN))
    prova("rifiutato dal moderatore: «Da restituire»",
          (True, "rimosso", "ritiro", True),
          (ok, riga(a4)["stato"], riga(a4)["custode_stato"],
           bool(mov_aperto(a4, "ritiro"))))
    # e) il rimborso: prima della spedizione il pezzo torna sullo
    # scaffale, dopo no (il pacco torna a chi vende)
    a5 = in_casa(3)
    c, r = compra_spedito(a5)
    o1 = r["ordine_id"]
    incassa(o1)
    prova("venduto un pezzo: in casa ne restano 2", 2, riga(a5)["quantita"])
    esegui("UPDATE ordini SET stato='dispute', payout_stato='uscito' "
           "WHERE id=?", o1)
    asyncio.run(SRV._rimborsa_compratore(o1))
    prova("rimborsato PRIMA di spedire: il pezzo torna in casa (3)",
          ("refunded", 3),
          (uno("SELECT stato FROM ordini WHERE id=?", o1)["stato"],
           riga(a5)["quantita"]))
    c, r = compra_spedito(a5)
    o2 = r["ordine_id"]
    incassa(o2)
    come(MAGAZZ)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Poste Italiane",
                                      "tracking": "CD456"}, o2, None)
    prova("spedito dal magazzino", (200, 2), (c, riga(a5)["quantita"]))
    esegui("UPDATE ordini SET stato='dispute', payout_stato='uscito' "
           "WHERE id=?", o2)
    asyncio.run(SRV._rimborsa_compratore(o2))
    prova("rimborsato DOPO la spedizione: in casa restano 2 (niente "
          "pezzo fantasma)", ("refunded", 2),
          (uno("SELECT stato FROM ordini WHERE id=?", o2)["stato"],
           riga(a5)["quantita"]))
    # f) il magazzino non segna «a mano» ne' l'accordo per un altro
    # indirizzo: sono parole di chi vende
    c, r = compra_spedito(a5)
    o3 = r["ordine_id"]
    incassa(o3)
    come(MAGAZZ)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Consegna a mano"},
                  o3, None)
    prova("il magazzino non segna «Consegna a mano»", 400, c)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Poste Italiane",
                                      "tracking": "EF7",
                                      "accordo_indirizzo": True}, o3, None)
    prova("...ne' l'accordo per un altro indirizzo", 400, c)
    prova("...e l'ordine resta da spedire", "locked",
          uno("SELECT stato FROM ordini WHERE id=?", o3)["stato"])
    # g) il magazzino richiuso con lavoro in corso: il cassetto resta
    c, r = pubblica({"magazzino": "neg33300", "quantita": 1})
    a7 = r["id"]
    bot("/magazzino togli @u333")
    come(MAGAZZ)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("richiuso con merce e ordini: il cassetto resta, senza "
          "«abilitato»", (200, False, True, True),
          (c, v["abilitato"], o3 in [x["id"] for x in v["da_spedire"]],
           a7 in [x["annuncio_id"] for x in v["in_arrivo"]]))
    c, r = chiama(SRV.magazzino_impostazioni, {"dove": "x"}, None)
    prova("...ma il «dove» non si scrive piu'", 400, c)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 1, "foto": FOTO},
                  mov_aperto(a7), None)
    prova("...la merce spedita prima si conta lo stesso", 200, c)
    c, r = chiama(SRV.segna_spedito, {"corriere": "Poste Italiane",
                                      "tracking": "GH8"}, o3, None)
    prova("...e l'ordine si spedisce: i sats non restano fermi", 200, c)
    come(ALTRO)
    c, v = chiama(SRV.il_mio_magazzino, None, None, None)
    prova("chi non ha mai fatto da magazzino non vede niente",
          (False, []), (v["abilitato"], v["da_spedire"]))
    bot("/magazzino @u333")


def invecchia(oid, giorni=60):
    """L'ordine pagato da `giorni`: il promemoria e' dovuto adesso."""
    t = int(time.time()) - giorni * 86400
    esegui("UPDATE ordini SET creato=?, pagato_il=?, sollecito_venditore_il=0 "
           "WHERE id=?", t, t, oid)


def scena_avvisi():
    print("\n── 14. CHI HA LA MERCE IN MANO RICEVE GLI AVVISI (#54) ──")
    max_ = SRV.PROMEMORIA_CONFERMA_MAX
    # a) il deposito nuovo: uno al magazzino, dalle quattro porte
    DETTI.clear()
    c, r = pubblica({"magazzino": "neg33300", "quantita": 3})
    a1 = r["id"]
    t1 = riga(a1)["titolo"]
    am = [t for chi, t, _b in DETTI if chi == MAGAZZ]
    prova("deposito nuovo: un avviso al magazzino, coi pezzi",
          (1, True), (len(am), f"📥 @u222 ti affida 3 pezzi di «{t1}»."
                      in am[0] if am else None))
    prova("...col tasto che apre il magazzino", "🏬 Il mio magazzino",
          [b for chi, _t, b in DETTI if chi == MAGAZZ][0][0])
    DETTI.clear()
    c, r = pubblica({"quantita": 1})
    a2 = r["id"]
    prova("pubblicato «Da me»: nessun avviso al magazzino", "",
          detti_a(MAGAZZ))
    c, r = modifica(a2, {"magazzino": "neg33300", "quantita": 1})
    prova("...da Modifica: un avviso, col pezzo solo", (200, 1, True),
          (c, len([1 for chi, _t, _b in DETTI if chi == MAGAZZ]),
           "ti affida un pezzo di «" in detti_a(MAGAZZ)))

    async def dubbio(*a, **k):
        return ("dubbio", "da guardare")
    vera = SRV.moderazione_ai
    SRV.moderazione_ai = dubbio
    DETTI.clear()
    c, r = pubblica({"magazzino": "neg33300", "quantita": 2})
    SRV.moderazione_ai = vera
    a3 = r["id"]
    prova("...anche se l'annuncio nasce in revisione", ("revisione", 1),
          (riga(a3)["stato"],
           len([1 for chi, _t, _b in DETTI if chi == MAGAZZ])))
    # b) «✅ Ricevuta»: a chi vende, coi pezzi CONTATI, una volta sola
    DETTI.clear()
    mid = mov_aperto(a1)
    come(MAGAZZ)
    chiama(SRV.magazzino_ricevuta, {"pezzi": 2, "foto": FOTO}, mid, None)
    prova("«✅ Ricevuta» avvisa chi vende, coi pezzi contati", True,
          f"✅ Bottega Rossi ha ricevuto 2 pezzi di «{t1}».\nL'annuncio "
          f"adesso è in vendita." in detti_a(VENDE))
    chiama(SRV.magazzino_ricevuta, {"pezzi": 2, "foto": FOTO}, mid, None)
    prova("...e il secondo tocco non ne manda un altro", 1,
          len([1 for chi, _t, _b in DETTI if chi == VENDE]))
    DETTI.clear()
    chiama(SRV.magazzino_ricevuta, {"pezzi": 1, "foto": FOTO},
           mov_aperto(a3), None)
    prova("...in revisione non promette la vendita", (True, False),
          ("appena un moderatore lo approva" in detti_a(VENDE),
           "adesso è in vendita" in detti_a(VENDE)))
    # c) il promemoria automatico
    c, r = compra_spedito(a1)
    oid = r["ordine_id"]
    incassa(oid)
    c, r = pubblica({"quantita": 1})
    c, r = compra_spedito(r["id"])
    mio = r["ordine_id"]
    incassa(mio)
    ADMINO = []

    async def allo_staff(testo, *a, **k):
        ADMINO.append(testo)
    zitto = SRV.notifica_admin
    SRV.notifica_admin = allo_staff
    invecchia(oid)
    DETTI.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    am, av = detti_a(MAGAZZ), detti_a(VENDE)
    prova("il promemoria a spedire va al magazzino", True,
          f"📦 L'ordine #{oid} di @u222 aspetta te" in am)
    prova("...senza prezzo, sats ne' indirizzo", [],
          [x for x in ("sats", "30.000", "32.000", "Via Roma", "Pavia",
                       "Mario", "Marco") if x in am])
    prova("...a chi vende la copia, non «segna la spedizione»",
          (True, False),
          (f"⏳ Bottega Rossi non ha ancora segnato la spedizione "
           f"dell'ordine #{oid}." in av, "segna la spedizione" in av))
    prova("...e chi compra lo sa, come sempre", True,
          "non è ancora partito" in detti_a(COMPRA))
    DETTI.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    prova("...il giro dopo tace: la cadenza e' quella di sempre", [], DETTI)
    # d) al tetto: i moderatori, e chi vende lo sa
    esegui("UPDATE ordini SET solleciti_venditore=? WHERE id=?", max_, oid)
    invecchia(oid)
    DETTI.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    prova("al tetto: i moderatori leggono che tace il magazzino", True,
          len(ADMINO) == 1 and f"ordine #{oid}" in ADMINO[0]
          and "Il magazzino (Bottega Rossi) ha ignorato" in ADMINO[0])
    prova("...chi vende sa che il caso e' in mano allo staff", True,
          "🧊 Bottega Rossi non ha ancora spedito" in detti_a(VENDE))
    prova("...al magazzino non si scrive piu'", "", detti_a(MAGAZZ))
    invecchia(oid)
    DETTI.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    prova("...poi silenzio per tutti", ([], 1), (DETTI, len(ADMINO)))
    o = uno("SELECT stato, payout_stato FROM ordini WHERE id=?", oid)
    prova("...e i sats non si muovono", "locked", o["stato"])
    # e) senza magazzino e' il mondo di ieri
    invecchia(mio)
    DETTI.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    prova("senza magazzino il promemoria resta di chi vende", (True, ""),
          ("<b>segna la spedizione</b> col tracciamento" in detti_a(VENDE),
           detti_a(MAGAZZ)))
    # f) il promemoria a comando di chi compra
    DETTI.clear()
    come(COMPRA)
    c, r = chiama(SRV.sollecita_venditore, None, oid)
    prova("chi compra bussa: arriva al magazzino, copia a chi vende",
          (200, True, True),
          (c, f"👋 Un promemoria gentile per l'ordine #{oid} di @u222"
           in detti_a(MAGAZZ), "chiede notizie" in detti_a(VENDE)))
    c, r = chiama(SRV.sollecita_venditore, None, oid)
    prova("...e il secondo tocco si ferma alla pausa", 400, c)
    DETTI.clear()
    c, r = chiama(SRV.sollecita_venditore, None, mio)
    prova("...senza magazzino bussa solo a chi vende", (200, True, ""),
          (c, "Un promemoria gentile" in detti_a(VENDE), detti_a(MAGAZZ)))
    # g) «✅ Restituiti»: a chi vende; e un avviso rotto non disfa niente
    a4 = in_casa(2)
    come(VENDE)
    chiama(SRV.riprendi_merce, None, a4, None, None)
    mr = mov_aperto(a4, "ritiro")
    DETTI.clear()
    come(MAGAZZ)
    chiama(SRV.magazzino_restituiti, None, mr, None, None)
    chiama(SRV.magazzino_restituiti, None, mr, None, None)
    av = [t for chi, t, _b in DETTI if chi == VENDE]
    prova("«✅ Restituiti» avvisa chi vende, una volta", (1, True, True),
          (len(av), "ha segnato come restituiti 2 pezzi di «" in av[0],
           "quando vuoi lo rimetti in vetrina" in av[0]) if av else None)
    detta = SRV.notifica

    async def rotta(*a, **k):
        raise RuntimeError("telegram giu'")
    c, r = pubblica({"magazzino": "neg33300", "quantita": 1})
    a5 = r["id"]
    SRV.notifica = rotta
    come(MAGAZZ)
    c, r = chiama(SRV.magazzino_ricevuta, {"pezzi": 1, "foto": FOTO},
                  mov_aperto(a5), None)
    prova("un avviso che non parte non disfa «Ricevuta»",
          (200, "in_casa"), (c, riga(a5)["custode_stato"]))
    ADMINO.clear()
    invecchia(oid)
    esegui("UPDATE ordini SET solleciti_venditore=? WHERE id=?", max_, oid)
    asyncio.run(SRV.sollecita_venditori_fermi())
    prova("...e i moderatori sono avvisati lo stesso", 1, len(ADMINO))
    SRV.notifica = detta
    SRV.notifica_admin = zitto


def main():
    print("=" * 66)
    print("  IL MAGAZZINO PER GLI ALTRI — il giro vero")
    print("=" * 66)
    avvio()
    scena_giudici()
    scena_comando()
    scena_dove()
    aid = scena_pubblica()
    scena_ricevuta(aid)
    scena_card(aid)
    scena_pezzi(aid)
    oid = scena_ordine(aid)
    scena_carrello(aid)
    scena_riprendi(aid, oid)
    scena_modifica_e_revisione()
    scena_leva()
    scena_cure_revisione()
    scena_avvisi()
    print("\n" + "=" * 66)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 66)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
