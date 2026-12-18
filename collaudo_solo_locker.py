# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI «SPEDISCO SOLO AL LOCKER / PUNTO DI RITIRO» E
DELL'AVVISO DELL'ESTERO COPIATO (8 dic 2026, cantiere solo-locker).

DA DOVE NASCE. Un venditore credeva di aver pubblicato «solo InPost» e
si e' ritrovato la spedizione a un indirizzo aperta, e l'estero allo
stesso prezzo. Non era un guasto: la casa e' sempre aperta (18 set), il
locker era solo una strada IN PIU', e la migrazione A delle zone (17
set) aveva copiato il costo di casa su tutti i continenti. Ma la frase
«solo al locker» il form non la sapeva dire. Adesso si'.

`prove.py` fa girare i giudici puri. Qui gira la cosa VERA — database,
rotte, preventivo, cassa — e si risponde a queste domande:

  · pubblicare con la spunta scrive la colonna, butta l'estero e la
    tariffa punto a parte, e il costo di casa resta (e' quello del
    locker); senza la spunta tutto come ieri;
  · il preventivo, in Italia, offre la SOLA via punto; all'estero la
    casa e' spenta col motivo; senza la spunta tornano casa e punto;
  · la cassa dice no alla via casa con la frase giusta, e la via punto
    passa la porta (si ferma piu' avanti, dove LNbits non c'e');
  · nel carrello basta un annuncio «solo al locker» a chiudere la casa;
  · se il venditore toglie InPost dal Profilo la casa RIAPRE: un
    annuncio che non si compra da nessuna parte e' peggio;
  · la Modifica senza la chiave CONSERVA la spunta (il client di ieri),
    con la chiave a 0 la toglie, e su un ritiro non resta accesa;
  · l'asta non la prende mai;
  · l'avviso dell'estero: chi riceve e chi no, il timbro che non lo fa
    ripartire, la leva spenta e il collaudo che non mandano niente;
  · (16 dic 2026) il filtro «Come lo ricevi» della vetrina: «A un
    indirizzo» e «Al locker o punto di ritiro» dicono le stesse strade
    che offre la cassa — la spunta viva o no, la rete di punti fra i
    corrieri (anche la colonna singolare di ieri), la casa chiusa.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. Le notifiche si registrano invece di partire,
LNbits non risponde: gira senza rete e senza chiavi.

USO:  python collaudo_solo_locker.py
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
DETTI = []      # (a chi, testo, bottone)
FOTO = "data:image/jpeg;base64,"   # riempita in avvio() con una foto vera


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
    tmp = tempfile.mkdtemp(prefix="barattolo-solo-locker-")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    # (18 dic 2026) i punti di ritiro di qui sono testi di prova: il
    # controllo dei punti InPost veri ha il suo (collaudo_inpost_punti)
    cfg.INPOST_PUNTI_ATTIVO = False
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = os.path.join(tmp, "usa-e-getta.db")
    # la leva dell'avviso NON si scrive qui apposta: deve nascere ACCESA
    # dal default del codice, ed e' una delle cose da provare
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

    async def fattura_di_cartone(*a, **k):
        # arrivare fin qui vuol dire aver passato OGNI porta della cassa
        raise server.HTTPException(599, "FATTURA")

    server.cambio_btc_eur = cambio_finto
    server.crea_invoice_escrow = fattura_di_cartone
    server.notifica = detta
    server.moderazione_ai = ai_finta
    server.moderazione_ai_lotto = lotto_finto
    for nome in ("notifica_admin", "annuncio_su_nostr", "premia_distintivi",
                 "premia_xp", "avvisa_contatto_mancante",
                 "polso_ordini_admin", "promo_venduto"):
        setattr(server, nome, zitto)
    server.accoda_promo = lambda *a, **k: None
    server.accoda_match = lambda *a, **k: None
    con = server.db()
    for chi in (111, 222, 333):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                    "registrato) VALUES(?,?,?,1)", (chi, f"U{chi}", f"neg{chi}"))
    con.commit()
    con.close()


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


def corrieri(lista, chi=222):
    come(chi)
    return chiama(SRV.scegli_spedizioniere, {"spedizionieri": list(lista)},
                  None)


_n = [0]


def pubblica(extra, chi=222):
    """Un titolo NUOVO a ogni pubblicazione: lo stesso titolo entro
    FINESTRA_ANTIDOPPIONE secondi torna l'annuncio di prima."""
    come(chi)
    _n[0] += 1
    corpo = {"titolo": f"Tastiera meccanica {_n[0]}", "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Torino (TO)",
             "descrizione": "Come nuova", "consegna": "spedizione",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             "foto": [FOTO], **extra}
    codice, r = chiama(SRV.pubblica, corpo, None)
    return codice, (r["id"] if codice == 200 else r)


