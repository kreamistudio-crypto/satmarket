# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL PAGAMENTO IN SOSPESO DEL MERCATINO (3 dic 2026).

Andrea: «nel mercatino su LN deve andare così, deve essere una hodl
invoice finché sono passate poche ore», poi «20 ore» (oggi 6, quelle
che il nodo regge). Chi compra paga
una fattura come sempre, ma e' una HOLD della cassaforte nodo: se
l'ordine si annulla in quelle ore la hold si scioglie e i sats tornano
da soli, senza fee; passate le ore si salda e l'ordine va come sempre.

Gira il SERVER VERO (la cassa `compra`, `invoice_pagata`, `_incassa_ordine`,
l'annullo del venditore col rimborso vero, il giro) su un database
usa-e-getta. Di finto ci sono SOLO LNbits (il banco di
`collaudo_lnbits_muto`, piu' il conio con l'hash nostro) e LND (col
macaroon delle cauzioni: la LookupInvoice, il settle e il cancel).

  1. il conto delle ore (`hold_salda_entro`) e la scadenza della fattura;
  2. la cassa conia una hold: riga 'aperta', ordine `fattura_hold`;
  3. pagata e ferma su LND: «pagata» per il server, ordine 'locked',
     riga 'tenuta', avviso a chi compra;
  4. chi vende annulla: la hold si scioglie, nessun pagamento in uscita,
     ordine 'refunded';
  5. il giro all'ora: la hold si salda e la cassaforte la registra;
  6. prima di pagare chi vende la hold si salda; se LNbits non salda,
     LnbitsMuto e la riga torna 'tenuta';
  7. un ordine morto: il giro scioglie la sua hold;
  8. LNbits vecchio (conia una fattura normale): tutto come sempre;
  9. a leva spenta: nessuna hold;
  10. il sospeso dura le sue ore (24 dic 2026): chi preme «Spedito» lo
      salda in quel momento e senza saldo non si segna; il giro salda
      le consegne partite da sole, il server che riparte salda prima che LND sciolga, un saldo
      a meta' si finisce, e una hold caduta la sa anche chi vende;
  12. LND 0.22 (29 dic 2026, #142): il titolo con a capo ed emoji
      composte, e il saldo partito col vicino di canale muto: un annullo
      in quel momento non rimborsa due volte.
Nelle scene 3 e 5 anche il margine della cassaforte (24 dic 2026): un
pagamento in sospeso non fa suonare la guardia, un margine basso si'.

USO:  python collaudo_hold_mercatino.py
"""

import asyncio
import datetime
import time
from zoneinfo import ZoneInfo

import collaudo_lnbits_muto as banco
from prove import bolt11_finta

prova = banco.prova

# LND di cartone: hash → {"state", "htlcs"}
LND = {}
# LNbits di cartone per le hold: hash → stato della riga ('pending',
# 'success', 'failed'); e come risponde il settle
# ("vicino_muto": la 0.22 col vicino di canale che non conferma il saldo)
HOLD = {"settle_ok": True, "vecchio": False, "intanto": None, "muto": False,
        "vicino_muto": False}
CONIATE = []


def main():
    print("=" * 58)
    print("  IL PAGAMENTO IN SOSPESO DEL MERCATINO")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV

    # --- la cassaforte nodo e la leva -----------------------------------
    SRV.LNBITS_NODO_URL = "http://127.0.0.1:2"
    SRV.LNBITS_NODO_INVOICE_KEY = "collaudo-usa-e-getta-nodo-lettura"
    SRV.LNBITS_NODO_ADMIN_KEY = "collaudo-usa-e-getta-nodo-paga"
    SRV.CASSAFORTE_NUOVA = True
    SRV.MERCATINO_HOLD_ATTIVO = True
    SRV.MERCATINO_HOLD_ORE = 20
    SRV._p2p_onchain_cauzione_macaroon = lambda *a: "macaroon-di-cartone"

    async def lnd(metodo, percorso, corpo=None, params=None):
        import base64
        import hashlib
        if percorso == "/v2/invoices/settle":
            if HOLD["intanto"]:
                await HOLD["intanto"]()
            if not HOLD["settle_ok"]:
                return None, "LND ha risposto 500"
            h = hashlib.sha256(base64.b64decode(corpo["preimage"])).hexdigest()
            if LND[h]["state"] == "CANCELED":
                return None, "LND ha risposto 500"
            if HOLD["vicino_muto"]:
                LND[h]["preimage_released"] = True   # resta ACCEPTED
                return {}, ""
            LND[h]["state"] = "SETTLED"
            if not HOLD["muto"]:
                banco.PAGAMENTI[h] = "success"   # LNbits la vede alla domanda
            return {}, ""
        if percorso == "/v2/invoices/cancel":
            h = base64.b64decode(corpo["payment_hash"]).hex()
            if (LND[h]["state"] == "SETTLED"
                    or (LND[h].get("preimage_released")
                        and LND[h]["state"] != "CANCELED")):
                return None, "LND ha risposto 500: invoice already settled"
            LND[h]["state"] = "CANCELED"
            banco.PAGAMENTI[h] = "failed"
            return {}, ""
        h = percorso.rsplit("/", 1)[-1]
        if h not in LND:
            return None, "LND ha risposto 404"
        return dict(LND[h]), ""

    SRV._lnd_cauzione = lnd

    # --- LNbits: le strade della hold sopra il banco di sempre ----------
    sotto = banco._FintoHttpx.AsyncClient

    class Cliente(sotto):
        async def post(self, url, **kw):
            corpo = kw.get("json") or {}
            if url.endswith("/api/v1/payments/settle") or url.endswith(
                    "/api/v1/payments/cancel"):
                raise AssertionError("la hold si salda e si scioglie su LND")
            if url.endswith("/api/v1/payments") and not corpo.get("bolt11"):
                h = corpo.get("payment_hash") or f"{len(CONIATE) + 1:064x}"
                if HOLD["vecchio"] and corpo.get("payment_hash"):
                    h = f"{len(CONIATE) + 9000:064x}"   # ignora il campo
                bolt = bolt11_finta(int(corpo["amount"]),
                                    int(corpo["expiry"]),
                                    int(time.time()), phash=len(CONIATE) + 1)
                CONIATE.append((h, corpo))
                if corpo.get("payment_hash") and not HOLD["vecchio"]:
                    banco.PAGAMENTI[h] = "pending"
                    LND[h] = {"state": "OPEN", "htlcs": []}
                return banco._Risposta(201, {"payment_hash": h,
                                             "payment_request": bolt})
            return await sotto.post(self, url, **kw)

    banco._FintoHttpx.AsyncClient = Cliente
    # LA FATTURA VERA: il banco la sostituisce con una finta, e qui
    # `crea_invoice_escrow` e' proprio il pezzo da provare. La si
    # ricompila dal sorgente dentro il modulo del server.
    import re as _re
    src = open(SRV.__file__, encoding="utf-8").read()
    i = src.index("async def crea_invoice_escrow(")
    j = _re.search(r"\n(?=\S)", src[i:]).start() + i
    exec(compile(src[i:j], SRV.__file__, "exec"), SRV.__dict__)

    async def zitto(*a, **k):
        return None

    SRV.annuncio_su_nostr = zitto
    SRV.promo_venduto = zitto
    SRV.polso_ordini_admin = zitto

    async def fattura_da_address(addr, sats):
        return bolt11_finta(sats, 3600, int(time.time()), phash=777)

    SRV.invoice_da_ln_address = fattura_da_address
    ids = banco.semina()

    def compra(aid):
        banco.come(111)
        return banco.chiama(SRV.compra, None,
                            corpo={"annuncio_id": aid, "consegna": "ritiro"})

    def riga_hold(h):
        con = SRV.db()
        r = con.execute("SELECT * FROM mercatino_hold WHERE payment_hash=?",
                        (h,)).fetchone()
        con.close()
        return dict(r) if r else None

    def paga_e_ferma(h, blocchi=80):
        LND[h] = {"state": "ACCEPTED", "htlcs": [{
            "state": "ACCEPTED", "accept_height": 1000,
            "expiry_height": 1000 + blocchi, "accept_time": int(time.time())}]}

    def pagata(o):
        return asyncio.run(SRV.invoice_pagata(o["payment_hash"],
                                              o["cassaforte"]))

    def sospeso_fino(entro):
        """Quanti avvisi «in sospeso» sono partiti, e se l'ultimo dice
        l'ora giusta letta sull'orologio di Roma."""
        detti = [t for _u, t in banco.DETTO if "sospeso.</b>" in t]
        ora = datetime.datetime.fromtimestamp(
            entro, ZoneInfo("Europe/Rome")).strftime("%H:%M")
        return len(detti), bool(detti) and f"alle {ora}:" in detti[-1]

    def margine():
        """La voce della guardia per la cassaforte nodo: (esito, testo)."""
        return next((e, t) for k, e, t in asyncio.run(SRV._voci_margine())
                    if k == "margine_nodo")

    def da_pagare():
        """Gli ordini da pagare sul nodo: per la guardia e per il
        riquadro «Di chi sono i sats»."""
        con = SRV.db()
        a = SRV._incassi_in_attesa(con).get("nodo", {}).get("sats", 0)
        b = SRV._venditori_da_pagare(con).get("nodo", {}).get("sats", 0)
        con.close()
        return a, b

    # ============ 1. IL CONTO DELLE ORE ================================
    print("\n[1. il conto delle ore]")
    t = 1_000_000
    prova("80 blocchi (il nodo di serie): 44 sicuri a 7 minuti = 5 h 08",
          t + 44 * 7 * 60,
          SRV.hold_salda_entro(t, 20, 0, [{"accept_height": 10,
                                           "expiry_height": 90}]))
    prova("576 blocchi: comandano le 6 ore del tetto", t + 6 * 3600,
          SRV.hold_salda_entro(t, 20, 0, [{"accept_height": 10,
                                           "expiry_height": 586}]))
    prova("una leva da 4 ore: comanda lei", t + 4 * 3600,
          SRV.hold_salda_entro(t, 4, 0, [{"accept_height": 10,
                                           "expiry_height": 586}]))
    prova("la bolt11 che scade prima: 2 ore prima di lei",
          t + 5 * 3600 - 2 * 3600,
          SRV.hold_salda_entro(t, 20, t + 5 * 3600,
                               [{"accept_height": 10, "expiry_height": 586}]))
    prova("HTLC senza blocchi: si conta da 80", t + 44 * 7 * 60,
          SRV.hold_salda_entro(t, 20, 0, []))
    prova("la fattura della hold muore 15 minuti dopo la nascita",
          (5000 + SRV.INVOICE_EXPIRY, 99999),
          (SRV.scadenza_fattura_hold({"fattura_hold": 1, "creato": 5000},
                                     99999),
           SRV.scadenza_fattura_hold({"fattura_hold": 0, "creato": 5000},
                                     99999)))

    # ============ 2. LA CASSA CONIA UNA HOLD ===========================
    print("\n[2. la cassa conia una hold]")
    c = compra(ids[0])
    con = SRV.db()
    o = dict(con.execute("SELECT * FROM ordini WHERE id=?",
                         (c["ordine_id"],)).fetchone())
    con.close()
    h = o["payment_hash"]
    r = riga_hold(h)
    prova("la risposta della cassa dice hold, l'ordine pure, cassaforte nodo",
          (True, 1, "nodo"), (c.get("fattura_hold"), o["fattura_hold"],
                              o["cassaforte"]))
    prova("...la riga e' 'aperta', legata all'ordine, con la preimage giusta",
          ("aperta", o["id"], 50000, True),
          (r["stato"], r["ordine_id"], r["sats"],
           __import__("hashlib").sha256(bytes.fromhex(r["preimage"]))
           .hexdigest() == h))
    prova("...la fattura chiesta a LNbits vive 24 ore, non 15 minuti",
          (86400, True), (CONIATE[-1][1]["expiry"],
                          abs(r["scade_bolt11"] - time.time() - 86400) < 60))
    prova("...non pagata: per il server non e' pagata", False, pagata(o))

    # ============ 3. PAGATA E FERMA ====================================
    print("\n[3. pagata e ferma]")
    banco.DETTO.clear()
    paga_e_ferma(h)
    prova("LND la tiene: il server la vede pagata", True, pagata(o))
    prova("a chi compra, una volta, l'ora vera del saldo, di Roma",
          (1, True), sospeso_fino(riga_hold(h)["salda_entro"]))
    banco.chiama(SRV._incassa_ordine, o["id"])
    r = riga_hold(h)
    prova("...il sospeso dura 5 ore e 8 minuti, non un giro", True,
          abs(r["salda_entro"] - time.time() - 308 * 60) < 60)
    asyncio.run(SRV.giro_hold_mercatino())
    prova("...e il giro dopo il pagamento non lo salda", ("ACCEPTED", "tenuta"),
          (LND[h]["state"], riga_hold(h)["stato"]))
    prova("...l'ordine e' 'locked', la riga 'tenuta' con l'ora del saldo",
          ("locked", "tenuta", True),
          (banco.riga(o["id"])["stato"], r["stato"],
           0 < r["salda_entro"] - r["tenuta_il"] <= 6 * 3600))
    asyncio.run(asyncio.sleep(0))
    # il falso allarme del 24 dic 2026: ordine pagato, sats non ancora
    # nel saldo di LNbits. Il margine vero e' tutto il saldo.
    banco.NODO["saldo"] = 20_000
    prova("in sospeso: i suoi 50.000 non sono ancora da pagare, ne' per la "
          "guardia ne' per il cruscotto", (0, 0), da_pagare())
    prova("...e la guardia tace: 20.000 di margine su 20.000 di saldo",
          (True, True), (margine()[0],
                         "✅ Margine nodo: 20.000 sats" in margine()[1]))
    banco.NODO["saldo"] = 9_999
    prova("...ma un saldo davvero corto suona anche col sospeso", False,
          margine()[0])

    # ============ 4. CHI VENDE ANNULLA =================================
    print("\n[4. chi vende annulla: la hold si scioglie]")
    banco.USCITE.clear()
    banco.come(222)
    esito = banco.chiama(SRV.annulla_vendita, o["id"], None,
                         corpo={"motivo": "esaurito"})
    prova("ordine 'refunded' e NESSUN pagamento in uscita",
          (True, "refunded", 0),
          (esito.get("ok"), banco.riga(o["id"])["stato"], len(banco.USCITE)))
    prova("...la hold e' sciolta su LND e la riga 'annullata'",
          ("CANCELED", "annullata"), (LND[h]["state"], riga_hold(h)["stato"]))

    # ============ 5. IL GIRO ALL'ORA ===================================
    print("\n[5. il giro all'ora: si salda]")
    c2 = compra(ids[1])
    o2 = banco.riga(c2["ordine_id"])
    h2 = o2["payment_hash"]
    paga_e_ferma(h2, blocchi=576)
    prova("pagata e ferma", True, pagata(dict(o2)))
    banco.chiama(SRV._incassa_ordine, o2["id"])
    asyncio.run(SRV.giro_hold_mercatino())
    prova("prima dell'ora il giro non la tocca", "tenuta",
          riga_hold(h2)["stato"])
    con = SRV.db()
    con.execute("UPDATE mercatino_hold SET salda_entro=? WHERE payment_hash=?",
                (int(time.time()) - 1, h2))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_hold_mercatino())
    prova("all'ora: saldata su LND, registrata da LNbits, riga 'saldata'",
          ("SETTLED", "success", "saldata", "locked"),
          (LND[h2]["state"], banco.PAGAMENTI[h2], riga_hold(h2)["stato"],
           banco.riga(o2["id"])["stato"]))
    prova("saldata: i 50.000 entrano fra quelli da pagare, coi loro sats",
          (50_000, 50_000), da_pagare())
    banco.NODO["saldo"] = 50_000 + 10_500
    prova("...al limite della soglia la guardia tace", True, margine()[0])
    banco.NODO["saldo"] = 50_000 + 10_499
    prova("...un sat sotto suona, con le parole di sempre", (False, True),
          (margine()[0], "⚠️ Margine nodo: solo 10.499 sats (saldo 60.499, "
           "50.000 sats in attesa su 1 ordine" in margine()[1]))
    banco.NODO["saldo"] = 10_000_000

    # ============ 6. PRIMA DI PAGARE CHI VENDE =========================
    print("\n[6. prima di pagare chi vende]")
    c3 = compra(ids[2])
    o3 = banco.riga(c3["ordine_id"])
    h3 = o3["payment_hash"]
    paga_e_ferma(h3, blocchi=576)
    pagata(dict(o3))
    HOLD["settle_ok"] = False
    try:
        asyncio.run(SRV._mhold_prima_di_pagare(dict(o3)))
        muto = False
    except SRV.LnbitsMuto:
        muto = True
    prova("LNbits non salda: LnbitsMuto, nessun sat, riga di nuovo 'tenuta'",
          (True, "tenuta"), (muto, riga_hold(h3)["stato"]))
    HOLD["settle_ok"] = True
    asyncio.run(SRV._mhold_prima_di_pagare(dict(o3)))
    prova("LNbits salda: si passa, riga 'saldata'", "saldata",
          riga_hold(h3)["stato"])

    # ============ 7. UN ORDINE MORTO ===================================
    print("\n[7. un ordine morto: il giro scioglie la hold]")
    c4 = compra(ids[3])
    h4 = banco.riga(c4["ordine_id"])["payment_hash"]
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE id=?",
                (c4["ordine_id"],))
    con.execute("UPDATE mercatino_hold SET creata=? WHERE payment_hash=?",
                (int(time.time()) - 600, h4))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_hold_mercatino())
    prova("la hold dell'ordine annullato e' sciolta", ("CANCELED", "annullata"),
          (LND[h4]["state"], riga_hold(h4)["stato"]))

    # ============ 8. LNbits VECCHIO ====================================
    print("\n[8. LNbits vecchio: fattura normale]")
    HOLD["vecchio"] = True
    con = SRV.db()
    con.execute("UPDATE annunci SET quantita=5, stato='attivo'")
    con.commit()
    con.close()
    c5 = compra(ids[0])
    o5 = banco.riga(c5["ordine_id"])
    prova("la fattura normale vive i minuti di sempre, senza hash nostro",
          (SRV.INVOICE_EXPIRY, False),
          (CONIATE[-1][1]["expiry"], "payment_hash" in CONIATE[-1][1]))
    prova("nessuna hold: ordine senza segno, nessuna riga",
          (False, 0, None), (c5.get("fattura_hold"), o5["fattura_hold"],
                             riga_hold(o5["payment_hash"])))
    HOLD["vecchio"] = False
    con = SRV.db()       # da pagare: `compra` ridarebbe questo ordine
    con.execute("UPDATE ordini SET stato='annullato' WHERE id=?", (o5["id"],))
    con.commit()
    con.close()

    # ============ 10. LE SUE ORE, FINO IN FONDO ========================
    print("\n[10. spedito, server riavviato, saldo a meta', hold caduta]")

    def nuova(aid, stato="locked"):
        """Un ordine pagato con una hold ferma: (id, hash)."""
        con = SRV.db()       # merce sempre in vetrina
        con.execute("UPDATE annunci SET quantita=5, stato='attivo'")
        con.commit()
        con.close()
        o = dict(banco.riga(compra(aid)["ordine_id"]))
        paga_e_ferma(o["payment_hash"])
        pagata(o)
        banco.chiama(SRV._incassa_ordine, o["id"])
        con = SRV.db()
        con.execute("UPDATE ordini SET stato=? WHERE id=?", (stato, o["id"]))
        con.commit()
        con.close()
        return o["id"], o["payment_hash"]

    def segna(h, **campi):
        con = SRV.db()
        con.execute("UPDATE mercatino_hold SET "
                    + ", ".join(f"{k}=?" for k in campi)
                    + " WHERE payment_hash=?", (*campi.values(), h))
        con.commit()
        con.close()

    for stato in ("shipped", "delivered", "confirmed"):
        _i, hs = nuova(ids[0], stato)
        asyncio.run(SRV.giro_hold_mercatino())
        prova(f"ordine '{stato}', ore ancora lunghe: il giro salda lo stesso",
              ("SETTLED", "saldata"), (LND[hs]["state"],
                                       riga_hold(hs)["stato"]))

    # CHI VENDE PREME «SPEDITO» (24 dic 2026): si incassa li'
    def preme(oid, digitale=False):
        """(200 o il codice del no, stato dell'ordine, stato della hold)"""
        if digitale:
            con = SRV.db()
            con.execute("UPDATE ordini SET consegna_scelta='digitale' "
                        "WHERE id=?", (oid,))
            con.commit()
            con.close()
        banco.come(222)
        corpo = ({"contenuto": "CODICE-DI-PROVA"} if digitale
                 else {"corriere": "Ritiro in zona"})
        try:
            banco.chiama(SRV.consegna_digitale if digitale
                         else SRV.segna_spedito, oid, None, corpo=corpo)
            esito = 200
        except SRV.HTTPException as e:
            esito = e.status_code
        o = banco.riga(oid)
        return esito, o["stato"], riga_hold(o["payment_hash"])["stato"]

    for digitale in (False, True):
        cosa = "consegna del codice" if digitale else "spedito"
        i, _h = nuova(ids[0])
        HOLD["settle_ok"] = False
        prova(f"{cosa}: il saldo non riesce, la consegna non si segna",
              (503, "locked", "tenuta"), preme(i, digitale))
        HOLD["settle_ok"] = True
        prova(f"{cosa}: il saldo riesce, segnata e sats gia' nostri",
              (200, "shipped", "saldata"), preme(i, digitale))
        i, hx = nuova(ids[0])
        LND[hx]["state"] = "CANCELED"
        prova(f"{cosa}: i sats erano gia' tornati a chi compra, si ferma",
              (409, "locked", "persa"), preme(i, digitale))

    i, _h = nuova(ids[0])
    HOLD["muto"] = True
    prova("LND ha saldato e LNbits tace: i sats sono nostri, si segna",
          (200, "shipped", "saldata"), preme(i))
    HOLD["muto"] = False

    i, _h = nuova(ids[0])

    async def annullano():
        con = SRV.db()
        con.execute("UPDATE ordini SET stato='refund' WHERE id=?", (i,))
        con.commit()
        con.close()

    HOLD["intanto"] = annullano
    prova("l'ordine si annulla mentre si salda: 'refund' non diventa 'shipped'",
          (409, "refund"), preme(i)[:2])

    i, hx = nuova(ids[0])

    async def appeso():
        await asyncio.sleep(3)

    HOLD["intanto"] = appeso
    SRV.MHOLD_ATTESA_CONSEGNA_S = 0.3
    inizio = time.time()
    prova("LND appeso: chi preme non resta ad aspettare",
          ((503, "locked", "saldando"), True),
          (preme(i), time.time() - inizio < 2))
    HOLD["intanto"] = None
    asyncio.run(SRV.giro_hold_mercatino())
    prova("...e il saldo lasciato li' lo finisce il giro", "saldata",
          riga_hold(hx)["stato"])

    # IL SERVER RIPARTE: resta solo il database. L'orologio, quello vero,
    # fa il primo giro appena parte.
    _i, hr = nuova(ids[1])
    segna(hr, salda_entro=int(time.time()) - 3600)
    SRV._mhold_lucchetti.clear()

    async def riavvio():
        giro = asyncio.create_task(SRV.orologio())
        for _ in range(100):
            await asyncio.sleep(0.1)
            if riga_hold(hr)["stato"] == "saldata":
                break
        giro.cancel()

    asyncio.run(riavvio())
    prova("riavviato un'ora dopo l'ora del saldo: salda subito, l'HTLC c'e' "
          "ancora", ("SETTLED", "saldata"),
          (LND[hr]["state"], riga_hold(hr)["stato"]))

    _i, hm = nuova(ids[1])
    segna(hm, stato="saldando")
    asyncio.run(SRV.giro_hold_mercatino())
    prova("server morto a meta' di un saldo: il giro lo finisce",
          ("SETTLED", "saldata"), (LND[hm]["state"], riga_hold(hm)["stato"]))

    ip, hp = nuova(ids[1])
    LND[hp]["state"] = "CANCELED"
    banco.DETTO.clear()
    asyncio.run(SRV.giro_hold_mercatino())
    asyncio.run(SRV.giro_hold_mercatino())
    prova("LND l'ha sciolta da solo: riga 'persa', e chi vende legge UNA volta "
          "di non spedire", ("persa", [222]),
          (riga_hold(hp)["stato"],
           [u for u, t in banco.DETTO if "non spedire e non consegnare" in t]))

    banco.DETTO.clear()
    asyncio.run(SRV._mhold_avvisa_tenuta(ip, int(time.time()) - 60))
    prova("un'ora gia' passata a chi compra non si scrive", 0,
          len(banco.DETTO))

    # ============ 11. IL TETTO DEI SOSPESI (25 dic 2026, giro 14) =======
    print("\n[11. i sats in sospeso tutti insieme hanno un tetto]")
    con = SRV.db()       # si parte senza sospesi
    con.execute("UPDATE mercatino_hold SET stato='saldata' "
                "WHERE stato IN ('tenuta','saldando')")
    con.commit()
    con.close()
    SRV.HOLD_SOSPESI_TETTO_SATS = 120_000
    banco.DETTO.clear()
    _a, ha = nuova(ids[1])
    _b, hb = nuova(ids[1])
    lunghe = [riga_hold(x)["salda_entro"] - time.time() > 5 * 3600 for x in (ha, hb)]
    prova("sotto il tetto (due da 50.000 su 120.000): sospese le sue ore, "
          "e chi compra lo sa", ([True, True], 2),
          (lunghe, len([t for _u, t in banco.DETTO if "sospeso.</b>" in t])))
    banco.DETTO.clear()
    _c, hc = nuova(ids[1])
    r = riga_hold(hc)
    prova("la terza passerebbe il tetto: si salda al giro dopo, niente "
          "avviso di sospeso", ("tenuta", True, 0),
          (r["stato"], r["salda_entro"] <= time.time(),
           len([t for _u, t in banco.DETTO if "sospeso.</b>" in t])))
    asyncio.run(SRV.giro_hold_mercatino())
    prova("...e il giro la salda, le altre due restano in sospeso",
          ("saldata", "tenuta", "tenuta"),
          (riga_hold(hc)["stato"], riga_hold(ha)["stato"], riga_hold(hb)["stato"]))
    SRV.HOLD_SOSPESI_TETTO_SATS = 150_000

    # ============ 12. LND 0.22 (29 dic 2026, #142) =====================
    print("\n[12. LND 0.22: il titolo, e il saldo che aspetta il vicino]")
    brutto = "Foto di\nfamiglia \U0001F468\u200d\U0001F469\u200d\U0001F467 a 5 €"
    con = SRV.db()
    con.execute("UPDATE mercatino_hold SET stato='saldata' "
                "WHERE stato IN ('tenuta','saldando')")
    # l'ordine mai incassato della scena 6: `compra` ridarebbe quello
    con.execute("UPDATE ordini SET stato='annullato' WHERE stato='creato'")
    buono = con.execute("SELECT titolo FROM annunci WHERE id=?",
                        (ids[2],)).fetchone()["titolo"]
    con.execute("UPDATE annunci SET titolo=? WHERE id=?", (brutto, ids[2]))
    con.commit()
    con.close()
    iv, hv = nuova(ids[2])
    con = SRV.db()
    resta = con.execute("SELECT titolo FROM annunci WHERE id=?",
                        (ids[2],)).fetchone()["titolo"]
    con.execute("UPDATE annunci SET titolo=? WHERE id=?", (buono, ids[2]))
    con.commit()
    con.close()
    prova("a capo ed emoji composta: la fattura nasce pulita, il titolo che si "
          "vede resta com'era",
          (f"Barattolo escrow #{ids[2]}: Foto di famiglia "
           "\U0001F468\U0001F469\U0001F467 a 5 €", brutto),
          (CONIATE[-1][1]["memo"], resta))

    def usciti():
        return len(banco.USCITE)

    def annulla(oid):
        banco.come(222)
        return banco.chiama(SRV.annulla_vendita, oid, None,
                            corpo={"motivo": "esaurito"})

    con = SRV.db()       # chi compra ha dove ricevere un rimborso
    con.execute("UPDATE utenti SET ln_address='compra@wallet.it' "
                "WHERE tg_id=111")
    con.commit()
    con.close()
    HOLD["vicino_muto"] = True
    # l'orologio finto: le quattro domande a LNbits senza aspettare davvero
    dormi = asyncio.sleep
    asyncio.sleep = lambda s, *a: dormi(0 if s == 1.5 else s, *a)
    segna(hv, salda_entro=int(time.time()) - 1)
    asyncio.run(SRV.giro_hold_mercatino())
    prova("all'ora del saldo il vicino tace: la riga resta 'saldando', non torna "
          "'tenuta'", ("ACCEPTED", "saldando"),
          (LND[hv]["state"], riga_hold(hv)["stato"]))
    prova("...e chi vende non puo' ancora spedire", (503, "locked", "saldando"),
          preme(iv))
    banco.USCITE.clear()
    annulla(iv)
    prova("chi vende annulla in quel momento: nessun sat esce e niente dice "
          "«tornati»", (0, "saldando", False),
          (usciti(), riga_hold(hv)["stato"],
           banco.riga(iv)["stato"] == "refunded"))
    banco.chiama(SRV._rimborsa_compratore, iv)
    prova("...e nemmeno riprovando", (0, False),
          (usciti(), banco.riga(iv)["stato"] == "refunded"))
    LND[hv]["state"] = "SETTLED"
    banco.PAGAMENTI[hv] = "success"
    HOLD["vicino_muto"] = False
    for _ in range(2):
        asyncio.run(SRV.giro_hold_mercatino())
        banco.chiama(SRV._rimborsa_compratore, iv)
    prova("il vicino torna: il rimborso parte dalla cassaforte, UNA volta",
          (1, "saldata", "refunded"),
          (usciti(), riga_hold(hv)["stato"], banco.riga(iv)["stato"]))

    # la risposta del settle si perde: per noi e' ancora 'tenuta'
    def perso(oid_h):
        LND[oid_h]["preimage_released"] = True

    iw, hw = nuova(ids[1])
    perso(hw)
    HOLD["vicino_muto"] = True
    banco.USCITE.clear()
    annulla(iw)
    prova("settle arrivato e risposta persa: l'annullo se ne accorge e non "
          "rimborsa", (0, "saldando", False),
          (usciti(), riga_hold(hw)["stato"],
           banco.riga(iw)["stato"] == "refunded"))
    _i, hy = nuova(ids[1])
    perso(hy)
    asyncio.run(SRV.giro_hold_mercatino())
    prova("...e se nessuno annulla se ne accorge il giro", "saldando",
          riga_hold(hy)["stato"])

    # il canale si chiude: CANCELED DOPO che il preimage e' uscito
    ik, hk = nuova(ids[1])
    LND[hk].update(state="CANCELED", preimage_released=True,
                   amt_paid_sat="20000")
    banco.USCITE.clear()
    banco.AVVISI.clear()
    annulla(ik)
    prova("CANCELED a saldo partito non vale un rimborso: riga 'persa', nessun "
          "sat, e i moderatori sanno quanti sats sono sul nodo",
          (0, "persa", False, True),
          (usciti(), riga_hold(hk)["stato"],
           banco.riga(ik)["stato"] == "refunded",
           any("20.000 sats" in str(a) for a in banco.AVVISI)))

    HOLD["vicino_muto"] = False
    asyncio.sleep = dormi
    con = SRV.db()       # «esaurito» li aveva tolti dalla vetrina
    con.execute("UPDATE annunci SET quantita=5, stato='attivo'")
    con.commit()
    con.close()

    # ============ 9. LEVA SPENTA =======================================
    print("\n[9. leva spenta]")
    SRV.MERCATINO_HOLD_ATTIVO = False
    prima = len(CONIATE)
    c6 = compra(ids[1])
    prova("la fattura e' quella di sempre: niente hash nostro",
          (False, False, 0),
          ("payment_hash" in CONIATE[prima][1], bool(c6.get("fattura_hold")),
           banco.riga(c6["ordine_id"])["fattura_hold"]))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0



if __name__ == "__main__":
    raise SystemExit(main())
