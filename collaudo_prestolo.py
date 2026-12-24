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
dallo stesso deposito, la strada del «meno spese»). Se non torna, o se
chi presta dice sì a «🛒 Chiedi di tenerlo» (dal 21 dic 2026: prima era
«Lo tengo», senza chiedere), i sats vanno a chi presta. Nessuno stato
nuovo.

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
 10. «🛒 Chiedi di tenerlo»: la conferma di sempre chiusa sul prestito,
     la richiesta non muove niente, il no lascia il prestito com'era, il
     sì manda i sats a chi presta, con le parole giuste;
 11. dove rimandarlo lo vede solo chi deve;
 12. solo i moderatori, finche' la leva e' accesa;
 13. le cure della revisione: il reso deciso in disputa non scade e si
     rimborsa intero, la restituzione a mano la conferma chi presta, una
     disputa arrivata all'ultimo ferma il pagamento, niente offerte sul
     carrello ne' pezzi rimessi a un libro fuori;
 14. (24 dic 2026, #92) la cauzione piu' alta del prezzo: rimborso e
     trattenuta al sat, anche sopra la soglia dell'on-chain, senza lo
     sconto del negozio e senza $₿aratto; e mai oltre il doppio di quanto
     vale il libro, in pubblicazione e in modifica, coi prestiti nati
     prima lasciati com'erano.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco). Nessuna rete,
nessuna chiave.

USO:  python collaudo_prestolo.py
"""

import base64
import io
import json
import os
import asyncio
import shutil
import tempfile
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

    # le scene giocano Prestolo aperto a tutti; il «solo moderatori»
    # (acceso di serie) ha la sua scena
    SRV.PRESTOLO_SOLO_ADMIN = False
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
          prestito=True, categoria="Libri e media", prezzo=PREZZO,
          valore=0):
    """Un annuncio del prestito, scritto come lo scrive `pubblica`: la
    riga e poi `_salva_prestito_annuncio` (il giudice si prova a parte,
    nella scena 1). `valore` a zero e' un prestito nato prima del 24 dic
    2026 (#92), quando non si chiedeva."""
    con = SRV.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,quantita_max,"
        "valuta,condizione,spedizione_sats) VALUES(222,?,'desc',?,?,"
        "'Bologna (BO)','attivo',?,?,1,1,'sats','buono',?)",
        (titolo, prezzo, categoria, int(time.time()), consegna,
         SPED if consegna != "ritiro" else 0))
    aid = cur.lastrowid
    if prestito:
        SRV._salva_prestito_annuncio(con, aid, 222,
                                     {"costo": costo, "ritorno": ritorno,
                                      "valore": valore})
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
          "prestito_costo_sats": COSTO, "prestito_valore": PREZZO}
    prova("senza la spunta non e' un prestito", None, giudica({}))
    prova("con la spunta: costo e dove rimandarlo",
          {"costo": COSTO, "valore": PREZZO, "ritorno": RITORNO},
          giudica(dict(ok)))
    alza("fuori da «Libri e media» no", lambda: giudica(
        dict(ok), categoria="Elettronica"), 400, "Libri e media")
    alza("il codice online no", lambda: giudica(
        dict(ok), consegna="digitale"), 400, "spedisce")
    alza("...nemmeno accanto alla spedizione", lambda: giudica(
        dict(ok), anche_dig=1), 400, "spedisce")
    alza("l'asta no", lambda: giudica(dict(ok), asta=True), 400, "asta")
    # (15 dic 2026, revisione) il prestito si paga e si riceve in Lightning
    alza("un servizio no", lambda: giudica(dict(ok), consegna="servizio"),
         400, "spedisce")
    _serv = SRV.SERVIZI_ATTIVI
    SRV.SERVIZI_ATTIVI = True     # coi servizi accesi, come in produzione
    try:
        _cs = asyncio.run(SRV.consegna_da_payload(
            {"consegna": "servizio", "servizio_durata": 60}, "sats"))[0]
    finally:
        SRV.SERVIZI_ATTIVI = _serv
    prova("...e «È un servizio» arriva al giudice proprio come «servizio»",
          "servizio", _cs)
    alza("l'incasso on-chain scelto sull'annuncio no", lambda: giudica(
        dict(ok, incasso="onchain")), 400, "Lightning")
    prova("...Lightning o «come nel Profilo» si'", (True, True),
          (giudica(dict(ok, incasso="ln")) is not None,
           giudica(dict(ok, incasso="")) is not None))
    alza("il palio no", lambda: giudica(dict(ok), palio={}), 400, "palio")
    alza("le varianti no", lambda: giudica(dict(ok), varianti=["a"]), 400,
         "libro solo")
    alza("con la spedizione dove rimandarlo e' obbligatorio", lambda: giudica(
        {"prestito": True, "prestito_valore": PREZZO}), 400, "rimandano")
    prova("...col solo ritiro a mano no",
          {"costo": 0, "valore": PREZZO, "ritorno": ""},
          giudica({"prestito": True, "prestito_valore": PREZZO},
                  consegna="ritiro"))
    # il cambio del banco: 100.000 €/BTC, quindi 1.000 sats = 1 €
    # (24 dic 2026, #92) LA CAUZIONE: ci vuole sempre, e di serie non ha tetto
    alza("senza cauzione no", lambda: giudica(dict(ok), prezzo=0), 400,
         "cauzione")
    prova("di serie nessun tetto fisso: 60 € e 5.000 € passano, se il "
          "libro li vale", (0, True, True),
          (SRV.PRESTITO_MAX_EURO,
           bool(giudica(dict(ok, prestito_valore=60_000), prezzo=60_000)),
           bool(giudica(dict(ok, prestito_valore=5_000_000),
                        prezzo=5_000_000))))
    # (24 dic 2026, #92) IL DOPPIO DI QUANTO VALE: esatto passa, oltre no,
    # nella valuta del listino
    alza("senza dire quanto vale no", lambda: giudica(
        dict(ok, prestito_valore=0)), 400, "quanto vale")
    for storto in ("tre", None, -5, float("nan"), float("inf"), [1]):
        alza(f"...ne' con un valore storto ({storto})", lambda: giudica(
            dict(ok, prestito_valore=storto)), 400, "quanto vale")
    prova("in sats il doppio esatto passa", PREZZO,
          giudica(dict(ok), prezzo=PREZZO * 2)["valore"])
    alza("...un sat oltre no", lambda: giudica(
        dict(ok), prezzo=PREZZO * 2 + 1), 400, "doppio")

    def giudica_euro(valore, cauzione, valuta="eur"):
        return asyncio.run(SRV.prestito_da_payload(
            dict(ok, prestito_valore=valore, prestito_costo_sats=0),
            "Libri e media", "spedizione",
            0, False, None, 0, None, valuta, int(cauzione * 1000), cauzione))
    prova("in euro e in franchi il doppio esatto passa, coi centesimi",
          [30.0, 0.35, 19.99, 30.0],
          [giudica_euro(30, 60.0)["valore"], giudica_euro(0.35, 0.7)["valore"],
           giudica_euro("19.99", 39.98)["valore"],
           giudica_euro(30, 60.0, "chf")["valore"]])
    alza("...un centesimo oltre no", lambda: giudica_euro(30, 60.01), 400,
         "doppio")
    alza("...nemmeno in franchi", lambda: giudica_euro(30, 60.01, "chf"), 400,
         "doppio")
    SRV.PRESTITO_MAX_EURO = 50
    try:
        alza("con la leva a 50 il tetto torna", lambda: giudica(
            dict(ok, prestito_valore=60_000), prezzo=60_000), 400, "50")
    finally:
        SRV.PRESTITO_MAX_EURO = 0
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
    banco.chiama(SRV.prestito_chiedi_tengo, oid, "", "")
    banco.come(222)
    banco.chiama(SRV.prestito_risposta_tengo, oid, None, "", "",
                 corpo={"si": True})
    prova("tenuto (il sì a «Chiedi di tenerlo»), esce dallo scaffale", [],
          card(p))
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
    print("\n── 10. «🛒 CHIEDI DI TENERLO» ──")
    semina()

    def chiedi(oid):
        banco.come(111)
        return banco.chiama(SRV.prestito_chiedi_tengo, oid, "", "")

    def rispondi(oid, si, chi=222):
        banco.come(chi)
        return banco.chiama(SRV.prestito_risposta_tengo, oid, None, "", "",
                            corpo={"si": si})

    # IL NO: il libro deve tornare
    aid = libro("Uno, nessuno e centomila")
    oid = prendi(aid)
    spedito(oid)
    alza("prima del «ricevuto» non si chiede", lambda: chiedi(oid), 400,
         "non permessa")
    ricevuto(oid)
    banco.DETTO.clear()
    CHIESTE.clear()
    banco.come(111)
    alza("la conferma di sempre e' chiusa sul prestito", lambda: banco.chiama(
        SRV.conferma_ricezione, oid, "", ""), 400, "chiedilo a chi")
    alza("chi presta non risponde a una richiesta che non c'e'",
         lambda: rispondi(oid, True), 400, "non c'è una richiesta")
    chiedi(oid)
    prova("la richiesta non muove un sat", ("delivered", []),
          (stato(oid), uscite()))
    prova("...e chi presta lo sa, con la cifra",
          True, "vorrebbe tenerlo per" in detti_a(222))
    alza("si chiede una volta sola", lambda: chiedi(oid), 400, "già chiesto")
    alza("risponde solo chi presta", lambda: rispondi(oid, True, chi=111),
         400, "non permessa")
    rispondi(oid, False)
    prova("il no lascia il prestito com'era", ("delivered", [], -1),
          (stato(oid), uscite(), banco.riga(oid)["prestito_tengo_esito"]))
    prova("...e chi ha il libro sa che va restituito", True,
          "lo rivuole" in detti_a(111))
    alza("dopo il no, il si' non passa", lambda: rispondi(oid, True), 400,
         "non c'è una richiesta")
    restituisco(oid)
    prova("...e «Restituisco» resta li'", "return_pending", stato(oid))

    # IL SI': il libro e' venduto
    aid = libro("Il fu Mattia Pascal")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    chiedi(oid)
    banco.DETTO.clear()
    CHIESTE.clear()
    rispondi(oid, True)
    prova("il si' manda i sats tutti a chi presta", [("venditore", TOTALE)],
          uscite())
    prova("...con le parole giuste", (True, True),
          ("Hai detto sì" in detti_a(222), "è tuo" in detti_a(111)))
    alza("dopo, «Restituisco» non c'e' piu'", lambda: restituisco(oid), 400,
         "non permessa")

    # (revisione della promozione, 21 dic 2026) IL SÌ COI SATS FERMI: lo
    # sblocco non paga (qui la cintura del «meno spese»), il libro resta
    # in mano e chi presta riprova lo stesso sì
    aid = libro("I Malavoglia")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    chiedi(oid)
    db_esegui("UPDATE ordini SET spese_rese_sats=1 WHERE id=?", oid)
    CHIESTE.clear()
    d = rispondi(oid, True)
    prova("il sì coi sats fermi non dice «fatto», e il libro resta li'",
          (False, "delivered", 1, []),
          (d.get("ok"), stato(oid), banco.riga(oid)["prestito_tengo_esito"],
           uscite()))
    db_esegui("UPDATE ordini SET spese_rese_sats=0 WHERE id=?", oid)
    rispondi(oid, True)
    prova("...e il sì ripetuto paga", [("venditore", TOTALE)], uscite())

    # LE PAROLE LE SCEGLIE IL SÌ, non `automatico`: una scadenza pagata
    # a mano (l'address salvato da chi presta) non dice «Sì: è tuo»
    aid = libro("Il gattopardo")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    banco.DETTO.clear()
    asyncio.run(SRV._sblocca_sats(oid))
    prova("senza il sì, nessuno legge «Hai detto sì» né «Sì: è tuo»",
          (False, False, True),
          ("Hai detto sì" in detti_a(222), "Sì: «" in detti_a(111),
           "non è tornato" in detti_a(222)))


