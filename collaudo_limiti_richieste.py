# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEI LIMITI (24 dic 2026, cantiere limiti-richieste).

Quattro limiti che si possono guardare solo a server acceso, coi casi
normali accanto, che devono continuare a passare:

  · la foto da un link (profilo Nostr, CSV): peso, tempo totale, tipo e
    pixel; se la foto non va resta quella di prima;
  · il corpo di una richiesta: il tetto della sua rotta, il tempo per
    arrivare, e cinque foto grosse che passano anche su una rete lenta;
  · lo ZIP dell'import: uno alla volta per persona, niente file orfani,
    e l'import con ZIP e CSV come sempre;
  · i freni: una linea IPv6 e' un chi solo, e il registro pieno non
    azzera i conteggi degli altri.

NON TOCCA NIENTE DI VERO: config di cartone, cartelle usa-e-getta, il
server delle foto e quello dell'app stanno su 127.0.0.1.

USO:  python collaudo_limiti_richieste.py
"""

import asyncio
import base64
import concurrent.futures
import io
import json
import os
import shutil
import socket
import struct
import sys
import tempfile
import threading
import time
import types
import zipfile
import zlib

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
CHI = [{"id": 222, "nome": "Vende", "first_name": "Vende",
        "username": "vende", "admin": False}]


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}", flush=True)
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}", flush=True)


def leva(nome, valore):
    """Un limite piu' corto, per non aspettare davvero."""
    setattr(SRV, nome, valore)


def jpeg_vero(seme=0, lato=240):
    from PIL import Image
    img = Image.effect_noise((lato, lato * 3 // 4), 60 + seme).convert("RGB")
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def png_dichiarato(w, h):
    """Un PNG vero nell'intestazione, con le misure che si vogliono."""
    def pezzo(tipo, dati):
        return (struct.pack(">I", len(dati)) + tipo + dati
                + struct.pack(">I", zlib.crc32(tipo + dati)))
    return (b"\x89PNG\r\n\x1a\n"
            + pezzo(b"IHDR", struct.pack(">IIBBBBB", w, h, 1, 0, 0, 0, 0))
            + pezzo(b"IDAT", zlib.compress(b"\0" * 1000)) + pezzo(b"IEND", b""))


# --- il sito delle foto, di cartone --------------------------------------
FOTO_BUONA = b""
SITO = ""


def _servi_foto(c):
    try:
        via = c.recv(4096).split(b" ")[1].decode()
        testa = b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Type: "

        def goccia():
            while True:
                c.sendall(b"a")
                time.sleep(0.1)
        if via == "/buona.jpg":
            c.sendall(testa + b"image/jpeg\r\nContent-Length: %d\r\n\r\n"
                      % len(FOTO_BUONA) + FOTO_BUONA)
        elif via == "/salto":
            c.sendall(b"HTTP/1.1 302 Found\r\nLocation: /buona.jpg\r\n"
                      b"Content-Length: 0\r\nConnection: close\r\n\r\n")
        elif via.startswith("/lenta"):
            c.sendall(testa + b"image/jpeg\r\nContent-Length: 5000000\r\n\r\n")
            goccia()
        elif via == "/testa-lenta":
            c.sendall(b"HTTP/1.1 200 OK\r\nX-A: ")
            goccia()
        elif via == "/salto-lento":
            c.sendall(b"HTTP/1.1 302 Found\r\nLocation: /buona.jpg\r\n"
                      b"Content-Length: 5000000\r\n\r\n")
            goccia()
        elif via == "/grossa":
            c.sendall(testa + b"image/jpeg\r\n\r\n")
            for _ in range(40):
                c.sendall(b"\xff" * 1_000_000)
        elif via == "/pagina":
            c.sendall(testa + b"text/html\r\n\r\n" + FOTO_BUONA)
        elif via == "/enorme.png":
            c.sendall(testa + b"image/png\r\n\r\n" + png_dichiarato(12000, 12000))
        elif via == "/non-foto":
            c.sendall(testa + b"image/jpeg\r\n\r\n" + b"ciao" * 100)
    except OSError:
        pass
    finally:
        c.close()


def accendi_sito():
    global SITO
    s = socket.create_server(("127.0.0.1", 0), backlog=64)
    SITO = f"http://127.0.0.1:{s.getsockname()[1]}"

    def ascolta():
        while True:
            threading.Thread(target=_servi_foto, args=(s.accept()[0],),
                             daemon=True).start()
    threading.Thread(target=ascolta, daemon=True).start()


def avvio():
    global SRV, FOTO_BUONA
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    tmp = tempfile.mkdtemp(prefix="barattolo-limiti-")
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
    server.FOTO_DIR = os.path.join(tmp, "foto")
    server.IMPORT_DIR = os.path.join(tmp, "import")
    os.makedirs(server.FOTO_DIR)
    os.makedirs(server.IMPORT_DIR)

    async def zitto(*a, **k):
        return None

    async def lotto(voci):
        return {}

    async def cambio():
        return 100_000.0
    for nome in ("notifica", "notifica_admin", "annuncio_su_nostr",
                 "premia_distintivi", "avvisa_contatto_mancante",
                 "polso_ordini_admin", "promo_venduto", "moderazione_ai"):
        setattr(server, nome, zitto)
    server.accoda_promo = lambda *a, **k: None
    server.accoda_match = lambda *a, **k: None
    server.moderazione_ai_lotto = lotto
    server.cambio_btc_eur = cambio
    server.cambio_per_import = lambda: {"EUR": 60_000.0, "USD": 65_000.0}
    server.verifica_utente = lambda *a, **k: CHI[0]
    # il sito delle foto di cartone sta in casa: qui il giudice degli
    # indirizzi lascia passare solo lui
    server.url_foto_ammesso = lambda u: str(u).startswith(SITO)
    con = server.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato) "
                "VALUES(222,'Vende','neg222',1)")
    con.commit()
    con.close()
    FOTO_BUONA = jpeg_vero()
    leva("FOTO_LINK_TEMPO_S", 1.5)
    return tmp


