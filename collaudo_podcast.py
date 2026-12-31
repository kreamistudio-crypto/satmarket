# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI BARATTOLO PODCAST (31 dic 2026, #165).

Il server vero su un database usa-e-getta, con YouTube di cartone: il feed
del canale e le immagini si cambiano a comando, e si guarda quel che vede
chi apre Barattolo (`/api/podcast`, le immagini, la busta della home).

La storia che conta: una puntata si vede SOLO quando il canale la elenca, e
fino a quel momento a YouTube non se ne chiede nemmeno la copertina; una
tolta sparisce con le sue immagini; un feed rotto non svuota niente.

USO:  python collaudo_podcast.py
"""
import asyncio
import io
import sys
import time

import collaudo_lnbits_muto as banco
from collaudo_lnbits_muto import prova

ALAN = "mDTgnyGyTQI"            # la prima puntata, l'unica qui con la sua clip
ORA = int(time.time())
GIORNO = 86400
YT = {"stato": 200, "voci": [], "senza_copertina": set(), "crudo": None}
CHIESTI = []


def video(vid, giorni_fa, titolo="Un video", descrizione=""):
    return {"id": vid, "quando": ORA - int(giorni_fa * GIORNO),
            "titolo": titolo, "descrizione": descrizione}


def feed():
    if YT["crudo"] is not None:
        return YT["crudo"]
    pezzi = "".join(
        f"<entry><yt:videoId>{v['id']}</yt:videoId><title>{v['titolo']}</title>"
        f"<published>{time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(v['quando']))}</published>"
        f"<media:group><media:description>{v['descrizione']}</media:description></media:group></entry>"
        for v in YT["voci"])
    return ('<?xml version="1.0" encoding="UTF-8"?><feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
            'xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">'
            f"{pezzi}</feed>").encode()


def jpeg(seme):
    from PIL import Image
    b = io.BytesIO()
    Image.effect_noise((480, 360), 40 + seme).convert("RGB").save(b, "JPEG")
    return b.getvalue()


class _Risposta:
    def __init__(self, codice, corpo=b""):
        self.status_code, self.content = codice, corpo


class _YouTube:
    class AsyncClient:
        def __init__(self, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, **kw):
            CHIESTI.append(url)
            if "/feeds/" in url:
                return _Risposta(YT["stato"], feed())
            vid, nome = url.rsplit("/", 2)[1:]
            if vid in YT["senza_copertina"] or nome == "maxres2.jpg":
                return _Risposta(404)
            return _Risposta(200, jpeg(len(nome)))


def giro():
    """Un giro dell'orologio: "" se e' andato, o l'errore che lo ferma."""
    CHIESTI.clear()
    try:
        asyncio.run(banco.SRV._podcast_giro())
        return ""
    except Exception as e:
        return type(e).__name__