def scena_modifica():
    print("\n── 11. LA MODIFICA DI UN ANNUNCIO ──")

    def corpo(aid, **extra):
        return {"titolo": db_uno("SELECT titolo FROM annunci WHERE id=?",
                                 aid)[0],
                "prezzo_sats": PREZZO, "categoria": "Libri e media",
                "zona": "Bologna (BO)", "descrizione": "desc",
                "consegna": "spedizione", "spedizione_sats": SPED,
                "quantita": 1, "condizione": "buono",
                **({"prestito_valore": PREZZO} if extra.get("prestito")
                   else {}), **extra}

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
    prova("...il timbro prima di mandare", True,
          srv.index("(TIMBRO_AVVISO_PRESTOLO, str(int(time.time()))))")
          < srv.index("tg_id, testo_avviso_prestolo("))
    prova("...e parte dal battito dei dieci minuti, non all'avvio", (True, False),
          ("await avviso_prestolo()" in srv,
           '@app.on_event("startup")\nasync def avviso_prestolo' in srv))

    print("\n   Quando parte l'avviso")
    leve = ("AVVISO_PRESTOLO", "MODALITA_COLLAUDO", "PROVA_SOLO_IDS",
            "PRESTOLO_ATTIVO", "PRESTOLO_SOLO_ADMIN", "MACRO_SEZIONI",
            "MACRO_SEZIONI_SOLO_ADMIN")
    prima = {k: getattr(SRV, k) for k in leve}

    def pronto(**k):
        for n, v in {"AVVISO_PRESTOLO": True, "MODALITA_COLLAUDO": False,
                     "PROVA_SOLO_IDS": set(), "PRESTOLO_ATTIVO": True,
                     "PRESTOLO_SOLO_ADMIN": False, "MACRO_SEZIONI": True,
                     "MACRO_SEZIONI_SOLO_ADMIN": False, **k}.items():
            setattr(SRV, n, v)
        return SRV.avviso_prestolo_pronto()
    try:
        prova("tutto di tutti: parte", True, pronto())
        prova("PRESTOLO ancora solo ai moderatori: FERMO (Andrea)", False,
              pronto(PRESTOLO_SOLO_ADMIN=True))
        prova("le sezioni ancora solo ai moderatori: fermo (la pagina dei "
              "libri non la troverebbero)", False,
              pronto(MACRO_SEZIONI_SOLO_ADMIN=True))
        prova("sul collaudo mai", False, pronto(MODALITA_COLLAUDO=True))
        prova("leva dell'avviso spenta: mai", False,
              pronto(AVVISO_PRESTOLO=False))
    finally:
        for k, v in prima.items():
            setattr(SRV, k, v)