def modifica(aid, extra, chi=222):
    come(chi)
    corpo = {"titolo": riga(aid)["titolo"], "prezzo_sats": 30000,
             "categoria": "Altro", "zona": "Torino (TO)",
             "descrizione": "Come nuova", "consegna": "spedizione",
             "spedizione_sats": 2000, "quantita": 3, "condizione": "buono",
             **extra}
    return chiama(SRV.modifica_annuncio, corpo, aid, None)


def riga(aid):
    con = SRV.db()
    r = con.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    con.close()
    return dict(r)


def vie(aid, paese=""):
    come(111)
    corpo = {"annuncio_id": aid, "quantita": 1, "offerta_id": 0}
    if paese:
        corpo["paese"] = paese
    codice, p = chiama(SRV.preventivo_ordine, corpo, None)
    if codice != 200:
        return codice, p
    return [(s["via"], bool(s.get("zona_non_offerta")))
            for s in p["strade"]]


def vie_set(ids):
    come(111)
    codice, p = chiama(SRV.preventivo_ordine,
                       {"righe": [{"annuncio_id": a, "quantita": 1}
                                  for a in ids]}, None)
    return [s["via"] for s in p["strade"]] if codice == 200 else (codice, p)


def compra(aid, via):
    come(111)
    return chiama(SRV.compra, {"annuncio_id": aid, "quantita": 1,
                               "consegna": "spedizione",
                               "spedizione_via": via}, None)


def compra_set(ids, via):
    come(111)
    return chiama(SRV.compra, {"righe": [{"annuncio_id": a, "quantita": 1}
                                         for a in ids],
                               "consegna": "spedizione",
                               "spedizione_via": via}, None)


ESTERO = {"eu": {"sats": 9000}, "asia": {"sats": 20000}}


# ---------------------------------------------------------------
def collaudo_pubblica():
    print("\n[pubblicare: la spunta, l'estero, la tariffa punto]")
    corrieri(["InPost"])
    codice, aid = pubblica({"solo_punto": 1, "spedizione_zone": ESTERO,
                            "spedizione_punto_sats": 1500,
                            "spedizione_punto_dichiarata": 1})
    r = riga(aid)
    prova("con la spunta si pubblica e la colonna dice 1", (200, 1),
          (codice, r["solo_punto"]))
    prova("...l'estero non resta: nella mappa la sola casa, col suo costo",
          {"dom": {"sats": 2000, "eur": 0.0}}, json.loads(r["spedizione_zone"]))
    prova("...la tariffa punto a parte non resta: il costo di casa E' "
          "quello del locker", (0, 0, 2000),
          (r["spedizione_punto_dichiarata"], r["spedizione_punto_sats"],
           r["spedizione_sats"]))
    codice, bid = pubblica({"spedizione_zone": ESTERO})
    r = riga(bid)
    prova("senza la spunta tutto come ieri: 0 e l'estero resta",
          (200, 0, ["asia", "dom", "eu"]),
          (codice, r["solo_punto"], sorted(json.loads(r["spedizione_zone"]))))
    codice, cid = pubblica({"solo_punto": 1, "consegna": "ritiro"})
    prova("sul solo ritiro la spunta non ha un posto: resta 0", (200, 0),
          (codice, riga(cid)["solo_punto"]))
    codice, did = pubblica({"solo_punto": 1, "non_spedisco_casa": 1,
                            "spedizione_zone": ESTERO})
    prova("insieme a «non spedisco in Italia» vince la spunta piu' vecchia",
          (200, 0, 1), (codice, riga(did)["solo_punto"],
                        riga(did)["non_spedisce_casa"]))
    return aid, bid