# --- 1. le foto da un link ------------------------------------------------
def entro(secondi, fai, *a):
    """(finito, risposta, secondi) di una chiamata che potrebbe non finire."""
    esito = {}

    def corre():
        esito["r"] = fai(*a)
    t = time.monotonic()
    filo = threading.Thread(target=corre, daemon=True)
    filo.start()
    filo.join(secondi)
    return "r" in esito, esito.get("r"), time.monotonic() - t


def collaudo_foto():
    print("\n[la foto da un link: peso, tempo, tipo e misure]")
    scarica = SRV.scarica_foto_url
    prova("una foto vera arriva intera", (FOTO_BUONA, "image/jpeg"),
          scarica(SITO + "/buona.jpg"))
    prova("...anche dietro un salto", (FOTO_BUONA, "image/jpeg"),
          scarica(SITO + "/salto"))
    vie = ("/lenta", "/testa-lenta", "/salto-lento")
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        esiti = list(pool.map(lambda v: entro(4, scarica, SITO + v), vie))
    for via, (finito, r, _s) in zip(vie, esiti):
        prova(f"{via}: finisce nel suo tempo, senza foto", (True, None),
              (finito, r))
    for via, cosa in (("/grossa", "senza peso dichiarato, oltre il tetto"),
                      ("/pagina", "una pagina web"),
                      ("/enorme.png", "oltre il tetto dei pixel"),
                      ("/non-foto", "byte che non sono un'immagine")):
        prova(f"{via}: {cosa}, non si tiene", None, scarica(SITO + via))


def _avatar(tg_id):
    con = SRV.db()
    r = con.execute("SELECT avatar, avatar_aggiornato FROM utenti "
                    "WHERE tg_id=?", (tg_id,)).fetchone()
    con.close()
    return r["avatar"] or "", r["avatar_aggiornato"]