def scena_solo_moderatori():
    print("\n── 12. PRESTOLO SOLO AI MODERATORI (acceso di serie) ──")
    SRV.PRESTOLO_SOLO_ADMIN = True
    try:
        semina()
        p = libro("Lezioni americane · Italo Calvino")
        v = libro("Palomar · Italo Calvino", prestito=False)

        def lista(chi, prestito=""):
            banco.come(chi, admin=(chi == 999))
            r = asyncio.run(SRV.lista_annunci(
                cat="Libri e media", limit=30, prestito=prestito,
                x_tg_init_data="collaudo", barattolo_sessione=""))
            return r.get("prestolo"), sorted(a["id"] for a in r["annunci"])
        prova("chi non e' moderatore: busta spenta, niente libri in "
              "prestito", (False, [v]), lista(111))
        prova("...nemmeno chiedendo «Prendi in prestito»", (False, []),
              lista(111, "1"))
        prova("il moderatore li vede", (True, sorted([p, v])), lista(999))
        r = asyncio.run(SRV.lista_annunci(
            cat="Libri e media", limit=30, x_tg_init_data="",
            barattolo_sessione=""))
        prova("...e chi guarda senza accesso no", (False, [v]),
              (r.get("prestolo"), sorted(a["id"] for a in r["annunci"])))
        banco.come(111)
        alza("chi non e' moderatore non prende in prestito",
             lambda: prendi(p), 400, "pausa")
        alza("...ne' pubblica un prestito", lambda: asyncio.run(
            SRV.prestito_da_payload(
                {"prestito": True, "prestito_ritorno": RITORNO,
                 "prestito_valore": PREZZO},
                "Libri e media", "spedizione", False, False, None, 0, None,
                "sats", PREZZO, 0, tg_id=111)), 400, "pausa")
        prova("...il moderatore si'", True, bool(asyncio.run(
            SRV.prestito_da_payload(
                {"prestito": True, "prestito_ritorno": RITORNO,
                 "prestito_valore": PREZZO},
                "Libri e media", "spedizione", False, False, None, 0, None,
                "sats", PREZZO, 0, tg_id=999))))
    finally:
        SRV.PRESTOLO_SOLO_ADMIN = False




