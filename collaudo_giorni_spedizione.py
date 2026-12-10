# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI «⏳ SPEDISCO ENTRO N GIORNI» (10 dic 2026, cantiere
giorni-spedizione).

Il caso: un venditore aveva scritto in descrizione «spedisco fra 10
giorni», chi comprava era d'accordo, e l'ordine gli diceva «Da spedire
entro» cinque giorni dopo il pagamento — letto come una scadenza. Da qui
la tendina nel form Vendi: chi vende dice fra quanti giorni spedisce,
chi compra lo legge prima di pagare, e la data dell'ordine col primo
promemoria si spostano insieme. Questo script cammina il giro col server
vero:

  1. pubblica scrive i giorni ammessi, scarta gli altri, li azzera
     senza spedizione;
  2. la modifica senza la chiave non li tocca, con la chiave li cambia;
  3. l'ordine nato li copia, e la modifica dopo non lo sposta; nel
     carrello vale il pezzo piu' lento;
  4. «Hai venduto», la data nell'ordine e il primo promemoria dicono
     lo stesso giorno, quello promesso;
  5. a leva spenta tutto torna ai giorni di serie.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. LNbits non viene mai chiamato, le notifiche si
registrano invece di partire.

USO:  python collaudo_giorni_spedizione.py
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
DETTO = []          # (destinatario, testo, bottone) di ogni notifica
FOTO = "data:image/jpeg;base64,"   # riempita in avvio() con una foto vera


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  [ok] {nome}")
    else:
        FALLITE += 1
        print(f"  [NO] {nome}\n       atteso: {atteso!r}\n       avuto:  {avuto!r}")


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
    """Il config finto PRIMA di importare server (la liturgia di
    collaudo_spedisci_entro). La leva nuova NON si scrive qui apposta:
    deve nascere ACCESA dal default del codice."""
    global SRV, FOTO
    if "server" in sys.modules:
        raise SystemExit("[!] server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    tmp = tempfile.mkdtemp(prefix="barattolo-giorni-sped-")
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
    cfg.DB = os.path.join(tmp, "usa-e-getta.db")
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
    # le foto in una cartella usa-e-getta, mai dentro foto/
    server.FOTO_DIR = os.path.join(tmp, "foto")
    os.makedirs(server.FOTO_DIR, exist_ok=True)
    FOTO = jpeg_vero(11)

    async def invoice_finta(sats, memo, expiry=None, cassaforte=""):
        return {"payment_hash": f"hash{int(time.time()*1000000)}",
                "payment_request": f"lnbc{sats}collaudo"}

    async def cambio_finto():
        return 100_000.0

    async def notifica_finta(chi, testo, bottone=None, *a, **k):
        DETTO.append((chi, testo, bottone))

    async def zitto(*a, **k):
        return None

    async def lotto_finto(voci):
        return {}

    server.crea_invoice_escrow = invoice_finta
    server.cambio_btc_eur = cambio_finto
    server.notifica = notifica_finta
    server.moderazione_ai = zitto
    server.moderazione_ai_lotto = lotto_finto
    for nome in ("notifica_admin", "annuncio_su_nostr", "premia_distintivi",
                 "premia_xp", "avvisa_contatto_mancante",
                 "polso_ordini_admin", "promo_venduto"):
        setattr(server, nome, zitto)
    server.accoda_promo = lambda *a, **k: None
    server.accoda_match = lambda *a, **k: None
    con = server.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(222,'Vende','neg22222',1,'')")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(111,'Compra','neg11111',1,"
                "'compra@wallet.tld')")
    con.commit()
    con.close()
    return tmp


def come(tg_id):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "first_name": f"U{tg_id}",
        "username": f"u{tg_id}", "admin": False}


def chiama(rotta, corpo, *argomenti):
    """La rotta VERA: torna (200, risposta) o (codice, detail)."""
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi

    async def giro():
        try:
            r = await rotta(*argomenti)
            await asyncio.sleep(0.05)
            return 200, r
        except SRV.HTTPException as e:
            return e.status_code, e.detail
    return asyncio.run(giro())


_n = [0]


def pubblica(extra):
    """Un titolo NUOVO a ogni pubblicazione: lo stesso titolo entro
    FINESTRA_ANTIDOPPIONE secondi torna l'annuncio di prima."""
    come(222)
    _n[0] += 1
    corpo = {"titolo": f"Lampada da tavolo {_n[0]}", "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Pavia (PV)",
             "descrizione": "Funziona benissimo", "consegna": "spedizione",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             "foto": [FOTO], **extra}
    codice, r = chiama(SRV.pubblica, corpo, None)
    if codice != 200:
        raise SystemExit(f"[!] pubblica ha risposto {codice}: {r}")
    # il collaudo compra subito: l'annuncio dev'essere in vetrina
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (r["id"],))
    con.commit()
    con.close()
    return r["id"]