def collaudo_profili():
    print("\n[la foto del profilo Nostr]")
    ids = [-9001, -9002]
    con = SRV.db()
    for i in ids:
        con.execute("INSERT INTO utenti(tg_id,nome,negozio,npub_accesso,avatar,"
                    "avatar_aggiornato) VALUES(?,?,?,?,'prima.jpg',0)",
                    (i, "finto", f"neg{-i}", f"npub1finto{-i}"))
    con.commit()
    con.close()
    dove = {"via": "/buona.jpg"}

    async def profilo(npub):
        return {"name": "Ada", "picture": SITO + dove["via"]}
    SRV._profilo_nostr = profilo

    async def prima():
        await SRV.aggiorna_profilo_social(ids[0])
    asyncio.run(prima())
    nome, _ = _avatar(ids[0])
    from PIL import Image
    prova("la foto vera del profilo diventa l'avatar, e si apre", True,
          nome not in ("", "prima.jpg")
          and Image.open(os.path.join(SRV.FOTO_DIR, nome)).size[0] > 0)

    leva("FOTO_LINK_TEMPO_S", 1.0)
    dove["via"] = "/lenta"

    finito, _r, _s = entro(5, lambda: asyncio.run(
        SRV.aggiorna_profilo_social(ids[1])))
    prova("una foto oltre il suo tempo: il rinfresco finisce lo stesso", True,
          finito)
    nome, timbro = _avatar(ids[1])
    prova("...la foto di prima resta", "prima.jpg", nome)
    # il timbro e' «sette giorni fa, piu' l'attesa»
    prova("...e si riprova il giorno dopo", 24,
          round((timbro - time.time()) / 3600 + SRV.GIORNI_AVATAR * 24))
    dove["via"] = "/non-foto"
    entro(5, lambda: asyncio.run(SRV.aggiorna_profilo_social(ids[1])))
    prova("byte che non sono una foto: resta quella di prima", "prima.jpg",
          _avatar(ids[1])[0])
    leva("FOTO_LINK_TEMPO_S", 1.5)


# --- 2. il corpo delle richieste ------------------------------------------
PORTA = 0