def scena_revisione():
    print("\n── 13. LE CURE DELLA REVISIONE (soldi) ──")
    # a) un reso DECISO in disputa non scade: chi rimanda il libro non
    #    perde i sats perche' il calendario e' andato avanti
    semina()
    aid = libro("Il nome della rosa")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    banco.come(111)
    banco.chiama(SRV.apri_disputa, oid, "", "")
    banco.come(999, admin=True)
    banco.chiama(SRV.risolvi_disputa, oid, None, "", "",
                 corpo={"esito": "reso"})
    o = banco.riga(oid)
    prova("reso deciso: return_pending, senza «Restituisco»",
          ("return_pending", 1, 0),
          (o["stato"], o["disputata"], o["prestito_restituisco_il"] or 0))
    db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
              int(time.time()) - 30 * GIORNO, oid)
    CHIESTE.clear()
    giro()
    prova("...scaduto da un mese: il timer NON paga chi presta",
          ("return_pending", []), (stato(oid), uscite()))
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "InPost", "tracking": "IP777777777IT"})
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    prova("...e tornato: il rimborso deciso e' INTERO, niente quota",
          ("refunded", [("compratore", TOTALE)]), (stato(oid), uscite()))

    # b) la restituzione A MANO: chi presta conferma da return_pending,
    #    e il calendario non paga mai
    semina()
    aid = libro("Il Gattopardo", consegna="ritiro", ritorno="")
    oid = prendi(aid, {"consegna": "ritiro"})
    ricevuto(oid)
    restituisco(oid)
    db_esegui("UPDATE ordini SET prestito_scade_il=?, "
              "prestito_restituisco_il=? WHERE id=?",
              int(time.time()) - 30 * GIORNO,
              int(time.time()) - 30 * GIORNO, oid)
    CHIESTE.clear()
    giro()
    prova("a mano, scaduto e grazia passata: i sats restano fermi",
          ("return_pending", []), (stato(oid), uscite()))
    prova("...e lo sanno i moderatori", True,
          any("a mano fermo" in a for a in banco.AVVISI))
    giro()
    prova("...una volta sola", [], list(banco.AVVISI))
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    prova("«✅ Tornato com'era» senza «L'ho rimandato»: il libro e' "
          "tornato, a chi presta solo il costo",
          ("refunded", [("compratore", PREZZO - COSTO), ("venditore", COSTO)]),
          (stato(oid), sorted(uscite())))
    aid = libro("Il fu Mattia Pascal", consegna="ritiro", ritorno="")
    oid = prendi(aid, {"consegna": "ritiro"})
    ricevuto(oid)
    restituisco(oid)
    CHIESTE.clear()
    banco.come(222)
    banco.chiama(SRV.prestito_rovinato, oid, "", "")
    prova("...e «⚠️ Tornato rovinato» anche lui da return_pending",
          ("dispute", []), (stato(oid), uscite()))
    aid = libro("Uno, nessuno e centomila")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    restituisco(oid)
    banco.come(222)
    alza("spedito, «Tornato com'era» prima del viaggio resta un no",
         lambda: banco.chiama(SRV.reso_ricevuto, oid, "", ""), 400,
         "non permessa")

    # il giudice da solo, sulle righe: ogni strato si prova per conto suo
    t = int(time.time())
    base = {"prestito": 1, "stato": "delivered", "disputata": 0,
            "prestito_scade_il": t - 60, "consegna_scelta": "spedizione",
            "prestito_restituisco_il": 0, "payout_stato": ""}
    g = SRV.PRESTITO_GRAZIA_GIORNI * GIORNO
    prova("il giudice della scadenza: i sei casi",
          [True, False, True, False, False, False],
          [SRV.prestito_scaduto(dict(base), t),
           SRV.prestito_scaduto(dict(base, disputata=1), t),
           SRV.prestito_scaduto(dict(base, stato="return_pending",
                                     prestito_restituisco_il=t - g - 60), t),
           SRV.prestito_scaduto(dict(base, stato="return_pending",
                                     prestito_restituisco_il=t - 60), t),
           SRV.prestito_scaduto(dict(base, stato="return_pending",
                                     consegna_scelta="ritiro",
                                     prestito_restituisco_il=t - g - 60), t),
           SRV.prestito_scaduto(dict(base, stato="return_pending",
                                     disputata=1), t)])

    # c) la disputa aperta fra la lettura del giro e il pagamento
    semina()
    aid = libro("Il sentiero dei nidi di ragno")
    oid = prendi(aid)
    spedito(oid)
    ricevuto(oid)
    db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
              int(time.time()) - 60, oid)
    vero = SRV.prestito_scaduto
    giri = [0]

    def in_mezzo(o, adesso):
        esito = vero(o, adesso)
        giri[0] += 1
        if giri[0] == 1:       # proprio adesso arriva la disputa
            db_esegui("UPDATE ordini SET stato='dispute', disputata=1 "
                      "WHERE id=?", oid)
        return esito
    SRV.prestito_scaduto = in_mezzo
    CHIESTE.clear()
    try:
        giro()
    finally:
        SRV.prestito_scaduto = vero
    prova("la disputa arrivata un attimo prima del pagamento lo ferma",
          ("dispute", []), (stato(oid), uscite()))

    # d) le strade che non c'entrano: l'offerta sul carrello e i pezzi
    semina()
    aid = libro("Marcovaldo")
    altro = libro("Un quaderno", prestito=False, categoria="Altro")
    banco.come(111)
    alza("l'offerta sul carrello non tratta un libro in prestito",
         lambda: banco.chiama(SRV.fai_offerta_carrello, None, "", "",
                              corpo={"righe": [{"annuncio_id": aid},
                                               {"annuncio_id": altro}],
                                     "importo": 1000}),
         400, "non si tratta")
    banco.come(222)
    alza("un libro in prestito e' uno solo", lambda: banco.chiama(
        SRV.ricarica_quantita, aid, None, "", "", corpo={"quantita": 3}),
        400, "uno solo")
    oid = prendi(aid)
    banco.come(222)
    alza("fuori in prestito: rimettere il pezzo lo presterebbe due volte",
         lambda: banco.chiama(SRV.ricarica_quantita, aid, None, "", "",
                              corpo={"quantita": 1}), 400, "in prestito")
    prova("...e il libro resta uno, fuori", (0, "venduto"),
          tuple(db_uno("SELECT quantita, stato FROM annunci WHERE id=?",
                       aid)))


