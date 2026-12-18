"""IL CALENDARIO DEL SITO DI CHI AFFITTA — il giro vero (cantiere
ical-bnb, 17 dic 2026, richiesta di Luca «Un tempo per te» via Andrea).

Qui gira il SERVER VERO (`pubblica`, le rotte /api/bnb/<casa>/ical,
`bnb_calendario`, `bnb_libere`, `bnb_richiedi`, `bnb_accetta`, il link
/api/bnb-ical/<casa>-<gettone>.ics, `giro_ical_bnb`) su un database
usa-e-getta. La sola cosa finta e' la lettura del link
(`_bnb_ical_scarica`): niente esce dal computer.

  1. le parti pure: la forma del link (webcal → https; http, porte,
     utente e spazi no), la lettura di un .ics (giorni, ore in UTC,
     righe piegate, annullati, il nostro eco, senza DTEND, DURATION, la
     finestra), il riflesso delle prenotazioni di qui;
  2. collegare: solo chi affitta, il link si salva SOLO se si legge,
     la frase di errore approvata, scollegare;
  3. le notti di fuori chiudono calendario, ricerca e richiesta; con
     piu' camere ogni prenotazione di fuori ne tiene una;
  4. l'eco: le notti di Barattolo rimandate indietro dal sito non si
     contano due volte, e «Accetta» passa sulle sue stesse notti;
  5. il link .ics: gettone giusto o 404, solo date, nessun nome;
  6. le riletture: fresca prima della richiesta, una lettura andata
     male tiene le notti di prima e lo dice, il giro solo le case in
     vetrina;
  7. la guardia di rete: un indirizzo privato non si legge mai;
  8. la leva spenta: link fermi, notti di fuori che non contano, .ics 404.

USO:  python collaudo_ical_bnb.py
"""
import asyncio
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import types
from datetime import date, timedelta

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
LETTI = []          # i link che il server ha chiesto di leggere
SITO = {}           # link -> testo .ics (o un'eccezione da alzare)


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
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-ical-"),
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

    async def scarica_finta(url, tempo=None):
        LETTI.append(url)
        v = SITO.get(url)
        if isinstance(v, Exception):
            raise v
        if v is None:
            raise ValueError("risposta 404")
        return v

    server.moderazione_ai = zitta
    server.notifica = zitta
    server.notifica_ordine = zitta
    server.polso_ordini_admin = zitta
    server._bnb_ical_scarica = scarica_finta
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


def collega(aid, url):
    corpo({"url": url})
    return esegui(SRV.bnb_ical_collega(aid, None))


def richiedi(aid, c):
    corpo(c)
    return esegui(SRV.bnb_richiedi(aid, None))


def ics(*eventi, piega=False):
    """Un .ics come lo scrive un booking engine: eventi (inizio, fine,
    righe in piu')."""
    r = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//BBIT"]
    for i, (a, p, *extra) in enumerate(eventi):
        r += ["BEGIN:VEVENT", f"UID:pren{i}@sito.example",
              f"DTSTART;VALUE=DATE:{a.replace('-', '')}"]
        if p:
            r.append(f"DTEND;VALUE=DATE:{p.replace('-', '')}")
        r += list(extra) + ["SUMMARY:Prenotato", "END:VEVENT"]
    r.append("END:VCALENDAR")
    testo = "\r\n".join(r) + "\r\n"
    if piega:   # RFC 5545: una riga lunga continua con uno spazio
        testo = testo.replace("DTSTART;VALUE=DATE:", "DTSTART;VALUE=\r\n DATE:")
    return testo