def collaudo_cassa(aid, bid):
    print("\n[il preventivo e la cassa]")
    prova("in Italia la sola via punto, viva", [("punto", False)], vie(aid))
    prova("all'estero la casa spenta col motivo, e niente locker",
          [("casa", True)], vie(aid, "DE"))
    prova("l'annuncio senza spunta: casa e punto, come ieri",
          [("casa", False), ("punto", False)], vie(bid))
    prova("...e all'estero spedisce", [("casa", False)], vie(bid, "DE"))
    prova("la cassa dice no alla via casa, con la frase giusta",
          (400, SRV.MSG_SOLO_PUNTI), compra(aid, "casa"))
    codice, detto = compra(aid, "punto")
    prova("la via punto passa la porta (si ferma piu' avanti, per altro)",
          True, detto != SRV.MSG_SOLO_PUNTI)
    codice, detto = compra(bid, "casa")
    prova("l'annuncio senza spunta: la via casa passa la porta", True,
          detto != SRV.MSG_SOLO_PUNTI)
    prova("nel carrello basta un annuncio «solo al locker» a chiudere la casa",
          ["punto"], vie_set([aid, bid]))
    prova("...e la cassa del carrello dice no alla casa",
          (400, SRV.MSG_SOLO_PUNTI), compra_set([aid, bid], "casa"))
    print("\n[il venditore toglie InPost: la casa riapre]")
    corrieri([])
    prova("senza una rete di punti torna la sola casa, viva",
          [("casa", False)], vie(aid))
    codice, detto = compra(aid, "casa")
    prova("...e la cassa non dice piu' «solo al locker»", True,
          detto != SRV.MSG_SOLO_PUNTI)
    prova("...l'estero resta chiuso (la mappa non ce l'ha piu')",
          [("casa", True)], vie(aid, "DE"))
    corrieri(["InPost"])


def vetrina(**filtri):
    """Gli id della vetrina VERA (`/api/listings`), da anonimo, col
    filtro chiesto. Senza il tetto per venditore: qui conta chi entra,
    non quante card per negozio."""
    async def giro():
        r = await SRV.lista_annunci(x_tg_init_data="", barattolo_sessione="",
                                    limit=100, **filtri)
        return sorted(a["id"] for a in r["annunci"])
    return asyncio.run(giro())


def collaudo_filtro(aid, bid):
    """IL FILTRO «COME LO RICEVI» (16 dic 2026, richiesta di Andrea:
    «filtrabili per chi vuole indirizzo, locker, punto di ritiro o
    no»). Le due voci della spedizione sono le strade della cassa:
    qui si confrontano col preventivo, annuncio per annuncio."""
    print("\n[il filtro «Come lo ricevi»]")
    SRV.VETRINA_PER_VENDITORE = 0
    con = SRV.db()
    ids = {r["id"]: r for r in con.execute(
        "SELECT id, consegna, non_spedisce_casa, solo_punto FROM annunci "
        "WHERE stato='attivo' AND venditore_id=222").fetchall()}
    con.close()
    ritiro = [i for i, r in ids.items() if r["consegna"] == "ritiro"]
    no_casa = [i for i, r in ids.items() if r["non_spedisce_casa"]]
    prova("i quattro di collaudo_pubblica sono in vetrina", True,
          {aid, bid} <= set(ids) and len(ritiro) == 1 and len(no_casa) == 1)
    # 333: aveva InPost quando ha pubblicato «solo al locker», poi l'ha
    # tolto dal Profilo — la spunta resta in colonna ma non e' viva
    corrieri(["InPost"], 333)
    codice, eid = pubblica({"solo_punto": 1}, chi=333)
    corrieri(["BRT"], 333)
    prova("...333 ha la spunta in colonna e la cassa gli offre la casa",
          (200, 1, [("casa", False)]),
          (codice, riga(eid)["solo_punto"], vie(eid)))
    # 444: il dato di IERI, la sola colonna singolare (Poste Italiane)
    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "spedizioniere,spedizionieri) VALUES(444,'U444','neg444',1,"
                "'Poste Italiane','')")
    con.commit()
    con.close()
    codice, fid = pubblica({}, chi=444)
    prova("...444 (solo la colonna di ieri) ha casa e punto alla cassa",
          (200, [("casa", False), ("punto", False)]), (codice, vie(fid)))
    indirizzo = vetrina(solo_indirizzo=1)
    locker = vetrina(solo_locker=1)
    prova("«A un indirizzo»: chi spedisce a casa senza spunta viva",
          sorted([bid, eid, fid]), indirizzo)
    prova("«Al locker o punto di ritiro»: chi ha una rete di punti",
          sorted([aid, bid, fid]), locker)
    prova("ogni annuncio sta dove la cassa gli offre la strada",
          [], [i for i in (aid, bid, eid, fid)
               if (i in indirizzo) != (("casa", False) in vie(i))
               or (i in locker) != (("punto", False) in vie(i))])
    prova("il ritiro e «non spedisco in Italia» in nessuna delle due",
          [], [i for i in ritiro + no_casa if i in indirizzo or i in locker])
    prova("il valore sconosciuto non filtra niente, e senza filtro tutti",
          ("", []), SRV.sql_ricevi("boh"))
    # il gate della rete di casa: coi punti spenti «Barattolo» non vale
    con = SRV.db()
    con.execute("UPDATE utenti SET spedizionieri='|Barattolo|' "
                "WHERE tg_id=333")
    con.commit()
    con.close()
    prova("la rete di casa a punti spenti non porta al locker",
          False, eid in vetrina(solo_locker=1))
    corrieri(["BRT"], 333)


