"""
IL COLLAUDO DELLA MAPPA UNICA (23 dic 2026, issue #71): una pagina sola con
servizi, oggetti da ritirare a mano e P2P in contanti.

`prove.py` difende il client in node (filtri, tocco, scheda). Qui girano le
ROTTE vere, `/api/mappa` e `/api/mappa/comuni`, sul server VERO e su un
database usa-e-getta:

  · escono i servizi e gli oggetti col ritiro a mano ATTIVI, ognuno col suo
    tipo; la sola spedizione e i venduti no;
  · AC-4, LA PRIVACY: il punto e' il CENTRO DEL COMUNE a due decimali e la
    zona scritta a mano (che puo' dire una via) non esce in NESSUN campo;
  · la zona senza comune non diventa un punto: si conta in `senza`;
  · il testo filtra, il tetto taglia e lo dice, il Prestolo segue le sue regole;
  · i comuni si cercano da anonimi, al piu' dieci, col loro centro;
  · `/map` e `/map/` (#77) danno la Mini App coi meta della mappa, da anonimi e
    senza rimando;
  · a leva spenta le rotte danno 404 e la busta della vetrina e' quella di ieri.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. Nessuna rete, nessuna chiave.

USO:  python collaudo_mappa_unica.py
"""

import asyncio
import json
import os
import sys
import tempfile
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def avvio():
    """Il config finto PRIMA di importare server. La leva della mappa NON
    si scrive: deve essere accesa di serie (regola delle leve nuove)."""
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-mappa-unica-"),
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
    cfg.MACRO_SEZIONI = True
    cfg.MACRO_SEZIONI_SOLO_ADMIN = False
    cfg.DB = db
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server
    return db


VIA = "via Segreta 12, Milano (MI)"
# titolo, descrizione, categoria, stato, consegna, zona
CATALOGO = [
    ("Idraulico", "Perdite e scarichi", "Lavoro e servizi", "attivo", "servizio", "Torino (TO)"),
    ("Lezioni di chitarra", "", "Lezioni e corsi", "attivo", "servizio", "Napoli (NA)"),
    ("Casa al mare", "", "Case e soggiorni", "attivo", "servizio", "Sanremo (IM)"),
    ("Divano", "Lo tengo in cantina", "Casa e giardino", "attivo", "ritiro", VIA),
    ("Bicicletta", "", "Sport e hobby", "attivo", "entrambe", "Firenze (FI)"),
    ("Libro raro", "", "Libri e media", "attivo", "spedizione", "Roma (RM)"),
    ("Tavolo venduto", "", "Casa e giardino", "venduto", "ritiro", "Roma (RM)"),
    ("Armadio", "", "Casa e giardino", "attivo", "ritiro", "dietro la stazione"),
]


def semina():
    con = SRV.db()
    con.execute("DELETE FROM annunci")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username,negozio,"
                "registrato) VALUES(222,'La Bottega','labottega',"
                "'neg22222',1)")
    for n, (tit, des, cat, stato, consegna, zona) in enumerate(CATALOGO):
        # la via resta nella zona (testo libero); il punto e' il centro di Milano
        lat, lon = SRV.coordinate_da_zona("Milano (MI)" if zona == VIA else zona)
        con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "regione,lat,lon) VALUES(222,?,?,10000,?,?,?,?,?,1,'sats','buono',"
            "?,?,?)",
            (tit, des, cat, zona, stato, 100 + n, consegna,
             SRV.regione_da_zona(zona), lat, lon))
    con.commit()
    con.close()


def mappa(q="", chi=""):
    return SRV.mappa_unica(q=q, lingua="", x_tg_init_data=chi,
                           barattolo_sessione="")


def codice(fn):
    try:
        fn()
    except SRV.HTTPException as e:
        return e.status_code
    return 200


