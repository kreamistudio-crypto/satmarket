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
import tempfile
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
    posa = c.get(p["posa"])
    prova("...con la sua posa, che si vede finche' non parte", (200, "image/webp"), (posa.status_code, posa.headers["content-type"]))
    prova("una che non c'e' no", [404] * 6, [codice(u) for u in (
        "/assets/podcast/99.mp4", "/podcast/foto/2.webp", "/podcast/foto/0.webp", "/podcast/foto/1.jpg",
        "/assets/podcast/99.webp", "/podcast/foto/1-clip.mp4")])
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

    print("\n3b) lo spezzone della card in home, caricato da un moderatore")
    import base64
    filmato = b"\0\0\0\x18ftypisommoovavc1" + bytes(range(256)) * 4
    corpo = {"clip": "data:video/mp4;base64," + base64.b64encode(filmato).decode(),
             "posa": "data:image/jpeg;base64," + base64.b64encode(jpeg(3)).decode()}

    def carica(tg, n=2, **altro):
        h = {"X-Tg-Init-Data": f"collaudo:{tg}:Utente{tg}"} if tg else {}
        return c.post(f"/api/admin/podcast/{n}/clip", headers=h, json=dict(corpo, **altro)).status_code
    prova("la carica solo un moderatore, solo se e' un mp4, al massimo per la prossima", [401, 403, 400, 404, 404, 404],
          [carica(0), carica(111), carica(999, clip="data:video/mp4;base64,AAAA"), carica(999, 4), carica(999, 0),
           codice("/podcast/foto/2-clip.mp4")])
    prova("quella della prossima si carica, e non la vede nessuno finche' non esce", (200, [2, 1], 404, 404, False),
          (carica(999, 3), numeri(), codice("/podcast/foto/3-clip.mp4"), codice("/podcast/foto/3-posa.webp"),
           "3-clip" in c.get("/api/podcast").text + c.get("/api/listings?limit=5").text))
    prova("caricata: la puntata ce l'ha, con la posa", (200, True, True),
          (carica(999), "clip" in puntate()[0], "posa" in puntate()[0]))
    p = puntate()[0]
    intera, pezzo, fine, oltre = (c.get(p["clip"], headers=h) for h in (
        {}, {"Range": "bytes=2-5"}, {"Range": "bytes=-4"}, {"Range": "bytes=999999-"}))
    prova("si scarica intera e a pezzi, come la vuole un iPhone",
          (200, "video/mp4", filmato, 206, filmato[2:6], f"bytes 2-5/{len(filmato)}", filmato[-4:], 416),
          (intera.status_code, intera.headers["content-type"], intera.content, pezzo.status_code, pezzo.content,
           pezzo.headers["content-range"], fine.content, oltre.status_code))
    posa = c.get(p["posa"]).content
    prova("la posa e' una webp fatta da noi, intera (480x360, non tagliata a fascia)", (b"WEBP", (480, 360)),
          (posa[8:12], Image.open(io.BytesIO(posa)).size))
    prova("una nuova prende il posto della vecchia con un altro indirizzo; una posa storta non la ferma",
          (200, True, False), (carica(999, posa="ciao"), puntate()[0]["clip"] != p["clip"], "posa" in puntate()[0]))
    prova("quella caricata vince su quella nel codice", (200, "/podcast/foto/1-clip.mp4"),
          (carica(999, 1), puntate()[1]["clip"].split("?")[0]))
    giro()
    prova("il giro dopo la lascia dov'e'", True, "clip" in puntate()[0])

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
    prova("...e lo spezzone caricato", 404, codice("/podcast/foto/2-clip.mp4"))
    YT["voci"].insert(0, n2)
    giro()
    prova("rimessa: torna", [2, 1], numeri())
    prova("...col suo spezzone", True, "clip" in puntate()[0])
    n3 = video("puntata_n_3", 0, "La terza", "Barattolo Podcast N° 3, con Terza Persona")
    YT["voci"].insert(0, n3)
    giro()
    prova("esce la prossima: lo spezzone caricato prima c'e' gia'", (3, "/podcast/foto/3-clip.mp4", 200),
          (puntate()[0]["n"], puntate()[0].get("clip", "").split("?")[0], codice("/podcast/foto/3-clip.mp4")))
    YT["voci"].remove(n3)
    giro()
    mandati.clear()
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
    print("\n7) il podcast in audio: l'mp3 dal bot, e il feed per le app")
    import xml.etree.ElementTree as ET
    IT, POD = "{http://www.itunes.com/dtds/podcast-1.0.dtd}", "{https://podcastindex.org/namespace/1.0}"
    detto, mp3 = [], b"ID3" + bytes(range(256)) * 40
    scarica = {"che": mp3}

    async def bot_api(metodo, dati):
        detto.append(dati.get("text", ""))
        return {"ok": True}

    async def _scarica(_id):
        if scarica["che"] is None:
            raise OSError("rete")
        return scarica["che"]
    SRV.bot_api, SRV._podcast_scarica = bot_api, _scarica
    # mai nella foto/ vera: gli mp3 di un giro prima falserebbero il conto
    SRV.PODCAST_AUDIO_DIR = tempfile.mkdtemp(prefix="barattolo-podcast-audio-")

    def manda(didascalia, chi=999, tipo="audio", peso=None, chat="private"):
        """Un messaggio al bot, dal campanello vero: torna quel che risponde."""
        detto.clear()
        m = {"message_id": 1, "from": {"id": chi, "first_name": "X"}, "chat": {"id": chi, "type": chat}}
        if tipo:
            m.update({"caption": didascalia, tipo: {"file_id": "f", "file_size": peso or 9, "duration": 179}})
        else:
            m["text"] = didascalia
        r = c.post("/api/telegram/aggiornamenti", json={"message": m},
                   headers={"x-telegram-bot-api-secret-token": "collaudo"})
        return (r.status_code, " ".join(detto))

    def righe():
        return [tuple(r) for r in con.execute("SELECT numero, byte, secondi, testo FROM podcast_audio ORDER BY numero")]

    def leggi():
        r = c.get("/podcast/feed.xml")
        return ET.fromstring(r.content).find("channel") if r.status_code == 200 else r.status_code

    def in_feed():
        ch = leggi()
        return ch if isinstance(ch, int) else [int(i.findtext(IT + "episode")) for i in ch.findall("item")]
    prova("senza audio il feed non c'e'", 404, in_feed())
    prova("un mp3 da chi non e' moderatore non entra, e nemmeno da un gruppo", (["", ""], []),
          ([manda("/podcast 1", chi=111)[1], manda("/podcast 1", chat="group")[1]], righe()))
    prova("un comando senza file, da chi non e' moderatore: come un comando che non esiste", True,
          "podcast" not in manda("/podcast", chi=111, tipo=None)[1].lower())
    prova("un mp3 senza numero, o con un numero storto: lo dice e non salva", ([True] * 3, []),
          (["numero della puntata" in manda(t)[1] for t in ("/podcast", "/podcast 0", "/podcast 1 2")], righe()))
    prova("troppo pesante per il bot", (True, []), ("20 MB" in manda("/podcast 1", peso=21 * 1024 * 1024)[1], righe()))
    scarica["che"] = b"<html>non un mp3"
    prova("un file che non e' un mp3", (True, []), ("non è un mp3" in manda("/podcast 1", tipo="document")[1], righe()))
    scarica["che"] = None
    prova("Telegram che non lo da'", (True, []), ("rimandalo" in manda("/podcast 1")[1], righe()))
    scarica["che"] = mp3
    r = manda("/podcast 1")
    prova("quello buono: 200 subito, e la N° 1 e' nel feed", (200, True, [(1, len(mp3), 179, "")], [1]),
          (r[0], "è nel feed" in r[1], righe(), in_feed()))
    ch = leggi()
    i = ch.find("item")
    enc = i.find("enclosure").attrib
    prova("il feed ha quel che chiedono Spotify e Apple", [], [k for k, v in {
        "titolo": ch.findtext("title") == "Barattolo Podcast", "lingua": ch.findtext("language") == "it",
        "descrizione": len(ch.findtext("description")) > 50, "autore": bool(ch.findtext(IT + "author")),
        "foto": ch.find(IT + "image").get("href", "").endswith("/podcast/copertina.jpg"),
        "foto della puntata (#171)": [getattr(v.find(IT + "image"), "attrib", None) for v in ch.findall("item")]
        == [{"href": SRV.URL_PUBBLICO + "/podcast/copertina.jpg"}],
        "categoria": ch.find(IT + "category").get("text") == "Business", "esplicito": ch.findtext(IT + "explicit") == "false",
        "guid": len(ch.findtext(POD + "guid") or "") == 36, "id puntata": i.findtext("guid") == "barattolo-podcast-1",
        "data": i.findtext("pubDate", "").endswith("GMT"), "durata": i.findtext(IT + "duration") == "179",
        "peso": enc["length"] == str(len(mp3)), "tipo": enc["type"] == "audio/mpeg",
        "https": enc["url"].startswith("https://") and enc["url"].endswith(".mp3")}.items() if not v])
    prova("la puntata e la serie dicono che le voci sono fatte con l'AI", (True, True),
          tuple("voci sono ricostruite con l'intelligenza artificiale" in t.replace("&#x27;", "'")
                for t in (i.findtext("description"), ch.findtext("description"))))
    audio = enc["url"].replace(SRV.URL_PUBBLICO, "")
    a = c.get(audio)
    pezzo_a = c.get(audio, headers={"Range": "bytes=0-99"})
    prova("l'mp3 si scarica intero, a pezzi, e risponde a HEAD", (mp3, "audio/mpeg", 206, 100, 200, str(len(mp3)), 200, 200),
          (a.content, a.headers["content-type"], pezzo_a.status_code, len(pezzo_a.content), c.head(audio).status_code,
           c.head(audio).headers["content-length"], c.head("/podcast/feed.xml").status_code, c.head("/podcast/copertina.jpg").status_code))
    f = c.get("/podcast/feed.xml")
    prova("un feed gia' letto non si riscarica", 304,
          c.get("/podcast/feed.xml", headers={"If-None-Match": f.headers["etag"]}).status_code)
    prova("altri nomi no", [404] * 5, [codice("/podcast/audio/" + u) for u in (
        "2-1.mp3", "1.mp3", "0-1.mp3", "..%2F..%2Fconfig.py", "1-1.jpg")])
    con.execute("DELETE FROM podcast_puntate WHERE numero=7")
    con.commit()
    r = manda("/podcast 7\nCon <b>Tizio</b> & Caio: https://esempio.it/a?b=1&c=2 ")
    prova("l'audio di una puntata NON ancora uscita aspetta: fuori dal feed, e non si scarica", (True, [1], 404),
          ("quando la puntata esce" in r[1], in_feed(), codice("/podcast/audio/7-1.mp3")))
    prova("...e /podcast lo dice", True, "N° 7: audio pronto, aspetta YouTube" in manda("/podcast", tipo=None)[1])
    YT["voci"].insert(0, video("puntata_n_7", 0, "Soldi &amp; altro", "Barattolo Podcast N° 7, con Tizio"))
    giro()
    sette = leggi().find("item")
    prova("esce su YouTube: entra da sola, per prima, col testo della didascalia scappato e il link toccabile",
          ([7, 1], "Soldi & altro", True), (in_feed(), sette.findtext("title"), sette.findtext("description").startswith(
              '<p>Con &lt;b&gt;Tizio&lt;/b&gt; &amp; Caio: <a href="https://esempio.it/a?b=1&amp;c=2">')))
    scarica["che"] = mp3 + b"nuovo"
    manda("/podcast 7")
    nuovo = leggi().find("item")
    url7 = nuovo.find("enclosure").get("url").replace(SRV.URL_PUBBLICO, "")
    prova("rimandato: audio e indirizzo nuovi, stessa puntata, stesso testo; il nome vecchio porta a quello nuovo",
          (True, True, True, True, 2),
          (nuovo.find("enclosure").get("url") != sette.find("enclosure").get("url"),
           nuovo.findtext("guid") == sette.findtext("guid"), nuovo.findtext("description") == sette.findtext("description"),
           c.get(url7).content == c.get("/podcast/audio/7-1.mp3").content == mp3 + b"nuovo",
           len(banco.os.listdir(SRV.PODCAST_AUDIO_DIR))))
    prova("nessuna email finche' non si mette; una storta no; una buona nel feed; spenta non c'e' piu'",
          (None, None, "podcast@esempio.it", None), tuple(
              (manda(t, tipo=None), leggi().findtext(f"{IT}owner/{IT}email"))[1] for t in (
                  "/podcast", "/podcast email ciao<b>@x", "/podcast email podcast@esempio.it", "/podcast email spento")))
    YT["voci"].pop(0)
    giro()
    prova("tolta da YouTube: esce anche dal feed, e l'audio non si scarica piu'", ([1], 404), (in_feed(), codice(url7)))
    prova("«togli»: fuori dal feed e dal disco", (True, 404, [7]), (
        "tolta dal feed" in manda("/podcast 1 togli", tipo=None)[1], in_feed(), [r[0] for r in righe()]))
    manda("/podcast 1")
    SRV.PODCAST_ATTIVO = False
    prova("leva spenta: niente feed e niente audio", (404, 404), (in_feed(), codice(audio)))
    prova("leva spenta: la campanella non si accende", 409, campana(333, True))
    prova("leva spenta: niente puntate, niente immagini, niente in home", ([], 404, []),
          (numeri(), codice("/podcast/foto/1.webp"), c.get("/api/listings?limit=5").json().get("podcast")))
    con.close()
    print(f"\n  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