def scena_cauzione():
    print("\n── 14. LA CAUZIONE PIÙ ALTA DEL PREZZO, E NIENTE $₿ARATTO (#92) ──")
    alta = 800_000                       # 800 €: sopra la soglia on-chain
    veri = {k: getattr(SRV, k) for k in (
        "onchain_ammesso", "_onchain_porta_chiusa", "onchain_sopra_il_tetto",
        "via_euro_ammesso", "giroconto_attivo", "cambio_noto_ora",
        "ONCHAIN_CONSIGLIATO_SOPRA_EURO", "ONCHAIN_SOLO_SOPRA_SOGLIA")}
    SRV.cambio_noto_ora = lambda *_a, **_k: 100_000.0
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 500
    SRV.ONCHAIN_SOLO_SOPRA_SOGLIA = True
    SRV.onchain_ammesso = lambda *_a, **_k: True
    SRV._onchain_porta_chiusa = lambda *_a, **_k: (False, "")
    SRV.onchain_sopra_il_tetto = lambda *_a, **_k: ""
    try:
        # il libro era in vendita a 30 €, e da Modifica diventa un prestito
        # con la cauzione al doppio di quel che vale
        semina()
        v = libro("Il Maestro e Margherita · Bulgakov", prestito=False)
        db_esegui("UPDATE annunci SET foto=? WHERE id=?",
                  json.dumps(["prestolo-prova.jpg"]), v)
        base = {"titolo": "Il Maestro e Margherita · Bulgakov",
                "categoria": "Libri e media", "zona": "Bologna (BO)",
                "descrizione": "desc", "consegna": "spedizione",
                "spedizione_sats": SPED, "quantita": 1, "condizione": "buono",
                "prestito": True, "prestito_ritorno": RITORNO,
                "prestito_valore": 400_000, "prestito_costo_sats": COSTO}
        banco.come(222)
        alza("da Modifica, senza cauzione non diventa prestito",
             lambda: banco.chiama(SRV.modifica_annuncio, v, None,
                                  corpo=dict(base, prezzo_sats=0)), 400, "")
        prova("...e resta una vendita", (0, PREZZO), tuple(db_uno(
            "SELECT prestito, prezzo_sats FROM annunci WHERE id=?", v)))
        banco.come(222)
        banco.chiama(SRV.modifica_annuncio, v, None,
                     corpo=dict(base, prezzo_sats=alta))
        prova("un libro da 400 € con la cauzione a 800 € si'",
              (1, alta, 400_000),
              tuple(db_uno("SELECT prestito, prezzo_sats, prestito_valore "
                           "FROM annunci WHERE id=?", v)))

        # IL RIMBORSO: la cauzione torna, meno andata e costo
        oid = prendi(v)
        prova("sopra la soglia dell'on-chain un prestito si blocca lo "
              "stesso in Lightning, per intero", ("locked", alta + SPED),
              (stato(oid), banco.riga(oid)["prezzo_sats"]))
        spedito(oid)
        ricevuto(oid)
        restituisco(oid)
        banco.come(111)
        banco.chiama(SRV.reso_spedito, oid, None, "", "",
                     corpo={"corriere": "InPost", "tracking": "IP888888888IT"})
        CHIESTE.clear()
        banco.come(222)
        banco.chiama(SRV.reso_ricevuto, oid, "", "")
        prova("tornato: a chi l'ha preso la cauzione meno il costo, a chi "
              "presta andata e costo", [("compratore", alta - COSTO),
                                        ("venditore", SPED + COSTO)],
              sorted(uscite()))
        prova("...e sommate fanno il deposito", alta + SPED,
              sum(s for _, s in uscite()))

        # LA TRATTENUTA: il libro non torna, la cauzione va tutta a chi presta
        aid = libro("Guerra e pace", prezzo=alta)
        oid = prendi(aid)
        spedito(oid)
        ricevuto(oid)
        db_esegui("UPDATE ordini SET prestito_scade_il=? WHERE id=?",
                  int(time.time()) - 60, oid)
        CHIESTE.clear()
        giro()
        prova("non tornato: a chi presta va tutta la cauzione",
              [("venditore", alta + SPED)], uscite())
        giro()
        prova("...una volta sola", [("venditore", alta + SPED)], uscite())

        # la controprova: la stessa cifra in VENDITA resta solo on-chain
        aid = libro("Un incunabolo", prestito=False, prezzo=alta)
        alza("controprova: una vendita da 800 € in Lightning no",
             lambda: prendi(aid), 409, "on-chain")

        # LO SCONTO DEL NEGOZIO non tocca la cauzione
        db_esegui("UPDATE utenti SET sconto_pacco_criterio='valore', "
                  "sconto_pacco_valore_valuta='eur', "
                  "sconto_pacco_valore_eur=10, sconto_pacco_percento=20 "
                  "WHERE tg_id=222")
        for nome, prestito, atteso in (
                ("il prestito blocca la cauzione intera", True, TOTALE),
                ("controprova: la vendita ha il suo −20%", False,
                 TOTALE - PREZZO // 5)):
            aid = libro("Lo sconto " + str(prestito), prestito=prestito)
            corpo = {"annuncio_id": aid, "quantita": 1,
                     "consegna": "spedizione", "spedizione_via": "casa",
                     "indirizzo": dict(CASA), "indirizzo_confermato": True}
            banco.come(111)
            p = banco.chiama(SRV.preventivo_ordine, None, "", "",
                             corpo=dict(corpo))
            oid = prendi(aid)
            prova(nome + ", in cassa e nel preventivo", (atteso, True),
                  (banco.riga(oid)["prezzo_sats"],
                   atteso in _numeri(p)))

        # $₿ARATTO: chi presta non lo offre, chi prende non lo chiede
        SRV.via_euro_ammesso = lambda *_a, **_k: True
        SRV.giroconto_attivo = lambda *_a, **_k: True
        aid = libro("Le notti bianche")
        banco.come(222)
        alza("$₿aratto: la commissione su un prestito no", lambda: banco.chiama(
            SRV.imposta_sbaratto_annuncio, aid, None, "", "",
            corpo={"percento": 5}), 400, "$₿aratto")
        banco.come(111)

        class _Req:
            async def json(self):
                return {"annuncio_id": aid,
                        "candidati": [{"id": "0" * 8 + "-0000-4000-8000-"
                                       + "0" * 12, "euro": 30}]}
        alza("$₿aratto: cercare chi vende sats per un prestito no",
             lambda: asyncio.run(SRV.chiedi_via_euro(_Req(), "", "")), 400,
             "$₿aratto")
    finally:
        for k, x in veri.items():
            setattr(SRV, k, x)


def _foto():
    """Una foto vera e piccola: pubblicare ne vuole almeno una."""
    from PIL import Image
    f = io.BytesIO()
    Image.effect_noise((320, 320), 60).convert("RGB").save(f, "JPEG")
    return ("data:image/jpeg;base64,"
            + base64.b64encode(f.getvalue()).decode())


def scena_doppio():
    print("\n── 14b. MAI OLTRE IL DOPPIO DI QUANTO VALE IL LIBRO (#92) ──")
    semina()
    cambio, SRV.cambio_noto_ora = SRV.cambio_noto_ora, lambda *_a, **_k: 100_000.0
    # le foto pubblicate qui non finiscono in quelle del progetto
    foto, SRV.FOTO_DIR = SRV.FOTO_DIR, tempfile.mkdtemp(prefix="prestolo-")
    base = {"categoria": "Libri e media", "zona": "Bologna (BO)",
            "descrizione": "desc", "consegna": "spedizione",
            "spedizione_sats": SPED, "quantita": 1, "condizione": "buono",
            "foto": [_foto()],
            "prestito": True, "prestito_ritorno": RITORNO}

    def quanti():
        return db_uno("SELECT COUNT(*) FROM annunci")[0]

    def pubblica(titolo, **k):
        # pubblica scrive il first_name nell'avviso ai moderatori
        SRV.verifica_utente = lambda *a, **q: {
            "id": 222, "nome": "U222", "first_name": "U222",
            "username": "u222", "admin": False}
        return banco.chiama(SRV.pubblica, None,
                            corpo=dict(base, titolo=titolo, **k))

    def modifica(aid, **k):
        banco.come(222)
        return banco.chiama(SRV.modifica_annuncio, aid, None, corpo={
            **{c: x for c, x in base.items() if c != "foto"},
            "titolo": db_uno("SELECT titolo FROM annunci WHERE id=?", aid)[0],
            **k})

    def salvato(aid):
        return tuple(db_uno("SELECT prestito, prezzo_sats, prestito_valore "
                            "FROM annunci WHERE id=?", aid))
    try:
        prima = quanti()
        alza("PUBBLICARE: 800 € su un libro da 30 € no", lambda: pubblica(
            "Troppo", prezzo_sats=800_000, prestito_valore=30_000), 400,
            "doppio")
        alza("...un sat oltre il doppio no", lambda: pubblica(
            "Troppo", prezzo_sats=60_001, prestito_valore=30_000), 400,
            "doppio")
        alza("...senza il valore no", lambda: pubblica(
            "Troppo", prezzo_sats=60_000), 400, "quanto vale")
        prova("...e non e' nato niente", prima, quanti())
        pubblica("Il doppio esatto", prezzo_sats=60_000,
                 prestito_valore=30_000)
        aid = db_uno("SELECT MAX(id) FROM annunci")[0]
        prova("il doppio esatto si pubblica, e il valore resta scritto",
              (prima + 1, (1, 60_000, 30_000)), (quanti(), salvato(aid)))
        pubblica("In euro", valuta="eur", prezzo_eur=60, prestito_valore=30)
        eid = db_uno("SELECT MAX(id) FROM annunci")[0]
        prova("...anche col listino in euro", (60.0, 30.0), tuple(db_uno(
            "SELECT prezzo_eur, prestito_valore FROM annunci WHERE id=?",
            eid)))

        alza("MODIFICARE: oltre il doppio no", lambda: modifica(
            aid, prezzo_sats=60_001, prestito_valore=30_000), 400, "doppio")
        alza("...nemmeno senza rimandare il valore (vale quello salvato)",
             lambda: modifica(aid, prezzo_sats=60_001), 400, "doppio")
        alza("...ne' cambiando valuta senza ridirlo", lambda: modifica(
            aid, valuta="eur", prezzo_eur=40), 400, "quanto vale")
        prova("...e resta com'era", (1, 60_000, 30_000), salvato(aid))
        modifica(aid, prezzo_sats=50_000)
        prova("entro il doppio si', e il valore salvato resta",
              (1, 50_000, 30_000), salvato(aid))
        modifica(aid, prezzo_sats=80_000, prestito_valore=40_000)
        prova("il doppio esatto di un valore nuovo si'", (1, 80_000, 40_000),
              salvato(aid))
        banco.come(111)
        r = asyncio.run(SRV.lista_annunci(
            cat="Libri e media", limit=30, prestito="1",
            x_tg_init_data="collaudo", barattolo_sessione=""))
        prova("il valore arriva a chi guarda", [40_000], [
            a["prestito_valore"] for a in r["annunci"] if a["id"] == aid])
        modifica(aid, prezzo_sats=40_000, prestito=False)
        prova("torna una vendita: via anche il valore", (0, 40_000, 0),
              salvato(aid))

        # I PRESTITI NATI PRIMA: nessun valore scritto
        vecchio = libro("Nato prima", prezzo=45_000)
        prova("un prestito nato prima si prende come sempre",
              ("locked", 45_000 + SPED),
              (lambda o: (stato(o), banco.riga(o)["prezzo_sats"]))(
                  prendi(vecchio)))
        vecchio = libro("Nato prima anche lui", prezzo=45_000)
        db_esegui("UPDATE annunci SET foto=? WHERE id=?",
                  json.dumps(["prestolo-prova.jpg"]), vecchio)
        alza("...ma salvandolo da Modifica il valore si scrive",
             lambda: modifica(vecchio, prezzo_sats=45_000), 400,
             "quanto vale")
        prova("...e il no lo lascia com'era", (1, 45_000, 0),
              salvato(vecchio))
    finally:
        SRV.cambio_noto_ora = cambio
        shutil.rmtree(SRV.FOTO_DIR, ignore_errors=True)
        SRV.FOTO_DIR = foto


def _numeri(x):
    if isinstance(x, dict):
        return [n for v in x.values() for n in _numeri(v)]
    if isinstance(x, (list, tuple)):
        return [n for v in x for n in _numeri(v)]
    return [x]


def scena_regole():
    print("\n── 15. LE REGOLE FERREE ──")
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
    scena_solo_moderatori()
    scena_revisione()
    scena_cauzione()
    scena_doppio()
    scena_regole()
    print("\n" + "=" * 66)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 66)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
