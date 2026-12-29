# -*- coding: utf-8 -*-
"""
LE GIFT CARD DI BITPOST, I CASI LIMITE (22 dic 2026, cantiere
44-giftcard-collaudo, issue #44).

Il giro dritto lo prova `collaudo_bitpost_gift_card`. Qui le strade
storte, quelle che nessuno aveva ancora percorso:
- il PONTE VERO (`_bitpost_chiama`) con un httpx finto: rete muta,
  timeout, 5xx, 4xx col messaggio di Bitpost, 409, risposta che non e'
  JSON, base non ammessa; la chiave API mai nell'errore;
- Bitpost muto alla pagina e alla creazione: niente righe a meta', il
  numero di conto non si brucia;
- la rete Bitcoin in pausa (lo «stock out» del catalogo), il minimo, il
  tetto: Bitpost non viene nemmeno chiamato;
- l'annullo che Bitpost rifiuta dopo il pagamento, il Bitworker che
  rinuncia e l'ordine che torna in bacheca;
- il webhook con la busta storta ma la firma giusta (Bitpost deve poter
  riprovare), il pagamento visto due volte con due eventi diversi, il
  rimborso, la carta scartata, l'incasso fallito, l'avviso che non parte;
- la ronda delle scadute quando Bitpost sbaglia su una.

NON TOCCA NIENTE DI VERO: config di cartone dal banco dei pagamenti,
Bitpost finto in memoria, gabbia senza rete.

USO:  python collaudo_gift_card_casi_limite.py
"""
import asyncio
import json
import sqlite3
import sys
import time

import collaudo_lnbits_muto as banco
from collaudo_bitpost_gift_card import (BitpostFinto, busta, SEGRETO,
                                        XPUB_A, XPUB_B)

prova = banco.prova
CHIAVE = "bpk_cartone_che_non_deve_uscire"


class BitpostCapriccioso(BitpostFinto):
    """Il Bitpost finto di sempre, piu' i guasti a comando: `guasti`
    porta (metodo, inizio del percorso) → l'eccezione da alzare."""

    def __init__(self):
        super().__init__()
        self.guasti = {}
        self.catalogo = None

    async def __call__(self, metodo, percorso, corpo=None, dati=None,
                       fuori_base=False):
        for (m, p), e in list(self.guasti.items()):
            if m == metodo and percorso.startswith(p):
                self.chiamate.append((metodo, percorso, corpo, dati))
                raise e
        if percorso == "/gift-cards/shoppycode" and self.catalogo:
            self.chiamate.append((metodo, percorso, corpo, dati))
            return self.catalogo
        if percorso.endswith("/cancel"):
            # come la API vera: chi compra annulla solo prima di pagare
            oid = int(percorso.strip("/").split("/")[1])
            o = self.ordini[oid]
            if o["status"]["id"] not in (1, 2, 15):
                from fastapi import HTTPException
                self.chiamate.append((metodo, percorso, corpo, dati))
                raise HTTPException(400, "Bitpost: Order cannot be canceled (invalid_state)")
            if corpo["party"] == "bitworker":
                o["bitworker_xpub"] = None
        if percorso.endswith("/cards") and getattr(self, "carte_rimborsate", 0):
            r = await super().__call__(metodo, percorso, corpo, dati, fuori_base)
            r = dict(r, refunded_quantity=self.carte_rimborsate,
                     missing_cards_deadline="2026-12-27T10:00:00Z")
            return r
        return await super().__call__(metodo, percorso, corpo, dati, fuori_base)


# ── httpx finto per il ponte vero ───────────────────────────────────────
class Risposta:
    def __init__(self, codice, corpo):
        self.status_code = codice
        self._corpo = corpo

    def json(self):
        if isinstance(self._corpo, (dict, list)):
            return self._corpo
        return json.loads(self._corpo)


class HttpxFinto:
    """Il minimo di httpx che serve a `_bitpost_chiama`: ricorda cosa gli
    si chiede e risponde quel che c'e' in `prossima` (o alza)."""
    prossima = None
    viste = []

    class TimeoutException(Exception):
        pass

    class AsyncClient:
        def __init__(self, timeout=None, **k):
            HttpxFinto.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, metodo, url, json=None, data=None, headers=None):
            HttpxFinto.viste.append((metodo, url, dict(headers or {})))
            p = HttpxFinto.prossima
            if isinstance(p, Exception):
                raise p
            return p


