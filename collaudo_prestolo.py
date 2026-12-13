# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI PRESTOLO, IL PRESTITO DEI LIBRI (13 dic 2026, cantiere
prestolo; idea del «Bit Book Crossing» di Silvia, disegno e cinque scelte
approvati da Andrea).

IL CASO: un libro si presta come si vende. Chi lo prende blocca il VALORE
nel deposito di garanzia, tocca «📚 L'ho ricevuto» e da quel giorno ha i
giorni del prestito; «↩️ Restituisco» apre il reso di sempre, e quando
chi presta tocca «✅ Tornato com'era» i sats tornano a chi l'ha preso,
MENO la spedizione dell'andata e il costo del prestito (due pagamenti
dallo stesso deposito, la strada del «meno spese»). Se non torna, o «🛒
Lo tengo», i sats vanno a chi presta. Nessuno stato nuovo.

`prove.py` difende la forma; qui gira la STORIA sul SERVER VERO, con un
database usa-e-getta e il nodo di cartone del banco di casa
(`collaudo_lnbits_muto`): rotte, giudici, uscite e orologio veri.

Le domande a cui risponde:
  1. pubblicare un prestito: i no del giudice, e il sì;
  2. lo scaffale: «Prendi in prestito» e «Compra» non si mescolano;
  3. prendere in prestito: le strade che non c'entrano dicono di no, e il
     tetto dei prestiti in corso;
  4. IL GIRO INTERO con la spedizione: «ricevuto» (solo chi prende, solo
     a libro partito), la proroga, «Restituisco», il ritorno, e le due
     uscite che fanno ESATTAMENTE il deposito;
  5. la scadenza: i promemoria, e il libro che non torna diventa di chi
     l'ha preso — e mai prima;
  6. la grazia di chi ha toccato «Restituisco» a ridosso della scadenza;
  7. il ritiro a mano: niente corriere, a chi presta resta solo il costo;
  8. il libro mai segnato «ricevuto»: solleciti, poi i moderatori, e i
     sats fermi;
  9. «⚠️ Tornato rovinato»: la disputa, e nessun sat che si muove;
 10. «🛒 Lo tengo»: i sats a chi presta, con le parole giuste;
 11. dove rimandarlo lo vede solo chi deve.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco). Nessuna rete,
nessuna chiave.

