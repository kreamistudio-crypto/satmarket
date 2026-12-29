# -*- coding: utf-8 -*-
"""
LE GIFT CARD DI BITPOST, IL GIRO VERO (20 nov 2026, cantiere
bitpost-gift-card).

Il server vero su un database usa-e-getta, con un BITPOST FINTO al posto
di `_bitpost_chiama` (nessuna rete: la gabbia dei collaudi lo pretende).
Il giro: chi compra (111) chiede due carte, il Bitworker (222) le prende,
il webhook firmato porta pagamento, carte e conferma, il Bitworker chiede
l'incasso e la firma passa solo dalla sua parte. In mezzo i cancelli che
non si devono rompere: la leva spenta, chi non e' admin, la firma HMAC
storta o vecchia, l'evento doppio, il webhook fuori ordine, il LINK DELLA
CARTA che non finisce mai nel database, le carte che vede solo chi
compra, le prove della disputa di una parte sola.

NON TOCCA NIENTE DI VERO: config di cartone dal banco dei pagamenti,
PRIMA dell'import del server.

USO:  python collaudo_bitpost_gift_card.py
"""
import asyncio
import hashlib
import hmac
import json
import sqlite3
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova
SEGRETO = "segreto-di-cartone-del-webhook"
XPUB_A = ("xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8Nqtwyb"
          "GhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8")
XPUB_B = ("xpub661MyMwAqRbcFW31YEwpkMuc5THy2PSt5bDMsktWQcFF8syAmRUapSCGu8ED9"
          "W6oDMSgv6Zz8idoc4a6mr8BDzTJY47LJhkJ8UB7WEGuduB")
LINK = "https://checkout.shopify.com/gift_cards/1/segretissimo-4f2a"


def rifiuto(codice, testo, kind):
    """Il no del ponte vero, com'e' scritto in `_bitpost_chiama`."""
    from fastapi import HTTPException
    classe = getattr(banco.SRV, "BitpostRifiuto", None)
    testo = f"Bitpost: {testo} ({kind})"
    return classe(codice, testo, kind) if classe else HTTPException(codice, testo)


class BitpostFinto:
    """Il minimo di Bitpost che serve al giro, in memoria."""

    def __init__(self):
        self.ordini = {}
        self.chiamate = []
        self.prossimo = 12345
        self.minimo = 4200
        self.tagli = [100, 500, 2500, 5000, 50000]
        self.commissione = 500      # `total_fee` di /utils/fees; None = tace
        self.privata = 50           # `private_fee`
        self.pretesa = None         # quella che la creazione accetta; None = total_fee
        self.scatta = None          # la commissione cambia DOPO la prossima lettura
        self.attesa = 0             # secondi per ogni creazione

    def stato(self, o, sid, nome):
        o["status"] = {"id": sid, "name": nome}

    async def __call__(self, metodo, percorso, corpo=None, dati=None,
                       fuori_base=False):
        self.chiamate.append((metodo, percorso, corpo, dati))
        if percorso == "/gift-cards/shoppycode":
            return {"currency": "EUR", "denominations": self.tagli,
                    "max_order_price": 90000,
                    "networks": [{"network": "Bitcoin", "available": True,
                                  "min_order_price": self.minimo}]}
        if percorso == "/utils/fees":
            assert fuori_base, "/utils/fees e' pubblica: niente chiave"
            if self.commissione is None:
                from fastapi import HTTPException
                raise HTTPException(502, "Bitpost non risponde, riprova fra poco")
            fee = self.commissione
            if self.scatta is not None:
                self.commissione, self.scatta = self.scatta[0], None
            return {"networks": [
                {"network": "Liquid", "network_id": 1, "total_fee": 800, "private_fee": 0},
                {"network": "Bitcoin", "network_id": 2, "total_fee": fee,
                 "collected_fee": fee, "fee_charged": True,
                 "available": True, "min_order_sats": 20000,
                 "private_fee": self.privata, "collected_private_fee": self.privata,
                 "private_fee_charged": True}]}
        if percorso == "/shoppycode/orders":
            if self.attesa:
                await asyncio.sleep(self.attesa)
            fee = self.commissione if self.pretesa is None else self.pretesa
            if corpo["expected_published_fee"] != fee:
                # come la API: 409, il `kind`, e MAI quella nuova
                raise rifiuto(409, "Fee changed", "fee_changed")
            oid = self.prossimo
            self.prossimo += 1
            o = {"id": oid, "reference": corpo["reference"],
                 "status": {"id": 1, "name": "Created"},
                 "denomination": corpo["denomination"], "quantity": corpo["quantity"],
                 "price": corpo["denomination"] * corpo["quantity"], "currency": "EUR",
                 "network": "Bitcoin", "buyer_fee": corpo["selected_fee"],
                 "bitworker_fee": fee - corpo["selected_fee"],
                 "total_fee": fee, "total_sats": None, "purchase": None,
                 "buyer_xpub": corpo["buyer_xpub"], "bitworker_xpub": None,
                 "created_at": "2026-11-20T10:00:00"}
            self.ordini[oid] = o
            return o
        parti = percorso.strip("/").split("/")
        oid = int(parti[1])
        o = self.ordini[oid]
        coda = "/".join(parti[2:])
        if coda == "select":
            if o["status"]["id"] != 1:
                from fastapi import HTTPException
                raise HTTPException(400, "Bitpost: Bad status")
            o["bitworker_xpub"] = corpo["bitworker_xpub"]
            o["total_sats"] = 11532
            self.stato(o, 2, "Processing")
            return o
        if coda == "":
            return o
        if coda == "payment":
            # come la API vera (27 nov 2026): niente `address`, solo il link
            return {"network": "Bitcoin", "method": "BitcoinAddress",
                    "destination": "bitcoin:bc1qfintofintofinto?amount=0.00011532",
                    "amount_sats": 11532}
        if coda == "cards":
            return {"quantity": 2, "denomination": 5000, "currency": "EUR",
                    "cards": [{"number": 1, "amount": 5000, "currency": "EUR",
                               "card_url": LINK, "expires_on": "2031-11-19"}],
                    "rejected_cards": [], "refunded_quantity": 0,
                    "missing_cards_deadline": None}
        if coda == "confirm":
            self.stato(o, 8, "Received")
            return o
        if coda == "dispute":
            if metodo == "GET":
                return {"open": True, "evidence": [
                    {"id": 1, "party": "buyer", "comment": "del compratore", "files": []},
                    {"id": 2, "party": "bitworker", "comment": "del bitworker", "files": []}]}
            self.stato(o, 9, "Disputed")
            return o
        if coda == "dispute/evidence":
            return {"open": True, "evidence": []}
        if coda == "cancel":
            if corpo["party"] == "bitworker":
                self.stato(o, 1, "Created")
            else:
                self.stato(o, 11, "Canceled")
            return o
        if coda == "payouts":
            if metodo == "GET":
                return {"network": "Bitcoin", "withdrawable": True, "payouts": [
                    {"party": "buyer", "state": "none", "owed_sats": 0},
                    {"party": "bitworker", "state": "available", "owed_sats": 11000}]}
            return {"party": corpo["party"], "network": "Bitcoin",
                    "state": "awaiting_signature", "amount_sats": 10650,
                    "session_id": 812, "psbt": "cHNidP8BAfinta"}
        if coda == "signature":
            return {"txid": "ab" * 32}
        raise AssertionError(f"rotta finta sconosciuta: {metodo} {percorso}")


def busta(tipo, dati, eid, quando, segreto=SEGRETO, t=None):
    corpo = json.dumps({"id": eid, "type": tipo, "created_at": quando,
                        "data": dati}).encode()
    t = int(time.time()) if t is None else t
    v1 = hmac.new(segreto.encode(), f"{t}.".encode() + corpo,
                  hashlib.sha256).hexdigest()
    return corpo, {"X-Bitpost-Signature": f"t={t},v1={v1}",
                   "Content-Type": "application/json"}