def accendi_app():
    global PORTA
    import uvicorn
    s = socket.create_server(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
    # niente avvio dell'app: l'orologio qui non serve
    srv = uvicorn.Server(uvicorn.Config(SRV.app, log_level="error",
                                        lifespan="off"))
    threading.Thread(target=lambda: asyncio.run(srv.serve([s])),
                     daemon=True).start()
    while not srv.started:
        time.sleep(0.05)


def chiedi(via, pezzi, lungo=None, pausa=0.0, attesa=6, extra=""):
    """Una POST a mano, a pezzi: (stato, risposta). 0 = nessuna risposta."""
    c = socket.create_connection(("127.0.0.1", PORTA))
    c.settimeout(attesa)
    lungo = sum(map(len, pezzi)) if lungo is None else lungo
    arrivo = b""
    try:
        try:
            c.sendall((f"POST {via} HTTP/1.1\r\nHost: barattolo.test\r\n"
                       f"Content-Type: application/json\r\n{extra}"
                       f"Content-Length: {lungo}\r\n\r\n").encode())
            for p in pezzi:
                c.sendall(p)
                if pausa:
                    time.sleep(pausa)
        except OSError:
            pass                      # ha gia' risposto e chiuso
        while b"\r\n\r\n" not in arrivo or not arrivo.endswith(b"}"):
            p = c.recv(65536)
            if not p:
                break
            arrivo += p
    except OSError:
        pass
    finally:
        c.close()
    if not arrivo.startswith(b"HTTP/1.1 "):
        return 0, {}
    corpo = arrivo.split(b"\r\n\r\n", 1)[-1]
    try:
        return int(arrivo[9:12]), json.loads(corpo)
    except ValueError:
        return int(arrivo[9:12]), {}


FIRMA = "X-Bitpost-Signature: t=1,v1=00\r\n"


def collaudo_corpi():
    print("\n[il corpo di una richiesta: il tetto e il tempo della sua rotta]")
    accendi_app()
    prova("una richiesta normale passa", 200,
          chiedi("/api/mappa/comuni", [b'{"nomi": []}'])[0])
    mega = b" " * 1_000_000
    prova("due mega su una rotta normale: 413", 413,
          chiedi("/api/mappa/comuni", [mega, mega])[0])
    prova("...e il peso dichiarato basta a dire di no", 413,
          chiedi("/api/bitpost/webhook", [], lungo=2_000_000, extra=FIRMA)[0])
    prova("senza la firma non si legge niente", 401,
          chiedi("/api/bitpost/webhook", [], lungo=1000)[0])
    stato, r = chiedi("/api/foto/anteprima", [], lungo=40_000_000)
    prova("una foto oltre misura dice cosa fare",
          (413, "Foto o file troppo pesanti: riducili e riprova"),
          (stato, r.get("detail")))
    leva("CORPO_NORMALE_TEMPO_S", 1.0)
    prova("un corpo che non arriva entro il suo tempo: 408", 408,
          chiedi("/api/login/telegram", [b"a"] * 25, lungo=1000, pausa=0.1)[0])
    leva("CORPO_PAUSA_MAX_S", 0.5)
    prova("...e uno che si ferma non si aspetta", 408,
          chiedi("/api/foto/anteprima", [b"{"], lungo=1000, attesa=3)[0])

    print("\n[un annuncio con cinque foto grosse, su una rete lenta]")
    leva("CORPO_PAUSA_MAX_S", 30)
    foto = ["data:image/jpeg;base64," + base64.b64encode(jpeg_vero(i, 2400)).decode()
            for i in range(5)]
    corpo = json.dumps({
        "titolo": "Tastiera meccanica", "prezzo_sats": 30000,
        "categoria": "Altro", "zona": "Torino (TO)",
        "descrizione": "Come nuova", "consegna": "spedizione",
        "spedizione_sats": 2000, "quantita": 1, "condizione": "buono",
        "foto": foto}).encode()
    quanto = len(corpo) // 12 + 1
    pezzi = [corpo[i:i + quanto] for i in range(0, len(corpo), quanto)]
    t = time.monotonic()
    stato, r = chiedi("/api/listings", pezzi, pausa=0.2, attesa=40)
    lento = time.monotonic() - t > 2 * SRV.CORPO_NORMALE_TEMPO_S
    con = SRV.db()
    a = con.execute("SELECT foto FROM annunci ORDER BY id DESC LIMIT 1").fetchone()
    con.close()
    prova(f"{len(corpo) // 1_000_000} MB, piu' lenti del tempo normale: "
          "l'annuncio nasce con le sue cinque foto", (200, True, 5),
          (stato, lento, len(json.loads(a["foto"])) if a else 0))
    # la risposta arriva qui un attimo PRIMA che il server chiuda la
    # richiesta (il suo `finally`): si aspetta che l'abbia chiusa
    fine = time.monotonic() + 3
    while SRV._CORPI_FOTO["byte"] and time.monotonic() < fine:
        time.sleep(0.01)
    prova("a richieste finite i conti tornano a zero", (0, {}),
          (SRV._CORPI_FOTO["byte"], SRV._CORPI_DI))
    leva("CORPI_FOTO_INSIEME_BYTE", 1_000_000)
    prova("oltre il tetto delle foto in arrivo insieme: si riprova dopo", 503,
          chiedi("/api/listings", pezzi)[0])

    # (25 dic 2026, giro 14 dell'audit) DUE CORPI A GOCCE NON TENGONO FERMI
    # GLI ALTRI: a tetto pieno escono i piu' lenti, non l'ultimo arrivato
    print("\n[due caricamenti fermi a meta' non bloccano quelli veri]")
    leva("CORPI_FOTO_INSIEME_BYTE", len(corpo) + 1_000_000)
    fermi = []

    def fermo():
        fermi.append(chiedi("/api/listings", [b"x" * (len(corpo) // 2)],
                            lungo=len(corpo), attesa=40)[0])
    gocce = [threading.Thread(target=fermo) for _ in range(2)]
    for g in gocce:
        g.start()
    fine = time.monotonic() + 10
    while (SRV._CORPI_FOTO["byte"] < len(corpo) // 2 * 2
           and time.monotonic() < fine):
        time.sleep(0.05)
    time.sleep(3)
    stato, r = chiedi("/api/listings", pezzi, attesa=40)
    for g in gocce:
        g.join(40)
    prova("il tetto e' pieno di due corpi fermi: quello vero passa, e i due "
          "fermi escono col 503", (200, [503, 503]), (stato, sorted(fermi)))
    fine = time.monotonic() + 3
    while SRV._CORPI_FOTO["byte"] and time.monotonic() < fine:
        time.sleep(0.01)
    prova("...e i conti tornano a zero", (0, {}, {}, {}),
          (SRV._CORPI_FOTO["byte"], SRV._CORPI_DI, SRV._CORPI_BYTE_DI,
           SRV._CORPI_IN_ARRIVO))
    leva("CORPI_FOTO_BYTE_PER_CHI", len(corpo) // 2)
    prova("una sessione sola oltre i suoi byte: 429", 429,
          chiedi("/api/listings", pezzi,
                 extra="Cookie: barattolo_sessione=collaudo\r\n")[0])
    leva("CORPI_FOTO_BYTE_PER_CHI", 128 * 1024 * 1024)
    leva("CORPI_FOTO_INSIEME_BYTE", 256 * 1024 * 1024)
    leva("CORPO_NORMALE_TEMPO_S", 30)


# --- 3. lo ZIP dell'import ------------------------------------------------
def zip_di_foto():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("trapano.jpg", jpeg_vero(3))
    return b.getvalue()


class Arrivo:
    """Una richiesta di cartone che porta i suoi byte, e poi aspetta."""

    def __init__(self, dati, via=None, cade=False):
        self.dati, self.via, self.cade = dati, via, cade
        self.query_params = {}

    async def stream(self):
        yield self.dati[:1000]
        if self.via:
            await self.via.wait()
        if self.cade:
            raise RuntimeError("connessione caduta")
        yield self.dati[1000:]


def collaudo_zip():
    print("\n[lo ZIP dell'import: uno alla volta, e niente avanzi]")
    dati = zip_di_foto()

    def sul_disco():
        return len(os.listdir(SRV.IMPORT_DIR))

    async def insieme():
        via = asyncio.Event()

        async def carica(cade=False):
            try:
                return (await SRV.import_zip(Arrivo(dati, via, cade), "", ""))["zip"]
            except SRV.HTTPException as e:
                return e.status_code
        tutti = [asyncio.create_task(carica(cade=True)) for _ in range(3)]
        await asyncio.sleep(0.3)
        durante = sul_disco()
        via.set()
        return durante, sorted(await asyncio.gather(*tutti), key=str)
    durante, esiti = asyncio.run(insieme())
    prova("tre insieme della stessa persona: uno sul disco, due 409",
          (1, [400, 409, 409]), (durante, esiti))
    prova("...e di quello caduto a meta' non resta il file", 0, sul_disco())

    async def staccato():
        t = asyncio.create_task(SRV.import_zip(Arrivo(dati, asyncio.Event()), "", ""))
        await asyncio.sleep(0.2)
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)
        return sul_disco()
    prova("una richiesta annullata non lascia niente", 0, asyncio.run(staccato()))

    print("\n[l'import con ZIP e CSV, come sempre]")
    zp = asyncio.run(SRV.import_zip(Arrivo(dati), "", ""))["zip"]
    testa = SRV.MODELLO_IMPORT.strip().splitlines()[0]
    fine = ";spedizione;100;piccolo;buono;1\n"
    csv = (testa + "\nDallo ZIP;Buona;1000;sats;Altro;;trapano.jpg" + fine
           + f"Dal link;Buona;1000;sats;Altro;;{SITO}/buona.jpg" + fine
           + f"Link lento;Buona;1000;sats;Altro;;{SITO}/lenta" + fine)

    async def leggi(_req):
        return {"csv": csv, "zip": zp}
    prima, SRV.leggi_json = SRV.leggi_json, leggi

    async def importa():
        r = await SRV.import_prepara(None, "", "")
        lavoro = SRV.IMPORT_LAVORI[r["biglietto"]]
        for una in lavoro["righe"]:
            await SRV._crea_riga_con_guardia(lavoro, una)
        return r["valide"], lavoro
    finito, esito, _s = entro(12, lambda: asyncio.run(importa()))
    SRV.leggi_json = prima
    prova("le tre righe sono valide e l'import finisce", (True, 3),
          (finito, esito[0] if finito else None))
    con = SRV.db()
    r = {x["titolo"]: SRV.ha_foto(x["foto"]) for x in con.execute(
        "SELECT titolo, foto FROM annunci WHERE stato='attivo' AND titolo IN "
        "('Dallo ZIP','Dal link','Link lento')")}
    con.close()
    prova("la foto dello ZIP e quella del link entrano; il link che non "
          "risponde ferma solo la sua riga", {"Dallo ZIP": True, "Dal link": True}, r)


# --- 4. i freni -----------------------------------------------------------
def collaudo_freni():
    print("\n[i freni: chi e' chi, e il registro]")
    def ip(a):
        return SRV._ip_di(types.SimpleNamespace(
            headers={"host": "barattolo.test", "x-forwarded-for": a}, client=None))
    prova("due indirizzi della stessa /64 sono la stessa linea", True,
          ip("2a01:4f8:1:2::1") == ip("2a01:4f8:1:2:ffff::9") != "")
    prova("...due /64 diverse no, e un IPv4 resta lui",
          (True, "8.8.8.8", "8.8.8.8"),
          (ip("2a01:4f8:1:2::1") != ip("2a01:4f8:1:3::1"), ip("8.8.8.8"),
           ip("::ffff:8.8.8.8")))
    passa = SRV._secchio_passa
    SRV._SECCHI.clear()
    adesso = 1_000_000.0
    for _ in range(3):
        passa("lungo:7", 2, 3600, adesso)
    for k in range(20_050):
        passa(f"login:{k}", 30, 60, adesso + 100 + k / 1000)
    prova("a registro pieno ogni freno tiene i suoi conti", False,
          passa("lungo:7", 2, 3600, adesso + 130))
    prova("...il registro resta sotto il suo tetto", True,
          len(SRV._SECCHI) <= 20_000)
    prova("...e chi e' arrivato adesso ha ancora il suo conto", True,
          "login:20049" in SRV._SECCHI)
    prova("a finestra finita si riparte", True,
          passa("lungo:7", 2, 3600, adesso + 3601))
    SRV._SECCHI.clear()


def main():
    accendi_sito()
    tmp = avvio()
    try:
        for f in (collaudo_foto, collaudo_profili, collaudo_corpi,
                  collaudo_zip, collaudo_freni):
            try:
                f()
            except Exception as e:
                prova(f"{f.__name__} arriva in fondo", "sì",
                      f"{type(e).__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'=' * 58}\n  {PASSATE} passate, {FALLITE} fallite\n{'=' * 58}")
    sys.stdout.flush()
    # i fili del sito di cartone possono essere ancora in volo
    os._exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