def main():
    db = avvio()
    print(f"Database usa-e-getta: {db}")
    semina()

    print("\n[quel che c'e' sulla mappa]")
    prova("MAPPA_UNICA e' accesa senza riga nel config", True, SRV.MAPPA_UNICA)
    r = mappa()
    prova("servizi (case comprese) e oggetti col ritiro, attivi, ognuno col suo "
          "tipo; niente sola spedizione, niente venduti",
          {"Idraulico": "servizi", "Lezioni di chitarra": "servizi",
           "Casa al mare": "servizi", "Divano": "oggetti",
           "Bicicletta": "oggetti"},
          {a["titolo"]: a["mappa_tipo"] for a in r["annunci"]})
    prova("la zona che non e' un comune si conta in `senza`, e niente e' "
          "tagliato", [1, False], [r["senza"], r["tagliata"]])

    print("\n[AC-4: mai piu' preciso del comune]")
    divano = ([a for a in r["annunci"] if a["titolo"] == "Divano"] or [{}])[0]
    lat, lon = SRV.coordinate_da_zona("Milano (MI)")
    prova("il punto e' il centro del comune a due decimali, col nome del comune",
          [round(lat, 2), round(lon, 2), "Milano (MI)"], divano.get("posto"))
    tutto = json.dumps(r, ensure_ascii=False)
    prova("la via scritta nella zona non esce in nessun campo", False,
          "Segreta" in tutto)
    prova("niente `zona`, `lat`, `lon` in nessun annuncio", [],
          sorted({k for a in r["annunci"] for k in ("zona", "lat", "lon")
                  if k in a}))
    prova("la descrizione di un oggetto non parte (quella di un servizio si': "
          "serve a riconoscere la mansione)", ["", "Perdite e scarichi"],
          [divano.get("descrizione"),
           [a["descrizione"] for a in r["annunci"]
            if a["titolo"] == "Idraulico"][0]])
    con = SRV.db()
    con.execute("UPDATE annunci SET lat=lat+0.0123, lon=lon+0.0123 "
                "WHERE titolo='Divano'")
    con.commit()
    con.close()
    prova("controprova: un punto spostato dal centro (piu' preciso del comune) "
          "non esce, si conta in `senza`", [False, 2],
          (lambda x: ["Divano" in [a["titolo"] for a in x["annunci"]],
                      x["senza"]])(mappa()))
    semina()

    print("\n[il testo, il tetto, il Prestolo]")
    prova("il testo cerca come la vetrina", ["Bicicletta"],
          [a["titolo"] for a in mappa(q="bicicletta")["annunci"]])
    prova("un testo che non c'e' = mappa vuota", [],
          mappa(q="zzzintrovabile")["annunci"])
    vecchio, SRV.MAPPA_UNICA_MAX = SRV.MAPPA_UNICA_MAX, 2
    try:
        x = mappa()
        prova("oltre il tetto restano i piu' recenti, e la busta lo dice",
              [["Bicicletta", "Divano"], True],
              [sorted(a["titolo"] for a in x["annunci"]), x["tagliata"]])
    finally:
        SRV.MAPPA_UNICA_MAX = vecchio
    con = SRV.db()
    con.execute("UPDATE annunci SET prestito=1 WHERE titolo='Bicicletta'")
    con.commit()
    con.close()
    vero = SRV.prestolo_per
    try:
        SRV.prestolo_per = lambda chi: False
        prova("un oggetto in prestito a chi il Prestolo non lo vede: niente",
              False, "Bicicletta" in [a["titolo"] for a in mappa()["annunci"]])
        SRV.prestolo_per = lambda chi: True
        prova("...e a chi lo vede si'", True,
              "Bicicletta" in [a["titolo"] for a in mappa()["annunci"]])
    finally:
        SRV.prestolo_per = vero

    print("\n[i comuni del campo «Dove»]")
    c = SRV.mappa_unica_comuni({"q": "mil"})["comuni"]
    prova("al piu' dieci, il primo e' Milano col suo centro",
          [True, [round(lat, 2), round(lon, 2), "Milano (MI)"]],
          [len(c) <= 10, c[0] if c else None])
    prova("una lettera sola non cerca", [],
          SRV.mappa_unica_comuni({"q": "m"})["comuni"])

    prova("si chiede in POST: il comune cercato non sta nell'indirizzo, che "
          "finisce nel registro del server", [{"POST"}],
          [r.methods for r in SRV.app.routes
           if getattr(r, "path", "") == "/api/mappa/comuni"])

    print("\n[l'indirizzo corto /map (#77)]")
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)   # senza `with`: i giri di fondo non partono

    def pagina(via):
        r = c.get(via, follow_redirects=False)
        return [r.status_code, "<title>Mappa — Barattolo</title>" in r.text,
                'content="noindex' in r.text, "id=\"view-mappa\"" in r.text]
    prova("/map e /map/ da anonimi: la Mini App col titolo della mappa, noindex",
          [[200, True, True, True]] * 2, [pagina("/map"), pagina("/map/")])
    prova("la home resta la home, e /?mappa=1 apre la stessa pagina di ieri",
          [[200, False, False, True]] * 2, [pagina("/"), pagina("/?mappa=1")])
    prova("controprova: un indirizzo vicino non esiste", 404, pagina("/mapp")[0])

    print("\n[la leva]")

    def vetrina():
        return asyncio.run(SRV.lista_annunci(
            q="", limit=30, cursore="", cat="", ordina="", prezzo_min=0,
            prezzo_max=0, valuta_filtro="sats", regione="", sezione="",
            comune="", x_tg_init_data="", barattolo_sessione=""))
    prova("la busta della vetrina dice che la mappa c'e'", True,
          vetrina().get("mappa_unica"))
    SRV.MAPPA_UNICA = False
    try:
        prova("a leva spenta: 404 sulle due rotte, niente chiave nella busta",
              [404, 404, False],
              [codice(mappa), codice(lambda: SRV.mappa_unica_comuni({"q": "mil"})),
               "mappa_unica" in vetrina()])
    finally:
        SRV.MAPPA_UNICA = True

    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
