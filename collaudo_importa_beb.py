"""LE CAMERE DAL MINI SITO beb.it — il giro vero (cantiere importa-beb,
17 dic 2026, richiesta di Luca «Un tempo per te» via Andrea; piano e
testi approvati da Andrea).

Qui gira il SERVER VERO (`beb_leggi_pagina`, le rotte /api/bnb-beb/leggi
e /api/bnb-beb/camera, `pubblica` per il «gia' nei tuoi annunci", la
filiera delle foto) su un database usa-e-getta. Finte sono solo le due
porte verso fuori: la lettura della pagina (`_beb_scarica`) e quella
delle foto (`scarica_foto_import`). Niente esce dal computer.

La pagina finta ha la FORMA di quella vera di beb.it (letta il 17 dic
2026): un sito Next.js coi dati nel carico `self.__next_f.push([1,"…"])`,
le camere in `"camere":[…]`, i servizi in `features`/`mainFeatures`, il
comune in `indirizzo`.

  1. le parti pure: il nome del sito dal link (e i no, con la frase
     approvata), le foto ammesse, i servizi tradotti nel nostro
     catalogo, la lettura della pagina (testi puliti, tagli, foto
     d'altri scartate, numeri fuori tetto);
  2. «Leggi il sito»: il server bussa solo a https://beb.it/<nome>/it/,
     la lista delle camere, «✓ Già nei tuoi annunci», i no;
  3. «Usa questa»: la camera dalla memoria (nessuna rilettura), le prime
     cinque foto in JPEG, il bagno privato solo della camera che ce l'ha,
     la camera che non c'e', la memoria che scade;
  4. il freno: dieci letture all'ora per persona;
  5. la guardia di rete: fuori da beb.it non si bussa, beb.it che
     risolve in casa nemmeno;
  6. la leva spenta: 404.

USO:  python collaudo_importa_beb.py
"""
import asyncio
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
LETTI = []          # le pagine che il server ha chiesto di leggere
FOTO_LETTE = []     # le foto che il server ha chiesto di scaricare
SITI = {}           # url -> testo della pagina (o un'eccezione)
CDN = "https://dhqbz5vfue3y3.cloudfront.net/fotobbit/71140/6"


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


def jpeg_piccolo() -> bytes:
    """Un JPEG vero e piccolo: con Pillow lo si disegna, senza basta la
    firma (la filiera senza Pillow accetta i JPEG sotto 2,5 MB)."""
    try:
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGB", (40, 30), (200, 120, 40)).save(b, "JPEG")
        return b.getvalue()
    except ImportError:
        return b"\xff\xd8\xff\xe0" + b"\x00" * 200 + b"\xff\xd9"


def avvio():
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-beb-"),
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

    async def scarica_finta(url):
        LETTI.append(url)
        v = SITI.get(url)
        if isinstance(v, Exception):
            raise v
        if v is None:
            raise ValueError("risposta 404")
        return v

    jpeg = jpeg_piccolo()

    def foto_finta(url):
        FOTO_LETTE.append(url)
        return None if "rotta" in url else jpeg

    server.moderazione_ai = zitta
    server.notifica = zitta
    server.notifica_ordine = zitta
    server.polso_ordini_admin = zitta
    server._beb_scarica = scarica_finta
    server.scarica_foto_import = foto_finta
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


def leggi(url):
    corpo({"url": url})
    return esegui(SRV.beb_leggi(None))


def camera(sito, cid):
    corpo({"sito": sito, "id": cid})
    return esegui(SRV.beb_camera(None))


def foto(n, cam, *, altro=""):
    return [{"width": 2000, "height": 1333, "descrizione": "",
             "url": altro or f"{CDN}/{cam}/z_{i}.jpg?rfh=1"} for i in range(n)]