def ponte(SRV, metodo, percorso, fuori_base=False):
    """(codice, dettaglio) dell'errore del ponte vero, o (200, json)."""
    from fastapi import HTTPException
    try:
        return 200, asyncio.run(SRV._BITPOST_PONTE_VERO(
            metodo, percorso, {"x": 1}, fuori_base=fuori_base))
    except HTTPException as e:
        return e.status_code, e.detail


def stato_riga(db, oid):
    con = sqlite3.connect(db)
    try:
        r = con.execute("SELECT stato, bitworker_id FROM bitpost_ordini WHERE id=?",
                        (oid,)).fetchone()
        return tuple(r) if r else None
    finally:
        con.close()


def quante_righe(db):
    con = sqlite3.connect(db)
    try:
        return con.execute("SELECT COUNT(*) FROM bitpost_ordini").fetchone()[0]
    finally:
        con.close()


def manda(c, tipo, dati, eid, quando="2026-12-22T10:00:00Z"):
    corpo, t = busta(tipo, dati, eid, quando)
    return c.post("/api/bitpost/webhook", content=corpo, headers=t)


def main():
    print("=" * 58)
    print("  LE GIFT CARD DI BITPOST — i casi limite, col Bitpost finto")
    print("=" * 58)
    db = banco.avvio()
    SRV = banco.SRV
    from fastapi import HTTPException
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    SRV._BITPOST_PONTE_VERO = SRV._bitpost_chiama
    finto = BitpostCapriccioso()
    SRV._bitpost_chiama = finto
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    SRV.ADMIN_IDS = [111, 222, 333, 999]
    SRV.BITPOST_ATTIVO = True
    SRV.BITPOST_API_KEY = CHIAVE
    SRV.BITPOST_WEBHOOK_SEGRETO = SEGRETO
    SRV._frena = lambda *a, **k: None

    # ── 1) il ponte vero ────────────────────────────────────────────────
    print("\n[il ponte vero: _bitpost_chiama con un httpx finto]")
    httpx_banco = SRV.httpx
    SRV.httpx = HttpxFinto
    SRV.BITPOST_API_BASE = "http://127.0.0.1:9911/api/v1/barattolo"
    HttpxFinto.prossima = Risposta(200, {"id": 7, "status": {"id": 1}})
    prova("una risposta buona torna com'e', col timeout di 20 secondi",
          ((200, {"id": 7, "status": {"id": 1}}), 20),
          (ponte(SRV, "GET", "/orders/7"), HttpxFinto.timeout))
    prova("...all'indirizzo giusto, con la chiave nella testata",
          ("GET", "http://127.0.0.1:9911/api/v1/barattolo/orders/7",
           f"Bearer {CHIAVE}"),
          (HttpxFinto.viste[-1][0], HttpxFinto.viste[-1][1],
           HttpxFinto.viste[-1][2].get("Authorization")))
    ponte(SRV, "GET", "/gift-cards/shoppycode", fuori_base=True)
    prova("il catalogo pubblico va fuori dalla base, SENZA la chiave",
          ("http://127.0.0.1:9911/api/gift-cards/shoppycode", None),
          (HttpxFinto.viste[-1][1], HttpxFinto.viste[-1][2].get("Authorization")))
    HttpxFinto.prossima = HttpxFinto.TimeoutException("lento")
    cod, det = ponte(SRV, "POST", "/shoppycode/orders")
    prova("timeout: 502, «non risponde», e la chiave non c'e'",
          (502, True, False), (cod, "non risponde" in det, CHIAVE in det))
    HttpxFinto.prossima = OSError(101, "rete giu'")
    prova("rete giu': 502", 502, ponte(SRV, "GET", "/orders/7")[0])
    HttpxFinto.prossima = Risposta(503, "<html>manutenzione</html>")
    cod, det = ponte(SRV, "GET", "/orders/7")
    prova("un 503 con una pagina HTML: 502, «ha un problema»",
          (502, True), (cod, "ha un problema" in det))
    HttpxFinto.prossima = Risposta(400, {"message": "Bad status", "kind": "invalid_state"})
    prova("un 400 di Bitpost arriva col suo messaggio e il suo tipo",
          (400, "Bitpost: Bad status (invalid_state)"), ponte(SRV, "POST", "/orders/7/select"))
    HttpxFinto.prossima = Risposta(409, {"message": "Already selected"})
    prova("un 409 resta 409", (409, "Bitpost: Already selected"),
          ponte(SRV, "POST", "/orders/7/select"))
    HttpxFinto.prossima = Risposta(409, {"message": "Fee changed", "kind": "fee_changed"})
    try:
        asyncio.run(SRV._BITPOST_PONTE_VERO("POST", "/shoppycode/orders", {"x": 1}))
        no = None
    except HTTPException as e:
        no = (e.status_code, getattr(e, "kind", ""))
    prova("...e il suo tipo si legge a parte, per chi decide (#136)", (409, "fee_changed"), no)
    HttpxFinto.prossima = Risposta(422, "non json")
    prova("un 4xx senza JSON: 400 «richiesta rifiutata»",
          (400, "Bitpost: richiesta rifiutata"), ponte(SRV, "POST", "/orders/7/select"))
    HttpxFinto.prossima = Risposta(401, {"message": "x" * 1000, "kind": "k" * 200})
    cod, det = ponte(SRV, "GET", "/orders/7")
    prova("un messaggio lunghissimo si taglia (300 + 60)", (400, True),
          (cod, len(det) <= len("Bitpost: ") + 300 + 3 + 60))
    HttpxFinto.prossima = Risposta(200, "<html>ok?</html>")
    prova("un 200 che non e' JSON diventa un dizionario vuoto (vedi #46: "
          "la creazione lo deve reggere)", (200, {}), ponte(SRV, "GET", "/orders/7"))
    n = len(HttpxFinto.viste)
    SRV.BITPOST_API_BASE = "https://beta.bitpost.shop/api/v1/barattolo"
    prova("in collaudo una base vera: 503, e nessuna chiamata parte",
          (503, n), (ponte(SRV, "GET", "/orders/7")[0], len(HttpxFinto.viste)))
    SRV.BITPOST_API_BASE = "http://127.0.0.1:9911/api/v1/barattolo"
    SRV.httpx = httpx_banco

    # ── 2) Bitpost muto alla pagina e alla creazione ────────────────────
    print("\n[Bitpost muto: la pagina si apre, la creazione non lascia mezzi ordini]")
    banco.come(111, admin=True)
    finto.guasti[("GET", "/gift-cards/shoppycode")] = HTTPException(502, "Bitpost non risponde, riprova fra poco")
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    r = c.get("/api/bitpost/stato")
    prova("la pagina «🎁 Gift card» si apre lo stesso, senza catalogo",
          (200, None, 0), (r.status_code, r.json().get("catalogo"), r.json()["prossimo_indice"]))
    prova("...e le carte del negozio non mostrano tagli inventati",
          True, all(not k.get("tagli") for k in r.json()["carte"]))
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("creare con Bitpost muto: 502 e nessuna riga", (502, 0),
          (r.status_code, quante_righe(db)))
    del finto.guasti[("GET", "/gift-cards/shoppycode")]
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    finto.guasti[("POST", "/shoppycode/orders")] = HTTPException(502, "Bitpost ha un problema, riprova fra poco")
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("catalogo si', creazione muta: 502, nessuna riga", (502, 0),
          (r.status_code, quante_righe(db)))
    finto.guasti[("POST", "/shoppycode/orders")] = HTTPException(400, "Bitpost: Invalid xpub (validation)")
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("un rifiuto di Bitpost arriva a chi compra col suo perche'",
          (400, "Bitpost: Invalid xpub (validation)", 0),
          (r.status_code, r.json().get("detail"), quante_righe(db)))
    del finto.guasti[("POST", "/shoppycode/orders")]
    prova("...e il numero di conto 0 non si e' bruciato", 0,
          c.get("/api/bitpost/stato").json()["prossimo_indice"])

    # ── 3) lo stock out del catalogo ────────────────────────────────────
    print("\n[il catalogo: rete in pausa, minimo, tetto]")
    def creazioni():
        return sum(1 for x in finto.chiamate if x[1] == "/shoppycode/orders")
    finto.catalogo = {"currency": "EUR", "denominations": [100, 500, 2500, 5000, 50000],
                      "max_order_price": 90000,
                      "networks": [{"network": "Bitcoin", "available": False,
                                    "min_order_price": 4200}]}
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    prima = creazioni()
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("rete Bitcoin in pausa: 400 «in pausa», Bitpost non chiamato",
          (400, True, prima), (r.status_code, "pausa" in r.json()["detail"], creazioni()))
    finto.catalogo = dict(finto.catalogo, networks=[{"network": "Liquid", "available": True}])
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 2500, "quanti": 1,
                                            "xpub": XPUB_A, "indice": 0})
    prova("niente rete Bitcoin nel catalogo: oggi l'ordine passa il nostro "
          "giudice (minimo 0) e decide Bitpost — vedi #46",
          200, r.status_code)
    finto.catalogo = None
    SRV._BITPOST_CATALOGO.update(t=0, d=None)
    prima = creazioni()
    ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    for nome, taglio, quanti in (("sotto il minimo di 42 €", 2500, 1),
                                 ("oltre il nostro tetto di 250 €", 5000, 6),
                                 ("un taglio che non c'e'", 3000, 1),
                                 ("51 carte", 100, 51), ("zero carte", 5000, 0)):
        r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": taglio, "quanti": quanti,
                                                "xpub": XPUB_A, "indice": ind})
        prova(f"{nome}: 400", 400, r.status_code)
    prova("...e Bitpost non ha visto nessuna di queste", prima, creazioni())

    # ── 4) l'annullo ────────────────────────────────────────────────────
    print("\n[l'annullo: dopo il pagamento no, la rinuncia del Bitworker si']")
    banco.come(111, admin=True)
    ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    r = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1,
                                            "xpub": XPUB_A, "indice": ind})
    oid = r.json()["ordine"]["id"]
    banco.come(222, admin=True)
    c.post(f"/api/bitpost/ordini/{oid}/prendi", json={"xpub": XPUB_B, "indice": 0})
    prova("preso: stato 2, Bitworker 222", (2, 222), stato_riga(db, oid))
    banco.DETTO.clear()
    r = c.post(f"/api/bitpost/ordini/{oid}/annulla")
    prova("il Bitworker rinuncia prima del pagamento: torna in attesa, "
          "senza Bitworker", (200, (1, 0)), (r.status_code, stato_riga(db, oid)))
    banco.come(333, admin=True)
    prova("...e un altro lo ritrova in bacheca", True,
          oid in [o["id"] for o in c.get("/api/bitpost/stato").json()["bacheca"]])
    r = c.post(f"/api/bitpost/ordini/{oid}/prendi", json={"xpub": XPUB_B, "indice": 0})
    prova("...e lo prende, col suo numero di conto", (200, (2, 333)),
          (r.status_code, stato_riga(db, oid)))
    o = dict(finto.ordini[oid])
    finto.stato(o, 1000, "GiftCardPurchasing")
    finto.ordini[oid] = o
    manda(c, "order.status_changed", {"order": o}, "ann-1")
    banco.come(111, admin=True)
    r = c.post(f"/api/bitpost/ordini/{oid}/annulla")
    prova("chi compra annulla DOPO aver pagato: Bitpost dice no, e si legge",
          (400, True), (r.status_code, "cannot be canceled" in r.json()["detail"]))
    prova("...e lo stato resta «Pagato»", (1000, 333), stato_riga(db, oid))
    banco.come(444, admin=True)
    prova("un estraneo non annulla l'ordine di altri", 404,
          c.post(f"/api/bitpost/ordini/{oid}/annulla").status_code)

    # ── 5) il webhook storto ────────────────────────────────────────────
    print("\n[il webhook: buste storte, doppioni, rimborsi, avvisi]")
    for nome, corpo in (("una lista", b"[1, 2]"), ("senza id", b'{"type": "x"}'),
                        ("non JSON", b"ciao")):
        import hmac, hashlib
        t = int(time.time())
        v1 = hmac.new(SEGRETO.encode(), f"{t}.".encode() + corpo, hashlib.sha256).hexdigest()
        r = c.post("/api/bitpost/webhook", content=corpo,
                   headers={"X-Bitpost-Signature": f"t={t},v1={v1}"})
        prova(f"firma giusta, busta {nome}: 400", 400, r.status_code)
    try:
        cod = manda(c, "order.status_changed",
                    {"order": {"id": "abc", "status": {"id": 8}}}, "storto-1").status_code
    except ValueError:
        cod = 500
    prova("un id d'ordine che non e' un numero: 200 e niente (non un 500 che "
          "Bitpost riproverebbe all'infinito)", 200, cod)
    try:
        cod = manda(c, "order.status_changed", {"order": [1, 2]}, "storto-3").status_code
    except AttributeError:
        cod = 500
    prova("...un `order` che e' una lista: 400, non 500", 400, cod)
    r = manda(c, "order.status_changed", "non un dizionario", "storto-2")
    prova("...`data` che non e' un dizionario: 400", 400, r.status_code)
    # i campi della carta e della firma (22 dic 2026): un dato illeggibile su
    # un ordine NOSTRO e' un 400 che non lascia niente, e la stessa busta
    # corretta, con lo stesso id, passa
    def righe():
        con = sqlite3.connect(db)
        try:
            return [con.execute(q, (oid,)).fetchall() for q in (
                "SELECT numero, importo FROM bitpost_carte WHERE ordine_id=? ORDER BY 1",
                "SELECT sessione, importo FROM bitpost_firme WHERE ordine_id=? ORDER BY 1",
                "SELECT stato, evento_at FROM bitpost_ordini WHERE id=?",
                "SELECT id FROM bitpost_eventi WHERE ordine_id=? ORDER BY 1")]
        finally:
            con.close()

    def codice(tipo, dati, eid):
        try:
            return manda(c, tipo, dati, eid).status_code
        except Exception:      # il TestClient rilancia quel che sarebbe un 500
            return 500
    CARTA, FIRMA = "order.gift_card_delivered", "order.signature_requested"
    adesso = dict(finto.ordini[oid])
    def firma(**k):
        return {"order": adesso, "party": "buyer", "psbt": "cHNidA==", "session_id": 7,
                "recipient": {"address": "bc1qx", "amount_sats": 900}, **k}
    prima = righe()
    banco.DETTO.clear()
    for nome, tipo, dati in (
            ("`card` e' una lista", CARTA, {"order": adesso, "card": [1]}),
            ("`card` e' un testo", CARTA, {"order": adesso, "card": "ciao"}),
            ("`number` non e' un numero", CARTA, {"order": adesso, "card": {"number": "uno", "amount": 5000}}),
            ("`amount` e' un testo", CARTA, {"order": adesso, "card": {"number": 1, "amount": "50,00"}}),
            ("`amount` e' un dizionario", CARTA, {"order": adesso, "card": {"number": 1, "amount": {"v": 1}}}),
            ("`amount` e' infinito", CARTA, {"order": adesso, "card": {"number": 1, "amount": float("inf")}}),
            ("`amount` oltre i 64 bit", CARTA, {"order": adesso, "card": {"number": 1, "amount": 10 ** 30}}),
            ("`session_id` e' un testo", FIRMA, firma(session_id="abc")),
            ("`session_id` e' una lista", FIRMA, firma(session_id=[1])),
            ("`recipient` e' un testo", FIRMA, firma(recipient="bc1qx")),
            ("`amount_sats` e' un testo", FIRMA, firma(recipient={"amount_sats": "tanti"}))):
        prova(f"...{nome}: 400, non 500", 400, codice(tipo, dati, "carta-storta"))
    prova("...e di quelle buste non resta niente: ne' carte, ne' firme, ne' eventi, "
          "ne' avvisi", (prima, []), (righe(), banco.DETTO))
    prova("...un id d'ordine enorme o infinito: 200 e niente", (200, 200),
          (codice("order.status_changed", {"order": {"id": 10 ** 30}}, "storto-4"),
           codice("order.status_changed", {"order": {"id": float("inf")}}, "storto-5")))
    prova("...uno `status` che e' un testo: 200, e lo stato resta quello che era",
          (200, prima[2][0][0]),
          (codice("order.status_changed", {"order": {**adesso, "status": "Paid"}}, "storto-6"),
           stato_riga(db, oid)[0]))
    # (22 dic 2026, revisione della promozione) lo status storto restava
    # nell'ordine salvato, e la pagina «Gift card» che lo rilegge faceva 500
    def pagina():
        try:
            r = c.get("/api/bitpost/stato")
            return r.status_code, [o["stato_testo"] for o in r.json()["miei"] if o["id"] == oid]
        except Exception:
            return 500, []
    banco.come(111, admin=True)
    detto = SRV.BITPOST_STATI[prima[2][0][0]]
    prova("...e la pagina «Gift card» di chi compra si apre, con lo stato di prima",
          (200, [detto]), pagina())
    for i, storto in enumerate(([1], {"id": [1]}, {"id": "abc"}, None)):
        codice("order.status_changed", {"order": {**adesso, "status": storto}}, f"storto-7-{i}")
        prova(f"...anche con `status` {storto!r}", (200, [detto]), pagina())
    prova("...e un ordine gia' salvato storto non rompe la lettura", "?",
          SRV.bitpost_per_chi({"id": oid, "status": "Paid"}, "compratore")["stato_testo"])
    prova("...la carta corretta e rimandata con lo STESSO id passa", (200, [(1, 5000)]),
          (codice(CARTA, {"order": adesso, "card": {"number": "1", "amount": 5000}}, "carta-storta"),
           righe()[0]))
    # l'evento non resta segnato se l'applicazione si rompe: Bitpost riprova
    vero = SRV._bitpost_applica
    def rotta(*a, **k):
        raise RuntimeError("disco pieno")
    SRV._bitpost_applica = rotta
    o = dict(finto.ordini[oid])
    finto.stato(o, 1001, "PartiallyDelivered")
    try:
        r = manda(c, "order.status_changed", {"order": o}, "riprova-1",
                  "2026-12-22T11:00:00Z")
        cod = r.status_code
    except RuntimeError:
        cod = 500
    SRV._bitpost_applica = vero
    prova("un guasto mentre si applica: non 200", True, cod >= 500)
    r = manda(c, "order.status_changed", {"order": o}, "riprova-1", "2026-12-22T11:00:00Z")
    prova("...e la stessa busta riprovata da Bitpost si applica davvero",
          (200, None, 1001), (r.status_code, r.json().get("gia"), stato_riga(db, oid)[0]))
    # il pagamento visto due volte con due eventi diversi
    banco.come(111, admin=True)
    ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
    o2 = c.post("/api/bitpost/ordini", json={"quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A,
                                             "indice": ind}).json()["ordine"]["id"]
    banco.come(222, admin=True)
    c.post(f"/api/bitpost/ordini/{o2}/prendi", json={"xpub": XPUB_B, "indice": 1})
    banco.DETTO.clear()
    p = dict(finto.ordini[o2])
    finto.stato(p, 3, "PaymentDetected")
    manda(c, "order.status_changed", {"order": p}, "pag-1", "2026-12-22T12:00:00Z")
    manda(c, "order.status_changed", {"order": p}, "pag-2", "2026-12-22T12:00:05Z")
    prova("lo stesso pagamento detto due volte (due eventi): un avviso solo al Bitworker",
          [222], [x[0] for x in banco.DETTO])
    # la carta scartata e l'incasso fallito
    banco.DETTO.clear()
    manda(c, "order.gift_card_rejected", {"order": p, "card": {"number": 2}}, "rej-1")
    prova("carta scartata da Bitpost: lo sa il Bitworker", [222], [x[0] for x in banco.DETTO])
    banco.DETTO.clear()
    manda(c, "order.payout_updated", {"order": p, "party": "buyer", "event": "failed"}, "pay-1")
    manda(c, "order.payout_updated", {"order": p, "party": "bitworker", "event": "broadcast"}, "pay-2")
    manda(c, "order.payout_updated", {"order": p, "party": "chissa", "event": "failed"}, "pay-3")
    prova("incasso fallito: lo sa solo chi doveva incassare", [111],
          [x[0] for x in banco.DETTO])
    # il rimborso (14) e le carte rimborsate
    banco.DETTO.clear()
    r14 = dict(finto.ordini[o2])
    finto.stato(r14, 14, "Refunding")
    finto.ordini[o2] = r14
    manda(c, "order.status_changed", {"order": r14}, "rimb-1", "2026-12-22T13:00:00Z")
    prova("rimborso (14): chi compra lo sa", [111], [x[0] for x in banco.DETTO])
    banco.come(111, admin=True)
    d = c.get(f"/api/bitpost/ordini/{o2}").json()
    prova("...e nella pagina vede il suo incasso da chiedere",
          ("Rimborso a chi compra", True), (d["ordine"]["stato_testo"], "incasso" in d))
    finto.carte_rimborsate = 1
    d = c.get(f"/api/bitpost/ordini/{o2}/carte").json()
    prova("le carte mancanti rimborsate e la scadenza delle mancanti arrivano a chi compra",
          (1, "2026-12-27T10:00:00Z"), (d["rimborsate"], d["scadenza_mancanti"]))
    finto.carte_rimborsate = 0
    r16 = dict(r14)
    finto.stato(r16, 16, "Refunded")
    finto.ordini[o2] = r16
    banco.DETTO.clear()
    manda(c, "order.status_changed", {"order": r16}, "rimb-2", "2026-12-22T14:00:00Z")
    prova("stato 16: incassabile come il 14 (vedi #46: oggi nessun avviso)",
          ([], True), ([x[0] for x in banco.DETTO],
                       "incasso" in c.get(f"/api/bitpost/ordini/{o2}").json()))
    # l'avviso che non parte non rompe il 200
    vera = SRV.notifica
    async def muta(*a, **k):
        raise RuntimeError("Telegram giu'")
    SRV.notifica = muta
    a11 = dict(r16)
    finto.stato(a11, 10, "Completed")
    r = manda(c, "order.gift_card_delivered", {"order": a11, "card": {"number": 1, "amount": 5000}},
              "muto-1", "2026-12-22T15:00:00Z")
    SRV.notifica = vera
    prova("Telegram giu' mentre arriva una carta: il webhook dice 200 lo stesso, "
          "e la carta e' segnata", (200, 10), (r.status_code, stato_riga(db, o2)[0]))

    # ── 6) la ronda delle scadute ───────────────────────────────────────
    print("\n[la ronda delle scadute: un errore su una non ferma le altre]")
    banco.come(111, admin=True)
    scadute = []
    for _ in range(2):
        ind = c.get("/api/bitpost/stato").json()["prossimo_indice"]
        scadute.append(c.post("/api/bitpost/ordini", json={
            "quota_totale": 500, "taglio": 5000, "quanti": 1, "xpub": XPUB_A, "indice": ind,
            "durata_ore": 1}).json()["ordine"]["id"])
    con = sqlite3.connect(db)
    con.execute("UPDATE bitpost_ordini SET scade=? WHERE id IN (?,?)",
                (int(time.time()) - 5, *scadute))
    con.commit()
    con.close()
    rotto = scadute[0]
    finto.guasti[("POST", f"/orders/{rotto}/cancel")] = HTTPException(502, "Bitpost non risponde")
    chiuse = asyncio.run(SRV._bitpost_ronda_scadute())
    prova("Bitpost muto sulla prima: la seconda si chiude lo stesso",
          (1, 1, 11), (chiuse, stato_riga(db, rotto)[0], stato_riga(db, scadute[1])[0]))
    del finto.guasti[("POST", f"/orders/{rotto}/cancel")]
    prova("...e al giro dopo si chiude anche la prima", (1, 11),
          (asyncio.run(SRV._bitpost_ronda_scadute()), stato_riga(db, rotto)[0]))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