def main():
    print("=" * 58 + "\n  BARATTOLO PODCAST, dal canale all'app\n" + "=" * 58)
    banco.avvio()
    SRV = banco.SRV
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    SRV.httpx = _YouTube
    con = SRV.db()
    # la tabella com'era prima della campanella, con una puntata dentro
    con.execute("DROP TABLE IF EXISTS podcast_puntate")
    con.execute("CREATE TABLE podcast_puntate(numero INTEGER PRIMARY KEY, video TEXT NOT NULL, titolo TEXT NOT NULL, "
                "ospite TEXT NOT NULL, pubblicato INTEGER NOT NULL, uscita INTEGER NOT NULL, visibile INTEGER DEFAULT 1, "
                "copertina BLOB, anteprima BLOB, foto_v INTEGER DEFAULT 0, foto_quando INTEGER DEFAULT 0)")
    con.execute("INSERT INTO podcast_puntate(numero, video, titolo, ospite, pubblicato, uscita) "
                "VALUES(9, 'x', 'x', 'x', ?, ?)", (ORA, ORA))
    SRV._tabella_podcast(con)
    SRV._tabella_podcast(con)
    prova("una puntata di prima della campanella vale gia' avvisata", 1,
          con.execute("SELECT avvisata FROM podcast_puntate").fetchone()[0])
    con.execute("DELETE FROM podcast_puntate")
    con.commit()
    mandati = []

    async def notifica(tg_id, testo, bottone=None):
        mandati.append((tg_id, testo, bottone))
        if tg_id == 222:
            raise RuntimeError("bot bloccato")
        return "telegram ok"

    async def subito(_s):
        return None
    SRV.notifica = notifica
    SRV.asyncio = type("A", (), {"sleep": staticmethod(subito), "__getattr__": lambda s, n: getattr(asyncio, n)})()

    def campana(tg, attiva=None):
        h = {"X-Tg-Init-Data": f"collaudo:{tg}:Utente{tg}"} if tg else {}
        if attiva is None:
            return c.get("/api/me", headers=h).json().get("podcast_campanella")
        r = c.post("/api/podcast/campanella", headers=h, json={"attiva": attiva})
        return r.json().get("attiva") if r.status_code == 200 else r.status_code

    def puntate():
        return c.get("/api/podcast").json()["puntate"]

    def numeri():
        return [p["n"] for p in puntate()]

    def codice(u):
        return c.get(u).status_code

    print("\n1) prima che ci sia una puntata")
    YT["voci"] = [video("altro_video", 3, "I mercati oggi", "Nel Barattolo Podcast N° 7, con Tizio, si dice")]
    prova("un video qualunque non diventa una puntata, nemmeno se nomina il podcast", ("", []), (giro(), numeri()))
    prova("...e delle sue immagini non si chiede niente", [], [u for u in CHIESTI if "/vi/" in u])

    print("\n2) la prima puntata, e la sua pagina")
    prova("la campanella e' spenta di serie, si accende, e un secondo tocco uguale non la gira",
          (False, True, True, True), (campana(111), campana(111, True), campana(111, True), campana(111)))
    prova("ognuno ha la sua; senza account non si accende", (False, True, 401),
          (campana(222), campana(222, True), campana(0, True)))
    prova("si spegne, e resta spenta", (True, False, False), (campana(333, True), campana(333, False), campana(333)))
    prova("quanti l'hanno accesa non esce coi conti pubblici", False,
          "podcast" in (c.get("/api/listings?limit=5").json().get("interessi") or {}))
    YT["voci"].append(video(ALAN, 2, "Non ho niente | Alan Bimbati", "Barattolo Podcast N° 1, con Alan Bimbati"))
    giro()
    p = (puntate() or [{}])[0]
    prova("la N° 1 c'e', col suo ospite e il titolo senza la coda",
          (1, ALAN, "Alan Bimbati", "Non ho niente"),
          (p.get("n"), p.get("video"), p.get("ospite"), p.get("titolo")))
    foto = c.get(p["foto"])
    prova("la copertina la serve Barattolo, in webp", (200, "image/webp", b"WEBP"),
          (foto.status_code, foto.headers["content-type"], foto.content[8:12]))
    mossa = c.get(p["mossa"])
    from PIL import Image
    prova("l'anteprima si muove, coi tre fotogrammi (uno chiesto nel formato di riserva)",
          (200, 3), (mossa.status_code, getattr(Image.open(io.BytesIO(mossa.content)), "n_frames", 1)))
    prova("la clip fatta a mano si scarica, anche a pezzi",
          (200, 206), (codice(p["clip"]), c.get(p["clip"], headers={"Range": "bytes=0-99"}).status_code))
    prova("una che non c'e' no", [404] * 4, [codice(u) for u in (
        "/assets/podcast/99.mp4", "/podcast/foto/2.webp", "/podcast/foto/0.webp", "/podcast/foto/1.jpg")])
    t = [c.get(u).text for u in ("/podcast", "/podcast/", "/sezione/podcast")]
    prova("/podcast apre la pagina col suo titolo, la stessa di /sezione/podcast",
          (True, True), ("<title>Barattolo Podcast" in t[0], t[0] == t[1] == t[2]))
    b = c.get("/api/listings?limit=5").json()
    prova("la busta della home la porta", [1],
          [x["n"] for x in b.get("podcast", [])] if isinstance(b, dict) else b)
    giro()
    prova("al giro dopo le immagini non si richiedono (basta una volta al giorno)", 1, len(CHIESTI))

    print("\n3) una puntata caricata giorni prima, che esce adesso")
    riga = "Nuova puntata!\nBarattolo Podcast N° 2, con Persona Finta\nhttps://esempio.it"
    n2 = video("puntata_n_2", 2.5, "Un titolo nuovo | Barattolo Podcast", riga)
    YT["senza_copertina"] = {"puntata_n_2"}
    prova("finche' il canale non la elenca non c'e', e a YouTube non se ne chiede niente",
          ([1], []), (numeri(), [u for u in CHIESTI if "puntata_n_2" in u]))
    YT["voci"].insert(0, n2)
    giro()
    prova("elencata ma senza copertina: aspetta, niente caselle vuote", ([1], 404),
          (numeri(), codice("/podcast/foto/2.webp")))
    prova("...e finche' non si vede la campanella tace", [], [m[0] for m in mandati if "N° 2" in m[1]])
    mandati.clear()
    YT["senza_copertina"] = set()
    giro()
    p = puntate()[0]
    prova("arriva la copertina: e' la prima della fila, col nome dalla riga",
          (2, "Persona Finta", "Un titolo nuovo", False), (p["n"], p["ospite"], p["titolo"], "clip" in p))
    prova("la data e' quella dell'USCITA, non del caricamento", True, p["uscita"] >= ORA)

    prova("la campanella suona a chi l'ha accesa, e uno che non riceve non ferma gli altri", [111, 222],
          [m[0] for m in mandati])
    prova("...col numero, l'ospite, il titolo e il tasto che apre il Podcast", (True, "/sezione/podcast"),
          ("N° 2, con Persona Finta\n<b>Un titolo nuovo</b>" in mandati[0][1], mandati[0][2][1].replace(SRV.URL_PUBBLICO, "")) if mandati else None)
    mandati.clear()
    giro()
    prova("al giro dopo nessun secondo avviso", [], mandati)

    print("\n4) lo spezzone con la stessa descrizione, e il titolo corretto")
    YT["voci"].insert(0, video("lo_spezzone", 0, "Il momento piu' bello", riga))
    n2["titolo"] = "Un titolo corretto"
    giro()
    prova("il numero resta alla puntata vera, e il titolo si aggiorna",
          [(2, "puntata_n_2", "Un titolo corretto"), (1, ALAN, "Non ho niente")],
          [(p["n"], p["video"], p["titolo"]) for p in puntate()])
    YT["voci"].pop(0)

    print("\n5) quando YouTube non risponde come si deve")
    prima = puntate()
    esiti = []
    for stato, crudo in ((500, None), (200, b""), (200, b"<html>"), (200, b"<!DOCTYPE feed><feed/>"),
                         (200, b'<feed xmlns="http://www.w3.org/2005/Atom"/>')):
        YT.update(stato=stato, crudo=crudo)
        esiti.append((giro(), puntate() == prima))
    YT.update(stato=200, crudo=None)
    prova("errore, vuoto o storto: il giro si ferma e resta tutto com'era", [("ValueError", True)] * 5, esiti)

    print("\n6) tolta dal canale, vecchia, spenta")
    YT["voci"].remove(n2)
    giro()
    prova("tolta dal canale: sparisce, e con lei le immagini", ([1], 404, 404),
          (numeri(), codice("/podcast/foto/2.webp"), codice("/podcast/foto/2-mossa.webp")))
    YT["voci"].insert(0, n2)
    giro()
    prova("rimessa: torna", [2, 1], numeri())
    YT_ALAN = YT["voci"][-1]
    YT["voci"] = [video(f"recente__{i:02d}", i / 10) for i in range(15)]
    giro()
    prova("uscite dagli ultimi 15 video perche' vecchie: restano", [2, 1], numeri())
    YT["voci"][0] = video("lo_spezzone", 0, "Il momento piu' bello", riga)
    giro()
    prova("...e uno spezzone col loro numero non ne prende il posto", "puntata_n_2", puntate()[0]["video"])
    n2b = dict(n2, id="ricaricata2", quando=ORA)
    YT["voci"] = [n2b, YT_ALAN]
    giro()
    giro()
    prova("tolta, rimessa o ricaricata con lo stesso numero: la campanella non risuona", ("ricaricata2", []),
          (puntate()[0]["video"], mandati))
    YT["voci"].insert(0, video("puntata_n_4", 3, "Vecchia", "Barattolo Podcast N° 4, con Tizia"))
    con.execute("UPDATE impostazioni SET valore=json_set(valore, '$.minimo', ?) WHERE chiave='podcast_letto'", (ORA,))
    con.commit()
    giro()
    prova("una uscita da piu' di due giorni compare senza suonare, e nemmeno dopo", (4, [], 0),
          (numeri()[0], mandati, con.execute("SELECT COUNT(*) FROM podcast_puntate WHERE avvisata=0").fetchone()[0]))
    SRV.PODCAST_ATTIVO = False
    prova("leva spenta: la campanella non si accende", 409, campana(333, True))
    prova("leva spenta: niente puntate, niente immagini, niente in home", ([], 404, []),
          (numeri(), codice("/podcast/foto/1.webp"), c.get("/api/listings?limit=5").json().get("podcast")))
    con.close()
    print(f"\n  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