def pagina(camere, *, features=None, citta="Dro", provincia="TN",
           nome="Un tempo per te", carico=True):
    """Una pagina del mini sito con la forma di quella vera."""
    dati = {
        "camere": camere,
        "indirizzo": "Via Torre", "zona": "centro", "cap": "38074",
        "provincia": provincia, "citta": citta,
    }
    struttura = {"localita": "$17", "nome": nome,
                 "websiteSettings": {"sectionList": "2-3"}}
    feats = features if features is not None else [
        {"featureList": [
            {"ico": "", "id": "animaliammessi", "name": "&Egrave; consentito portare animali"},
            {"ico": "", "id": "wifigratis", "name": "Wifi Gratis"},
            {"ico": "", "id": "casaimpiantocondizionamentonorma", "name": "Impianto a norma"}],
         "category": "Informazioni varie", "idCategory": "informazionivarie"},
        {"featureList": [{"ico": "", "id": "angolocottura", "name": "Angolo cottura"}],
         "category": "Pertinenze", "idCategory": "pertinenze"}]
    principali = [{"ico": "", "id": "riscaldamento", "name": "Riscaldamento"},
                  {"ico": "", "id": "design", "name": "Struttura di design"}]
    testo = ("1:" + json.dumps({"features": feats}, ensure_ascii=False) + "\n"
             + "2:" + json.dumps(struttura, ensure_ascii=False) + "\n"
             + "3:" + json.dumps({"data": dati, "mainFeatures": principali},
                                 ensure_ascii=False) + "\n")
    if not carico:
        return "<html><body><h1>Le nostre camere</h1></body></html>"
    # Next.js spezza il carico in piu' push: qui in due, a meta' strada
    a, b = testo[:len(testo) // 2], testo[len(testo) // 2:]
    push = "".join(
        f'<script>self.__next_f.push({json.dumps([1, pezzo])})</script>'
        for pezzo in (a, b))
    return ("<!DOCTYPE html><html><head><title>Un tempo per te</title></head>"
            f"<body><section id=\"roomsSection\">…</section>{push}</body></html>")


def cam(cid, nome, **k):
    c = {"postiDisponibili": 2, "bagnoInCamera": False, "numeroUnits": 1,
         "maximumAdults": 2, "foto": foto(4, cid), "id": cid,
         "nome": nome, "descrizione": f"Descrizione di {nome}",
         "labelColazione": "Colazione inclusa", "bagnoCondiviso": True}
    c.update(k)
    return c


def main():
    print("=" * 58)
    print("  LE CAMERE DAL MINI SITO beb.it — il giro vero")
    print("=" * 58)
    db = avvio()
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    con = sqlite3.connect(db)
    for tg in (111, 222, 333, 444, 555, 666):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username) "
                    "VALUES(?,?,?)", (tg, f"U{tg}", f"u{tg}"))
    con.commit()
    con.close()
    NON_LEGGO = "controlla il link (es. beb.it/il-tuo-nome)"

    # --- 1. le parti pure ---------------------------------------------
    print("\n— 1. le parti pure")
    N = SRV.beb_nome_sito
    for scritto in ("beb.it/untempoperte", "https://beb.it/untempoperte/it/",
                    "https://www.beb.it/UnTempoPerTe/en/#camere",
                    "http://beb.it/untempoperte", " beb.it/untempoperte?x=1 "):
        prova(f"il nome del sito da «{scritto.strip()}»", "untempoperte", N(scritto))
    for nome, scritto in (("un altro sito", "https://evil.example/untempoperte"),
                          ("beb.it come sottodominio d'altri", "https://beb.it.evil.example/x"),
                          ("la sola radice", "https://beb.it/"),
                          ("un nome di una lettera", "beb.it/a"),
                          ("utente e password", "https://io:pw@beb.it/untempoperte"),
                          ("una porta strana", "https://beb.it:8443/untempoperte"),
                          ("uno spazio dentro", "beb.it/un tempo"),
                          ("un file locale", "file:///etc/passwd"),
                          ("vuoto", "")):
        alza(f"no: {nome}, con la frase approvata", lambda s=scritto: N(s),
             dentro=NON_LEGGO)
    prova("la sola pagina letta e' l'italiano del sito",
          "https://beb.it/untempoperte/it/", SRV.beb_url_sito("untempoperte"))
    F = SRV.beb_foto_ammessa
    prova("una foto del loro archivio si prende", True, F(f"{CDN}/1/z.jpg?rfh=1"))
    for nome, u in (("un altro host", "https://altro.cloudfront.net/fotobbit/1.jpg"),
                    ("http in chiaro", f"{CDN.replace('https', 'http')}/1/z.jpg"),
                    ("fuori da /fotobbit/", "https://dhqbz5vfue3y3.cloudfront.net/img/x.png"),
                    ("utente e password", "https://a:b@dhqbz5vfue3y3.cloudfront.net/fotobbit/1.jpg"),
                    ("niente", None)):
        prova(f"no: una foto da {nome}", False, F(u))
    S = SRV.beb_servizi
    prova("i servizi del sito nel nostro catalogo, in ordine di catalogo",
          ["wifi", "cucina", "clima", "riscaldamento", "giardino", "animali"],
          S(["strutturagiardino", "animaliammessi", "casaariacondizionata",
             "angolocottura", "wifigratis", "casaimpiantoriscaldamento"]))
    prova("«impianto a norma» non e' l'aria condizionata", [],
          S(["casaimpiantocondizionamentonorma", "design", "charme"]))
    lunga = "Parola " * 400
    pag = pagina([
        cam(1, "Camera Matrimoniale Con Bagno Condiviso",
            descrizione="Camera Ushtrasana 1\r\n\r\n\r\n\r\nUna camera &egrave; <b>bella</b>."),
        cam(2, "Appartamento Vrikshasana", postiDisponibili=4, numeroUnits=1,
            bagnoInCamera=True, descrizione=lunga,
            foto=foto(6, 2) + foto(1, 2, altro="https://altro.example/fotobbit/x.jpg")),
        cam(3, "Tre camere uguali", numeroUnits=3, postiDisponibili=999),
        cam(4, "", descrizione="senza nome"),
    ])
    d = SRV.beb_leggi_pagina(pag)
    prova("il nome e il comune della struttura", ("Un tempo per te", "Dro (TN)"),
          (d["nome"], d["zona"]))
    prova("i servizi della struttura", ["wifi", "cucina", "riscaldamento", "animali"],
          d["servizi"])
    prova("le camere con un nome (quella senza si salta)", [1, 2, 3],
          [c["id"] for c in d["camere"]])
    c1, c2, c3 = d["camere"]
    prova("descrizione pulita: entita', tag, a capo e righe vuote",
          "Camera Ushtrasana 1\n\nUna camera è bella.", c1["descrizione"])
    prova("una descrizione lunga si taglia a 1500 su una parola, coi puntini",
          (True, True, True), (len(c2["descrizione"]) <= 1501,
                               c2["descrizione"].endswith("Parola…"),
                               len(c2["descrizione"]) > 1400))
    prova("ospiti, camere e bagno privato della camera", (4, 1, True),
          (c2["ospiti"], c2["camere"], c2["bagno"]))
    prova("le foto d'altri si scartano, l'ordine resta", 6, len(c2["foto"]))
    prova("ospiti fuori tetto: niente; tre camere uguali restano tre", (0, 3),
          (c3["ospiti"], c3["camere"]))
    try:
        SRV.beb_leggi_pagina(pagina([], carico=False))
        prova("una pagina senza carico non si legge", True, False)
    except ValueError:
        prova("una pagina senza carico non si legge", True, True)
    prova("un carico senza camere: lista vuota", [],
          SRV.beb_leggi_pagina(pagina([]))["camere"])

    # --- 2. «Leggi il sito» --------------------------------------------
    print("\n— 2. «Leggi il sito»")
    url = "https://beb.it/untempoperte/it/"
    SITI[url] = pag
    chi(222)
    LETTI.clear()
    r = leggi("www.beb.it/untempoperte/en/")
    prova("il server bussa solo all'indirizzo ricomposto", [url], LETTI)
    prova("la lista: sito, nome e camere", ("untempoperte", "Un tempo per te", 3),
          (r["sito"], r["nome"], len(r["camere"])))
    prova("ogni riga: id, nome, ospiti, quante foto, gia'",
          {"id": 2, "nome": "Appartamento Vrikshasana", "ospiti": 4, "foto": 6,
           "gia": False}, r["camere"][1])
    prova("la lista non porta foto ne' descrizioni", False,
          any("descrizione" in c or isinstance(c["foto"], list) for c in r["camere"]))
    # una camera gia' pubblicata con lo stesso titolo (maiuscole a parte)
    casa = {"titolo": "camera matrimoniale  con bagno condiviso",
            "descrizione": "gia' qui", "prezzo_sats": 50000,
            "categoria": SRV.BNB_CATEGORIA, "sottocategoria": "",
            "zona": "Dro (TN)", "consegna": "servizio",
            "servizio_dove": "presenza", "bnb_notti_min": 1,
            "bnb_ospiti_max": 2, "foto": ["foto-di-cartone"]}
    corpo(casa)
    esegui(SRV.pubblica(None))
    r = leggi("beb.it/untempoperte")
    prova("«✓ Già nei tuoi annunci» per il titolo uguale, solo quella",
          [True, False, False], [c["gia"] for c in r["camere"]])
    chi(333)
    r = leggi("beb.it/untempoperte")
    prova("...e solo per chi l'ha pubblicata", [False, False, False],
          [c["gia"] for c in r["camere"]])
    LETTI.clear()
    alza("un link non beb.it: la frase approvata", lambda: leggi("https://evil.example/x"),
         dentro=NON_LEGGO)
    prova("...e il server non bussa a nessuno", [], LETTI)
    SITI["https://beb.it/giu/it/"] = ValueError("risposta 503")
    alza("il sito che non risponde: la frase approvata", lambda: leggi("beb.it/giu"),
         dentro=NON_LEGGO)
    SITI["https://beb.it/vuoto/it/"] = pagina([])
    alza("un sito senza camere: «In questo sito non trovo camere.»",
         lambda: leggi("beb.it/vuoto"), dentro="In questo sito non trovo camere.")
    SITI["https://beb.it/strano/it/"] = pagina([], carico=False)
    alza("una pagina che non e' un mini sito: la frase approvata",
         lambda: leggi("beb.it/strano"), dentro=NON_LEGGO)

    # --- 3. «Usa questa» -------------------------------------------------
    print("\n— 3. «Usa questa»")
    chi(444)
    leggi("beb.it/untempoperte")
    LETTI.clear()
    FOTO_LETTE.clear()
    c = camera("untempoperte", 2)
    prova("la camera arriva dalla memoria: nessuna rilettura", [], LETTI)
    prova("titolo, ospiti, camere e comune", ("Appartamento Vrikshasana", 4, 1, "Dro (TN)"),
          (c["titolo"], c["ospiti"], c["camere"], c["zona"]))
    # (le foto si scaricano insieme: l'ordine dei download non e' un fatto)
    prova("le prime cinque foto, solo dal loro archivio", [f"{CDN}/2/z_{i}.jpg?rfh=1" for i in range(5)],
          sorted(FOTO_LETTE))
    prova("...pronte per il modulo come quelle del telefono", (5, True),
          (len(c["foto"]), all(f.startswith("data:image/jpeg;base64,") for f in c["foto"])))
    prova("il bagno privato entra per la camera che ce l'ha, in ordine di catalogo",
          ["wifi", "cucina", "riscaldamento", "bagno", "animali"], c["servizi"])
    c = camera("untempoperte", 1)
    prova("...e non per quella col bagno condiviso",
          ["wifi", "cucina", "riscaldamento", "animali"], c["servizi"])
    prova("il prezzo non c'e': lo scrive chi affitta", False,
          any(k in c for k in ("prezzo", "prezzo_sats", "prezzo_eur")))
    # una foto che non arriva si salta, le altre restano
    SITI["https://beb.it/rotte/it/"] = pagina([cam(9, "Con foto rotte", foto=[
        {"url": f"{CDN}/9/rotta.jpg"}, {"url": f"{CDN}/9/buona.jpg"}])])
    leggi("beb.it/rotte")
    prova("una foto che non arriva si salta", 1, len(camera("rotte", 9)["foto"]))
    alza("una camera che il sito non ha: 404", lambda: camera("rotte", 12345),
         codici=(404,), dentro="non trovo camere")
    alza("un id storto: la frase delle camere", lambda: camera("rotte", "x"),
         dentro="non trovo camere")
    alza("un nome di sito storto torna alla regola del link",
         lambda: camera("../etc", 9), dentro=NON_LEGGO)
    # un altro sito: si legge quello, non la memoria
    LETTI.clear()
    camera("untempoperte", 3)
    prova("un altro sito rispetto alla memoria: si rilegge", [url], LETTI)
    # la memoria scade
    LETTI.clear()
    v = SRV._BEB_LETTI[444]
    SRV._BEB_LETTI[444] = (time.time() - 1, v[1], v[2])
    camera("untempoperte", 3)
    prova("la memoria di un quarto d'ora scade: si rilegge", [url], LETTI)
    prova("il link non finisce nel database", 0,
          sqlite3.connect(db).execute(
              "SELECT COUNT(*) FROM annunci WHERE descrizione LIKE '%beb.it%'"
              " OR titolo LIKE '%beb.it%'").fetchone()[0])

    # --- 4. il freno -------------------------------------------------------
    print("\n— 4. il freno")
    chi(555)
    for _ in range(10):
        leggi("beb.it/untempoperte")
    alza("l'undicesima lettura dell'ora: 429", lambda: leggi("beb.it/untempoperte"),
         codici=(429,))
    chi(666)
    prova("...per persona: un altro legge", 3, len(leggi("beb.it/untempoperte")["camere"]))

    # --- 5. la guardia di rete --------------------------------------------
    print("\n— 5. la guardia di rete")
    sorgente = open(os.path.join(QUI, "server.py"), encoding="utf-8").read()
    corpo_vero = sorgente[sorgente.index("async def _beb_scarica"):
                          sorgente.index("def _beb_gia_miei")]
    prova("la lettura vera non segue i redirect da sola", True,
          "follow_redirects=False" in corpo_vero)
    prova("...e a ogni salto guarda l'host E url_api_ammesso", True,
          "not in BEB_HOST" in corpo_vero
          and "await asyncio.to_thread(url_api_ammesso, dove)" in corpo_vero)
    prova("...col tetto di peso e di tempo", True,
          "BEB_TETTO" in corpo_vero and "BEB_TEMPO_S" in corpo_vero)
    # la funzione vera, ripresa dal modulo: fuori da beb.it si ferma
    # PRIMA di aprire la rete
    import server as _s
    spec = {}
    exec(compile("import asyncio, httpx\nfrom urllib.parse import urlparse\n"
                 + corpo_vero, "beb_scarica", "exec"),
         {**_s.__dict__, **spec}, spec)
    scarica_vera = spec["_beb_scarica"]
    # il DNS e' finto (la gabbia della CI non lascia risolvere niente):
    # tutto risolve a un indirizzo PUBBLICO, quindi a fermare un host
    # d'altri resta solo la regola «solo beb.it»
    import socket as _socket
    vero_dns = _socket.getaddrinfo
    try:
        _socket.getaddrinfo = lambda *a, **k: [
            (_socket.AF_INET, _socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        for nome, u in (("un altro host", "https://evil.example/x/it/"),
                        ("beb.it come sottodominio d'altri",
                         "https://beb.it.evil.example/x/it/")):
            try:
                esegui(scarica_vera(u))
                prova(f"la lettura vera rifiuta {nome}", True, False)
            except Exception as e:
                prova(f"la lettura vera rifiuta {nome}", "indirizzo non ammesso", str(e))
        _socket.getaddrinfo = lambda *a, **k: [
            (_socket.AF_INET, _socket.SOCK_STREAM, 6, "", ("10.0.0.1", 443))]
        try:
            esegui(scarica_vera("https://beb.it/untempoperte/it/"))
            prova("beb.it che risolve in casa: non si bussa", True, False)
        except ValueError as e:
            prova("beb.it che risolve in casa: non si bussa",
                  "indirizzo non ammesso", str(e))
    finally:
        _socket.getaddrinfo = vero_dns

    # --- 6. la leva spenta -------------------------------------------------
    print("\n— 6. la leva spenta")
    SRV.BNB_IMPORTA_BEB_ATTIVO = False
    chi(111)
    LETTI.clear()
    alza("«Leggi il sito»: 404", lambda: leggi("beb.it/untempoperte"), codici=(404,))
    alza("«Usa questa»: 404", lambda: camera("untempoperte", 1), codici=(404,))
    prova("...e il server non bussa", [], LETTI)
    SRV.BNB_IMPORTA_BEB_ATTIVO = True
    prova("riaccesa, si legge di nuovo", 3, len(leggi("beb.it/untempoperte")["camere"]))

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