def collaudo_modifica(aid):
    print("\n[la Modifica]")
    codice, _ = modifica(aid, {"spedizione_sats": 2500})
    r = riga(aid)
    prova("senza la chiave (il client di ieri) la spunta resta", (200, 1),
          (codice, r["solo_punto"]))
    codice, _ = modifica(aid, {"spedizione_zone": ESTERO})
    prova("...e anche se manda l'estero, non entra",
          ["dom"], sorted(json.loads(riga(aid)["spedizione_zone"])))
    codice, _ = modifica(aid, {"solo_punto": 0, "spedizione_zone": ESTERO})
    r = riga(aid)
    prova("con la chiave a 0 la spunta si toglie e l'estero torna scrivibile",
          (200, 0, ["asia", "dom", "eu"]),
          (codice, r["solo_punto"], sorted(json.loads(r["spedizione_zone"]))))
    prova("...e il preventivo riapre la casa", [("casa", False),
                                               ("punto", False)], vie(aid))
    codice, _ = modifica(aid, {"solo_punto": 1})
    prova("riaccesa", (200, 1), (codice, riga(aid)["solo_punto"]))
    # (8 dic 2026, revisione della promozione) tolto InPost dal Profilo
    # la spunta nel form non si vede e la chiave non parte: la Modifica
    # non deve buttare in silenzio l'estero che il venditore scrive
    corrieri([])
    codice, _ = modifica(aid, {"spedizione_zone": ESTERO})
    r = riga(aid)
    prova("senza una rete di punti la Modifica spegne la spunta e l'estero "
          "scritto entra", (200, 0, ["asia", "dom", "eu"]),
          (codice, r["solo_punto"], sorted(json.loads(r["spedizione_zone"]))))
    corrieri(["InPost"])
    codice, _ = modifica(aid, {"solo_punto": 1})
    prova("...rimessa la rete, si riaccende", (200, 1),
          (codice, riga(aid)["solo_punto"]))
    codice, _ = modifica(aid, {"consegna": "ritiro"})
    prova("passato al solo ritiro, la spunta conservata non resta accesa",
          (200, 0), (codice, riga(aid)["solo_punto"]))


def collaudo_asta():
    print("\n[l'asta]")
    SRV.ASTA_ABILITATA = True
    codice, aid = pubblica({"solo_punto": 1, "quantita": 1,
                            "asta": {"durata_minuti": 10}})
    prova("l'asta si pubblica e non prende mai la spunta", (200, True, 0),
          (codice, bool(codice == 200 and riga(aid)["asta_base_sats"]),
           riga(aid)["solo_punto"] if codice == 200 else None))


def semina_vecchio(venditore, titolo, zone, creato=1_700_000_000, **extra):
    con = SRV.db()
    cols = {"venditore_id": venditore, "titolo": titolo,
            "descrizione": "di settembre", "prezzo_sats": 30000,
            "categoria": "Altro", "zona": "Torino (TO)", "stato": "attivo",
            "creato": creato, "consegna": "spedizione", "quantita": 1,
            "valuta": "sats", "condizione": "buono", "spedizione_sats": 3000,
            "spedizione_zone": json.dumps(zone), **extra}
    cur = con.execute(
        f"INSERT INTO annunci({','.join(cols)}) "
        f"VALUES({','.join('?' * len(cols))})", tuple(cols.values()))
    con.commit()
    aid = cur.lastrowid
    con.close()
    return aid


def migrata(sats=3000):
    return {z: {"sats": sats, "eur": 0.0} for z in SRV.ZONE_SPEDIZIONE}