def modifica(aid, extra):
    come(222)
    corpo = {"titolo": colonna(aid, "titolo"), "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Pavia (PV)",
             "descrizione": "Funziona benissimo", "consegna": "spedizione",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             **extra}
    return chiama(SRV.modifica_annuncio, corpo, aid, None)


def colonna(aid, nome):
    con = SRV.db()
    r = con.execute(f"SELECT {nome} FROM annunci WHERE id=?", (aid,)).fetchone()
    con.close()
    return r[0] if r else None


def riga(oid):
    con = SRV.db()
    con.row_factory = sqlite3.Row
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    con.close()
    return dict(o)


def tocca(oid, **campi):
    con = SRV.db()
    con.execute("UPDATE ordini SET "
                + ", ".join(f"{k}=?" for k in campi)
                + " WHERE id=?", tuple(campi.values()) + (oid,))
    con.commit()
    con.close()


INDIRIZZO = {"nome": "Mario Rossi", "via": "Via Roma 1", "cap": "27100",
             "citta": "Pavia", "provincia": "PV"}


def ordine_a_casa(annuncio_id):
    come(111)
    codice, c = chiama(SRV.compra, {
        "annuncio_id": annuncio_id, "consegna": "spedizione",
        "spedizione_via": "casa", "indirizzo": INDIRIZZO}, None)
    if codice != 200:
        raise SystemExit(f"[!] compra ha risposto {codice}: {c}")
    return c["ordine_id"]


def ordine_carrello(aids):
    come(111)
    codice, c = chiama(SRV.compra, {
        "righe": [{"annuncio_id": a, "quantita": 1} for a in aids],
        "consegna": "spedizione", "spedizione_via": "casa",
        "indirizzo": INDIRIZZO}, None)
    if codice != 200:
        raise SystemExit(f"[!] il carrello ha risposto {codice}: {c}")
    return c["ordine_id"]


def paga(oid):
    DETTO.clear()
    asyncio.run(SRV._incassa_ordine(oid))
    return [(t, b) for chi, t, b in DETTO if chi == 222]


def vista(oid, chi):
    come(chi)
    for r in SRV.miei_ordini(0, "", ""):
        if r["id"] == oid:
            return r
    return None


def squilla(oid, pagato_il):
    """Il promemoria al venditore con il pagamento portato indietro:
    vero se a chi vende arriva «aspetta te»."""
    tocca(oid, pagato_il=pagato_il, sollecito_venditore_il=0,
          solleciti_venditore=0)
    DETTO.clear()
    asyncio.run(SRV.sollecita_venditori_fermi())
    return any("aspetta te" in t for chi, t, b in DETTO if chi == 222)


