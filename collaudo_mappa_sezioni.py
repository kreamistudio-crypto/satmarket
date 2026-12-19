"""
IL COLLAUDO DELLA MAPPA COI PREZZI DI B&B E LAVORO (19 dic 2026, cantiere
mappa-sezioni, richiesta di Andrea: «una mappa nelle schede b&b e lavori,
per vedere gli annunci in una mappa, magari con anche il prezzo come nei
siti come booking o immobiliare.it»).

`prove.py` difende i pezzi del client in node (il cartellino, il tocco, il
chip). Qui gira la ROTTA vera: `/api/listings?sezione=…` sul server VERO,
su un database usa-e-getta, e si chiede solo quel che conta:

  · la busta di prima pagina di B&B e Lavoro porta `mappa_sezione` coi
    comuni degli annunci ATTIVI di quella sezione, e solo loro (niente
    Market, niente venduti, niente altre sezioni);
  · il punto e' il CENTRO DEL COMUNE (quello del dizionario), mai altro;
  · la zona senza comune non diventa un punto: si conta in `senza`;
  · la mappa segue la ricerca, come l'elenco;
  · le altre sezioni, il Market, le pagine dopo la prima: niente chiave;
  · chi le sezioni non le vede (solo moderatori): niente chiave;
  · a leva spenta la busta e' quella di ieri.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. Nessuna rete, nessuna chiave.

USO:  python collaudo_mappa_sezioni.py
"""

import asyncio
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
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-mappa-sezioni-"),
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


# titolo, categoria, stato, consegna, zona
CATALOGO = [
    ("Casa al mare", "Case e soggiorni", "attivo", "servizio", "Sanremo (IM)"),
    ("Stanza in centro", "Case e soggiorni", "attivo", "servizio", "Milano (MI)"),
    ("Baita", "Case e soggiorni", "attivo", "servizio", "Milano (MI)"),
    ("Villa venduta", "Case e soggiorni", "venduto", "servizio", "Roma (RM)"),
    ("Casa senza comune", "Case e soggiorni", "attivo", "servizio", "dietro la stazione"),
    ("Idraulico", "Lavoro e servizi", "attivo", "servizio", "Torino (TO)"),
    ("Lezioni di chitarra", "Lezioni e corsi", "attivo", "servizio", "Torino (TO)"),
    ("Divano", "Casa e giardino", "attivo", "ritiro", "Milano (MI)"),
    ("Libro raro", "Libri e media", "attivo", "spedizione", "Roma (RM)"),
]


def semina():
    con = SRV.db()
    con.execute("DELETE FROM annunci")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username,negozio,"
                "registrato) VALUES(222,'La Bottega','labottega',"
                "'neg22222',1)")
    for n, (tit, cat, stato, consegna, zona) in enumerate(CATALOGO):
        lat, lon = SRV.coordinate_da_zona(zona)
        con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
            "regione,lat,lon) VALUES(222,?,'',10000,?,?,?,?,?,1,'sats','buono',"
            "?,?,?)",
            (tit, cat, zona, stato, 100 + n, consegna,
             SRV.regione_da_zona(zona), lat, lon))
    con.commit()
    con.close()


def vetrina(**extra):
    """La rotta vera, chiamata come la chiamerebbe FastAPI."""
    return asyncio.run(SRV.lista_annunci(
        q=extra.pop("q", ""), limit=extra.pop("limit", 30),
        cursore=extra.pop("cursore", ""), cat="", ordina="", prezzo_min=0,
        prezzo_max=0, valuta_filtro="sats", regione="",
        sezione=extra.pop("sezione", ""), comune="",
        x_tg_init_data="", barattolo_sessione="", **extra))


def ids_di(*titoli):
    con = SRV.db()
    try:
        return sorted(r[0] for r in con.execute(
            "SELECT id FROM annunci WHERE titolo IN (%s)"
            % ",".join("?" * len(titoli)), titoli))
    finally:
        con.close()


def punti(r):
    m = r.get("mappa_sezione")
    return None if m is None else sorted(
        [p[2], sorted(p[3])] for p in m["punti"])


def main():
    db = avvio()
    print(f"Database usa-e-getta: {db}")
    semina()

    print("\n[la leva nasce accesa, la busta del B&B]")
    prova("SEZIONI_MAPPA e' accesa senza riga nel config", True,
          SRV.SEZIONI_MAPPA)
    r = vetrina(sezione="bnb")
    prova("il B&B porta i comuni delle sue case attive, coi loro id "
          "(niente venduta, niente Market, niente altre sezioni)",
          [["Milano (MI)", ids_di("Stanza in centro", "Baita")],
           ["Sanremo (IM)", ids_di("Casa al mare")]], punti(r))
    prova("...e la casa con una zona che non e' un comune si conta in "
          "`senza`, senza punto", 1, (r.get("mappa_sezione") or {}).get("senza"))
    lat, lon = SRV.coordinate_da_zona("Milano (MI)")
    tutti = (r.get("mappa_sezione") or {}).get("punti") or []
    m = ([p for p in tutti if p[2] == "Milano (MI)"] or [[None, None]])[0]
    prova("il punto e' il centro del comune del dizionario, a due decimali",
          [round(lat, 2), round(lon, 2)], m[:2])
    prova("la busta non porta prezzi ne' indirizzi: solo lat, lon, nome, id",
          [4], sorted({len(p) for p in tutti}))

    print("\n[Lavoro, la ricerca, le pagine]")
    r = vetrina(sezione="lavoro")
    prova("Lavoro porta i suoi servizi", [["Torino (TO)", ids_di(
        "Idraulico", "Lezioni di chitarra")]], punti(r))
    r = vetrina(sezione="bnb", q="baita")
    prova("la mappa segue la ricerca, come l'elenco",
          [["Milano (MI)", ids_di("Baita")]], punti(r))
    r1 = vetrina(sezione="bnb", limit=1)
    r2 = vetrina(sezione="bnb", limit=1, cursore=r1["cursore"] or "x")
    prova("la prima pagina porta TUTTI i punti anche se l'elenco ne ha uno",
          3, sum(len(p[3]) for p in (r1.get("mappa_sezione") or {}).get("punti", [])))
    prova("le pagine dopo la prima: niente chiave", False,
          "mappa_sezione" in r2)
    for sez in ("libri", "motori", "gift", "market", ""):
        prova(f"«{sez or 'vetrina'}»: niente mappa delle sezioni", False,
              "mappa_sezione" in vetrina(sezione=sez))

    print("\n[chi non vede le sezioni, la leva spenta]")
    SRV.MACRO_SEZIONI_SOLO_ADMIN = True
    try:
        prova("sezioni ai soli moderatori: l'anonimo non ha la mappa (la "
              "WHERE non e' quella della sezione)", False,
              "mappa_sezione" in vetrina(sezione="bnb"))
    finally:
        SRV.MACRO_SEZIONI_SOLO_ADMIN = False
    SRV.SEZIONI_MAPPA = False
    try:
        r = vetrina(sezione="bnb")
        prova("a leva spenta la busta e' quella di ieri", False,
              "mappa_sezione" in r)
        prova("...e l'elenco resta quello", 4, len(r["annunci"]))
    finally:
        SRV.SEZIONI_MAPPA = True
    prova("controprova: riaccesa, la chiave torna", True,
          "mappa_sezione" in vetrina(sezione="bnb"))

    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