def collaudo_avviso():
    print("\n[l'avviso dell'estero copiato]")
    con = SRV.db()
    con.execute("DELETE FROM annunci")
    con.commit()
    con.close()
    tutte = migrata()
    a1 = semina_vecchio(222, "Lampada <b>&</b>", tutte)
    a2 = semina_vecchio(222, "Radio", tutte)
    # il costo standard del 24 set ha riscritto la casa: migrato lo stesso
    a3 = semina_vecchio(333, "Sedia", {**migrata(3000),
                                       "dom": {"sats": 5000, "eur": 0.0}},
                        spedizione_sats=5000)
    # non ricevono: un continente svuotato, nato dopo, non piu' attivo,
    # da Nostr, «non spedisco in Italia», solo ritiro
    senza_asia = {z: v for z, v in tutte.items() if z != "asia"}
    semina_vecchio(111, "Svuotata", senza_asia)
    # tutte e sette ci sono, ma a cifre diverse: l'ha scritte il venditore
    semina_vecchio(111, "Prezzi suoi", {**tutte,
                                        "eu": {"sats": 9000, "eur": 0.0}})
    semina_vecchio(111, "Nata dopo", tutte,
                   creato=SRV.ZONE_MIGRATE_PRIMA_DI + 10)
    semina_vecchio(111, "Venduta", tutte, stato="venduto")
    semina_vecchio(111, "Da Nostr", tutte, contatto_nostr="npub1finta")
    semina_vecchio(111, "Chiusa in casa", tutte, non_spedisce_casa=1)
    semina_vecchio(111, "A mano", tutte, consegna="ritiro")
    con = SRV.db()
    chi = SRV.destinatari_avviso_estero(con)
    con.close()
    prova("ricevono solo i venditori con l'estero come l'ha lasciato la "
          "migrazione", {222: [a1, a2], 333: [a3]},
          {k: [r[0] for r in v] for k, v in chi.items()})
    prova("la leva nasce ACCESA dal codice", True, SRV.AVVISO_ESTERO_MIGRATO)

    # il giro vero, senza aspettare il minuto e senza MODALITA_COLLAUDO
    dormi_vero = asyncio.sleep
    compiti = []

    async def dormi(s, *a, **k):
        return await dormi_vero(0)

    def crea(c):
        compiti.append(c)

    async def giro():
        compiti.clear()
        SRV.asyncio.sleep = dormi
        vero_crea = SRV.asyncio.create_task
        SRV.asyncio.create_task = crea
        try:
            await SRV.avviso_estero_migrato()
            for c in compiti:
                await c
        finally:
            SRV.asyncio.sleep = dormi_vero
            SRV.asyncio.create_task = vero_crea

    SRV.MODALITA_COLLAUDO = True
    DETTI.clear()
    asyncio.run(giro())
    prova("in MODALITA_COLLAUDO non parte niente", ([], []),
          (DETTI, compiti))
    SRV.MODALITA_COLLAUDO = False
    SRV.PROVA_SOLO_IDS = {111}
    asyncio.run(giro())
    prova("...e nemmeno sul collaudo (PROVA_SOLO_IDS)", [], DETTI)
    SRV.PROVA_SOLO_IDS = set()
    SRV.AVVISO_ESTERO_MIGRATO = False
    asyncio.run(giro())
    prova("...ne' a leva spenta", [], DETTI)
    SRV.AVVISO_ESTERO_MIGRATO = True
    compiti.clear()
    asyncio.run(giro())
    prova("a leva accesa: un messaggio per venditore", [222, 333],
          sorted(c for c, _, _ in DETTI))
    testo = dict((c, t) for c, t, _ in DETTI)[222]
    prova("...coi titoli scappati per Telegram e il plurale", True,
          "Lampada &lt;b&gt;&amp;&lt;/b&gt;" in testo
          and "Hai 2 annunci" in testo and "• Radio" in testo)
    prova("...e il singolare per chi ne ha uno", True,
          "Hai 1 annuncio pubblicato" in dict(
              (c, t) for c, t, _ in DETTI)[333])
    prova("...col tasto sul primo annuncio",
          ("Apri l'annuncio", SRV.link_telegram("annuncio", a1)),
          dict((c, b) for c, _, b in DETTI)[222])
    con = SRV.db()
    timbro = con.execute("SELECT 1 FROM impostazioni WHERE chiave=?",
                         (SRV.TIMBRO_AVVISO_ESTERO,)).fetchone()
    con.close()
    prova("il timbro e' scritto", True, bool(timbro))
    DETTI.clear()
    compiti.clear()
    asyncio.run(giro())
    prova("al riavvio dopo non riparte", [], DETTI)
    SRV.MODALITA_COLLAUDO = True


def main():
    avvio()
    aid, bid = collaudo_pubblica()
    collaudo_cassa(aid, bid)
    collaudo_filtro(aid, bid)
    collaudo_modifica(aid)
    collaudo_asta()
    collaudo_avviso()
    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