USO:  python collaudo_prestolo.py
"""

import json
import os
import asyncio
import time

import collaudo_lnbits_muto as banco
from prove import bolt11_finta

prova = banco.prova
SRV = None

PREZZO, SPED, COSTO = 30_000, 6_000, 500
TOTALE = PREZZO + SPED
RITORNO = "Locker InPost Bologna Stazione BOL01M"
CASA = {"nome": "Mario Rossi", "via": "Via Garibaldi 17", "cap": "27100",
        "citta": "Pavia", "provincia": "PV", "telefono": "3330000000"}
A_COMPRA, A_VENDE = "compra@wallet.tld", "vende@wallet.tld"
GIORNO = 86400

FATTURE = {}
CHIESTE = []          # (a chi, sats, esito) di ogni richiesta di PAGAMENTO
_coniate = [0]


def fattura(chi, sats):
    _coniate[0] += 1
    b = bolt11_finta(sats, 3600, int(time.time()), phash=700 + _coniate[0])
    FATTURE[b] = {"chi": chi, "sats": sats}
    return b


def uscite():
    return [(c, s) for c, s, e in CHIESTE if e == "success"]


def alza(nome, fn, codice, dentro=""):
    try:
        fn()
    except Exception as e:
        cod = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        ok = cod == codice and ((not dentro) or dentro.lower() in testo.lower())
        prova(nome, (codice, True), (cod, ok))
        if not ok:
            print(f"      testo: {testo!r}")
        return
    prova(nome, codice, "nessun rifiuto")


def avvio():
    global SRV
    banco.avvio()
    SRV = banco.SRV

    async def fattura_da_address(addr, sats):
        return fattura("compratore" if addr == A_COMPRA else "venditore",
                       sats)

    async def zitto(*a, **k):
        return None

    SRV.invoice_da_ln_address = fattura_da_address
    SRV.annuncio_su_nostr = zitto
    SRV.promo_venduto = zitto

    vero_post = banco._FintoHttpx.AsyncClient.post

    async def post(self, url, **kw):
        j = kw.get("json") or {}
        b = j.get("data") or j.get("bolt11") or ""
        if b in FATTURE:
            banco.NODO["sats"] = FATTURE[b]["sats"]
            banco.NODO["esito"] = "success"
            if "decode" not in url:
                CHIESTE.append((FATTURE[b]["chi"], FATTURE[b]["sats"],
                                "success"))
        return await vero_post(self, url, **kw)

    banco._FintoHttpx.AsyncClient.post = post


def db_esegui(sql, *args):
    con = SRV.db()
    con.execute(sql, args)
    con.commit()
    con.close()


def db_uno(sql, *args):
    con = SRV.db()
    r = con.execute(sql, args).fetchone()
    con.close()
    return r


def libro(titolo, consegna="spedizione", ritorno=RITORNO, costo=COSTO,
          prestito=True, categoria="Libri e media"):
    """Un annuncio del prestito, scritto come lo scrive `pubblica`: la
    riga e poi `_salva_prestito_annuncio` (il giudice si prova a parte,
    nella scena 1)."""
    con = SRV.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,quantita_max,"
        "valuta,condizione,spedizione_sats) VALUES(222,?,'desc',?,?,"
        "'Bologna (BO)','attivo',?,?,1,1,'sats','buono',?)",
        (titolo, PREZZO, categoria, int(time.time()), consegna,
         SPED if consegna != "ritiro" else 0))
    aid = cur.lastrowid
    if prestito:
        SRV._salva_prestito_annuncio(con, aid, 222,
                                     {"costo": costo, "ritorno": ritorno})
    con.commit()
    con.close()
    return aid


def semina():
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci", "rimborsi_asta",
              "payout_passi", "payout_tentati", "prestito_ritorni"):
        try:
            con.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address,spedizionieri,spedizioniere) VALUES(222,'Silvia',"
                "'neg22222',1,?,'|InPost|','InPost')", (A_VENDE,))
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(111,'Marco','neg11111',1,?)", (A_COMPRA,))
    con.commit()
    con.close()
    FATTURE.clear()
    CHIESTE.clear()
    banco.PAGAMENTI.clear()
    banco.USCITE.clear()
    banco.NODO.update(codice=200, esito="success")


def prendi(aid, corpo=None):
    """Il prestito preso dai percorsi veri: l'acquisto e l'incasso
    (`_incassa_ordine`). Torna l'id dell'ordine, a 'locked'."""
    banco.come(111)
    corpo = corpo or {"consegna": "spedizione", "spedizione_via": "casa",
                      "indirizzo": dict(CASA), "indirizzo_confermato": True}
    c = banco.chiama(SRV.compra, None,
                     corpo=dict(corpo, annuncio_id=aid, quantita=1))
    oid = c["ordine_id"]
    banco.chiama(SRV._incassa_ordine, oid)
    return oid


def spedito(oid, giorni_fa=1):
    db_esegui("UPDATE ordini SET stato='shipped', corriere='BRT', "
              "tracking='BRT001', spedito_il=? WHERE id=?",
              int(time.time()) - giorni_fa * GIORNO, oid)


def ricevuto(oid):
    banco.come(111)
    return banco.chiama(SRV.prestito_ricevuto, oid, "", "")


def restituisco(oid):
    banco.come(111)
    return banco.chiama(SRV.prestito_restituisco, oid, "", "")


def info(oid, chi):
    banco.come(chi)
    return SRV.info_prestito(oid, "", "")


def giro():
    banco.DETTO.clear()
    banco.AVVISI.clear()
    asyncio.run(SRV.giro_prestiti())


def detti_a(chi):
    return " || ".join(t for c, t in banco.DETTO if c == chi)


def stato(oid):
    return banco.riga(oid)["stato"]


# ---------------------------------------------------------------
def scena_giudice():
    print("\n── 1. PUBBLICARE UN PRESTITO: I NO E IL SÌ ──")

    def giudica(d, categoria="Libri e media", consegna="spedizione",
                anche_dig=0, asta=False, palio=None, abbonamento=0,
                varianti=None, prezzo=PREZZO):
        return asyncio.run(SRV.prestito_da_payload(
            d, categoria, consegna, anche_dig, asta, palio, abbonamento,
            varianti, "sats", prezzo, 0))

    ok = {"prestito": True, "prestito_ritorno": RITORNO,
          "prestito_costo_sats": COSTO}
    prova("senza la spunta non e' un prestito", None, giudica({}))
    prova("con la spunta: costo e dove rimandarlo",
          {"costo": COSTO, "ritorno": RITORNO}, giudica(dict(ok)))
    alza("fuori da «Libri e media» no", lambda: giudica(
        dict(ok), categoria="Elettronica"), 400, "Libri e media")
    alza("il codice online no", lambda: giudica(
        dict(ok), consegna="digitale"), 400, "spedisce")
    alza("...nemmeno accanto alla spedizione", lambda: giudica(
        dict(ok), anche_dig=1), 400, "spedisce")
    alza("l'asta no", lambda: giudica(dict(ok), asta=True), 400, "asta")
    alza("il palio no", lambda: giudica(dict(ok), palio={}), 400, "palio")
    alza("le varianti no", lambda: giudica(dict(ok), varianti=["a"]), 400,
         "libro solo")
    alza("con la spedizione dove rimandarlo e' obbligatorio", lambda: giudica(
        {"prestito": True}), 400, "rimandano")
    prova("...col solo ritiro a mano no", {"costo": 0, "ritorno": ""},
          giudica({"prestito": True}, consegna="ritiro"))
    # il cambio del banco: 100.000 €/BTC, quindi 1.000 sats = 1 €
    alza("sopra i 50 € di valore no", lambda: giudica(dict(ok), prezzo=60_000),
         400, "50")
    alza("il costo del prestito mai sopra meta' del valore", lambda: giudica(
        dict(ok, prestito_costo_sats=PREZZO // 2 + 1)), 400, "massimo")
    alza("...e mai sopra il tetto fisso", lambda: giudica(
        dict(ok, prestito_costo_sats=SRV.PRESTITO_COSTO_MAX_SATS + 1)), 400,
        "massimo")
    prova("un costo negativo o storto vale zero", (0, 0),
          (giudica(dict(ok, prestito_costo_sats=-5))["costo"],
           giudica(dict(ok, prestito_costo_sats="tre"))["costo"]))
    leva = SRV.PRESTOLO_ATTIVO
    SRV.PRESTOLO_ATTIVO = False
    alza("a leva spenta non nasce", lambda: giudica(dict(ok)), 400, "pausa")
    SRV.PRESTOLO_ATTIVO = leva


def scena_scaffale():
    print("\n── 2. LO SCAFFALE: PRESTITO E VENDITA NON SI MESCOLANO ──")
    semina()
    p = libro("Il nome della rosa")
    v = libro("Il Gattopardo", prestito=False)
    banco.come(111)

    def ids(prestito):
        r = asyncio.run(SRV.lista_annunci(
            cat="Libri e media", limit=30, prestito=prestito,
            x_tg_init_data="", barattolo_sessione=""))
        return sorted(a["id"] for a in (r.get("annunci") or []))
    prova("«Prendi in prestito» mostra solo i prestiti", [p], ids("1"))
    prova("«Compra» solo le vendite", [v], ids("0"))
    prova("senza filtro ci sono tutti e due", sorted([p, v]), ids(""))
    r = asyncio.run(SRV.lista_annunci(cat="Libri e media", limit=30,
                                      x_tg_init_data="",
                                      barattolo_sessione=""))
    prova("la busta dice la leva e i giorni", (True, SRV.PRESTITO_GIORNI),
          (r.get("prestolo"), r.get("prestito_giorni")))
    riga = [a for a in r["annunci"] if a["id"] == p][0]
    prova("la vetrina porta il prestito e il costo, MAI dove rimandarlo",
          (1, COSTO, False),
          (riga.get("prestito"), riga.get("prestito_costo_sats"),
           any(RITORNO in str(x) for x in riga.values())))
    prova("...e il libro libero non e' fuori", (False, 0),
          (riga.get("prestito_fuori"), riga.get("prestito_torna")))

    def card(aid, prestito="1"):
        r = asyncio.run(SRV.lista_annunci(
            cat="Libri e media", limit=30, prestito=prestito,
            x_tg_init_data="", barattolo_sessione=""))
        return [a for a in r.get("annunci") or [] if a["id"] == aid]
    oid = prendi(p)
    prova("PRESO, il libro resta su «Prendi in prestito» (timbro «torna "
          "entro»), ancora senza giorno", [(True, 0)],
          [(a["prestito_fuori"], a["prestito_torna"]) for a in card(p)])
    spedito(oid)
    ricevuto(oid)
    scade = banco.riga(oid)["prestito_scade_il"]
    c = card(p)
    prova("...dal «ricevuto» porta il giorno in cui torna", [(True, scade)],
          [(a["prestito_fuori"], a["prestito_torna"]) for a in c])
    prova("...e MAI chi l'ha preso", False,
          any(x in (111, "111", "U111", "u111") for a in c
              for k, x in a.items() if k != "id"))
    prova("fuori da «Prendi in prestito» non compare altrove", [],
          card(p, "0") + card(p, ""))
    banco.come(111)
    banco.chiama(SRV.conferma_ricezione, oid, "", "")
    prova("tenuto («Lo tengo»), esce dallo scaffale", [], card(p))
    # una fattura viva e' un posto preso: il «creato» conta fra i
    # prestiti in corso di chi prende (13 dic 2026: una seconda tupla
    # con lo stesso nome l'aveva tolto in silenzio)
    db_esegui("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
              "stato, prestito, creato) VALUES(?,?,?,?,1,?)",
              p, 444, 222, "creato", int(time.time()))
    con = SRV.db()
    prova("il prestito ancora da pagare conta fra quelli in corso", 1,
          SRV.prestiti_in_corso(con, 444))
    con.close()
    db_esegui("DELETE FROM ordini WHERE compratore_id=444")


def scena_prendere():
    print("\n── 3. PRENDERE IN PRESTITO: I NO ──")
    semina()
    aid = libro("Siddharta")
    base = {"consegna": "spedizione", "spedizione_via": "casa",
            "indirizzo": dict(CASA), "indirizzo_confermato": True,
            "annuncio_id": aid, "quantita": 1}
    banco.come(111)
    for nome, extra, dentro in (
            ("on-chain no", {"metodo": "onchain"}, "on-chain"),
            ("un codice sconto no", {"codice_sconto": "LIBRI10"}, "codice"),
            ("un'offerta no", {"offerta_id": 7}, "offerta")):
        alza(nome, lambda e=extra: banco.chiama(
            SRV.compra, None, corpo=dict(base, **e)), 400, dentro)
    # $₿aratto: la sua porta e' chiusa nel banco, quindi il giudice si
    # chiama da solo, sulla riga vera dell'annuncio
    con = SRV.db()
    a = con.execute("SELECT * FROM annunci WHERE id=?", (aid,)).fetchone()
    alza("$₿aratto no", lambda: SRV.guardia_prestito_compra(
        con, a, 111, {"metodo": "giroconto"}), 400, "$₿aratto")
    # tre prestiti in corso: il quarto no
    for i in range(SRV.PRESTITO_MAX_IN_CORSO):
        db_esegui("INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,"
                  "stato,prezzo_sats,creato,prestito) VALUES(?,111,222,"
                  "'delivered',1000,?,1)", aid, int(time.time()))
    alza(f"col {SRV.PRESTITO_MAX_IN_CORSO + 1}° prestito in corso no",
         lambda: banco.chiama(SRV.compra, None, corpo=dict(base)), 400,
         "restituiscine")
    db_esegui("UPDATE ordini SET stato='refunded' WHERE prestito=1")
    oid = prendi(aid)
    o = banco.riga(oid)
    prova("l'ordine nasce prestito, coi giorni e il costo di adesso",
          (1, SRV.PRESTITO_GIORNI, COSTO, "locked", TOTALE),
          (o["prestito"], o["prestito_giorni"], o["prestito_costo_sats"],
           o["stato"], o["prezzo_sats"]))


def scena_giro_intero():
    print("\n── 4. IL GIRO INTERO, CON LA SPEDIZIONE ──")
    semina()
    aid = libro("Il barone rampante")
    oid = prendi(aid)
    alza("«ricevuto» prima che parta: no", lambda: ricevuto(oid), 400,
         "non è ancora partito")
    spedito(oid)
    banco.come(222)
    alza("«ricevuto» non lo dice chi presta (regola 5)", lambda: banco.chiama(
        SRV.prestito_ricevuto, oid, "", ""), 400, "non permessa")
    prima = int(time.time())
    banco.DETTO.clear()
    r = ricevuto(oid)
    o = banco.riga(oid)
    prova("«📚 L'ho ricevuto»: delivered, e i giorni partono da adesso",
          ("delivered", True),
          (o["stato"], abs(o["prestito_scade_il"]
                           - (prima + SRV.PRESTITO_GIORNI * GIORNO)) < 5))
    prova("...la rotta risponde con la scadenza", o["prestito_scade_il"],
          r["prestito_scade_il"])
    prova("...e chi presta lo sa, con la data", True,
          "è arrivato" in detti_a(222))
    i_c, i_v = info(oid, 111), info(oid, 222)
    prova("dove rimandarlo: chi presta lo vede, chi ha il libro ancora no",
          (RITORNO, "", False), (i_v["ritorno"], i_c["ritorno"],
                                  i_c["ritorno_visibile"]))
    prova("la quota di chi presta: andata + costo", SPED + COSTO,
          i_c["quota_sats"])
    # la proroga
    banco.come(111)
    banco.chiama(SRV.prestito_chiedi_proroga, oid, "", "")
    alza("la proroga si chiede una volta sola", lambda: banco.chiama(
        SRV.prestito_chiedi_proroga, oid, "", ""), 400, "già chiesto")
    banco.come(111)
    alza("...e la risposta non la da' chi l'ha chiesta", lambda: banco.chiama(
        SRV.prestito_risposta_proroga, oid, None, "", "", corpo={"si": True}),
        400, "non permessa")
    scade = banco.riga(oid)["prestito_scade_il"]
    banco.come(222)
    banco.chiama(SRV.prestito_risposta_proroga, oid, None, "", "",
                 corpo={"si": True})
    prova("sì: la scadenza si sposta di 20 giorni",
          scade + SRV.PRESTITO_PROROGA_GIORNI * GIORNO,
          banco.riga(oid)["prestito_scade_il"])
    # il ritorno
    r = restituisco(oid)
    prova("«↩️ Restituisco»: return_pending, e ADESSO si vede dove",
          ("return_pending", RITORNO, RITORNO),
          (stato(oid), r["ritorno"], info(oid, 111)["ritorno"]))
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "InPost", "tracking": "IP123456789IT"})
    prova("il tracciamento del ritorno: return_shipped", "return_shipped",
          stato(oid))
    prova("...e chi presta legge che e' il LIBRO che torna, non un reso",
          (True, False), ("Il libro sta tornando" in detti_a(222),
                          "Il reso è in viaggio" in detti_a(222)))
    banco.DETTO.clear()
    CHIESTE.clear()
    stock = db_uno("SELECT quantita FROM annunci WHERE id=?", aid)[0]
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    o = banco.riga(oid)
    prova("«✅ Tornato com'era»: refunded, con la quota trattenuta",
          ("refunded", SPED + COSTO), (o["stato"], o["spese_rese_sats"]))
    prova("le uscite sono DUE: il resto a chi l'ha preso, la quota a chi "
          "presta", [("compratore", TOTALE - SPED - COSTO),
                     ("venditore", SPED + COSTO)], sorted(uscite()))
    prova("...e sommate fanno ESATTAMENTE il deposito", TOTALE,
          sum(s for _, s in uscite()))
    prova("il libro torna sullo scaffale", stock + 1,
          db_uno("SELECT quantita FROM annunci WHERE id=?", aid)[0])
    c, v = detti_a(111), detti_a(222)
    prova("le parole: il libro e' tornato, non «disputa» ne' «reso»",
          (True, True, False, False),
          ("tornato" in c, "tornato" in v, "isputa" in c + v,
           "reso" in c.lower().replace("restituisc", "")))


def scena_scadenza():
    print("\n── 5. LA SCADENZA ──")
    semina()
    aid = libro("Cent'anni di solitudine")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    CHIESTE.clear()
    giro()
    prova("a 40 giorni dalla fine non succede niente", ("delivered", "", []),
          (stato(oid), detti_a(111), uscite()))
    db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
              int(time.time()) + 3 * GIORNO - 60, oid)
    giro()
    prova("a 3 giorni dalla fine il promemoria, e i sats fermi", (True, []),
          ("restano 3 giorni" in detti_a(111), uscite()))
    giro()
    prova("...una volta sola", "", detti_a(111))
    db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
              int(time.time()) - 60, oid)
    giro()
    o = banco.riga(oid)
    prova("scaduto: il libro e' di chi l'ha preso, i sats a chi presta",
          (True, [("venditore", TOTALE)]),
          (o["stato"] in ("released", "confirmed"), uscite()))
    prova("...con le parole del prestito, non «affare concluso»",
          (True, True, False),
          ("non è tornato" in detti_a(222), "ora è tuo" in detti_a(111),
           "Affare concluso" in detti_a(111)))
    prova("restituire dopo la scadenza non si puo' piu'", True,
          stato(oid) != "return_pending")


def scena_grazia():
    print("\n── 6. LA GRAZIA DI CHI HA TOCCATO «RESTITUISCO» ──")
    semina()
    aid = libro("Il piccolo principe")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    restituisco(oid)
    db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
              int(time.time()) - 60, oid)
    CHIESTE.clear()
    giro()
    prova("scaduto ma «Restituisco» di oggi: resta suo da rimandare",
          ("return_pending", []), (stato(oid), uscite()))
    db_esegui("UPDATE ordini SET prestito_restituisco_il=? WHERE id=?",
              int(time.time()) - (SRV.PRESTITO_GRAZIA_GIORNI + 1) * GIORNO,
              oid)
    giro()
    prova("passati i giorni di grazia senza pacco: diventa suo",
          (True, [("venditore", TOTALE)]),
          (stato(oid) in ("released", "confirmed"), uscite()))
    # col pacco partito la scadenza non morde mai
    aid = libro("Il deserto dei tartari")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    restituisco(oid)
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "InPost", "tracking": "IP999999999IT"})
    db_esegui("UPDATE ordini SET prestito_scade_il=?, "
              "prestito_restituisco_il=?, aggiornato=? WHERE id=?",
              int(time.time()) - 30 * GIORNO, int(time.time()) - 30 * GIORNO,
              int(time.time()) - (SRV.PRESTITO_RITORNO_GIORNI + 1) * GIORNO,
              oid)
    CHIESTE.clear()
    giro()
    prova("col libro in viaggio di ritorno la scadenza non morde",
          ("return_shipped", []), (stato(oid), uscite()))
    prova("...e se chi presta non conferma, lo sanno lui e i moderatori",
          (True, True), ("rimandato" in detti_a(222),
                         any("rimandato" in a for a in banco.AVVISI)))
    giro()
    prova("...una volta sola", ("", []), (detti_a(222), banco.AVVISI))


def scena_ritiro():
    print("\n── 7. IL RITIRO A MANO ──")
    semina()
    aid = libro("Le città invisibili", consegna="ritiro", ritorno="")
    oid = prendi(aid, {"consegna": "ritiro"})
    prova("si prende col ritiro: locked", "locked", stato(oid))
    ricevuto(oid)
    prova("«ricevuto» direttamente da locked: il libro e' passato di mano",
          "delivered", stato(oid))
    r = restituisco(oid)
    prova("niente indirizzo da mostrare: ve lo ridate a mano", "",
          r["ritorno"])
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "Consegna a mano", "tracking": ""})
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    prova("a chi presta resta solo il costo: nessun corriere da pagare",
          [("compratore", PREZZO - COSTO), ("venditore", COSTO)],
          sorted(uscite()))
    # senza costo e senza spedizione: tutto torna a chi l'ha preso
    aid = libro("Se una notte d'inverno", consegna="ritiro", ritorno="",
                costo=0)
    oid = prendi(aid, {"consegna": "ritiro"})
    ricevuto(oid)
    restituisco(oid)
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "Consegna a mano", "tracking": ""})
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    prova("gratis e a mano: torna tutto, in un pagamento solo",
          [("compratore", PREZZO)], uscite())


def scena_mai_ricevuto():
    print("\n── 8. IL LIBRO MAI SEGNATO «RICEVUTO» ──")
    semina()
    aid = libro("Il giorno della civetta")
    oid = prendi(aid)
    spedito(oid, giorni_fa=SRV.PRESTITO_ARRIVO_GIORNI + 1)
    CHIESTE.clear()
    giro()
    prova("passati 7 giorni: «Hai ricevuto…?» a chi l'ha preso",
          (True, "shipped", []),
          ("Hai ricevuto" in detti_a(111), stato(oid), uscite()))
    for _ in range(SRV.PRESTITO_ARRIVO_MAX + 2):
        db_esegui("UPDATE ordini SET prestito_arrivo_il=? WHERE id=?",
                  int(time.time()) - 30 * GIORNO, oid)
        giro()
    o = banco.riga(oid)
    prova("al massimo tre solleciti, e nessun sat mosso, mai",
          (SRV.PRESTITO_ARRIVO_MAX, "shipped", []),
          (o["prestito_arrivo_solleciti"], o["stato"], uscite()))
    prova("i giorni non sono mai partiti", 0, o["prestito_scade_il"] or 0)


def scena_rovinato():
    print("\n── 9. «⚠️ TORNATO ROVINATO» ──")
    semina()
    aid = libro("La coscienza di Zeno")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    restituisco(oid)
    banco.come(111)
    alza("«rovinato» non lo dice chi l'ha preso", lambda: banco.chiama(
        SRV.prestito_rovinato, oid, "", ""), 400, "non permessa")
    banco.come(222)
    alza("...ne' prima che il libro sia in viaggio", lambda: banco.chiama(
        SRV.prestito_rovinato, oid, "", ""), 400, "non permessa")
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "InPost", "tracking": "IP555555555IT"})
    banco.AVVISI.clear()
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.prestito_rovinato, oid, "", "")
    o = banco.riga(oid)
    prova("si apre la disputa, e i sats restano fermi",
          ("dispute", 1, []), (o["stato"], o["disputata"], uscite()))
    prova("...e i moderatori lo sanno", True, bool(banco.AVVISI))
    giro()
    prova("l'orologio del prestito non tocca una disputa", ("dispute", []),
          (stato(oid), uscite()))


def scena_lo_tengo():
    print("\n── 10. «🛒 LO TENGO» ──")
    semina()
    aid = libro("Il fu Mattia Pascal")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    banco.DETTO.clear()
    CHIESTE.clear()
    banco.come(111)
    banco.chiama(SRV.conferma_ricezione, oid, "", "")
    prova("i sats tutti a chi presta", [("venditore", TOTALE)], uscite())
    prova("...con le parole giuste", (True, True),
          ("ha deciso di tenerlo" in detti_a(222), "ora è tuo" in detti_a(111)))
    alza("dopo, «Restituisco» non c'e' piu'", lambda: restituisco(oid), 400,
         "non permessa")


def scena_modifica():
    print("\n── 11. LA MODIFICA DI UN ANNUNCIO ──")

    def corpo(aid, **extra):
        return {"titolo": db_uno("SELECT titolo FROM annunci WHERE id=?",
                                 aid)[0],
                "prezzo_sats": PREZZO, "categoria": "Libri e media",
                "zona": "Bologna (BO)", "descrizione": "desc",
                "consegna": "spedizione", "spedizione_sats": SPED,
                "quantita": 1, "condizione": "buono", **extra}

    def modifica(aid, **extra):
        banco.come(222)
        return banco.chiama(SRV.modifica_annuncio, aid, None,
                            corpo=corpo(aid, **extra))

    a = libro("Il sentiero dei nidi di ragno · Italo Calvino")
    v = libro("Il visconte dimezzato · Italo Calvino", prestito=False)
    # la foto che c'era: la modifica senza «foto» la eredita
    db_esegui("UPDATE annunci SET foto=? WHERE id IN (?,?)",
              json.dumps(["prestolo-prova.jpg"]), a, v)
    modifica(a, prestito=True, prestito_costo_sats=800,
             prestito_ritorno="Locker InPost Bologna Centrale BOL02M")
    prova("la modifica tiene il prestito e cambia il costo", 800,
          db_uno("SELECT prestito_costo_sats FROM annunci WHERE id=?", a)[0])
    con = SRV.db()
    prova("...e dove rimandarlo",
          "Locker InPost Bologna Centrale BOL02M",
          SRV._ritorno_prestito(con, a))
    con.close()
    modifica(a, prestito=True, prestito_costo_sats=900)
    con = SRV.db()
    prova("«dove» non rimandato dal form: resta quello di prima",
          ("Locker InPost Bologna Centrale BOL02M", 900),
          (SRV._ritorno_prestito(con, a), db_uno(
              "SELECT prestito_costo_sats FROM annunci WHERE id=?", a)[0]))
    con.close()
    alza("la vendita che diventa prestito vuole «dove rimandarlo»",
         lambda: modifica(v, prestito=True), 400, "rimandano")
    db_esegui("UPDATE annunci SET quantita=4, quantita_max=4 WHERE id=?", v)
    modifica(v, prestito=True, prestito_ritorno=RITORNO)
    prova("UNA VENDITA DIVENTA PRESTITO DA MODIFICA (scelta di Andrea), "
          "un pezzo solo", (1, 1, 1),
          tuple(db_uno("SELECT prestito, quantita, quantita_max FROM annunci "
                 "WHERE id=?", v)))
    modifica(a)
    con = SRV.db()
    prova("...e un prestito torna vendita: via segno, costo e «dove»",
          (0, 0, ""),
          (*db_uno("SELECT prestito, prestito_costo_sats FROM annunci "
                   "WHERE id=?", a), SRV._ritorno_prestito(con, a)))
    con.close()
    alza("la modifica passa dallo stesso giudice (niente varianti)",
         lambda: modifica(v, prestito=True, scelte=[["Copertina",
                                                     ["rigida", "morbida"]]]),
         400, "varianti")
    modifica(a, prezzo_sats=PREZZO + 1000)
    prova("la vendita si ritocca come sempre", PREZZO + 1000,
          db_uno("SELECT prezzo_sats FROM annunci WHERE id=?", a)[0])
    w = libro("Marcovaldo · Italo Calvino")
    db_esegui("UPDATE annunci SET foto=? WHERE id=?",
              json.dumps(["prestolo-prova.jpg"]), w)
    prendi(w)
    alza("il libro preso in prestito non si modifica",
         lambda: modifica(w), 400, "")
    # anche se tornasse in vetrina (una scorta rimessa a mano), con
    # l'ordine aperto la guardia «affare in corso» ferma il cambio
    db_esegui("UPDATE annunci SET stato='attivo', quantita=1 WHERE id=?", w)
    alza("con un prestito in corso il libro non torna vendita",
         lambda: modifica(w), 400, "affare in corso")
    prova("...e resta un prestito", 1,
          db_uno("SELECT prestito FROM annunci WHERE id=?", w)[0])

    print("\n   L'avviso del lancio")
    con = SRV.db()
    chi = SRV.destinatari_avviso_prestolo(con)
    con.close()
    ids = [r[0] for r in chi.get(222, [])]
    prova("va a chi ha libri IN VENDITA, non a chi li presta gia'",
          (True, False, False), (a in ids, v in ids, w in ids))
    t = SRV.testo_avviso_prestolo(["Il <b>barone</b>", "T2", "T3", "T4"])
    prova("il testo: la novita', Modifica e la spunta, i titoli puliti",
          (True, True, True, True, False),
          ("PRESTARLO" in t, "Modifica → spunta «📚 Prestalo invece di "
           "venderlo»" in t, "Il &lt;b&gt;barone" in t, "… e altri 1" in t,
           "• T4" in t))
    srv = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "server.py"), encoding="utf-8").read()
    prova("...mai sul collaudo ne' a leva spenta, e il timbro prima di "
          "mandare", (True, True),
          ("if (not AVVISO_PRESTOLO or not PRESTOLO_ATTIVO or "
           "MODALITA_COLLAUDO\n            or PROVA_SOLO_IDS):" in srv,
           srv.index("(TIMBRO_AVVISO_PRESTOLO, str(int(time.time()))))")
           < srv.index("tg_id, testo_avviso_prestolo(")))


def scena_regole():
    print("\n── 12. LE REGOLE FERREE ──")
    validi = {"creato", "locked", "shipped", "delivered", "confirmed",
              "released", "dispute", "return_pending", "return_shipped",
              "refund", "refunded", "annullato"}
    con = SRV.db()
    visti = {r[0] for r in con.execute("SELECT DISTINCT stato FROM ordini")}
    con.close()
    prova("nessuno stato nuovo (regola 4)", set(), visti - validi)
    alza("un estraneo non legge il prestito di altri", lambda: info(
        db_uno("SELECT MAX(id) FROM ordini")[0], 333), 404, "")


def main():
    print("=" * 66)
    print("  PRESTOLO, IL PRESTITO DEI LIBRI — il giro vero")
    print("=" * 66)
    avvio()
    scena_giudice()
    scena_scaffale()
    scena_prendere()
    scena_giro_intero()
    scena_scadenza()
    scena_grazia()
    scena_ritiro()
    scena_mai_ricevuto()
    scena_rovinato()
    scena_lo_tengo()
    scena_modifica()
    scena_regole()
    print("\n" + "=" * 66)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 66)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