def main():
    G = 86400
    tmp = avvio()
    print(f"\n  cartella usa-e-getta: {tmp}\n")
    serie = SRV.PROMEMORIA_SPEDIZIONE_GIORNI
    prova("la leva nasce accesa dal codice", True,
          SRV.GIORNI_SPEDIZIONE_ANNUNCIO)
    prova("i giorni di serie sono quelli del promemoria (5)", 5, serie)

    # ============================================================
    print("\n[1] PUBBLICA SCRIVE I GIORNI AMMESSI")
    # ============================================================
    a10 = pubblica({"giorni_spedizione": 10})
    prova("10 giorni si scrivono", 10, colonna(a10, "giorni_spedizione"))
    a9 = pubblica({"giorni_spedizione": 9})
    prova("9 non e' fra le scelte: torna di serie, senza errore", 0,
          colonna(a9, "giorni_spedizione"))
    a0 = pubblica({})
    prova("senza la chiave (un client di ieri) resta di serie", 0,
          colonna(a0, "giorni_spedizione"))
    ar = pubblica({"giorni_spedizione": 14, "consegna": "ritiro",
                   "spedizione_sats": 0})
    prova("senza spedizione non c'e' niente da promettere", 0,
          colonna(ar, "giorni_spedizione"))
    prova("la vetrina li fa uscire", True,
          "a.giorni_spedizione AS giorni_spedizione" in
          " ".join(SRV.CAMPI_VETRINA.split()))

    # ============================================================
    print("\n[2] LA MODIFICA")
    # ============================================================
    codice, _ = modifica(a10, {})
    prova("senza la chiave i giorni restano", (200, 10),
          (codice, colonna(a10, "giorni_spedizione")))
    codice, _ = modifica(a0, {"giorni_spedizione": 14})
    prova("con la chiave cambiano", (200, 14),
          (codice, colonna(a0, "giorni_spedizione")))
    codice, _ = modifica(a0, {"consegna": "ritiro", "spedizione_sats": 0})
    prova("passare al ritiro li azzera anche senza la chiave", (200, 0),
          (codice, colonna(a0, "giorni_spedizione")))
    modifica(a0, {"giorni_spedizione": 14})
    prova("...e tornando alla spedizione si riscrivono", 14,
          colonna(a0, "giorni_spedizione"))

    # ============================================================
    print("\n[3] L'ORDINE COPIA I GIORNI")
    # ============================================================
    o1 = ordine_a_casa(a10)
    prova("l'ordine nato porta i 10 giorni dell'annuncio", 10,
          riga(o1)["giorni_spedizione"])
    o2 = ordine_a_casa(a9)
    prova("l'annuncio di serie da' un ordine di serie", 0,
          riga(o2)["giorni_spedizione"])
    modifica(a10, {"giorni_spedizione": 21})
    prova("cambiare l'annuncio dopo NON sposta l'ordine gia' nato", 10,
          riga(o1)["giorni_spedizione"])
    oc = ordine_carrello([a9, a0])
    prova("nel carrello vale il pezzo piu' lento (0 e 14 → 14)", 14,
          riga(oc)["giorni_spedizione"])
    come(111)
    codice, c = chiama(SRV.compra, {"annuncio_id": ar,
                                    "consegna": "ritiro"}, None)
    prova("il ritiro non porta giorni", 0,
          riga(c["ordine_id"])["giorni_spedizione"] if codice == 200
          else codice)

    # ============================================================
    print("\n[4] «HAI VENDUTO», L'ORDINE E IL PROMEMORIA: LO STESSO GIORNO")
    # ============================================================
    detti = paga(o1)
    r1 = riga(o1)
    prova("l'ordine e' pagato", "locked", r1["stato"])
    entro = r1["pagato_il"] + 10 * G
    testo = detti[0][0] if detti else ""
    prova("«Hai venduto» dice il giorno promesso", True,
          f"Spedisci entro {SRV.giorno_entro(entro)}" in testo)
    prova("...e non quello di serie", False,
          f"Spedisci entro {SRV.giorno_entro(r1['pagato_il'] + serie * G)}"
          in testo)
    prova("chi vende e chi compra leggono la stessa data", (entro, entro),
          (vista(o1, 222)["spedire_entro"], vista(o1, 111)["spedire_entro"]))
    adesso = int(time.time())
    prova("passati i giorni di serie (6 su 10) il promemoria tace", False,
          squilla(o1, adesso - 6 * G))
    prova("passati i 10 giorni promessi suona", True,
          squilla(o1, adesso - 10 * G - 60))
    paga(o2)
    prova("l'ordine di serie squilla coi giorni di serie, come ieri", True,
          squilla(o2, adesso - serie * G - 60))

    # ============================================================
    print("\n[5] LA LEVA SPENTA")
    # ============================================================
    SRV.GIORNI_SPEDIZIONE_ANNUNCIO = False
    pag = riga(o1)["pagato_il"]
    prova("la data torna ai giorni di serie", pag + serie * G,
          vista(o1, 222)["spedire_entro"])
    prova("...e il promemoria suona coi giorni di serie", True,
          squilla(o1, adesso - 6 * G))
    come(222)
    codice, me = chiama(SRV.mio_profilo, None, "", "")
    prova("/api/me lo dice al form, coi giorni di serie", (False, serie),
          (me.get("giorni_spedizione_annuncio"),
           me.get("promemoria_spedizione_giorni")) if codice == 200
          else codice)
    SRV.GIORNI_SPEDIZIONE_ANNUNCIO = True
    codice, me = chiama(SRV.mio_profilo, None, "", "")
    prova("...e riaccesa lo dice acceso", True,
          me.get("giorni_spedizione_annuncio") if codice == 200 else codice)
    pag = riga(o1)["pagato_il"]
    prova("riaccesa, i 10 giorni tornano", pag + 10 * G,
          vista(o1, 222)["spedire_entro"])

    print("\n" + "=" * 60)
    print(f"  {PASSATE} verdi, {FALLITE} rosse")
    print("=" * 60)
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