def commissione_che_cambia(c, SRV, finto, db):
    """#136: la commissione si legge da Bitpost ogni volta che nasce qualcosa,
    e se non e' quella mostrata non nasce niente: si chiede una seconda
    conferma, con le cifre nuove. La leva non c'e' piu'."""
    print("\n[la commissione di Bitpost si legge (29 dic 2026, #136)]")
    porta = lambda: [x[2] for x in finto.chiamate if x[1] == "/shoppycode/orders"]
    attese = lambda: [x["expected_published_fee"] for x in porta()]
    letture = lambda: len([1 for x in finto.chiamate if x[1] == "/utils/fees"])
    memoria = lambda **k: getattr(SRV, "_BITPOST_FEE", {}).update(k)

    def riparti(vera, poi=0, pretesa=None):
        """Bitpost dice `vera` (None = tace). `poi`: la cambia subito dopo la
        prima lettura, che e' il cambio delle 2 di notte preso in pieno
        (`(None,)` = da li' tace)."""
        memoria(t=0.0, letta=None)
        finto.commissione, finto.pretesa = vera, pretesa
        finto.scatta = (poi if isinstance(poi, tuple) else (poi,)) if poi else None
        finto.chiamate.clear()

    def stato(chi=111):
        banco.come(chi, admin=True)
        return c.get("/api/bitpost/stato").json()

    def prossimo(chi=111):
        con = SRV._bitpost_db()
        try:
            return SRV._bitpost_prossimo_indice(con, chi)
        finally:
            con.close()

    def ordina(**k):
        banco.come(111, admin=True)
        return c.post("/api/bitpost/ordini", json=dict(
            {"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": prossimo()}, **k))

    def conta(tabella="bitpost_ordini"):
        con = sqlite3.connect(db)
        n = con.execute(f"SELECT COUNT(*) FROM {tabella}").fetchone()[0]
        con.close()
        return n

    def nuove(r):
        """Il no che riapre la conferma: totale nuovo e parte di chi chiede."""
        d = r.json()
        return r.status_code, d.get("motivo"), d.get("quota_totale"), d.get("quota")
    CAMBIATA = "commissione_cambiata"

    # AC-1: si legge, e basta
    riparti(400)
    prova("la pagina dice la commissione di oggi", 400, stato()["quota_totale"])
    r = ordina(quota=200, quota_totale=400)
    prova("...l'ordine la rilegge e nasce con quella: total_fee, mai la private_fee",
          (200, [400], 2), (r.status_code, attese(), letture()))
    riparti(400)
    stato(), stato()
    prova("...due pagine nello stesso minuto: una lettura sola", 1, letture())
    r = ordina(quota_totale=400)
    prova("...senza quota: meta' a testa di quella di oggi", (200, 200, [400]),
          (r.status_code, porta()[-1]["selected_fee"], attese()))

    # AC-2: cambiata dopo che la pagina l'ha mostrata: SENZA LA SECONDA
    # CONFERMA NON NASCE NIENTE, e con la conferma nasce con quella mostrata
    for vera, quota, parte in ((650, 250, 325), (400, 100, 80), (800, 500, 800), (425, 250, 213)):
        riparti(vera)
        prima, ind = conta(), prossimo()
        r = ordina(quota=quota, quota_totale=500)
        prova(f"la pagina diceva 500, oggi e' {vera}: l'ordine NON nasce, e Bitpost non lo sente",
              (409, prima, [], ind), (r.status_code, conta(), attese(), prossimo()))
        prova(f"...{quota} su 500 resta la stessa parte: {parte} su {vera}, da confermare",
              (409, CAMBIATA, vera, parte), nuove(r))
        prova("...e il no e' un testo, anche per un'app aperta da prima", True,
              "non è nato niente" in str(r.json().get("detail")))
        r = ordina(quota=parte, quota_totale=vera)
        o = r.json().get("ordine") or {}
        prova("...confermate le cifre nuove l'ordine nasce, con quelle",
              (200, [vera], parte, vera - parte),
              (r.status_code, attese(), o.get("buyer_fee"), o.get("bitworker_fee")))
    riparti(500)
    prima = conta()
    for nome, visto in (("non lo dice", None), ("lo dice storto", "500"), ("dice un si'/no", True),
                        ("dice zero", 0)):
        prova(f"un'app che {nome} non l'ha mostrata: si chiede", (409, CAMBIATA, 500, prima),
              (*nuove(ordina(quota=250, quota_totale=visto))[:3], conta()))
    R = getattr(SRV, "bitpost_quota_riporta", lambda *x: -1)
    prova("meta' di un totale dispari resta meta', dalle due parti, e i capi restano capi",
          [325, 325, 213, 212, 213, 0, 650],
          [R(213, 425, 650), R(212, 425, 650), R(213, 425, 425), R(212, 425, 425),
           R(325, 650, 425), R(0, 425, 650), R(425, 425, 650)])

    # cambia fra la lettura e la creazione: `fee_changed`
    riparti(500, poi=650)
    prima = conta()
    r = ordina(quota=250, quota_totale=500)
    prova("cambia fra la lettura e l'ordine: una rilettura, NESSUNA riprova, e si chiede",
          ((409, CAMBIATA, 650, 325), [500], 2, prima), (nuove(r), attese(), letture(), conta()))
    riparti(650, poi=700)
    r = ordina(quota=325, quota_totale=650)
    prova("...cambia ancora mentre conferma: si chiede ancora",
          ((409, CAMBIATA, 700, 350), [650], prima), (nuove(r), attese(), conta()))
    r = ordina(quota=350, quota_totale=700)
    prova("...e alla conferma giusta nasce, una volta sola", (200, [650, 700], 350, prima + 1),
          (r.status_code, attese(), porta()[-1]["selected_fee"], conta()))

    # AC-4: Bitpost tace, o la dice storta: non nasce niente
    for nome, vera in (("tace", None), ("dice una cosa storta", "400")):
        riparti(vera)
        prima = conta(), conta("bitpost_offerte")
        r = ordina(quota=200, quota_totale=400)
        r2 = c.post("/api/bitpost/offerte", json={
            "massimo": 10000, "quota": 200, "quota_totale": 400, "durata_ore": 6,
            "xpub": XPUB_A, "indice": prossimo()})
        prova(f"Bitpost {nome}: ne' ordine ne' annuncio, e un messaggio chiaro",
              (502, 502, True, True, [], prima),
              (r.status_code, r2.status_code, "commissione di oggi" in r.json()["detail"],
               "non è nato niente" in r2.json()["detail"], attese(), (conta(), conta("bitpost_offerte"))))
        d = stato()
        prova("...e la pagina si apre lo stesso, senza un numero vecchio", (None, True),
              (d.get("quota_totale", "manca"), bool(d["catalogo"])))
    riparti(None)
    stato(), stato()
    prova("...il silenzio non si richiede a ogni pagina", 1, letture())
    memoria(t=time.time() - 11)
    finto.commissione = 400
    prova("...e passati dieci secondi si richiede", 400, stato()["quota_totale"])
    L = getattr(SRV, "bitpost_fee_letta", lambda d: "manca")
    btc = lambda **k: {"networks": [dict({"network": "Bitcoin", "total_fee": 400, "private_fee": 50}, **k)]}
    prova("una lettura storta non diventa una commissione", [None] * 9 + [400, 0],
          [L(x) for x in (None, {}, [], {"networks": [{"network": "Liquid", "total_fee": 800}]},
                          btc(total_fee="400"), btc(total_fee=-1), btc(total_fee=412.5),
                          btc(total_fee=True), btc(total_fee=5001), btc(), btc(total_fee=0))])

    # AC-3: anche chi pubblica un annuncio
    riparti(650)
    banco.come(222, admin=True)
    corpo = {"massimo": 10000, "quota": 250, "quota_totale": 500, "durata_ore": 6,
             "xpub": XPUB_B, "indice": prossimo(222)}
    prima = conta("bitpost_offerte")
    r = c.post("/api/bitpost/offerte", json=corpo)
    prova("la pagina diceva 500, oggi e' 650: nemmeno l'annuncio nasce, e si chiede",
          ((409, CAMBIATA, 650, 325), prima), (nuove(r), conta("bitpost_offerte")))
    r = c.post("/api/bitpost/offerte", json=dict(corpo, quota=325, quota_totale=650))
    prova("...confermato, nasce con le cifre nuove", (200, prima + 1), (r.status_code, conta("bitpost_offerte")))
    c.post(f"/api/bitpost/offerte/{r.json().get('id')}/ritira")

    # AC-5: LA LEVA NON C'E' PIU'
    import config
    riparti(400)
    con = SRV.db()
    SRV._leve_pannello_tabella(con)
    con.execute("INSERT OR REPLACE INTO leve_pannello(chiave, valore, chi, quando) "
                "VALUES('BITPOST_QUOTA_TOTALE', ?, 999, 1)", (json.dumps({"t": "=", "v": 777}),))
    con.commit()
    con.close()
    SRV._leve_pannello_sopra_il_config()
    r = ordina(quota_totale=400)
    prova("un valore rimasto nel pannello e nel config non conta e non rompe niente",
          (777, 200, [400]), (getattr(config, "BITPOST_QUOTA_TOTALE", None), r.status_code, attese()))
    banco.come(999, admin=True)
    r = c.get("/api/admin/leve")
    prova("...il pannello si apre e non la mostra", (200, False),
          (r.status_code, "BITPOST_QUOTA_TOTALE" in r.text))
    prova("...e non la lascia scrivere", True,
          c.post("/api/admin/leve/BITPOST_QUOTA_TOTALE", json={"valore": 500}).status_code >= 400)

    # un annuncio nato prima della colonna `quota_su`: il totale di partenza
    # e' quello che la leva diceva allora, letto una volta sola
    for vecchia, atteso in ((400, 400), ("storta", 500), (None, 500)):
        if vecchia is None:
            del config.BITPOST_QUOTA_TOTALE
        else:
            config.BITPOST_QUOTA_TOTALE = vecchia
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE bitpost_offerte(id INTEGER PRIMARY KEY, quota INTEGER)")
        con.execute("INSERT INTO bitpost_offerte(quota) VALUES (100)")
        SRV._bitpost_prepara(con)
        config.BITPOST_QUOTA_TOTALE = 650
        SRV._bitpost_prepara(con)
        prova(f"un annuncio di prima, con la leva a {vecchia}: nato su {atteso}", (100, atteso),
              con.execute("SELECT quota, quota_su FROM bitpost_offerte").fetchone())
        con.close()
    del config.BITPOST_QUOTA_TOTALE
    con = SRV.db()
    con.execute("DELETE FROM leve_pannello WHERE chiave='BITPOST_QUOTA_TOTALE'")
    con.commit()
    con.close()

    # AC-2 e AC-4: l'annuncio
    def annuncio(quota, su):
        banco.come(222, admin=True)
        return c.post("/api/bitpost/offerte", json={
            "massimo": 10000, "quota": quota, "quota_totale": su, "durata_ore": 6,
            "xpub": XPUB_B, "indice": prossimo(222)}).json()["id"]

    def compra(fid, **k):
        banco.come(111, admin=True)
        return c.post(f"/api/bitpost/offerte/{fid}/compra", json=dict(
            {"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": prossimo()}, **k))

    def stato_annuncio(fid):
        con = sqlite3.connect(db)
        r = con.execute("SELECT stato, ordine_id FROM bitpost_offerte WHERE id=?", (fid,)).fetchone()
        con.close()
        return tuple(r)

    riparti(500)
    fid = annuncio(100, 500)
    fid2 = annuncio(250, 500)
    riparti(650)
    viste = {f["id"]: (f["quota"], f["quota_su"]) for f in stato()["offerte"]}
    prova("annunci di ieri, commissione di oggi: chi compra vede le cifre di oggi",
          ((130, 650), (325, 650)), (viste.get(fid), viste.get(fid2)))
    finto.chiamate.clear()
    r = compra(fid, quota_totale=650)
    o = r.json().get("ordine") or {}
    prova("...e comprando resta il quinto scelto da chi ha pubblicato",
          (200, [650], 520, 130),
          (r.status_code, attese(), o.get("buyer_fee"), o.get("bitworker_fee")))
    riparti(None)
    viste = {f["id"]: (f["quota"], f["quota_su"]) for f in stato()["offerte"]}
    prova("Bitpost tace: l'annuncio resta in elenco con la sua proporzione", (250, 500), viste.get(fid2))
    r = compra(fid2, quota_totale=650)
    prova("...ma non si compra: nessun ordine, e resta aperto", (502, [], ("aperta", 0)),
          (r.status_code, attese(), stato_annuncio(fid2)))
    riparti(650)
    prima = conta()
    r = compra(fid2, quota_totale=500)
    prova("chi compra aveva visto 500, oggi e' 650: non nasce, si chiede, e l'annuncio resta aperto",
          ((409, CAMBIATA, 650, 325), [], prima, ("aperta", 0)),
          (nuove(r), attese(), conta(), stato_annuncio(fid2)))
    for nome, poi, atteso in (("la rilettura dice la stessa", 0, [650]),
                              ("la rilettura tace", (None,), [650])):
        riparti(650, poi=poi, pretesa=999)
        prima = conta()
        r = compra(fid2, quota_totale=650)
        prova(f"{nome}: un no chiaro, nessun ordine, e l'annuncio torna aperto",
              (409, True, atteso, prima, ("aperta", 0)),
              (r.status_code, "l'ordine non è nato" in r.json()["detail"], attese(),
               conta(), stato_annuncio(fid2)))
    riparti(650, poi=700)
    prima = conta()
    r = compra(fid2, quota_totale=650)
    prova("cambia mentre compra: nessuna riprova, si chiede, e l'annuncio torna aperto",
          ((409, CAMBIATA, 700, 350), [650], prima, ("aperta", 0)),
          (nuove(r), attese(), conta(), stato_annuncio(fid2)))
    r = compra(fid2, quota_totale=700)
    prova("...e alla seconda conferma si compra a meta', con quella mostrata", (200, "presa", [650, 700], 350),
          (r.status_code, stato_annuncio(fid2)[0], attese(), porta()[-1]["selected_fee"]))

    # un errore diverso ferma tutto: a rete muta l'ordine puo' essere nato
    from fastapi import HTTPException
    for nome, guaio, atteso in (
            ("Bitpost muto", HTTPException(502, "Bitpost non risponde, riprova fra poco"), 502),
            ("un altro 409", rifiuto(409, "Duplicated reference", "duplicated"), 409)):
        riparti(500, poi=650)
        vero = SRV._bitpost_chiama

        async def guasto(metodo, percorso, corpo=None, dati=None, fuori_base=False):
            if percorso == "/shoppycode/orders":
                finto.chiamate.append((metodo, percorso, corpo, dati))
                raise guaio
            return await vero(metodo, percorso, corpo, dati, fuori_base)
        SRV._bitpost_chiama = guasto
        prima = conta()
        r = ordina(quota_totale=500)
        prova(f"{nome} alla creazione: ci si ferma li', senza riprovare",
              (atteso, 1, prima), (r.status_code, len(porta()), conta()))
        SRV._bitpost_chiama = vero

    # AC-4: due dita insieme, lo stesso tocco due volte
    import httpx

    async def insieme(*richieste):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=SRV.app),
                                     base_url="http://prova") as h:
            return await asyncio.gather(*(h.post(u, json=j) for u, j in richieste))
    riparti(500)
    fid = annuncio(250, 500)
    banco.come(111, admin=True)
    ind = prossimo()
    corpo = {"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ind}
    # anche con una lettura lenta: la seconda puo' arrivare a ordine gia' nato
    veloce = SRV._bitpost_chiama
    giro = [0]

    async def lenta(metodo, percorso, *a, **k):
        if percorso == "/utils/fees":
            giro[0] += 1
            await asyncio.sleep(0.15 if giro[0] % 2 == 0 else 0)
        return await veloce(metodo, percorso, *a, **k)
    for nome, chiama in (("", veloce), (", la seconda con la lettura lenta", lenta)):
        SRV._bitpost_chiama = chiama
        for u, dove in (("/api/bitpost/ordini", "sulla richiesta"),
                        (f"/api/bitpost/offerte/{fid}/compra", "sull'annuncio")):
            riparti(500)
            finto.attesa, prima = 0.02, conta()
            rr = asyncio.run(insieme((u, corpo), (u, corpo)))
            prova(f"doppio tocco {dove}{nome}: un ordine solo, anche su Bitpost",
                  ([200, 409], prima + 1, 1),
                  (sorted(x.status_code for x in rr), conta(),
                   len([o for o in finto.ordini.values() if o["reference"] in {x["reference"] for x in porta()}])))
            corpo = dict(corpo, indice=corpo["indice"] + 1)
        prova("...e l'annuncio resta preso", "presa", stato_annuncio(fid)[0])
        riparti(500)
        SRV._bitpost_chiama = veloce
        fid = annuncio(250, 500) if not nome else fid
        banco.come(111, admin=True)
    finto.attesa = 0
    riparti(500)


def main():
    print("=" * 58)
    print("  LE GIFT CARD DI BITPOST — il giro vero, col Bitpost finto")
    print("=" * 58)
    db = banco.avvio()
    SRV = banco.SRV
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    finto = BitpostFinto()
    SRV._bitpost_chiama = finto
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    SRV.ADMIN_IDS = [111, 222, 999]
    SRV.BITPOST_API_KEY = "bpk_cartone"
    SRV.BITPOST_WEBHOOK_SEGRETO = SEGRETO
    SRV._frena = lambda *a, **k: None
    # mempool di cartone: le monete dell'indirizzo del deposito (#139)
    rete = {"utxo": [], "muta": False, "chiesto": []}

    async def utxo_finte(indirizzo, base=""):
        rete["chiesto"].append((indirizzo, base))
        if rete["muta"]:
            raise OSError("muta")
        return rete["utxo"]
    SRV.onchain_mempool_utxo = utxo_finte

    print("\n[il cancello]")
    SRV.BITPOST_ATTIVO = False
    banco.come(111, admin=True)
    prova("leva spenta: la pagina non esiste, nemmeno per un admin", 404,
          c.get("/api/bitpost/stato").status_code)
    SRV.BITPOST_ATTIVO = True
    SRV.ADMIN_IDS = [999]
    prova("accesa, solo admin: chi non lo e' non la vede", 404,
          c.get("/api/bitpost/stato").status_code)
    SRV.ADMIN_IDS = [111, 222, 999]
    d = c.get("/api/bitpost/stato").json()
    prova("admin: catalogo, tetto 250 € e il primo numero di conto",
          (5000 in d["catalogo"]["denominations"], 250, 0, []),
          (True, d["max_euro"], d["prossimo_indice"], d["miei"]))

    print("\n[chi compra chiede le carte]")
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 50000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("500 € oltre il nostro tetto di 250: no", (400, True),
          (r.status_code, "250" in r.json()["detail"]))
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 500, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("5 € sotto il minimo di Bitcoin: no", 400, r.status_code)
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 2,
                                            "xpub": "tpubNONVA", "indice": 0})
    prova("una tpub non e' mainnet: no", 400, r.status_code)
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 2,
                                            "xpub": "xprv9s21ZrQH143K", "indice": 0})
    prova("una privata non entra", (400, True),
          (r.status_code, "PRIVATA" in r.json()["detail"]))
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 2,
                                            "xpub": XPUB_A, "indice": 0})
    prova("due carte da 50 €: l'ordine nasce", 200, r.status_code)
    oid = r.json()["ordine"]["id"]
    inviato = [x for x in finto.chiamate if x[1] == "/shoppycode/orders"][-1][2]
    prova("a Bitpost: la xpub, il webhook di casa, la rete Bitcoin DETTA "
          "(senza, Bitpost sceglie Liquid)",
          (XPUB_A, True, "Bitcoin"),
          (inviato["buyer_xpub"], inviato["webhook_url"].endswith("/api/bitpost/webhook"),
           inviato.get("network")))
    prova("la risposta non ripete la xpub", False,
          "buyer_xpub" in r.json()["ordine"])
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 2,
                                            "xpub": XPUB_A, "indice": 0})
    prova("lo stesso numero di conto due volte: no", 409, r.status_code)
    prova("...e il prossimo e' l'1", 1,
          c.get("/api/bitpost/stato").json()["prossimo_indice"])
    prova("chi compra non prende il suo ordine", 400,
          c.post(f"/api/bitpost/ordini/{oid}/prendi",
                 json={"xpub": XPUB_B, "indice": 1}).status_code)

    print("\n[il Bitworker lo prende]")
    banco.come(222, admin=True)
    d = c.get("/api/bitpost/stato").json()
    prova("in bacheca, senza xpub ne' reference", (1, False, False),
          (len(d["bacheca"]), "buyer_xpub" in d["bacheca"][0],
           "reference" in d["bacheca"][0]))
    banco.DETTO.clear()
    r = c.post(f"/api/bitpost/ordini/{oid}/prendi", json={"xpub": XPUB_B, "indice": 0})
    prova("preso", 200, r.status_code)
    prova("...e chi compra lo sa", [111], [x[0] for x in banco.DETTO])
    # «I miei scambi» del P2P (#94): lo stesso ordine da tutte e due le parti
    d = c.get("/api/bitpost/stato").json()
    prova("preso: fuori dalla bacheca, fra i miei di chi vende", ([], [(oid, "bitworker", 2)]),
          (d["bacheca"], [(x["id"], x["ruolo"], x["status"]["id"]) for x in d["miei"]]))
    banco.come(111, admin=True)
    prova("...e fra quelli di chi compra", [(oid, "compratore", 2, False)],
          [(x["id"], x["ruolo"], x["status"]["id"], x["firmato"])
           for x in c.get("/api/bitpost/stato").json()["miei"]])
    banco.come(333, admin=True)
    prova("un terzo non vede l'ordine", 404, c.get(f"/api/bitpost/ordini/{oid}").status_code)
    banco.come(111, admin=True)
    d = c.get(f"/api/bitpost/ordini/{oid}").json()
    prova("chi compra vede il pagamento, non `purchase`", (11532, False),
          (d["pagamento"]["amount_sats"], "purchase" in d["ordine"]))
    prova("...con l'indirizzo ricavato dal link bitcoin: (la API vera non lo "
          "manda a parte)", "bc1qfintofintofinto", d["pagamento"].get("address"))
    banco.come(222, admin=True)
    prova("il Bitworker il pagamento non lo vede", False,
          "pagamento" in c.get(f"/api/bitpost/ordini/{oid}").json())

    print("\n[il deposito in attesa (#139)]")
    TX = "cd" * 32
    moneta = {"txid": TX, "vout": 0, "value": 11532,
              "status": {"confirmed": False}}

    def vista(chi):
        banco.come(chi, admin=True)
        return c.get(f"/api/bitpost/ordini/{oid}").json()

    def riga_db():
        con = SRV.db()
        try:
            return con.execute("SELECT stato FROM bitpost_ordini WHERE id=?",
                               (oid,)).fetchone()[0]
        finally:
            con.close()

    prova("niente in rete: niente deposito", False, "deposito" in vista(111))
    prova("...guardato su mempool di MAINNET, all'indirizzo del pagamento",
          ("bc1qfintofintofinto", "https://mempool.space/api"), rete["chiesto"][-1])
    rete["utxo"] = [dict(moneta, value=5000)]
    d = vista(111)
    prova("pagato a meta': si dice quanto, l'annulla resta", (5000, 11532),
          (d["deposito"]["visti"], d["deposito"]["dovuto"]))
    rete["utxo"] = [moneta]
    d = vista(111)
    prova("visto senza conferme: chi paga ha transazione ed esploratore",
          (TX, 11532, False, "https://mempool.space"),
          tuple(d["deposito"][k] for k in ("txid", "visti", "confermato", "esploratore")))
    prova("...ma per Bitpost e' ancora da pagare (decide lui)", (2, 2),
          (d["ordine"]["status"]["id"], riga_db()))
    d = vista(222)
    prova("la vede anche chi vende, senza pagamento ne' cose da comprare",
          (TX, False, None),
          (d["deposito"]["txid"], "pagamento" in d, d["ordine"].get("purchase")))
    prova("...e sta nella sua card, senza aprire l'ordine", TX,
          c.get("/api/bitpost/stato").json()["miei"][0]["deposito"]["txid"])
    prova("...e non puo' rinunciare prima della conferma", 409,
          c.post(f"/api/bitpost/ordini/{oid}/annulla").status_code)
    banco.come(111, admin=True)
    prova("...ne' chi compra annullare", 409,
          c.post(f"/api/bitpost/ordini/{oid}/annulla").status_code)
    rete["muta"] = True
    prova("mempool muto: resta l'ultima lettura", TX, vista(111)["deposito"]["txid"])
    rete["muta"] = False

    # l'avviso di Bitpost non arriva: ci pensa la ronda
    in_conferma = dict(finto.ordini[oid])
    finto.stato(in_conferma, 3, "Confirming")
    finto.ordini[oid] = in_conferma
    banco.DETTO.clear()
    asyncio.run(SRV._bitpost_ronda_depositi())
    prova("avviso mancante: la ronda porta lo stato avanti e avvisa chi vende",
          (3, [222]), (riga_db(), [x[0] for x in banco.DETTO]))
    corpo, t = busta("order.status_changed", {"reason": "x", "order": in_conferma},
                     "ev-tardi-3", "2026-11-20T10:02:00Z")
    c.post("/api/bitpost/webhook", content=corpo, headers=t)
    prova("avviso in ritardo: nessun doppione", 1, len(banco.DETTO))
    corpo, t = busta("order.status_changed",
                     {"reason": "x", "order": dict(in_conferma, status={"id": 2})},
                     "ev-tardi-2", "2026-11-20T10:03:00Z")
    c.post("/api/bitpost/webhook", content=corpo, headers=t)
    prova("...e uno «da pagare» in ritardo non riporta indietro", 3, riga_db())
    rete["utxo"] = [dict(moneta, status={"confirmed": True})]
    d = vista(111)
    prova("confermata in rete ma Bitpost non ancora: in conferma, non pagato",
          (True, 3), (d["deposito"]["confermato"], d["ordine"]["status"]["id"]))
    rete["utxo"] = []
    con = SRV._bitpost_db()
    SRV._bitpost_applica(con, dict(in_conferma, status={"id": 1}))
    prova("tornato in bacheca: l'indirizzo e la transazione di prima si scordano",
          ("", "", 0), tuple(con.execute("SELECT dep_indirizzo, dep_txid, dep_visti FROM "
                                         "bitpost_ordini WHERE id=?", (oid,)).fetchone()))
    SRV._bitpost_applica(con, in_conferma)
    con.commit()
    con.close()
    banco.come(222, admin=True)

    print("\n[il webhook: la firma]")
    o = dict(finto.ordini[oid])
    finto.stato(o, 1000, "GiftCardPurchasing")
    o["purchase"] = {"url": "https://thegiftcard.shoppycode.com/",
                     "recipient_email": "giftcard-x@gift.bitpost.shop",
                     "denomination": 5000, "quantity": 2, "currency": "EUR"}
    finto.ordini[oid] = o
    corpo, t = busta("order.status_changed", {"reason": "x", "order": o},
                     "ev-1", "2026-11-20T10:05:00Z", segreto="sbagliato")
    prova("firma storta: 401", 401,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    corpo, t = busta("order.status_changed", {"reason": "x", "order": o},
                     "ev-1", "2026-11-20T10:05:00Z", t=int(time.time()) - 600)
    prova("firma di dieci minuti fa: 401", 401,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    SRV.BITPOST_WEBHOOK_SEGRETO = "INCOLLA_QUI_IL_SEGRETO"
    corpo, t = busta("order.status_changed", {"reason": "x", "order": o},
                     "ev-1", "2026-11-20T10:05:00Z", segreto="INCOLLA_QUI_IL_SEGRETO")
    prova("col segnaposto nel config non passa niente", 401,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    SRV.BITPOST_WEBHOOK_SEGRETO = SEGRETO
    banco.DETTO.clear()
    corpo, t = busta("order.status_changed", {"reason": "x", "order": o},
                     "ev-1", "2026-11-20T10:05:00Z")
    prova("firma giusta: 200", 200,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    prova("...e il Bitworker sa che deve comprare", [222], [x[0] for x in banco.DETTO])
    prova("la stessa busta di nuovo: 200 e niente di nuovo", (200, True),
          (c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code,
           len(banco.DETTO) == 1))
    vecchio = dict(o)
    finto.stato(vecchio, 2, "Processing")
    corpo, t = busta("order.status_changed", {"reason": "x", "order": vecchio},
                     "ev-0", "2026-11-20T10:01:00Z")
    c.post("/api/bitpost/webhook", content=corpo, headers=t)
    con = SRV.db()
    prova("un evento piu' vecchio arrivato dopo non torna indietro", 1000,
          con.execute("SELECT stato FROM bitpost_ordini WHERE id=?", (oid,)).fetchone()[0])
    con.close()
    d = c.get(f"/api/bitpost/ordini/{oid}").json()
    prova("il Bitworker vede cosa comprare e dove regalarlo",
          "giftcard-x@gift.bitpost.shop", d["ordine"]["purchase"]["recipient_email"])

    print("\n[le carte]")
    banco.DETTO.clear()
    carta = {"number": 1, "amount": 5000, "currency": "EUR", "card_url": LINK,
             "expires_on": "2031-11-19", "received_at": "2026-11-20T11:00:00",
             "delivered_at": "2026-11-20T11:00:01"}
    corpo, t = busta("order.gift_card_delivered", {"card": carta, "order": o},
                     "ev-2", "2026-11-20T11:00:01Z")
    prova("carta arrivata: 200", 200,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    prova("...chi compra lo sa", [111], [x[0] for x in banco.DETTO])
    crudo = open(db, "rb").read()
    prova("IL LINK DELLA CARTA NON E' NEL DATABASE", False,
          b"segretissimo" in crudo)
    con = SRV.db()
    prova("...ma i suoi dati si'", (1, 5000, "2031-11-19"),
          tuple(con.execute("SELECT numero, importo, scade FROM bitpost_carte "
                            "WHERE ordine_id=?", (oid,)).fetchone()))
    con.close()
    prova("il Bitworker le carte non le vede", 403,
          c.get(f"/api/bitpost/ordini/{oid}/carte").status_code)
    banco.come(111, admin=True)
    r = c.get(f"/api/bitpost/ordini/{oid}/carte")
    prova("chi compra si', col link riletto da Bitpost", (200, LINK),
          (r.status_code, r.json()["carte"][0]["card_url"]))

    print("\n[conferma, disputa, prove]")
    finto.stato(finto.ordini[oid], 1002, "GiftCardWaitingConfirm")
    banco.come(222, admin=True)
    prova("il Bitworker non conferma al posto di chi compra", 403,
          c.post(f"/api/bitpost/ordini/{oid}/conferma").status_code)
    banco.come(111, admin=True)
    prova("disputa senza motivo: no", 400,
          c.post(f"/api/bitpost/ordini/{oid}/disputa", json={}).status_code)
    prova("disputa: si'", 200, c.post(f"/api/bitpost/ordini/{oid}/disputa",
          json={"motivo": "NotWorking", "note": "la 1 dice gia' usata"}).status_code)
    prova("...a Bitpost arrivano motivo e note",
          {"reason": "NotWorking", "notes": "la 1 dice gia' usata"},
          [x for x in finto.chiamate if x[1].endswith("/dispute")][-1][2])
    d = c.get(f"/api/bitpost/ordini/{oid}").json()
    prova("chi compra vede solo le SUE prove", ["del compratore"],
          [p["comment"] for p in d["disputa"]["prove"]])
    banco.come(222, admin=True)
    prova("il Bitworker manda la sua prova, come bitworker", (200, "bitworker"),
          (c.post(f"/api/bitpost/ordini/{oid}/prove",
                  json={"commento": "erano nuove"}).status_code,
           finto.chiamate[-1][3]["party"]))

    print("\n[l'incasso e la firma]")
    finto.stato(finto.ordini[oid], 8, "Received")
    d = c.get(f"/api/bitpost/ordini/{oid}").json()
    prova("il Bitworker ha il suo incasso disponibile", ("available", 11000),
          (d["incasso"]["state"], d["incasso"]["owed_sats"]))
    prova("un indirizzo di testnet non va", 400,
          c.post(f"/api/bitpost/ordini/{oid}/incasso",
                 json={"indirizzo": "tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx"}).status_code)
    r = c.post(f"/api/bitpost/ordini/{oid}/incasso",
               json={"indirizzo": "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4"})
    prova("un bc1 maiuscolo va, e si manda minuscolo", (200, "bitworker",
          "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"),
          (r.status_code, finto.chiamate[-1][2]["party"], finto.chiamate[-1][2]["address"]))
    banco.come(111, admin=True)
    prova("chi compra non firma la sessione del Bitworker", 404,
          c.post(f"/api/bitpost/ordini/{oid}/firma",
                 json={"sessione": 812, "psbt": "cHNidP8"}).status_code)
    banco.come(222, admin=True)
    d = c.get(f"/api/bitpost/ordini/{oid}").json()
    prova("la firma aspetta il telefono del Bitworker", [812],
          [f["sessione"] for f in d["firme"]])
    r = c.post(f"/api/bitpost/ordini/{oid}/firma",
               json={"sessione": 812, "psbt": "cHNidP8firmata"})
    prova("il Bitworker firma: parte", (200, "ab" * 32), (r.status_code, r.json()["txid"]))
    prova("...e la firma non aspetta piu'", [],
          c.get(f"/api/bitpost/ordini/{oid}").json()["firme"])
    firmato = lambda: [x["firmato"] for x in c.get("/api/bitpost/stato").json()["miei"] if x["id"] == oid]
    prova("...e la lista dice che ha gia' firmato (#94)", [True], firmato())
    banco.come(111, admin=True)
    prova("...ma non a chi compra: la firma non e' sua", [False], firmato())

    print("\n[la webhook di una firma chiesta, e un ordine non nostro]")
    corpo, t = busta("order.signature_requested",
                     {"session_id": 900, "network": "Bitcoin", "party": "buyer",
                      "pset": "cHNidP8BAaltra", "recipient": {"address": "bc1q", "amount_sats": 5},
                      "expires_at": "2026-11-21T10:00:00Z", "order": finto.ordini[oid]},
                     "ev-3", "2026-11-20T12:00:00Z")
    c.post("/api/bitpost/webhook", content=corpo, headers=t)
    banco.come(111, admin=True)
    prova("chi compra ritrova la sua firma da fare", [900],
          [f["sessione"] for f in c.get(f"/api/bitpost/ordini/{oid}").json()["firme"]])
    corpo, t = busta("order.status_changed", {"order": {"id": 1, "status": {"id": 8}}},
                     "ev-4", "2026-11-20T12:00:00Z")
    prova("un ordine che non e' nostro: 200 e basta", 200,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)

    print("\n[nel P2P: la quota, la durata, la ronda delle scadute (21 nov 2026)]")
    banco.come(111, admin=True)
    ind = c.get("/api/bitpost/stato").json()
    prova("lo stato dice la commissione intera e le durate",
          (500, [1, 6, 24, 72]), (ind["quota_totale"], ind["durate_ore"]))
    base = {"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ind["prossimo_indice"]}
    prova("una quota oltre il totale: no", 400,
          c.post("/api/bitpost/ordini", json=dict(base, quota=600)).status_code)
    prova("...una durata fuori elenco: no", 400,
          c.post("/api/bitpost/ordini", json=dict(base, quota=400, durata_ore=5)).status_code)
    r = c.post("/api/bitpost/ordini", json=dict(base, quota=400, durata_ore=1))
    oq = r.json()["ordine"]["id"]
    corpo_q = [x[2] for x in finto.chiamate if x[1] == "/shoppycode/orders"][-1]
    prova("la quota arriva a Bitpost come selected_fee, col totale atteso",
          (200, 400, 500), (r.status_code, corpo_q["selected_fee"], corpo_q["expected_published_fee"]))
    banco.come(222, admin=True)
    in_bacheca = [o["id"] for o in c.get("/api/bitpost/stato").json()["bacheca"]]
    prova("...chi vende la vede in bacheca, con la scadenza", True, oq in in_bacheca)
    con = sqlite3.connect(db)
    con.execute("UPDATE bitpost_ordini SET scade=? WHERE id=?", (int(time.time()) - 5, oq))
    con.commit()
    con.close()
    prova("scaduta: sparisce dalla bacheca", False,
          oq in [o["id"] for o in c.get("/api/bitpost/stato").json()["bacheca"]])
    prova("...e non si puo' piu' prendere", 409,
          c.post(f"/api/bitpost/ordini/{oq}/prendi", json={"xpub": XPUB_B, "indice": 0}).status_code)
    banco.DETTO.clear()
    chiuse = asyncio.run(SRV._bitpost_ronda_scadute())
    con = sqlite3.connect(db)
    st = con.execute("SELECT stato FROM bitpost_ordini WHERE id=?", (oq,)).fetchone()[0]
    con.close()
    prova("la ronda la annulla da Bitpost, come chi compra, e glielo dice",
          (1, 11, ["buyer"], [111]),
          (chiuse, st, [x[2]["party"] for x in finto.chiamate if x[1] == f"/orders/{oq}/cancel"],
           [x[0] for x in banco.DETTO]))
    prova("...e al giro dopo non c'e' piu' niente da chiudere", 0,
          asyncio.run(SRV._bitpost_ronda_scadute()))

    print("\n[una sola carta da 10 €: nel libro P2P di chi la puo' prendere (#94)]")
    finto.tagli = [100, 500, 1000, 2500, 5000, 50000]
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    banco.come(111, admin=True)
    dieci = {"quota_totale": 500, "taglio": 1000, "quanti": 1, "xpub": XPUB_A,
             "indice": c.get("/api/bitpost/stato").json()["prossimo_indice"]}
    r = c.post("/api/bitpost/ordini", json=dieci)
    prova("sotto il minimo on-chain di Bitpost l'ordine non nasce, e lo dice", (400, True),
          (r.status_code, "il minimo per ordine è 42" in r.json()["detail"]))
    finto.minimo = 0
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    r = c.post("/api/bitpost/ordini", json=dieci)
    o10 = r.json()["ordine"]["id"]
    banco.come(222, admin=True)
    visti = lambda: [(x["denomination"], x["quantity"]) for x in
                     c.get("/api/bitpost/stato").json()["bacheca"] if x["id"] == o10]
    prova("...se Bitpost la ammette, chi vende la vede", (200, [(1000, 1)]), (r.status_code, visti()))
    banco.come(111, admin=True)
    c.post(f"/api/bitpost/ordini/{o10}/annulla")
    banco.come(222, admin=True)
    prova("...e annullata sparisce", [], visti())
    finto.minimo, finto.tagli = 4200, [100, 500, 2500, 5000, 50000]
    SRV._BITPOST_CATALOGO.update(t=0, d=None)

    print("\n[«Vendi gift card»: l'annuncio di chi vende (21 nov 2026)]")
    banco.come(222, admin=True)
    s2 = c.get("/api/bitpost/stato").json()
    iv = s2["prossimo_indice"]
    av = {"massimo": 10000, "quota": 100, "quota_totale": 500, "durata_ore": 6, "xpub": XPUB_B, "indice": iv}
    prova("una quota fuori misura: no", 400,
          c.post("/api/bitpost/offerte", json=dict(av, quota=900)).status_code)
    prova("...oltre il nostro tetto di 250 €: no", 400,
          c.post("/api/bitpost/offerte", json=dict(av, massimo=30000)).status_code)
    r = c.post("/api/bitpost/offerte", json=av)
    fid = r.json().get("id")
    prova("l'annuncio nasce, e il suo numero di conto e' riservato", (200, iv + 1),
          (r.status_code, c.get("/api/bitpost/stato").json()["prossimo_indice"]))
    prova("...chi l'ha pubblicato lo vede fra i suoi, non fra quelli da comprare",
          ([fid], []), ([f["id"] for f in c.get("/api/bitpost/stato").json()["mie_offerte"]],
                        [f["id"] for f in c.get("/api/bitpost/stato").json()["offerte"]]))
    banco.come(111, admin=True)
    s1 = c.get("/api/bitpost/stato").json()
    viste = {f["id"]: f for f in s1["offerte"]}
    prova("chi compra lo vede, senza la xpub e senza chi l'ha pubblicato",
          (True, ["creato", "id", "massimo", "minimo", "quota", "quota_su", "scade"]),
          (fid in viste, sorted(viste.get(fid, {}))))
    ib = s1["prossimo_indice"]
    prova("oltre il massimo dell'annuncio: no", 400,
          c.post(f"/api/bitpost/offerte/{fid}/compra",
                 json={"quota_totale": 500, "taglio": 5000, "quanti": 3, "xpub": XPUB_A, "indice": ib}).status_code)
    banco.DETTO.clear()
    r = c.post(f"/api/bitpost/offerte/{fid}/compra",
               json={"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ib})
    nuovo_id = r.json()["ordine"]["id"]
    corpo_f = [x[2] for x in finto.chiamate if x[1] == "/shoppycode/orders"][-1]
    sel = [x[2] for x in finto.chiamate if x[1] == f"/orders/{nuovo_id}/select"]
    prova("compra: l'ordine nasce con la quota che resta, e si aggancia a chi vende",
          (200, True, 400, [XPUB_B], 2),
          (r.status_code, r.json()["agganciato"], corpo_f["selected_fee"],
           [x["bitworker_xpub"] for x in sel], finto.ordini[nuovo_id]["status"]["id"]))
    con = sqlite3.connect(db)
    riga = con.execute("SELECT bitworker_id, bitworker_indice FROM bitpost_ordini WHERE id=?",
                       (nuovo_id,)).fetchone()
    stf = con.execute("SELECT stato, ordine_id FROM bitpost_offerte WHERE id=?", (fid,)).fetchone()
    con.close()
    prova("...chi vende incassera' col numero lasciato pubblicando, e l'annuncio e' chiuso",
          ((222, iv), ("presa", nuovo_id)), (tuple(riga), tuple(stf)))
    prova("...e chi vende lo sa", [222], [x[0] for x in banco.DETTO])
    prova("un secondo dito sullo stesso annuncio: non c'e' piu'", 409,
          c.post(f"/api/bitpost/offerte/{fid}/compra",
                 json={"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ib + 1}).status_code)
    banco.come(222, admin=True)
    r = c.post("/api/bitpost/offerte", json=dict(av, indice=c.get("/api/bitpost/stato").json()["prossimo_indice"]))
    f2 = r.json()["id"]
    prova("ritira: l'annuncio sparisce", (200, []),
          (c.post(f"/api/bitpost/offerte/{f2}/ritira").status_code,
           [f["id"] for f in c.get("/api/bitpost/stato").json()["mie_offerte"]]))
    banco.come(111, admin=True)
    prova("...e non si ritira quello di un altro", 404,
          c.post(f"/api/bitpost/offerte/{f2}/ritira").status_code)

    print("\n[il «da» dell'annuncio (#135)]")
    banco.come(222, admin=True)
    iv = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    av = {"massimo": 10000, "quota": 100, "quota_totale": 500, "durata_ore": 6, "xpub": XPUB_B, "indice": iv}
    nuovo = lambda m: c.post("/api/bitpost/offerte", json=dict(av, minimo=m))
    for che, m, parola in (("sotto il minimo di Bitcoin", 4199, "almeno"),
                           ("sopra il massimo", 10100, "superare"),
                           ("negativo", -5000, "valido"), ("con la virgola", 5000.5, "valido"),
                           ("un testo", "abc", "valido"), ("un sì/no", True, "valido"),
                           ("una lista", [5000], "valido")):
        r = nuovo(m)
        prova(f"un «da» {che}: no, col perché", (400, True),
              (r.status_code, parola in r.json().get("detail", "")))
    finto.tagli = [100, 500, 2500, 5000, 50000]
    for che, corpo in (("«da» che non si compone coi tagli", dict(av, minimo=5150)),
                       ("«fino a» che non si compone coi tagli", dict(av, massimo=10050))):
        r = c.post("/api/bitpost/offerte", json=corpo)
        prova(f"un {che}: no, col perché", (400, True),
              (r.status_code, "tagli" in r.json().get("detail", "")))
    prova("un «fino a» sotto il minimo di Bitcoin: nessuno comprerebbe, no", 400,
          c.post("/api/bitpost/offerte", json=dict(av, massimo=4000)).status_code)
    r = nuovo(6000)
    fm = r.json().get("id")
    prova("«da 60 € a 100 €»: l'annuncio nasce", 200, r.status_code)
    banco.come(111, admin=True)
    st = c.get("/api/bitpost/stato").json()
    prova("...chi compra legge la fascia", (6000, 10000),
          next(((f.get("minimo"), f["massimo"]) for f in st["offerte"] if f["id"] == fm), None))
    ib = st["prossimo_indice"]
    compra = lambda f, t, q, i: c.post(f"/api/bitpost/offerte/{f}/compra",
                                       json={"quota_totale": 500, "taglio": t, "quanti": q, "xpub": XPUB_A, "indice": i})
    r = compra(fm, 5000, 1, ib)
    prova("...comprare sotto il «da»: no, e lo dice", (400, "Chi vende parte da 60,00 €"),
          (r.status_code, r.json().get("detail")))
    prova("...e l'annuncio resta aperto", True,
          fm in [f["id"] for f in c.get("/api/bitpost/stato").json()["offerte"]])
    r = compra(fm, 2500, 3, ib)
    prova("...dentro la fascia si compra", 200, r.status_code)
    banco.come(222, admin=True)
    ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    vuoti = []
    for i, m in enumerate((None, "", 0)):
        r = c.post("/api/bitpost/offerte", json=dict(av, minimo=m, indice=ind + i))
        vuoti.append(r.json().get("id"))
    st = SRV._bitpost_db()
    minimi = lambda ids: [st.execute("SELECT minimo FROM bitpost_offerte WHERE id=?",
                                     (f,)).fetchone()[0] for f in ids]
    prova("«da» non detto: il primo taglio che arriva al minimo di Bitcoin (42 €)",
          [5000, 5000, 5000], minimi(vuoti))
    st.close()
    for f in vuoti:
        c.post(f"/api/bitpost/offerte/{f}/ritira")

    def di_serie(rete, tagli, massimo):
        finto.minimo, finto.tagli = rete, tagli
        SRV._BITPOST_CATALOGO.update(t=0, d=None)
        i = c.get("/api/bitpost/stato").json()["prossimo_indice"]
        r = c.post("/api/bitpost/offerte", json=dict(av, massimo=massimo, indice=i))
        if r.status_code != 200:
            return r.status_code
        s = SRV._bitpost_db()
        m = s.execute("SELECT minimo FROM bitpost_offerte WHERE id=?", (r.json()["id"],)).fetchone()[0]
        s.close()
        c.post(f"/api/bitpost/offerte/{r.json()['id']}/ritira")
        return m

    standard = [100, 500, 1000, 2500, 5000, 10000]
    prova("di serie 5 € dove sono ammessi", 500, di_serie(0, standard, 10000))
    prova("...col minimo a 9 € parte dal taglio valido piu' piccolo", 1000,
          di_serie(900, standard, 10000))
    prova("...se quel taglio sta oltre il «fino a», vale il «fino a»", 1000,
          di_serie(900, [500, 2500], 1000))
    finto.minimo, finto.tagli = 4200, [100, 500, 2500, 5000, 50000]
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    vuoti = []
    ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    for i in range(3):
        vuoti.append(c.post("/api/bitpost/offerte", json=dict(av, indice=ind + i)).json().get("id"))
    st = sqlite3.connect(db)
    st.execute("UPDATE bitpost_offerte SET minimo=0 WHERE id IN (?,?,?)", vuoti)
    st.commit()
    st.close()

    # un database di prima: la tabella senza la colonna, con un annuncio aperto
    st = sqlite3.connect(db)
    st.execute("ALTER TABLE bitpost_offerte DROP COLUMN minimo")
    st.commit()
    st.close()
    banco.come(111, admin=True)
    d = c.get("/api/bitpost/stato").json()
    prova("annunci di prima: la colonna arriva da sé e valgono 0", [0, 0, 0],
          [f.get("minimo") for f in d["offerte"] if f["id"] in vuoti])
    prova("...e si comprano come prima", 200,
          compra(vuoti[0], 5000, 1, d["prossimo_indice"]).status_code)
    banco.come(222, admin=True)
    for f in vuoti[1:]:
        c.post(f"/api/bitpost/offerte/{f}/ritira")

    print("\n[i due segreti dal pannello (21 nov 2026)]")
    avvisi = []
    async def _avvisa(testo, *a, **k):
        avvisi.append((testo, k.get("argomento")))
    SRV.notifica_admin = _avvisa
    NUOVA = "bpk_dal_pannello_0123456789abcdef"
    NUOVO = "whsec_dal_pannello_0123456789abcdef"
    banco.come(222, admin=False)
    SRV.ADMIN_IDS = [111, 999]
    prova("chi non e' moderatore non scrive", 403,
          c.post("/api/admin/bitpost/segreti", json={"nome": "api_key", "valore": NUOVA}).status_code)
    SRV.ADMIN_IDS = [111, 222, 999]
    prova("prima: tutt'e due dal config", {"api_key": "config", "webhook": "config"},
          SRV.bitpost_segreti_origine())
    r = c.post("/api/admin/bitpost/segreti", json={"nome": "api_key", "valore": "corta"})
    prova("una chiave corta si rifiuta col perche'", (400, True),
          (r.status_code, "corto" in r.json()["detail"]))
    r = c.post("/api/admin/bitpost/segreti", json={"nome": "api_key", "valore": "bpk con spazi 0123456789"})
    prova("...con gli spazi anche", 400, r.status_code)
    prova("...un nome che non e' dei due: no", 400,
          c.post("/api/admin/bitpost/segreti", json={"nome": "BOT_TOKEN", "valore": NUOVA}).status_code)
    r = c.post("/api/admin/bitpost/segreti", json={"nome": "api_key", "valore": "  " + NUOVA + "\n"})
    prova("la chiave scritta: torna la provenienza, MAI il valore",
          (200, "pannello", False), (r.status_code, r.json()["origine"]["api_key"], NUOVA in r.text))
    prova("...vale subito, ripulita dagli spazi", NUOVA, SRV.bitpost_chiave())
    prova("...e tutti i moderatori lo sanno, nella stanza della moderazione, senza valore",
          (1, "moderazione", False), (len(avvisi), avvisi[0][1], NUOVA in avvisi[0][0]))
    leve = c.get("/api/admin/leve").text
    prova("il pannello dice «da qui» e non la mostra", (True, False),
          ('"api_key": "pannello"' in leve.replace('":"', '": "'), NUOVA in leve))
    prova("...ne' la storia ne' il backup delle leve la conoscono", (False, False),
          (NUOVA in c.get("/api/admin/leve-storia").text,
           NUOVA in c.get("/api/admin/leve-backup").text))
    c.post("/api/admin/bitpost/segreti", json={"nome": "webhook", "valore": NUOVO})
    corpo, t = busta("order.status_changed", {"order": {"id": 1, "status": {"id": 8}}},
                     "ev-5", "2026-11-20T13:00:00Z")
    prova("il webhook col segreto vecchio non passa piu'", 401,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    corpo, t = busta("order.status_changed", {"order": {"id": 1, "status": {"id": 8}}},
                     "ev-6", "2026-11-20T13:00:00Z", segreto=NUOVO)
    prova("...col segreto del pannello si'", 200,
          c.post("/api/bitpost/webhook", content=corpo, headers=t).status_code)
    r = c.post("/api/admin/bitpost/segreti", json={"nome": "webhook", "torna_al_config": True})
    prova("«Torna al config» cancella la riga", "config", r.json()["origine"]["webhook"])
    prova("...e il segreto vivo e' di nuovo quello del config", SEGRETO, SRV.bitpost_segreto_webhook())
    con = sqlite3.connect(db)
    righe = con.execute("SELECT motivo FROM moderazione_log WHERE strato='leva'").fetchall()
    con.close()
    prova("il registro ha i cambi, senza i valori", (True, False),
          (any("Bitpost" in r[0] for r in righe), any(NUOVA in r[0] or NUOVO in r[0] for r in righe)))
    c.post("/api/admin/bitpost/segreti", json={"nome": "api_key", "torna_al_config": True})

    print("\n[il negozio delle carte (23 nov 2026)]")
    banco.come(111, admin=True)
    PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
    con = SRV._bitpost_db()
    con.execute("INSERT OR REPLACE INTO shoppy_carte(id, negozio, titolo, tipo, tagli, "
                "immagine, immagine_tipo) VALUES (?,?,?,?,?,?,?)",
                ("9011748897091", SRV.SHOPPY_NEGOZI[0], "THE GIFT CARD", "Gift Card",
                 "[100, 2500, 5000, 200000]", PNG, "image/png"))
    con.execute("INSERT OR REPLACE INTO shoppy_carte(id, negozio, titolo, tipo, tagli) "
                "VALUES (?,?,?,?,?)", ("77", SRV.SHOPPY_NEGOZI[1], "Conad", "", "[5000]"))
    con.execute("INSERT OR REPLACE INTO shoppy_carte(id, negozio, titolo, tipo, tagli, "
                "immagine, immagine_tipo) VALUES (?,?,?,?,?,?,?)",
                ("78", SRV.SHOPPY_NEGOZI[1], "Furba", "", "[5000]", b"<svg/>", "image/svg+xml"))
    con.commit()
    con.close()
    st = c.get("/api/bitpost/stato").json()
    prova("lo stato porta le carte: Bitpost coi tagli di Bitpost, i marchi «presto»",
          [("9011748897091", [100, 2500, 5000], False, "/api/bitpost/carta/9011748897091"),
           ("77", [5000], True, ""), ("78", [5000], True, "")],
          [(k["id"], k["tagli"], k["presto"], k["immagine"]) for k in st["carte"] if not k.get("giftbox")])
    r = c.get("/api/bitpost/carta/9011748897091")
    prova("la foto si serve da qui, col suo tipo", (200, "image/png", PNG),
          (r.status_code, r.headers["content-type"], r.content))
    prova("...un SVG non esce mai, un id storto nemmeno", (404, 404, 404),
          (c.get("/api/bitpost/carta/78").status_code,
           c.get("/api/bitpost/carta/..%2Fconfig.py").status_code,
           c.get("/api/bitpost/carta/999").status_code))
    ind = st["prossimo_indice"]
    base = {"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ind}
    prova("un marchio non ancora ordinabile: no", (400, True),
          (lambda r: (r.status_code, "ancora" in r.json()["detail"]))(
              c.post("/api/bitpost/ordini", json=dict(base, carta="77"))))
    prova("...un taglio che la carta non ha: no", 400,
          c.post("/api/bitpost/ordini", json=dict(base, carta="9011748897091",
                                                  taglio=500, quanti=10)).status_code)
    prova("...una carta che non c'e': no", 400,
          c.post("/api/bitpost/ordini", json=dict(base, carta="123")).status_code)
    r = c.post("/api/bitpost/ordini", json=dict(base, carta="9011748897091"))
    prova("la carta del negozio: l'ordine nasce", 200, r.status_code)
    oc = r.json()["ordine"]["id"]
    mio = [o for o in c.get("/api/bitpost/stato").json()["miei"] if o["id"] == oc]
    prova("...e la lista dice quale carta", [{"id": "9011748897091", "titolo": "THE GIFT CARD"}],
          [o["carta"] for o in mio])
    prova("...anche il dettaglio", "THE GIFT CARD",
          c.get(f"/api/bitpost/ordini/{oc}").json()["carta"].get("titolo"))

    print("\n[la GiftBox: solo la carta di Shoppy Code (15 dic 2026)]")
    banco.come(111, admin=True)
    st = c.get("/api/bitpost/stato").json()
    gb = {k["id"]: k for k in st["carte"] if k.get("giftbox")}
    prova("a marchi spenti la GiftBox vende solo THE GIFT CARD, coi tagli di Bitpost",
          (["gb-tgc"], "/assets/gift-card-shoppy.webp", True),
          (list(gb), gb.get("gb-tgc", {}).get("immagine"), len(gb.get("gb-tgc", {}).get("tagli") or []) > 0))
    ind = st["prossimo_indice"]
    t0 = next((t for t in gb["gb-tgc"]["tagli"] if t >= 5000), gb["gb-tgc"]["tagli"][-1])
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": t0, "quanti": 1, "xpub": XPUB_A,
                                            "indice": ind, "carta": "gb-tgc"})
    prova("THE GIFT CARD: l'ordine nasce", (200, ""), (r.status_code, "" if r.status_code == 200 else r.text))
    prova("...un marchio spento: no", 400,
          c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 1500, "quanti": 4, "xpub": XPUB_A,
                                              "indice": ind + 1, "carta": "gb-apple"}).status_code)

    print("\n[la GiftBox: le carte dei marchi, a leva accesa (13 dic 2026)]")
    SRV.GIFTBOX_MARCHI = True
    st = c.get("/api/bitpost/stato").json()
    gb = {k["id"]: k for k in st["carte"] if k.get("giftbox")}
    prova("lo stato porta le 59 carte della GiftBox (piu' la carta di Shoppy Code), col logo di casa",
          (60, "/assets/giftbox/img/hm.webp"), (len(gb), gb.get("gb-hm", {}).get("immagine")))
    r = c.get("/assets/giftbox/img/hm.webp")
    prova("il logo si serve; un nome fuori dal catalogo no", (200, "image/webp", 404, 404),
          (r.status_code, r.headers.get("content-type"),
           c.get("/assets/giftbox/img/..%2Fcatalogo.json").status_code,
           c.get("/assets/giftbox/img/nonce.webp").status_code))
    ind = st["prossimo_indice"]
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 1500, "quanti": 4, "xpub": XPUB_A,
                                            "indice": ind, "carta": "gb-apple"})
    prova("Apple da 15 € x 4: l'ordine nasce", (200, ""), (r.status_code, "" if r.status_code == 200 else r.text))
    inviato = [x for x in finto.chiamate if x[1] == "/shoppycode/orders"][-1][2]
    prova("...e a Bitpost va pagato con carte sue (il finto vende da 5 €): 12 da 5 €", (500, 12),
          (inviato["denomination"], inviato["quantity"]))
    o = [x for x in c.get("/api/bitpost/stato").json()["miei"] if x["id"] == r.json()["ordine"]["id"]][0]
    prova("...la lista dice la carta, il valore e le quante del marchio",
          ("Apple", 1500, 4), (o["carta"]["titolo"].split()[0], o["carta"]["valore"], o["carta"]["quante"]))
    prova("un valore che la carta non ha: no", 400,
          c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 2000, "quanti": 1, "xpub": XPUB_A,
                                              "indice": ind + 1, "carta": "gb-apple"}).status_code)
    prova("...un id storto: no", 400,
          c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 2500, "quanti": 1, "xpub": XPUB_A,
                                              "indice": ind + 1, "carta": "gb-nonce"}).status_code)
    SRV.GIFTBOX_MARCHI = False

    commissione_che_cambia(c, SRV, finto, db)

    print("\n[il ponte vero: l'indirizzo e gli errori di Bitpost]")
    prova("in collaudo una base fuori casa non e' ammessa", False,
          SRV._bitpost_base_ammessa("https://beta.bitpost.shop/api/v1/barattolo", True))
    prova("...in collaudo il finto su loopback si'", True,
          SRV._bitpost_base_ammessa("http://127.0.0.1:9911/api/v1/barattolo", True))
    prova("...fuori dal collaudo serve https", (True, False),
          (SRV._bitpost_base_ammessa("https://beta.bitpost.shop/api/v1/barattolo", False),
           SRV._bitpost_base_ammessa("http://beta.bitpost.shop/api/v1/barattolo", False)))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