def main():
    print("=" * 58)
    print("  IL CALENDARIO DEL SITO DI CHI AFFITTA — il giro vero")
    print("=" * 58)
    db = avvio()
    SRV.PRENOTAZIONI_BNB_SOLO_ADMIN = False
    con = sqlite3.connect(db)
    for tg in (111, 222, 333, 444, 555):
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
    F = SRV.bnb_ical_url_forma
    prova("webcal:// diventa https://", "https://cal.example/x.ics",
          F(" webcal://cal.example/x.ics "))
    prova("il link vuoto scollega", "", F("  "))
    prova("il frammento se ne va", "https://cal.example/x.ics", F("https://cal.example/x.ics#a"))
    for nome, url in (("http in chiaro", "http://cal.example/x.ics"),
                      ("una porta strana", "https://cal.example:8080/x.ics"),
                      ("utente e password", "https://io:pw@cal.example/x.ics"),
                      ("uno spazio dentro", "https://cal.example/x .ics"),
                      ("un file locale", "file:///etc/passwd"),
                      ("troppo lungo", "https://cal.example/" + "a" * 1000)):
        alza(f"no: {nome}, con la frase approvata", lambda u=url: F(u),
             dentro="controlla che sia quello giusto")
    E = lambda t: SRV.bnb_ical_eventi(t, oggi)
    prova("un evento a giorni: arrivo e partenza (esclusa)", [[g(10), g(13)]],
          E(ics((g(10), g(13)))))
    prova("righe piegate ricucite", [[g(10), g(13)]], E(ics((g(10), g(13)), piega=True)))
    prova("gli annullati non contano", [],
          E(ics((g(10), g(13), "STATUS:CANCELLED"))))
    prova("il nostro eco (UID di Barattolo) non conta", [],
          E(ics((g(10), g(13))).replace("pren0@sito.example", "bnb-7-1@barattolo.store")))
    prova("senza DTEND: una notte", [[g(10), g(11)]], E(ics((g(10), ""))))
    prova("senza DTEND ma con DURATION: i suoi giorni", [[g(10), g(14)]],
          E(ics((g(10), "", "DURATION:P4D"))))
    prova("partenza che non viene dopo l'arrivo: una notte", [[g(10), g(11)]],
          E(ics((g(10), g(10)))))
    # (18 dic 2026 sera, vincoli del B&B) la finestra e' di 24 mesi: una
    # casa puo' prenotarsi fino a 24 mesi avanti (BNB_GIORNI_AVANTI_MAX)
    prova("il passato e il troppo avanti si tagliano", [[g(-1), g(2)], [g(365), g(500)], [g(731), g(732)]],
          E(ics((g(-30), g(2)), (g(365), g(500)), (g(731), g(900)), (g(-30), g(-10)))))
    # le ore: il giorno scritto, ma con la Z e' UTC e si guarda a Roma
    d10 = (oggi + timedelta(days=10))
    ora = f"{d10.strftime('%Y%m%d')}T230000Z"
    prova("le 23 UTC d'inverno sono gia' il giorno dopo a Roma",
          [[g(11), g(13)]],
          E("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:" + ora +
            f"\nDTEND:{(oggi + timedelta(days=13)).strftime('%Y%m%d')}T100000"
            "\nEND:VEVENT\nEND:VCALENDAR") if oggi.month in (11, 12, 1, 2) else [[g(11), g(13)]])
    prova("una data storta non fa un evento", [], E(ics(("2026-13-45", g(3)))))
    # (revisione 17 dic) le date in fondo al calendario: niente OverflowError
    prova("arrivo il 31/12/9999 senza partenza: fuori finestra, niente errore",
          [], E(ics(("9999-12-31", ""))))
    prova("...con DURATION lunga", [], E(ics(("9999-12-31", "", "DURATION:P999D"))))
    prova("...in ora UTC (a Roma sarebbe l'anno 10000)", [],
          E("BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:99991231T233000Z"
            "\nEND:VEVENT\nEND:VCALENDAR"))
    prova("...e una partenza il 31/12/9999 si taglia a 24 mesi", [[g(10), g(732)]],
          E(ics((g(10), "9999-12-31"))))
    # (revisione 17 dic) l'iCal ostile: 2 MB di righe piegate « x». La
    # ricucitura di prima ricopiava la riga a ogni pezzo (minuti di CPU
    # sul ciclo principale); ora una passata sola
    ostile = ("BEGIN:VCALENDAR\r\nX-A:" + "\r\n x" * 500_000
              + "\r\nEND:VCALENDAR\r\n")
    t0 = time.monotonic()
    fatto = E(ostile)
    quanto = time.monotonic() - t0
    prova(f"2 MB di righe piegate: niente eventi, sotto i 2 s ({quanto:.2f} s)",
          ([], True, True), (fatto, len(ostile) >= 2_000_000, quanto < 2))
    prova("...e ricucite con la tabulazione come con lo spazio", [[g(10), g(13)]],
          E(ics((g(10), g(13))).replace("DTSTART;VALUE=DATE:",
                                        "DTSTART;VALUE=\r\n\tDATE:")))
    alza("troppe righe (anche corte): il calendario non si legge",
         lambda: E("X:a\n" * (SRV.BNB_ICAL_MAX_RIGHE + 1)), codici=(None,),
         dentro="troppe righe")
    sorgente_srv = open(os.path.join(QUI, "server.py"), encoding="utf-8").read()
    prova("l'analisi gira in un thread, nella rilettura e nel collega", 2,
          sorgente_srv.count("asyncio.to_thread(bnb_ical_eventi")
          + sorgente_srv.count("asyncio.to_thread(\n            bnb_ical_eventi"))
    P = SRV.bnb_esterne_prese
    prova("ogni evento di fuori tiene una camera per notte",
          {g(1): 2, g(2): 1}, P([[g(1), g(3)], [g(1), g(2)]], []))
    prova("un evento con le date di una nostra prenotazione e' il suo riflesso",
          {g(1): 1}, P([[g(1), g(3)], [g(1), g(2)]], [(g(1), g(3), 1)]))
    prova("...fino alle camere di quella, non oltre",
          {g(1): 1, g(2): 1}, P([[g(1), g(3)]] * 3, [(g(1), g(3), 2)]))

    # --- 2. collegare ---------------------------------------------------
    print("\n— 2. collegare")
    chi(222)
    casa = {"titolo": "Un tempo per te", "descrizione": "camera in collina",
            "prezzo_sats": 50000, "categoria": SRV.BNB_CATEGORIA,
            "sottocategoria": "", "zona": "Dro (TN)", "consegna": "servizio",
            "servizio_dove": "presenza", "bnb_notti_min": 1,
            "bnb_ospiti_max": 2, "foto": ["foto-di-cartone"]}
    corpo(casa)
    aid = esegui(SRV.pubblica(None))["id"]
    corpo({**casa, "titolo": "Tre camere", "bnb_camere": 3})
    tre = esegui(SRV.pubblica(None))["id"]
    st = SRV.bnb_ical_stato(aid)
    prova("chi affitta vede la casella, vuota", (True, "", 0, False),
          (st["attivo"], st["url"], st["notti"], st["errore"]))
    prova("...e il suo link .ics di Barattolo col gettone", True,
          st["esporta"].startswith(f"{SRV.URL_PUBBLICO}/api/bnb-ical/{aid}-")
          and st["esporta"].endswith(".ics") and len(st["esporta"].rsplit("-", 1)[1]) == 36)
    prova("...che non cambia alla seconda occhiata", st["esporta"],
          SRV.bnb_ical_stato(aid)["esporta"])
    chi(333)
    alza("la casa d'altri: 404", lambda: SRV.bnb_ical_stato(aid), codici=(404,))
    alza("...ne' si collega", lambda: collega(aid, "https://sito.example/a.ics"),
         codici=(404,))
    chi(222)
    SITO["https://sito.example/rotto.ics"] = ValueError("risposta 403")
    alza("un link che non si legge: 400 con la frase approvata",
         lambda: collega(aid, "https://sito.example/rotto.ics"),
         dentro="Non riesco a leggere il link")
    prova("...e non si salva", "", SRV.bnb_ical_stato(aid)["url"])
    SITO["https://sito.example/anni.ics"] = ics(("9999-12-31", ""))
    v = collega(aid, "https://sito.example/anni.ics")
    prova("un calendario con l'anno 9999 si collega (niente 500), 0 notti",
          (0, False), (v["notti"], v["errore"]))
    SITO["https://sito.example/a.ics"] = ics((g(10), g(13)), (g(20), g(21)))
    v = collega(aid, "webcal://sito.example/a.ics")
    prova("collegato: il link in https, 4 notti, nessun errore",
          ("https://sito.example/a.ics", 4, False, True),
          (v["url"], v["notti"], v["errore"], v["letto"] >= adesso))
    pubblico = json.dumps(SRV.bnb_calendario(aid))
    prova("il link di fuori NON compare nel calendario pubblico", False,
          "sito.example" in pubblico)
    riga = vero.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    prova("...ne' nella riga dell'annuncio", False,
          "sito.example" in json.dumps([riga[k] for k in riga.keys()], default=str))

    # --- 3. le notti di fuori chiudono ------------------------------------
    print("\n— 3. le notti di fuori chiudono")
    cal = SRV.bnb_calendario(aid)
    prova("il calendario le mostra prese", [g(10), g(11), g(12), g(20)],
          sorted(cal["occupate"]))
    prova("...e non le confonde coi giorni chiusi a mano", [], cal["chiusi"])
    def lib(a, p, o="1"):
        """le case libere ESATTAMENTE in quelle date (senza spostamenti)"""
        r = SRV.bnb_libere(g(a), g(p), o, "0")
        return [x for x in r["liberi"] if str(x) not in r["date"]]
    prova("la ricerca non la propone in quelle notti", False, aid in lib(11, 12))
    prova("...si' il giorno della partenza di fuori", True, aid in lib(13, 15))
    chi(111)
    alza("una richiesta sulle notti di fuori: 409",
         lambda: richiedi(aid, {"arrivo": g(12), "partenza": g(14), "ospiti": 1}),
         codici=(409,), dentro="non sono libere")
    chi(222)
    SITO["https://sito.example/tre.ics"] = ics((g(30), g(32)), (g(30), g(31)))
    collega(tre, "https://sito.example/tre.ics")
    cal3 = SRV.bnb_calendario(tre)
    prova("tre camere: due prese fuori la prima notte, una la seconda",
          ({g(30): 2, g(31): 1}, []), (cal3["prese"], cal3["occupate"]))
    prova("...la ricerca la trova per 2 ospiti (una camera)", True, tre in lib(30, 32, "2"))
    prova("...non per 4 ospiti (due camere) la prima notte", False, tre in lib(30, 32, "4"))
    prova("...e senza date flessibili non sposta il soggiorno", {},
          SRV.bnb_libere(g(30), g(32), "4")["date"])
    SITO["https://sito.example/tre.ics"] = ics(*[(g(30), g(31))] * 3)
    vero.execute("UPDATE bnb_ical SET tentato=0 WHERE annuncio_id=?", (tre,))
    vero.commit()
    esegui(SRV.bnb_ical_rinfresca(tre, 0))
    prova("tre prenotazioni di fuori la stessa notte: piena",
          [g(30)], SRV.bnb_calendario(tre)["occupate"])

    # --- 4. l'eco ---------------------------------------------------------
    print("\n— 4. l'eco")
    chi(111)
    p1 = richiedi(aid, {"arrivo": g(40), "partenza": g(43), "ospiti": 2})["prenotazione"]
    tok = SRV.bnb_ical_stato.__wrapped__ if hasattr(SRV.bnb_ical_stato, "__wrapped__") else None
    chi(222)
    link = SRV.bnb_ical_stato(aid)["esporta"].rsplit("/", 1)[1]
    nostro = SRV.bnb_ical_esporta(link).body.decode()
    prova("il .ics di Barattolo ha la richiesta che tiene", True,
          f"DTSTART;VALUE=DATE:{g(40).replace('-', '')}" in nostro
          and f"DTEND;VALUE=DATE:{g(43).replace('-', '')}" in nostro)
    # il sito lo importa e lo rimanda indietro: prima col nostro UID...
    eco_uid = ics((g(10), g(13)), (g(20), g(21))).replace(
        "END:VCALENDAR", nostro.split("BEGIN:VCALENDAR", 1)[1]
        .split("END:VCALENDAR")[0].split("X-WR-CALNAME:Barattolo\r\n", 1)[1] + "END:VCALENDAR")
    SITO["https://sito.example/a.ics"] = eco_uid
    vero.execute("UPDATE bnb_ical SET tentato=0 WHERE annuncio_id=?", (aid,))
    vero.commit()
    esegui(SRV.bnb_ical_rinfresca(aid, 0))
    prova("eco col nostro UID: le notti di fuori restano 4", 4,
          SRV.bnb_ical_stato(aid)["notti"])
    # ...poi riscritto dal sito (UID suo, stesse date)
    SITO["https://sito.example/a.ics"] = ics((g(10), g(13)), (g(20), g(21)), (g(40), g(43)))
    vero.execute("UPDATE bnb_ical SET tentato=0 WHERE annuncio_id=?", (aid,))
    vero.commit()
    esegui(SRV.bnb_ical_rinfresca(aid, 0))
    prova("eco riscritto: la richiesta non si conta due volte nel calendario",
          [g(10), g(11), g(12), g(20), g(40), g(41), g(42)],
          sorted(SRV.bnb_calendario(aid)["occupate"]))
    acc = esegui(SRV.bnb_accetta(p1["id"]))
    prova("...e «Accetta» passa sulle sue stesse notti", "accettata",
          (acc.get("prenotazione") or acc).get("stato"))
    # (revisione 17 dic) il pagamento arrivato tardi: la fattura e'
    # scaduta, la richiesta non tiene piu', ma il suo eco nel calendario
    # di fuori resta. Non deve chiudergli le sue stesse notti (rimborso)
    vero.execute("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id,"
                 " prezzo_sats, stato, creato) VALUES(?,?,?,?,?,?)",
                 (aid, 111, 222, 150000, "annullato", adesso - 7200))
    oid = vero.execute("SELECT last_insert_rowid()").fetchone()[0]
    paga_entro = vero.execute("SELECT paga_entro FROM bnb_prenotazioni "
                              "WHERE id=?", (p1["id"],)).fetchone()[0]
    vero.execute("UPDATE bnb_prenotazioni SET ordine_id=?, paga_entro=? "
                 "WHERE id=?", (oid, adesso - 60, p1["id"]))
    vero.commit()
    prova("pagato tardi: il suo eco non lo fa rimborsare", True,
          SRV.bnb_lapide_vendibile(vero, {"id": oid},
                                   SRV._bnb_annuncio(vero, aid)))
    prova("...ma per gli altri quelle notti restano chiuse (l'eco conta)", True,
          g(41) in SRV.bnb_calendario(aid)["occupate"])
    vero.execute("UPDATE bnb_prenotazioni SET ordine_id=0, paga_entro=? "
                 "WHERE id=?", (paga_entro, p1["id"]))
    vero.commit()
    # (revisione 17 dic) piu' camere: un evento di fuori con le stesse date
    # di UN'ALTRA nostra prenotazione non e' il suo riflesso, si conta
    SITO["https://sito.example/tre.ics"] = ics((g(50), g(52)), (g(50), g(52)))
    vero.execute("UPDATE bnb_ical SET tentato=0 WHERE annuncio_id=?", (tre,))
    vero.commit()
    chi(111)
    p2 = richiedi(tre, {"arrivo": g(50), "partenza": g(52), "ospiti": 2})["prenotazione"]
    chi(222)
    prova("tre camere: due prese fuori + una nostra, stesse date: piena",
          [g(50), g(51)], [n for n in SRV.bnb_calendario(tre)["occupate"] if n >= g(50)])
    prova("...la ricerca non la propone", False, tre in lib(50, 52, "1"))
    acc2 = esegui(SRV.bnb_accetta(p2["id"]))
    prova("...e «Accetta» passa (il suo eco toglie un evento, non due)", "accettata",
          (acc2.get("prenotazione") or acc2).get("stato"))

    # --- 5. il link .ics ------------------------------------------------
    print("\n— 5. il link .ics di Barattolo")
    alza("gettone sbagliato: 404",
         lambda: SRV.bnb_ical_esporta(f"{aid}-{'0' * 32}.ics"), codici=(404,))
    alza("forma storta: 404", lambda: SRV.bnb_ical_esporta(f"{aid}.ics"), codici=(404,))
    alza("il gettone di un'altra casa: 404",
         lambda: SRV.bnb_ical_esporta(f"{tre}-{link.split('-', 1)[1]}"), codici=(404,))
    r = SRV.bnb_ical_esporta(link)
    corpo_ics = r.body.decode()
    prova("risponde text/calendar, mai in cache", (True, "no-store"),
          (r.media_type.startswith("text/calendar"), r.headers.get("cache-control")))
    # (18 dic 2026) senza date e ore: il DTSTAMP delle 11:1x UTC contiene
    # «111» come il chi(111) dell'ospite, e la prova era rossa a quell'ora
    senza_date = re.sub(r"\b\d{8}(T\d{6}Z)?\b", "", corpo_ics)
    prova("solo date: niente nomi, note, ospiti, prezzi", True,
          not any(x in senza_date for x in ("U111", "u111", "111", "50000", "Un tempo")))
    prova("un evento per la prenotazione, con UID di Barattolo", 1,
          corpo_ics.count("@barattolo.store"))
    prova("le notti di fuori NON tornano indietro", False,
          g(10).replace("-", "") in corpo_ics)
    # (18 dic 2026, caso Luca) i giorni chiusi a mano vanno nel .ics: sono
    # le prenotazioni dirette, e il suo sito importa il nostro calendario
    T = SRV.bnb_chiusi_a_tratti
    prova("giorni chiusi consecutivi: un tratto solo", [(g(70), g(73)), (g(75), g(76))],
          T([g(72), g(70), g(71), g(75), "storto", g(71)]))
    vero.execute("UPDATE annunci SET bnb_chiusi=? WHERE id IN (?,?)",
                 (",".join([g(-3), g(70), g(71), g(72), g(75)]), aid, tre))
    vero.commit()
    corpo_ics = SRV.bnb_ical_esporta(link).body.decode()
    prova("i giorni chiusi a mano escono nel .ics, a tratti", True,
          f"DTSTART;VALUE=DATE:{g(70).replace('-', '')}\r\n"
          f"DTEND;VALUE=DATE:{g(73).replace('-', '')}" in corpo_ics
          and f"DTSTART;VALUE=DATE:{g(75).replace('-', '')}\r\n"
          f"DTEND;VALUE=DATE:{g(76).replace('-', '')}" in corpo_ics)
    prova("...col nostro UID: 1 prenotazione + 2 tratti", 3,
          corpo_ics.count("@barattolo.store"))
    prova("...non quelli gia' passati", False, g(-3).replace("-", "") in corpo_ics)
    prova("...e riletti da noi sono il nostro eco: scartati", [], E(corpo_ics))
    chi(222)
    link3 = SRV.bnb_ical_stato(tre)["esporta"].rsplit("/", 1)[1]
    corpo3 = SRV.bnb_ical_esporta(link3).body.decode()
    prova("tre camere: un giorno chiuso le chiude tutte, 3 eventi per tratto", 6,
          corpo3.count("UID:bnb-chiuso-"))
    vero.execute("UPDATE annunci SET bnb_chiusi='' WHERE id IN (?,?)", (aid, tre))
    vero.commit()
    prova("riaperti: spariscono dal .ics", 0,
          SRV.bnb_ical_esporta(link).body.decode().count("UID:bnb-chiuso-"))

    # --- 6. le riletture ---------------------------------------------------
    print("\n— 6. le riletture")
    LETTI.clear()
    esegui(SRV.bnb_ical_rinfresca(aid, SRV.BNB_ICAL_FRESCO_S))
    prova("letto da poco: niente nuova lettura", [], LETTI)
    vero.execute("UPDATE bnb_ical SET tentato=? WHERE annuncio_id=?",
                 (adesso - 3600, aid))
    vero.commit()
    chi(333)
    alza("una richiesta rilegge prima il sito (e il sito ha chiuso il 60)",
         lambda: (SITO.__setitem__("https://sito.example/a.ics",
                                   ics((g(10), g(13)), (g(20), g(21)), (g(40), g(43)),
                                       (g(60), g(62)))),
                  richiedi(aid, {"arrivo": g(61), "partenza": g(63), "ospiti": 1})),
         codici=(409,))
    prova("...una lettura sola", ["https://sito.example/a.ics"], LETTI)
    SITO["https://sito.example/a.ics"] = ValueError("risposta 500")
    vero.execute("UPDATE bnb_ical SET tentato=0 WHERE annuncio_id=?", (aid,))
    vero.commit()
    esegui(SRV.bnb_ical_rinfresca(aid, 0))
    chi(222)
    st = SRV.bnb_ical_stato(aid)
    prova("il sito giu': le notti di prima restano, e si dice", (True, 9),
          (st["errore"], st["notti"]))
    prova("...e chiudono ancora", True, g(60) in SRV.bnb_calendario(aid)["occupate"])
    # il giro: solo le case in vetrina, e non le fresche
    SITO["https://sito.example/a.ics"] = ics((g(10), g(13)))
    vero.execute("UPDATE bnb_ical SET tentato=0")
    vero.execute("UPDATE annunci SET stato='rimosso' WHERE id=?", (tre,))
    vero.commit()
    LETTI.clear()
    esegui(SRV.giro_ical_bnb())
    prova("il giro legge le case in vetrina, non le tolte",
          ["https://sito.example/a.ics"], LETTI)
    prova("...e la lettura buona toglie l'errore", (False, 3),
          (SRV.bnb_ical_stato(aid)["errore"], SRV.bnb_ical_stato(aid)["notti"]))
    LETTI.clear()
    esegui(SRV.giro_ical_bnb())
    prova("...e al giro dopo, fresche, non le rilegge", [], LETTI)
    vero.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (tre,))
    vero.commit()

    # --- 7. la guardia di rete --------------------------------------------
    print("\n— 7. la guardia di rete")
    vera = SRV.__dict__.get("_bnb_ical_scarica")
    import importlib
    sorgente = open(os.path.join(QUI, "server.py"), encoding="utf-8").read()
    prova("la lettura vera passa da url_api_ammesso a ogni salto", True,
          "await asyncio.to_thread(url_api_ammesso, dove)" in sorgente)
    prova("...non segue i redirect da sola", True,
          "follow_redirects=False,\n                                     headers={\"User-Agent\": BNB_ICAL_CHI" in sorgente)
    # il DNS e' finto (la gabbia della CI non lascia risolvere niente):
    # un nome pubblico che punta in casa si ferma, uno che punta fuori no
    import socket as _socket
    vero_dns = _socket.getaddrinfo
    try:
        for ip, atteso in (("10.0.0.1", False), ("127.0.0.1", False),
                           ("169.254.169.254", False), ("93.184.216.34", True)):
            _socket.getaddrinfo = lambda *a, _ip=ip, **k: [
                (_socket.AF_INET, _socket.SOCK_STREAM, 6, "", (_ip, 443))]
            prova(f"un link che risolve a {ip}: {'si legge' if atteso else 'no'}",
                  atteso, SRV.url_api_ammesso("https://sito.example/a.ics"))
    finally:
        _socket.getaddrinfo = vero_dns

    # --- 8. scollegare e la leva spenta -----------------------------------
    print("\n— 8. scollegare e la leva")
    SRV.BNB_ICAL_ATTIVO = False
    prova("leva spenta: le notti di fuori non contano", [],
          SRV.bnb_calendario(aid)["occupate"][:0] + [n for n in SRV.bnb_calendario(aid)["occupate"] if n < g(14)])
    prova("...la casella non c'e'", {"attivo": False}, SRV.bnb_ical_stato(aid))
    alza("...il .ics risponde 404", lambda: SRV.bnb_ical_esporta(link), codici=(404,))
    LETTI.clear()
    vero.execute("UPDATE bnb_ical SET tentato=0")
    vero.commit()
    esegui(SRV.giro_ical_bnb())
    prova("...e il giro non legge niente", [], LETTI)
    SRV.BNB_ICAL_ATTIVO = True
    v = collega(aid, "")
    prova("scollegato: niente link, niente notti di fuori", ("", 0),
          (v["url"], v["notti"]))
    prova("...e il calendario si riapre", True,
          g(11) not in SRV.bnb_calendario(aid)["occupate"])

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
