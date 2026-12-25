# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL DIZIONARIO INGLESE (17 nov 2026, cantiere inglese-tappa-1).

`prove.py` tiene le sentinelle e fa girare il traduttore in node; qui
risponde il SERVER VERO (fastapi c'e' solo nei collaudi): la rotta
`/lingua/{codice}.js` serve il dizionario con la cache di un giorno e le
cinture, rifiuta un nome fuori lista, e a leva LINGUA_INGLESE spenta
risponde 404 anche per l'inglese; la pagina porta il caricatore con la
versione del file servito, e per chi legge in italiano non cambia niente.
(16 dic 2026, inglese-in-pari) `/api/me` dice «inglese» solo ai
moderatori finche' LINGUA_INGLESE_SOLO_ADMIN e' accesa, a tutti dopo.
(16 dic 2026, cantiere spagnolo) lo stesso per lo spagnolo: `/lingua/es.js`,
«spagnolo» in /api/me, il bot in spagnolo, le sue due leve.
(22 dic 2026, cantiere tedesco-francese) e per tedesco e francese:
`/lingua/de.js`, `/lingua/fr.js`, aperti a tutti dalla nascita.

NON TOCCA NIENTE DI VERO: il `config` finto lo installa `avvio()` del
banco, PRIMA dell'import di server. Nessuna rete.

