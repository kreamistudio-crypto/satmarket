# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI «$₿ARATTO IN ATTESA» (23 dic 2026, issue #78). Andrea ha fatto
un ordine con $₿aratto e nel canale admin non e' arrivato niente: «Nuovo
ordine $₿aratto» parte a pagamento confermato. Qui, col SERVER VERO, il tocco
di «Ho inviato» sulle quattro strade (salvadanaio Lightning e on-chain,
scambio Lightning del libro, scambio on-chain):
- parte UNA riga ai moderatori, col titolo, la cifra e il metodo;
- una volta sola per ordine: secondo tocco, evento ripetuto, acquisto diviso
  in due, scambio ripreso;
- mai per uno scambio che non paga un ordine del mercatino, ne' per un legame
  scritto a mano su uno scambio di un altro;
- mai un nome, un recapito o un pezzo di HTML altrui;
- un guasto dell'avviso non tocca il gesto di chi ha pagato.

USO:  python collaudo_sbaratto_attesa.py
"""
import asyncio
import json
import time

import collaudo_lnbits_muto as banco
from collaudo_lnbits_muto import come, prova

SEGRETO = "collaudo-segreto"
KC, KV = "c" * 64, "d" * 64
C, V = 111, 222                    # chi compra in euro, chi vende i sats
CODA = ". Manca la conferma di chi vende i sats."
TESTA = "💶 <b>$₿aratto in attesa:</b> "


class Busta:
    """Il POST di mostrod, senza la rete."""
    def __init__(self, corpo):
        self.corpo, self.headers = corpo, {"authorization": f"Bearer {SEGRETO}"}

    async def json(self):
        return self.corpo


def main():
    print("=" * 58)
    print("  $₿ARATTO IN ATTESA, AI MODERATORI — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    # il banco azzittisce il polso: qui serve quello vero
    with open(SRV.__file__, encoding="utf-8") as f:
        src = f.read()
    i = src.index("async def polso_ordini_admin(")
    exec(src[i:src.index("\n\n\n", i)], SRV.__dict__)
    stanze = []

    async def admin(testo, *a, argomento="", **k):
        stanze.append(argomento)
        banco.AVVISI.append(testo)
    SRV.notifica_admin = admin
    SRV.P2P_EVENTI_SEGRETO = SEGRETO
    SRV._p2p_onchain_serve = lambda user: None
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    annunci = banco.semina()
    ora = int(time.time())
    con = SRV.db()
    SRV._tabelle_salvadanaio(con)
    SRV._tabelle_salvadanaio_oc(con)
    SRV._tabella_via_euro(con)
    SRV._onchain_prepara_ordini(con)
    SRV._p2p_onchain_prepara(con)
    con.execute("UPDATE annunci SET titolo='Kimchi <b>Artigianale' WHERE id=?", (annunci[0],))
    for chi, k in ((C, KC), (V, KV)):
        con.execute("INSERT INTO chiavi_p2p(pubkey, tg_id, creato) VALUES(?,?,0)", (k, chi))
    con.commit()

    def detti():
        fuori = list(banco.AVVISI)
        del banco.AVVISI[:]
        return fuori

    def ordine(righe=1, gruppo=0, stato="creato"):
        """Un ordine da pagare: un articolo, o un carrello di `righe`."""
        oid = con.execute(
            "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, prezzo_sats, "
            "stato, creato, quantita) VALUES(?,?,?,50000,?,?,?)",
            (annunci[0] if righe == 1 else 0, C, V, stato, ora, righe)).lastrowid
        for n in range(righe if righe > 1 else 0):
            con.execute("INSERT INTO ordine_righe(ordine_id, annuncio_id, quantita, "
                        "unitario_sats, titolo) VALUES(?,?,1,1000,?)",
                        (oid, annunci[n % 4], "Kimchi Artigianale" if n == 0 else f"Cosa {n}"))
        if gruppo:
            con.execute("UPDATE ordini SET carrello_gruppo=? WHERE id=?",
                        (oid if gruppo == -1 else gruppo, oid))
        con.commit()
        return oid

    def impegno(oid, euro, metodo="Satispay", fiat="EUR", parte=1, quanto="", oc=False):
        tab, col = (("salvadanaio_oc_impegni", "oc_ordine") if oc
                    else ("salvadanaio_impegni", "ordine_id"))
        n = con.execute(
            f"INSERT INTO {tab}({col}, parte, venditore_tg, compratore_tg, sats, commissione, "
            "euro, fiat, metodo, recapito, stato, creato, quanto" + (", rete" if oc else "")
            + ") VALUES(?,?,?,?,50000,0,?,?,?,'IBAN-SEGRETO','attesa',?,?"
            + (",0" if oc else "") + ")",
            (oid, parte, V, C, euro, fiat, metodo, ora, quanto)).lastrowid
        con.commit()
        return n

    def oc_ordine(titolo, righe=1, stato="attesa"):
        colonne = {"indirizzo_id": ora + ordine(), "annuncio_id": annunci[0],
                   "compratore_id": C, "venditore_id": V, "titolo": titolo,
                   "prezzo_sats": 50000, "margine_sats": 0, "importo_sats": 50000,
                   "incasso": "x", "rimborso": "x", "stato": stato, "scade": ora + 9999,
                   "creato": ora, "aggiornato": ora,
                   "set_righe": json.dumps([{"annuncio_id": k} for k in range(righe)])
                   if righe > 1 else ""}
        n = con.execute(f"INSERT INTO onchain_ordini({','.join(colonne)}) VALUES("
                        f"{','.join('?' * len(colonne))})", tuple(colonne.values())).lastrowid
        con.commit()
        return n

    def tocca(via):
        come(C)
        r = c.post(via, json={})
        return r.status_code

    # ---- 1) il salvadanaio Lightning ----------------------------------------
    print("\n[dal salvadanaio, Lightning]")
    oid = ordine(5)
    impegno(oid, 51.19)
    prova("prima del tocco, niente", [], detti())
    prova("«Ho inviato»: 200", 200, tocca(f"/api/salvadanaio/inviato/{oid}"))
    prova("la riga ai moderatori, come l'ha approvata Andrea",
          [TESTA + "«Kimchi Artigianale +4», 51,19 € con Satispay" + CODA], detti())
    prova("nella stanza del polso degli ordini", ["riepiloghi"], stanze)
    tocca(f"/api/salvadanaio/inviato/{oid}")
    prova("il secondo tocco non la ripete", [], detti())

    oid = ordine()
    impegno(oid, 30)
    impegno(oid, 20.5, metodo="SEPA Instant", parte=2)
    tocca(f"/api/salvadanaio/inviato/{oid}")
    prova("un acquisto diviso: la cifra intera, e l'HTML del titolo non passa",
          [TESTA + "«Kimchi &lt;b&gt;Artigianale», 50,50 € con Satispay o bonifico istantaneo"
           + CODA], detti())
    tocca(f"/api/salvadanaio/inviato/{oid}?parte=2")
    prova("...e la seconda parte non ne manda un altro", [], detti())

    capo = ordine(2, gruppo=-1)
    ordine(3, gruppo=capo)
    impegno(capo, 80)
    tocca(f"/api/salvadanaio/inviato/{capo}")
    prova("il carrello con piu' negozi conta gli articoli di tutti",
          [TESTA + "«Kimchi Artigianale +4», 80 € con Satispay" + CODA], detti())

    SRV.salvadanaio_txid_valido = lambda imp, corpo: ("", "ab" * 32)
    oid = ordine(2)
    impegno(oid, 50, metodo="USDT (Tron)", fiat="USDT")
    tocca(f"/api/salvadanaio/inviato/{oid}")
    prova("in USDT: la moneta e la rete",
          [TESTA + "«Kimchi Artigianale +1», 50 USDT su Tron" + CODA], detti())
    oid = ordine(2)
    impegno(oid, 50, metodo="ETH (Ethereum)", fiat="ETH", quanto="0.0153")
    tocca(f"/api/salvadanaio/inviato/{oid}")
    prova("...e in ETH",
          [TESTA + "«Kimchi Artigianale +1», 0,0153 ETH su Ethereum" + CODA], detti())

    # ---- 2) il salvadanaio on-chain -------------------------------------------
    print("\n[dal salvadanaio, on-chain]")
    oc = oc_ordine("Kimchi Artigianale +4", righe=5)
    n = impegno(oc, 51.19, oc=True)
    prova("«Ho inviato»: 200", 200, tocca(f"/api/salvadanaio/onchain/inviato/{n}"))
    prova("la stessa riga, col «+4» una volta sola",
          [TESTA + "«Kimchi Artigianale +4», 51,19 € con Satispay" + CODA], detti())
    tocca(f"/api/salvadanaio/onchain/inviato/{n}")
    prova("il secondo tocco non la ripete", [], detti())

    # ---- 3) lo scambio Lightning del libro ------------------------------------
    print("\n[dal libro P2P, Lightning: l'evento di mostrod]")

    def scambio(n, lega=0, preso=C, metodi=("Revolut",), euro="25,00 €", fiat="EUR"):
        o = f"{n:08x}-1111-4222-8333-444455556666"
        con.execute("INSERT INTO p2p_ordini(ordine, tg_id, creato, stato, lato, maker, preso_da,"
                    " sats, euro, metodi, fiat) VALUES(?,?,?,'active','sell',1,?,25000,?,?,?)",
                    (o, V, ora, preso, euro, json.dumps(list(metodi)), fiat))
        if lega:
            con.execute("INSERT INTO via_euro_scambi VALUES(?,?,?,?)", (o, C, lega, ora))
        con.commit()
        return o

    async def evento(o, azione, ts, dettaglio=""):
        r = await SRV.evento_p2p(Busta({
            "v": 1, "order": o, "action": azione, "ts": ts, "buyer": KC, "seller": KV,
            "actor": "buyer", "detail": dettaglio}))
        await asyncio.gather(*list(SRV._TASK_EVENTI_P2P))
        return json.loads(r.body)["nuovo"]

    def manda(o, azione="fiat-sent", ts=0, dettaglio=""):
        return asyncio.run(evento(o, azione, ts or ora, dettaglio))

    oid = ordine(3)
    o = scambio(1, lega=oid)
    prova("l'evento entra", True, manda(o))
    prova("la riga ai moderatori",
          [TESTA + "«Kimchi Artigianale +2», 25,00 € con Revolut" + CODA], detti())
    prova("lo stesso evento ripetuto non la ripete", (False, []), (manda(o), detti()))
    o2 = scambio(2, lega=oid)
    prova("un altro scambio per lo stesso ordine nemmeno", (True, []), (manda(o2), detti()))
    prova("uno scambio P2P normale non dice niente", (True, []), (manda(scambio(3)), detti()))
    prova("...ne' un legame su uno scambio preso da un altro", (True, []),
          (manda(scambio(4, lega=ordine(), preso=333)), detti()))
    prova("...ne' un ordine gia' pagato", (True, []),
          (manda(scambio(5, lega=ordine(stato="locked"))), detti()))
    o = scambio(6, lega=ordine(2), metodi=("SEPA", "Rev<i>olut"))
    manda(o)
    prova("due metodi e nessuna scelta detta: tutti e due, scappati",
          [TESTA + "«Kimchi Artigianale +1», 25,00 € con SEPA o Rev&lt;i&gt;olut" + CODA], detti())
    o = scambio(7, lega=ordine(2), metodi=("SEPA", "Revolut"))
    SRV.P2P_RESPIRO_S = 0
    manda(o, "taken", ora - 60, "invoice-next")
    prova("la presa non e' un «Ho inviato»: niente", [], detti())
    giro = SRV._parti_scambio_p2p(con, o)["giro"]
    con.execute("INSERT INTO p2p_metodi_scelti(ordine, giro, metodo, tg_id, quando) "
                "VALUES(?,?,'Revolut',?,?)", (o, giro, C, ora))
    con.commit()
    manda(o)
    prova("...con la scelta, quella",
          [TESTA + "«Kimchi Artigianale +1», 25,00 € con Revolut" + CODA], detti())
    manda(scambio(8, lega=ordine(2), metodi=("USDT (Tron)",)))
    manda(scambio(9, lega=ordine(2), metodi=("TWINT",), fiat="CHF"))
    manda(scambio(10, lega=ordine(2), metodi=("ETH (Ethereum) 0.0153",)))
    prova("USDT, franchi ed ETH: la moneta vera",
          [TESTA + "«Kimchi Artigianale +1», " + x + CODA for x in (
              "25,00 USDT su Tron", "25,00 CHF con TWINT", "0,0153 ETH su Ethereum")], detti())

    # ---- 4) lo scambio on-chain -----------------------------------------------
    print("\n[dal libro P2P, on-chain]")

    def scambio_oc(n, ve=0):
        r = con.execute(
            "INSERT INTO p2p_onchain_ordini(ordine, lato, maker_id, taker_id, depositante_id, "
            "ricevente_id, prezzo_sats, euro_cent, metodi, stato, scade, creato, aggiornato, "
            "recapito, via_euro_ordine) VALUES(?,'sell',?,?,?,?,50000,5119,'[\"Satispay\"]',"
            "'depositato',?,?,?,'IBAN-SEGRETO',?)",
            (f"bar-onchain-{n:016x}", V, C, V, C, ora + 9999, ora, ora, ve)).lastrowid
        con.commit()
        return r
    n = scambio_oc(1, ve=oc_ordine("Kimchi Artigianale +4", righe=5))
    prova("«Ho inviato»: 200", 200, tocca(f"/api/p2p/onchain/{n}/euro-inviati"))
    prova("la riga ai moderatori",
          [TESTA + "«Kimchi Artigianale +4», 51,19 € con Satispay" + CODA], detti())
    prova("uno scambio on-chain normale non dice niente", (200, []),
          (tocca(f"/api/p2p/onchain/{scambio_oc(2)}/euro-inviati"), detti()))

    # ---- 5) la leva e i guasti ------------------------------------------------
    print("\n[la leva e i guasti]")
    oid = ordine()
    impegno(oid, 10)
    SRV.AVVISI_ORDINI_ADMIN = False
    prova("a leva spenta il gesto va e l'avviso no", (200, []),
          (tocca(f"/api/salvadanaio/inviato/{oid}"), detti()))
    SRV.AVVISI_ORDINI_ADMIN = True

    def rotto(*a):
        raise RuntimeError("guasto finto")
    vero, SRV._sbaratto_attesa_dati = SRV._sbaratto_attesa_dati, rotto
    oid = ordine()
    n = impegno(oid, 10)
    del banco.DETTO[:]
    codice = tocca(f"/api/salvadanaio/inviato/{oid}")
    prova("un guasto non tocca chi ha pagato: 200, segnato, chi vende avvisato",
          (200, "inviato", True, []),
          (codice, con.execute("SELECT stato FROM salvadanaio_impegni WHERE id=?",
                               (n,)).fetchone()[0],
           any(chi == V for chi, _ in banco.DETTO), detti()))
    SRV._sbaratto_attesa_dati = vero
    con.close()

    print("\n" + "=" * 58)
    print(f"  passate: {banco.PASSATE} · fallite: {banco.FALLITE}")
    print("=" * 58)
    raise SystemExit(1 if banco.FALLITE else 0)


if __name__ == "__main__":
    main()