USO:  python collaudo_lingua.py
"""

import hashlib
import re
import sys

import collaudo_lnbits_muto as banco

prova = banco.prova


def main():
    print("=" * 58)
    print("  IL DIZIONARIO INGLESE, SERVITO")
    print("=" * 58)
    banco.avvio()
    from fastapi.testclient import TestClient

    c = TestClient(banco.SRV.app)

    # la leva nasce ACCESA dal 16 dic 2026 (era spenta dal 17 nov sera):
    # qui si riaccende comunque, per non dipendere dal config finto; la
    # sezione «la leva spenta» la rispegne
    banco.SRV.LINGUA_INGLESE = True
    prova("di serie (25 dic, #100) le due leve «solo moderatori» sono spente",
          (False, False), (banco.SRV.LINGUA_INGLESE_SOLO_ADMIN,
                           banco.SRV.LINGUA_SPAGNOLO_SOLO_ADMIN))
    # il resto del collaudo le prova accese, com'erano
    banco.SRV.LINGUA_INGLESE_SOLO_ADMIN = True
    banco.SRV.LINGUA_SPAGNOLO_SOLO_ADMIN = True
    print("\n[la rotta del dizionario]")
    r = c.get("/lingua/en.js")
    prova("il dizionario inglese risponde 200", 200, r.status_code)
    prova("...come JavaScript", True,
          r.headers.get("content-type", "").startswith("application/javascript"))
    prova("...con la cache di un giorno", "public, max-age=86400",
          r.headers.get("cache-control"))
    prova("...e le cinture", "nosniff", r.headers.get("x-content-type-options"))
    prova("...ed e' il file del repo, byte per byte",
          hashlib.sha256(open("lingua/en.js", "rb").read()).hexdigest(),
          hashlib.sha256(r.content).hexdigest())
    prova("...che si registra da solo nella pagina", True,
          "(globalThis.BARATTOLO_LINGUE = globalThis.BARATTOLO_LINGUE || {}).en = {" in r.text
          and "registraTraduzioni('en')" in r.text)
    prova("una lingua che non c'e' e' un 404", 404, c.get("/lingua/it.js").status_code)
    prova("...e un nome storto pure", [404, 404, 404],
          [c.get("/lingua/..%2Fconfig.js").status_code,
           c.get("/lingua/en.js.bak").status_code,
           c.get("/lingua/en").status_code])

    print("\n[la pagina]")
    g = c.get("/")
    m = re.search(r"const LINGUA_VER = '([0-9a-f]+)';", g.text)
    prova("la pagina porta la versione del dizionario", True, bool(m))
    prova("...uguale all'inizio dello sha256 del file servito",
          hashlib.sha256(r.content).hexdigest()[:10], m and m.group(1))
    prova("...e lo chiede solo a chi legge in un'altra lingua ed e' ammesso", True,
          "if (linguaApp() !== 'it' && linguaConcessa(linguaApp())) caricaLingua(linguaApp());" in g.text
          and "({es: LINGUA_VER_ES, de: LINGUA_VER_DE, fr: LINGUA_VER_FR}[l] || LINGUA_VER)" in g.text)
    prova("la pagina resta <html lang=\"it\">: l'inglese lo mette il "
          "traduttore quando il dizionario arriva", True,
          '<html lang="it">' in g.text)

    print("\n[chi lo vede: solo i moderatori, poi tutti]")

    def inglese(tg, nome):
        return c.get("/api/me", headers={"X-Tg-Init-Data": f"collaudo:{tg}:{nome}"}).json().get("inglese")

    prova("a leva accesa l'inglese e' dei soli moderatori: si' all'admin, no a "
          "chi compra", (True, True, False),
          (banco.SRV.LINGUA_INGLESE_SOLO_ADMIN, inglese(999, "Admin"),
           inglese(111, "Compratore")))
    banco.SRV.LINGUA_INGLESE_SOLO_ADMIN = False
    try:
        prova("a LINGUA_INGLESE_SOLO_ADMIN spenta lo ha anche chi compra",
              (True, True), (inglese(111, "Compratore"), inglese(999, "Admin")))
    finally:
        banco.SRV.LINGUA_INGLESE_SOLO_ADMIN = True
    banco.SRV.LINGUA_INGLESE = False
    try:
        prova("a LINGUA_INGLESE spenta non lo ha nessuno, moderatori compresi",
              (False, False), (inglese(999, "Admin"), inglese(111, "Compratore")))
    finally:
        banco.SRV.LINGUA_INGLESE = True

    print("\n[il bot nella sua lingua (16 dic 2026, inglese-bot)]")
    import asyncio
    import contextlib
    import io
    import json as _json
    srv = banco.SRV

    def lingua_salvata(tg, nome, l):
        return c.post("/api/me/lingua", json={"lingua": l},
                      headers={"X-Tg-Init-Data": f"collaudo:{tg}:{nome}"})

    def me(tg, nome):
        return c.get("/api/me", headers={"X-Tg-Init-Data": f"collaudo:{tg}:{nome}"}).json()

    def bot(dati, metodo="sendMessage"):
        """Quel che bot_api manderebbe a Telegram (in collaudo lo stampa)."""
        fuori = io.StringIO()
        with contextlib.redirect_stdout(fuori):
            asyncio.run(srv.bot_api(metodo, dati))
        riga = [r for r in fuori.getvalue().splitlines() if "[telegram simulato]" in r][-1]
        return _json.loads(riga.split(f"{metodo} ", 1)[1])

    tasti = {"inline_keyboard": [[{"text": "💬 Apri la conversazione", "url": "https://t.me/x"}]]}
    prova("la pagina salva la lingua: 'en' e 'it' passano, un nome fuori "
          "lista e' un 400", (200, 200, 400),
          (lingua_salvata(999, "Admin", "en").status_code,
           lingua_salvata(111, "Compratore", "it").status_code,
           lingua_salvata(999, "Admin", "../config").status_code))
    prova("...e /api/me la dice", ("en", "it"),
          (me(999, "Admin").get("lingua"), me(111, "Compratore").get("lingua")))
    a = bot({"chat_id": 999, "text": "🫙 <b>Ciao, benvenuto nel Barattolo!</b>\n\nOrdine non trovato",
             "parse_mode": "HTML", "reply_markup": tasti})
    prova("il bot scrive all'admin (lingua 'en', inglese concesso) in "
          "inglese: testo, tag e tasti; l'indirizzo del tasto non cambia",
          ("🫙 <b>Hi, welcome to Barattolo!</b>\n\nOrder not found", "💬 Open the conversation", "https://t.me/x"),
          (a["text"], a["reply_markup"]["inline_keyboard"][0][0]["text"],
           a["reply_markup"]["inline_keyboard"][0][0]["url"]))
    lingua_salvata(111, "Compratore", "en")
    prova("chi compra ha scelto 'en' ma l'inglese e' solo dei moderatori: "
          "il bot gli scrive in italiano", "Ordine non trovato",
          bot({"chat_id": 111, "text": "Ordine non trovato"})["text"])
    srv.LINGUA_INGLESE_SOLO_ADMIN = False
    try:
        prova("...aperto a tutti, in inglese anche a lui", "Order not found",
              bot({"chat_id": 111, "text": "Ordine non trovato"})["text"])
        prova("i gruppi e i canali restano in italiano", "Ordine non trovato",
              bot({"chat_id": -1001234567, "text": "Ordine non trovato"})["text"])
        testo, bottone = srv.in_lingua(111, "Hai ricevuto un'offerta!", ("💬 Apri la conversazione", "https://t.me/y"))
        prova("notifica traduce testo e tasto con in_lingua (una sola volta, per "
              "tutte le strade)", ("You received an offer!", ("💬 Open the conversation", "https://t.me/y")),
              (testo, bottone))
        lingua_salvata(111, "Compratore", "it")
        prova("chi torna all'italiano riceve in italiano", "Ordine non trovato",
              bot({"chat_id": 111, "text": "Ordine non trovato"})["text"])
    finally:
        srv.LINGUA_INGLESE_SOLO_ADMIN = True
    srv.LINGUA_INGLESE = False
    try:
        prova("a LINGUA_INGLESE spenta il bot e' italiano per tutti, admin compreso",
              "Ordine non trovato", bot({"chat_id": 999, "text": "Ordine non trovato"})["text"])
    finally:
        srv.LINGUA_INGLESE = True

    def scrive_al_bot(tg, codice):
        fuori = io.StringIO()
        with contextlib.redirect_stdout(fuori):
            asyncio.run(srv.gestisci_update({"message": {
                "text": "/start", "chat": {"type": "private", "id": tg},
                "from": {"id": tg, "first_name": "Nuovo", "language_code": codice}}}))
        con = srv.db()
        try:
            return con.execute("SELECT lingua FROM utenti WHERE tg_id=?", (tg,)).fetchone()["lingua"]
        finally:
            con.close()
    prova("chi scrive al bot senza aver mai aperto l'app prende la lingua del "
          "suo Telegram (it… → it, il resto → en)", ("en", "it"),
          (scrive_al_bot(424242, "en-GB"), scrive_al_bot(424243, "it")))
    lingua_salvata(999, "Admin", "it")
    prova("...ma la lingua detta dalla pagina vince: Telegram non la riscrive",
          "it", scrive_al_bot(999, "en"))
    lingua_salvata(999, "Admin", "en")

    print("\n[lo spagnolo (16 dic 2026, cantiere spagnolo)]")
    srv.LINGUA_SPAGNOLO = True
    r = c.get("/lingua/es.js")
    prova("il dizionario spagnolo risponde 200, ed e' il file del repo",
          (200, True), (r.status_code, r.content == open("lingua/es.js", "rb").read()))
    m = re.search(r"const LINGUA_VER_ES = '([0-9a-f]+)'", c.get("/").text)
    prova("...e la pagina porta la sua versione", True,
          bool(m) and hashlib.sha256(r.content).hexdigest().startswith(m.group(1)))
    prova("a leva accesa lo spagnolo e' dei soli moderatori", (True, True, False),
          (srv.LINGUA_SPAGNOLO_SOLO_ADMIN, me(999, "Admin").get("spagnolo"),
           me(111, "Compratore").get("spagnolo")))
    prova("la pagina salva 'es'", (200, "es"),
          (lingua_salvata(999, "Admin", "es").status_code, me(999, "Admin").get("lingua")))
    a = bot({"chat_id": 999, "text": "🫙 <b>Ciao, benvenuto nel Barattolo!</b>\n\nOrdine non trovato",
             "parse_mode": "HTML", "reply_markup": tasti})
    prova("il bot scrive all'admin in spagnolo: testo, tag e tasti",
          ("Pedido no encontrado", "https://t.me/x"),
          (a["text"].rsplit("\n", 1)[1], a["reply_markup"]["inline_keyboard"][0][0]["url"]))
    prova("...e il tasto non e' piu' italiano", True,
          a["reply_markup"]["inline_keyboard"][0][0]["text"] != "💬 Apri la conversazione")
    lingua_salvata(111, "Compratore", "es")
    prova("chi compra ha scelto 'es' ma lo spagnolo e' solo dei moderatori: "
          "italiano", "Ordine non trovato",
          bot({"chat_id": 111, "text": "Ordine non trovato"})["text"])
    srv.LINGUA_SPAGNOLO_SOLO_ADMIN = False
    try:
        prova("...aperto a tutti, in spagnolo anche a lui (anche se l'inglese "
              "resta dei moderatori)", "Pedido no encontrado",
              bot({"chat_id": 111, "text": "Ordine non trovato"})["text"])
    finally:
        srv.LINGUA_SPAGNOLO_SOLO_ADMIN = True
        lingua_salvata(111, "Compratore", "it")
    prova("chi scrive al bot con Telegram in spagnolo prende 'es'", "es",
          scrive_al_bot(424244, "es-ES"))
    srv.LINGUA_SPAGNOLO = False
    try:
        prova("a LINGUA_SPAGNOLO spenta: dizionario 404, /api/me senza "
              "spagnolo, il bot in italiano (l'inglese non c'entra)",
              (404, False, "Ordine non trovato", 200),
              (c.get("/lingua/es.js").status_code, me(999, "Admin").get("spagnolo"),
               bot({"chat_id": 999, "text": "Ordine non trovato"})["text"],
               c.get("/lingua/en.js").status_code))
    finally:
        srv.LINGUA_SPAGNOLO = True
    lingua_salvata(999, "Admin", "en")

    # (22 dic 2026, cantiere tedesco-francese) una leva a testa, aperta a
    # TUTTI: niente giro «solo moderatori»
    for lingua, nome, leva, telegram, attesa in (
            ("de", "tedesco", "LINGUA_TEDESCO", "de-AT", "Bestellung nicht gefunden"),
            ("fr", "francese", "LINGUA_FRANCESE", "fr-CA", "Commande introuvable")):
        print(f"\n[il {nome} (22 dic 2026)]")
        setattr(srv, leva, True)
        r = c.get(f"/lingua/{lingua}.js")
        prova(f"il dizionario {nome} risponde 200, ed e' il file del repo",
              (200, True), (r.status_code, r.content == open(f"lingua/{lingua}.js", "rb").read()))
        m = re.search(r"const LINGUA_VER_%s = '([0-9a-f]+)'" % lingua.upper(), c.get("/").text)
        prova("...e la pagina porta la sua versione", True,
              bool(m) and hashlib.sha256(r.content).hexdigest().startswith(m.group(1)))
        prova(f"di serie il {nome} e' di tutti, non dei soli moderatori", (True, True),
              (me(111, "Compratore").get(nome), me(999, "Admin").get(nome)))
        prova(f"chi compra sceglie '{lingua}', /api/me la dice e il bot gli scrive cosi'",
              (200, lingua, attesa),
              (lingua_salvata(111, "Compratore", lingua).status_code, me(111, "Compratore").get("lingua"),
               bot({"chat_id": 111, "text": "Ordine non trovato"})["text"]))
        prova(f"chi scrive al bot con Telegram in «{telegram}» prende '{lingua}'", lingua,
              scrive_al_bot(424245 if lingua == "de" else 424246, telegram))
        setattr(srv, leva, False)
        try:
            prova(f"a {leva} spenta: dizionario 404, /api/me senza {nome}, il bot in "
                  "italiano (lo spagnolo non c'entra)", (404, False, "Ordine non trovato", 200),
                  (c.get(f"/lingua/{lingua}.js").status_code, me(111, "Compratore").get(nome),
                   bot({"chat_id": 111, "text": "Ordine non trovato"})["text"],
                   c.get("/lingua/es.js").status_code))
        finally:
            setattr(srv, leva, True)
            lingua_salvata(111, "Compratore", "it")

    print("\n[il link nella lingua di chi lo riceve, senza entrare (#100)]")
    anonimo = TestClient(banco.SRV.app)
    aperte = lambda: anonimo.get("/api/lingue").json()["lingue"]
    prova("con le leve accese ai soli moderatori, a chi non e' entrato "
          "restano tedesco e francese", ["de", "fr"], aperte())
    srv.LINGUA_INGLESE_SOLO_ADMIN = False
    srv.LINGUA_SPAGNOLO_SOLO_ADMIN = False
    prova("di serie: tutte e quattro", ["en", "es", "de", "fr"], aperte())
    srv.LINGUA_TEDESCO = False
    try:
        prova("una lingua spenta non c'e'", ["en", "es", "fr"], aperte())
    finally:
        srv.LINGUA_TEDESCO = True

    # un venditore con tre annunci: uno tradotto tutto, uno solo nel
    # titolo, uno mai
    me(111, "Compratore")
    con = srv.db()
    try:
        negozio = con.execute("SELECT negozio FROM utenti WHERE tg_id=111").fetchone()[0]
        srv._tabella_tradotti(con)
        ids = []
        for tit in ("Bici", "Lampada", "Divano"):
            ids.append(con.execute(
                "INSERT INTO annunci(venditore_id, titolo, descrizione, categoria,"
                " prezzo_sats, stato, creato) VALUES(111,?,?,'Casa',1000,'attivo',1)",
                (tit, "Descrizione " + tit)).lastrowid)
        con.execute(
            "INSERT INTO annunci_tradotti(annuncio_id, lingua, h_titolo, titolo,"
            " h_scheda, descrizione, uguale, aggiornato) VALUES(?,'de',?,?,?,?,0,1)",
            (ids[0], srv._impronta_tradotto("Bici"), "Fahrrad",
             srv._impronta_tradotto("Bici", "Descrizione Bici"), "Beschreibung"))
        con.execute(
            "INSERT INTO annunci_tradotti(annuncio_id, lingua, h_titolo, titolo,"
            " uguale, aggiornato) VALUES(?,'de',?,'Lampe',0,1)",
            (ids[1], srv._impronta_tradotto("Lampada")))
        con.commit()
    finally:
        con.close()

    chiamate = []
    vera = srv._chiedi_traduzione
    chiave, srv.ANTHROPIC_API_KEY = srv.ANTHROPIC_API_KEY, "chiave-finta"
    srv._chiedi_traduzione = lambda *a, **k: chiamate.append(a)
    try:
        titoli = lambda j: {a["id"]: a.get("titolo_tr") for a in j["annunci"] if a["id"] in ids}
        attesi = {ids[0]: "Fahrrad", ids[1]: "Lampe", ids[2]: None}
        prova("il negozio dall'anonimo: i titoli gia' salvati, gli altri com'erano",
              attesi, titoli(anonimo.get(f"/api/negozio/{negozio}?lingua=de").json()))
        prova("...a pagine pure", attesi,
              titoli(anonimo.get(f"/api/negozio/{negozio}?limit=10&lingua=de").json()))
        prova("...e la vetrina", attesi,
              titoli(anonimo.get("/api/listings?limit=40&lingua=de").json()))
        prova("senza lingua, in italiano", {i: None for i in ids},
              titoli(anonimo.get(f"/api/negozio/{negozio}").json()))
        prova("il singolo annuncio del link porta il titolo salvato", "Fahrrad",
              anonimo.get(f"/api/listings/{ids[0]}?lingua=de").json().get("titolo_tr"))
        scheda = lambda i: anonimo.get(f"/api/annunci/{i}/tradotto?lingua=de").json()
        prova("la descrizione salvata si legge senza entrare",
              {"tradotto": True, "titolo": "Fahrrad", "descrizione": "Beschreibung"},
              scheda(ids[0]))
        prova("quella mai tradotta resta in originale", [{"tradotto": False}] * 2,
              [scheda(ids[1]), scheda(ids[2])])
        prova("...e per chi non e' entrato NESSUNA chiamata di traduzione", [], chiamate)
        c.get(f"/api/annunci/{ids[2]}/tradotto?lingua=de",
              headers={"X-Tg-Init-Data": "collaudo:999:Admin"})
        prova("controprova: a chi e' entrato la chiamata parte", 1, len(chiamate))
        srv.LINGUA_TEDESCO = False
        try:
            prova("a lingua spenta niente titoli ne' descrizione salvati",
                  ({i: None for i in ids}, {"tradotto": False}),
                  (titoli(anonimo.get(f"/api/negozio/{negozio}?lingua=de").json()),
                   scheda(ids[0])))
        finally:
            srv.LINGUA_TEDESCO = True
    finally:
        srv._chiedi_traduzione = vera
        srv.ANTHROPIC_API_KEY = chiave

    print("\n[la leva spenta]")
    banco.SRV.LINGUA_INGLESE = False
    try:
        prova("a LINGUA_INGLESE spenta il dizionario e' un 404", 404,
              c.get("/lingua/en.js").status_code)
        prova("...e la pagina e' la stessa di prima", 200, c.get("/").status_code)
    finally:
        banco.SRV.LINGUA_INGLESE = True
    prova("riaccesa, torna", 200, c.get("/lingua/en.js").status_code)

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
