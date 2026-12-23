# -*- coding: utf-8 -*-
"""
LO SCONTO $₿ARATTO DI CHI VENDE QUANDO SI PAGA ON-CHAIN (23 dic 2026,
cantiere sconto-carrello) — il giro col SERVER VERO, per HTTP.

Tre persone: Luca (777) vende l'oggetto e offre lo sconto, Alan (888)
vende bitcoin nel P2P on-chain a prezzo di mercato, Andrea (999) compra
l'oggetto in euro. Le domande:
  · la presa accetta il deposito scontato fin dove copre Luca, e un sat
    sotto no; senza lo sconto di Luca, o a prezzo fisso, niente;
  · l'ordine resta a prezzo intero finche' lo scambio non ha sbloccato:
    la cifra scontata mandata da un wallet non basta mai;
  · a scambio sbloccato e sats confermati l'ordine nasce col prezzo
    scontato, chi vende li incassa con le due firme, e il libro mastro
    torna (un oggetto, tre pezzi, un carrello con tetti diversi);
  · lo scambio che cade chiude l'ordine e non lascia sconti in giro; una
    seconda presa senza sconto toglie quello della prima;
  · il cambio che si muove fra il preventivo e l'ordine, in su e in giu',
    non fa dire di no: dal salvadanaio on-chain e dal libro P2P, con un
    oggetto e col carrello, e chi vende non copre mai piu' del suo tetto.

MEMPOOL E' DI CARTONE e i relay sono muti. Lo sblocco dello scambio P2P si
scrive a mano (lo stato «rilasciato»): le sue firme hanno il loro collaudo
(collaudo_p2p_onchain).

USO:  python collaudo_sconto_onchain.py
"""
import hashlib
import json
import os
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova
CAMBIO, FEE, PREMIO = 50_000.0, 0.03, 12


def main():
    print("=" * 58)
    print("  LO SCONTO DI CHI VENDE, ON-CHAIN")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    from embit import bip32, bip39, script
    from embit.ec import PublicKey
    from embit.networks import NETWORKS
    from embit.psbt import PSBT
    from embit.transaction import (Transaction, TransactionInput,
                                   TransactionOutput)
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    N = NETWORKS["signet"]
    vett = json.load(open(os.path.join(banco.QUI, "vendor",
                                       "vettori-bip.json"), encoding="utf-8"))
    parole = [v["parole"] for v in vett["bip39_english"]]
    semi = {999: parole[0], 888: parole[1], 777: parole[3], "wallet": parole[2]}

    def radice(tg):
        return bip32.HDKey.from_seed(bip39.mnemonic_to_seed(semi[tg]),
                                     version=N["xprv"])

    def conto(tg):
        return radice(tg).derive("m/48h/1h/0h/2h").to_public().to_string(
            version=N["xpub"])

    def dal_wallet(i):
        k = radice("wallet").derive(f"m/84h/1h/0h/0/{i}")
        return script.p2wpkh(k.key.get_public_key()).address(N)

    def firma_dest(tg, tipo, valore):
        msg = SRV.onchain_messaggio_destinazione(tipo, valore)
        der = radice(tg).derive("m/48h/1h/0h/2h/2/0").key.sign(
            hashlib.sha256(msg).digest()).serialize()
        lr = der[3]
        r, s_ = der[4:4 + lr], der[6 + lr:]
        return (r[-32:].rjust(32, b"\0") + s_[-32:].rjust(32, b"\0")).hex()

    MONETE = {}

    async def utxo_finte(indirizzo):
        return list(MONETE.get(indirizzo, []))

    async def tariffa_finta():
        return 2.0

    async def scheda_vuota(indirizzo):
        return {"chain_stats": {"tx_count": 0}, "mempool_stats": {"tx_count": 0}}
    SRV.onchain_mempool_utxo = utxo_finte
    SRV.onchain_mempool_tariffa = tariffa_finta
    SRV.onchain_mempool_indirizzo = scheda_vuota

    def sql(q, *a):
        con = SRV.db()
        try:
            r = [tuple(x) for x in con.execute(q, a).fetchall()]
            con.commit()
            return r
        finally:
            con.close()

    for tg, nome in ((999, "Andrea"), (888, "Alan"), (777, "Luca")):
        sql("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
            "ln_address) VALUES(?,?,?,1,'')", tg, nome, f"neg{tg}{tg}")
    SRV.ADMIN_IDS = [999, 888, 777]
    SRV.ONCHAIN_ATTIVO = SRV.P2P_ATTIVO = SRV.P2P_ONCHAIN_ATTIVO = True
    SRV._P2P_INFO["fee"] = FEE
    SRV.MOSTRO_HEX = "cd" * 32
    SRV.MOSTRO_RELAY = ["ws://127.0.0.1:9"]
    SRV.P2P_PROVA_IDS = []
    SRV.P2P_ONCHAIN_APERTI_MAX = 100
    # la porta di $₿aratto aperta (i segreti veri qui non ci sono)
    SRV.via_euro_ammesso = lambda tg: True
    for nome in ("p2p_onchain_pubblica", "p2p_onchain_prendi", "onchain_firma",
                 "onchain_controlla", "p2p_onchain_controlla", "ordine", "ordini",
                 "salvadanaio_oc_compra"):
        SRV.FRENI[nome] = (1000, 3600)
    SRV._cambio_cache["valori"]["eur"] = CAMBIO
    SRV._cambio_cache["quando"] = time.time()

    def come(tg):
        banco.come(tg, admin=True)

    for tg, i in ((999, 50), (888, 51), (777, 52)):
        come(tg)
        c.post("/api/onchain/xpub", json={"xpub": conto(tg)})
        d = dal_wallet(i)
        c.post("/api/onchain/incasso", json={"tipo": "indirizzo", "valore": d,
                                             "firma": firma_dest(tg, "indirizzo", d)})

    def annuncio(titolo, prezzo, pct=None, pezzi=1):
        aid = sql("INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
                  "categoria,zona,stato,creato,consegna,quantita,valuta,condizione) "
                  "VALUES(777,?,'x',?,'Altro','Pavia (PV)','attivo',1,'ritiro',?,"
                  "'sats','nuovo') RETURNING id", titolo, prezzo, pezzi)[0][0]
        if pct is not None:
            con = SRV.db()
            SRV.sbaratto_imposta_annuncio(con, con.execute(
                "SELECT * FROM annunci WHERE id=?", (aid,)).fetchone(), pct)
            con.commit()
            con.close()
        return aid

    def compra(**d):
        come(999)
        r = c.post("/api/orders", json={"consegna": "ritiro", "metodo": "onchain", **d})
        assert r.status_code == 200, r.text
        return r.json()["onchain"]

    def libera(oc):
        """L'ordine del mercatino resta li', ma la prossima prova ne vuole
        uno suo: lo si chiude se aspetta ancora."""
        sql("UPDATE onchain_ordini SET stato='annullato' WHERE id=? AND stato='attesa'", oc)

    def vendita(**d):
        come(888)
        base = {"lato": "sell", "tipo": "mercato", "premio": PREMIO,
                "euro_min_cent": 1000, "euro_cent": 50000, "metodi": ["Revolut"],
                "recapito": "IT00 X 1234"}
        r = c.post("/api/p2p/onchain/pubblica", json={**base, **d})
        assert r.status_code == 200, r.text
        return r.json()["id"]

    def arrivano(cent, premio=PREMIO):
        """Quanto arriva al deposito dell'oggetto mandando `cent`."""
        p = SRV.p2p_onchain_sats_mercato(cent, premio, CAMBIO)
        con = SRV.db()
        try:
            return p - SRV._p2p_onchain_commissioni(con, 888, 999, p, FEE)[1]
        finally:
            con.close()

    def centesimi(sats):
        """La cifra piu' piccola che porta almeno `sats`."""
        basso, alto = 1000, 50_000
        while basso < alto:
            mezzo = (basso + alto) // 2
            basso, alto = (basso, mezzo) if arrivano(mezzo) >= sats else (mezzo + 1, alto)
        return basso

    def prendi(p2p, oc, cent):
        come(999)
        return c.post(f"/api/p2p/onchain/{p2p}/prendi", json={
            "metodo": "Revolut", "via_euro": oc, "euro_cent": cent})

    def paga(oc, quanto, confermata=True):
        dove = sql("SELECT i.indirizzo FROM onchain_ordini o JOIN onchain_indirizzi i "
                   "ON i.id=o.indirizzo_id WHERE o.id=?", oc)[0][0]
        MONETE[dove] = [{"txid": f"{oc:02x}" * 32, "vout": 0, "value": quanto,
                         "status": {"confirmed": confermata}}]

    def controlla(oc):
        come(999)
        return c.post(f"/api/onchain/ordini/{oc}/controlla").json()

    def sbloccato(p2p):
        sql("UPDATE p2p_onchain_ordini SET stato='rilasciato' WHERE id=?", p2p)

    def sconto_scritto(oc):
        try:
            return sql("SELECT sconto_sats, percento FROM sbaratto_oc WHERE oc_ordine=?", oc)
        except Exception:
            return []

    def nato(oc):
        """(stato, prezzo) dell'ordine di sempre, e lo sconto scritto accanto"""
        r = sql("SELECT o.stato, o.prezzo_sats, COALESCE(s.sconto_sats,0), "
                "COALESCE(s.percento,0) FROM onchain_ordini c JOIN ordini o ON "
                "o.id=c.ordine_id LEFT JOIN sbaratto_ordini s ON s.ordine_id=o.id "
                "WHERE c.id=?", oc)
        return r[0] if r else None

    def ronda():
        return [x[0] for nome, _p, q in SRV.CONTROLLI_LIBRO_MASTRO
                if nome.startswith("aritmetica") for x in sql(q)]

    # ---- 1) la presa --------------------------------------------------------
    print("\n[1] LA PRESA: il deposito scontato, fin dove copre Luca")
    a = annuncio("Yoga", 100_000, 5)
    o = compra(annuncio_id=a)
    oc, pieno = o["id"], o["importo_sats"]
    # premio 12 -> conta il 5; 5% + 1,5% + 1,5% = 8%, sopra il 5% di Luca
    minimo = pieno - 5_000
    cent = centesimi(minimo)
    p = vendita()
    r = prendi(p, oc, cent - 1)
    prova("un centesimo in meno porta meno del massimo di Luca (5.000): 409",
          (True, 409, "Il prezzo è cambiato: riprova", []),
          (arrivano(cent - 1) < minimo, r.status_code, r.json().get("detail"),
           sconto_scritto(oc)))
    r = prendi(p, oc, cent)
    manca = pieno - arrivano(cent)
    prova("al limite si': la presa si lega, e lo sconto misurato e' scritto accanto",
          (200, [(manca, 5)], True), (r.status_code, sconto_scritto(oc), 0 < manca <= 5_000))
    prova("...l'ordine del mercatino resta a prezzo intero",
          [(100_000, pieno, "attesa")],
          sql("SELECT prezzo_sats, importo_sats, stato FROM onchain_ordini WHERE id=?", oc))

    # ---- 2) il wallet furbo -------------------------------------------------
    print("\n[2] LA CIFRA SCONTATA DA UN WALLET non basta")
    paga(oc, pieno - manca)
    d = controlla(oc)
    prova("scambio ancora vivo, sats confermati ma scontati: l'ordine aspetta, e la "
          "pagina dice il prezzo intero", ("attesa", pieno, None),
          (d["stato"], d["importo_sats"], nato(oc)))

    # ---- 3) sbloccato -------------------------------------------------------
    print("\n[3] LO SCAMBIO SBLOCCA: l'ordine nasce scontato")
    sbloccato(p)
    paga(oc, pieno - manca, confermata=False)
    d = controlla(oc)
    prova("visto e non confermato: la pagina dice gia' la cifra scontata, senza «ne "
          "mancano»", ("attesa", pieno - manca, pieno - manca),
          (d["stato"], d["visti_sats"], d["importo_sats"]))
    paga(oc, pieno - manca - 1)
    prova("un sat sotto: ancora attesa", "attesa", controlla(oc)["stato"])
    paga(oc, pieno - manca)
    d = controlla(oc)
    prova("confermato: pagato, e l'ordine di sempre nasce col prezzo scontato e lo "
          "sconto scritto", ("pagato", ("locked", 100_000 - manca, manca, 5)),
          (d["stato"], nato(oc)))
    prova("...il libro mastro torna", [], ronda())

    # chi vende li incassa: le due firme sul prezzo scontato
    ch = d["indirizzo"]["chiavi"]
    pubs = sorted((PublicKey.parse(bytes.fromhex(ch[k]))
                   for k in ("compratore", "venditore", "barattolo")),
                  key=lambda x: x.sec())
    ws = script.multisig(2, pubs)

    def psbt(al_venditore, resto):
        tx = Transaction(
            vin=[TransactionInput(bytes.fromhex(u["txid"]), u["vout"]) for u in d["utxo"]],
            vout=[TransactionOutput(v, script.address_to_scriptpubkey(x)) for x, v in
                  ((d["incasso"], al_venditore), (d["rimborso"], resto)) if v])
        q = PSBT(tx)
        for i, u in zip(q.inputs, d["utxo"]):
            i.witness_utxo = TransactionOutput(u["value"], script.p2wsh(ws))
            i.witness_script = ws
        q.sign_with(radice(999).derive(
            f"m/48h/1h/0h/2h/0/{d['indirizzo']['mio_numero']}").key)
        return q.to_string()

    def proponi(testo):
        come(999)
        return c.post(f"/api/onchain/ordini/{oc}/proposta",
                      json={"verso": "venditore", "psbt": testo})
    prova("con mille sats meno del prezzo scontato la firma non passa", 400,
          proponi(psbt(100_000 - manca - 1_000, 0)).status_code)
    r = proponi(psbt(100_000 - manca, 0))
    prova("...col prezzo scontato si': chi vende incassa quello",
          (200, [("venditore",)]),
          (r.status_code, sql("SELECT proposta_verso FROM onchain_ordini WHERE id=?", oc)))

    # ---- 4) il prezzo intero ------------------------------------------------
    print("\n[4] ARRIVA IL PREZZO INTERO lo stesso: niente sconto")
    a = annuncio("Vaso", 100_000, 5)
    o = compra(annuncio_id=a)
    p = vendita()
    prova("presa scontata", 200, prendi(p, o["id"], cent).status_code)
    sbloccato(p)
    paga(o["id"], pieno)
    controlla(o["id"])
    prova("l'ordine nasce a prezzo intero, senza sconto", ("locked", 100_000, 0, 0),
          nato(o["id"]))

    # ---- 5) lo scambio cade, e il secondo ------------------------------------
    print("\n[5] LO SCAMBIO CADE, e la presa di dopo")
    a = annuncio("Libro", 100_000, 5)
    o = compra(annuncio_id=a)
    p = vendita()
    prendi(p, o["id"], cent)
    prova("lo sconto e' scritto", 1, len(sconto_scritto(o["id"])))
    sql("UPDATE p2p_onchain_ordini SET stato='annullato' WHERE id=?", p)
    # la seconda presa, a prezzo intero, prima che la ronda chiuda l'ordine
    p2 = vendita()
    r = prendi(p2, o["id"], centesimi(pieno))
    prova("la seconda presa a prezzo intero toglie lo sconto della prima", (200, []),
          (r.status_code, sconto_scritto(o["id"])))
    sbloccato(p2)
    paga(o["id"], pieno - manca)
    prova("...e la cifra scontata non basta piu'", "attesa", controlla(o["id"])["stato"])
    libera(o["id"])
    a = annuncio("Quadro", 100_000, 5)
    o = compra(annuncio_id=a)
    p = vendita()
    prendi(p, o["id"], cent)
    sql("UPDATE p2p_onchain_ordini SET stato='annullato' WHERE id=?", p)
    prova("caduto e basta: l'ordine si chiude, niente nasce", ("annullato", None),
          (controlla(o["id"])["stato"], nato(o["id"])))

    # ---- 6) chi non offre, e il prezzo fisso ----------------------------------
    print("\n[6] SENZA LO SCONTO DI LUCA, o a prezzo fisso")
    a = annuncio("Tazza", 100_000)
    o = compra(annuncio_id=a)
    p = vendita()
    prova("Luca non offre niente: la cifra scontata e' un no", 409,
          prendi(p, o["id"], centesimi(pieno - 1_000)).status_code)
    libera(o["id"])
    a = annuncio("Penna", 100_000, 5)
    o = compra(annuncio_id=a)
    p = vendita(tipo="fisso", sats=pieno - 1_000, euro_min_cent=0, euro_cent=5_600)
    come(999)
    prova("un ordine a prezzo fisso non ha un premio: niente sconto", 409,
          c.post(f"/api/p2p/onchain/{p}/prendi", json={
              "metodo": "Revolut", "via_euro": o["id"]}).status_code)
    libera(o["id"])

    # ---- 7) tre pezzi, e il carrello -----------------------------------------
    print("\n[7] TRE PEZZI, E IL CARRELLO CON TETTI DIVERSI")
    a = annuncio("Candela", 30_000, 5, pezzi=5)
    o = compra(annuncio_id=a, quantita=3)
    p = vendita()
    ce = centesimi(o["importo_sats"] - 4_400)
    prendi(p, o["id"], ce)
    sbloccato(p)
    paga(o["id"], arrivano(ce))
    controlla(o["id"])
    m3 = o["importo_sats"] - arrivano(ce)
    prova("tre pezzi: l'ordine nasce scontato e la divisione per pezzo torna",
          (("locked", 90_000 - m3, m3, 5), []), (nato(o["id"]), ronda()))
    sql("UPDATE sbaratto_ordini SET sconto_sats=sconto_sats+1")
    prova("CONTROPROVA: con un sat di sconto in piu' la ronda grida", True, len(ronda()) > 0)
    sql("UPDATE sbaratto_ordini SET sconto_sats=sconto_sats-1")

    x, y = annuncio("Corso", 60_000, 5), annuncio("Olio", 40_000)
    o = compra(righe=[{"annuncio_id": x, "quantita": 1}, {"annuncio_id": y, "quantita": 1}])
    # il 5% solo sui 60.000 del corso: 3.000
    minimo = o["importo_sats"] - 3_000
    ce = centesimi(minimo)
    p = vendita()
    prova("il carrello: sotto il 5% dei soli 60.000 che lo offrono, no", (True, 409),
          (arrivano(ce - 1) < minimo, prendi(p, o["id"], ce - 1).status_code))
    prova("...al limite si'", 200, prendi(p, o["id"], ce).status_code)
    sbloccato(p)
    paga(o["id"], arrivano(ce))
    controlla(o["id"])
    m = o["importo_sats"] - arrivano(ce)
    prova("...l'ordine del carrello nasce scontato, le righe restano intere, il libro "
          "mastro torna", (("locked", 100_000 - m, m, 5), [(60_000,), (40_000,)], []),
          (nato(o["id"]), sql("SELECT r.unitario_sats FROM ordine_righe r JOIN "
                              "onchain_ordini c ON c.ordine_id=r.ordine_id WHERE c.id=? "
                              "ORDER BY r.annuncio_id", o["id"]), ronda()))

    # ---- 8) il cambio che si muove ---------------------------------------------
    print("\n[8] IL CAMBIO SI MUOVE fra il preventivo e l'ordine")
    SRV._salvadanaio_oc_chiave = lambda: True
    SRV.SALVADANAIO_ATTIVO = SRV.SALVADANAIO_ONCHAIN = True
    SRV.SALVADANAIO_DALL_ORDINE = False
    SRV.salvadanaio_troppi_annulli = lambda *a: False
    SRV.salvadanaio_oc_troppi_vivi = lambda *a, **k: False

    async def cambio_vivo():
        return SRV._cambio_cache["valori"]["eur"]
    SRV.cambio_btc_eur = cambio_vivo
    con = SRV.db()
    SRV._tabelle_salvadanaio(con)
    SRV._tabelle_salvadanaio_oc(con)
    conto_sd = con.execute(
        "INSERT INTO salvadanaio_conti(tg_id,premio,metodi,recapiti,acceso,creato) "
        "VALUES(888,?,'[\"Revolut\"]','{\"Revolut\":\"@alan\"}',1,1)", (PREMIO,)).lastrowid
    SRV._salvadanaio_oc_movimento(con, 888, 5_000_000, "versamento", "prova")
    con.commit()
    con.close()

    def cambio(quanto):
        SRV._cambio_cache["valori"]["eur"] = quanto
        SRV._cambio_cache["quando"] = time.time()

    def in_euro(titolo, euro, pct):
        """Un annuncio col prezzo in euro: i suoi sats seguono il cambio."""
        aid = annuncio(titolo, 1, pct)
        sql("UPDATE annunci SET valuta='eur', prezzo_eur=? WHERE id=?", euro, aid)
        return aid

    def cassa(corpo):
        """Quello che il telefono ha in mano al preventivo, al tetto di
        Luca: lo sconto e gli euro."""
        cambio(CAMBIO)
        o = compra(**corpo)
        con = SRV.db()
        try:
            sconto = SRV.sbaratto_oc_massimo(con, o["id"], PREMIO, FEE)[0]
        finally:
            con.close()
        libera(o["id"])
        return sconto, SRV.salvadanaio_euro(o["importo_sats"] - sconto, FEE, PREMIO,
                                            CAMBIO, cent=True)

    def dal_salvadanaio(corpo, mossa, in_piu=0):
        """(risposta, sconto scritto, massimo di Luca) con l'ordine nato al
        cambio mosso di `mossa`; `in_piu` = sats di sconto chiesti oltre."""
        sconto, euro = cassa(corpo)
        cambio(CAMBIO * (1 + mossa))
        o = compra(**corpo)
        r = c.post("/api/salvadanaio/onchain/compra", json={
            "ordine": o["id"], "conto": conto_sd, "metodo": "Revolut", "euro": euro,
            "sats": o["importo_sats"] - sconto - in_piu})
        con = SRV.db()
        try:
            massimo = SRV.sbaratto_oc_massimo(con, o["id"], PREMIO, FEE)[0]
        finally:
            con.close()
        scritto = (sconto_scritto(o["id"]) or [(0, 0)])[0][0]
        deposito = sql("SELECT sats FROM salvadanaio_oc_impegni WHERE oc_ordine=?", o["id"])
        if r.status_code == 200:
            prova(f"   il deposito bloccato e' il prezzo meno lo sconto ({mossa:+.2%})",
                  [(o["importo_sats"] - scritto,)], deposito)
        libera(o["id"])
        # i sats bloccati tornano ad Alan: ogni caso parte dallo stesso saldo
        sql("DELETE FROM salvadanaio_oc_impegni")
        sql("DELETE FROM salvadanaio_oc_movimenti WHERE rif<>'prova'")
        cambio(CAMBIO)
        return r.status_code, scritto, massimo, r.json().get("detail", "")

    uno = {"annuncio_id": in_euro("Chitarra", 100, 3)}
    misto = {"righe": [{"annuncio_id": in_euro("Tavolo", 60, 5), "quantita": 1},
                       {"annuncio_id": annuncio("Sedia", 80_000), "quantita": 1}]}
    MOSSE = (0, 0.0005, 0.003, 0.012, -0.0005, -0.003, -0.012)
    for nome, corpo in (("un oggetto da 100 € al 3%", uno),
                        ("un carrello con un pezzo in euro al 5% e uno in sats senza sconto", misto)):
        esiti = [(m, dal_salvadanaio(corpo, m)) for m in MOSSE]
        prova(f"salvadanaio, {nome}: il cambio sale o scende fino all'1,2% e si compra lo stesso",
              [], [(m, e) for m, e in esiti if e[0] != 200])
        prova("...con lo sconto scritto, mai oltre il massimo di Luca", [],
              [(m, e) for m, e in esiti if not 0 < e[1] <= e[2]])
    prova("chiedere molto piu' del massimo resta un no", (409, "Il prezzo è cambiato: riprova"),
          dal_salvadanaio(uno, 0, 500)[::3])
    vero = SRV.sbaratto_deposito_al_massimo
    SRV.sbaratto_deposito_al_massimo = lambda t, s, m: s
    prova("CONTROPROVA: senza la cura, bitcoin su dello 0,05% e il server dice no",
          [(409, "Il prezzo è cambiato: riprova")] * 2, [dal_salvadanaio(x, 0.0005)[::3] for x in (uno, misto)])
    SRV.sbaratto_deposito_al_massimo = vero

    # dal libro P2P il telefono manda solo gli euro (col suo mezzo punto di
    # margine): prezzo, deposito e massimo si muovono insieme
    def dal_libro(corpo, mossa):
        cambio(CAMBIO)
        o = compra(**corpo)
        con = SRV.db()
        try:
            sconto = SRV.sbaratto_oc_massimo(con, o["id"], PREMIO, FEE)[0]
        finally:
            con.close()
        libera(o["id"])
        cent = centesimi(int((o["importo_sats"] - sconto) * 1.005) + 1)
        p = vendita()
        cambio(CAMBIO * (1 + mossa))
        o = compra(**corpo)
        r = prendi(p, o["id"], cent)
        con = SRV.db()
        try:
            massimo = SRV.sbaratto_oc_massimo(con, o["id"], PREMIO, FEE)[0]
        finally:
            con.close()
        scritto = (sconto_scritto(o["id"]) or [(0, 0)])[0][0]
        libera(o["id"])
        sql("UPDATE p2p_onchain_ordini SET stato='annullato' WHERE id=?", p)
        cambio(CAMBIO)
        return r.status_code, scritto, massimo
    for nome, corpo in (("un oggetto", uno), ("il carrello misto", misto)):
        esiti = [(m, dal_libro(corpo, m)) for m in (0, 0.0005, 0.003, -0.0005, -0.003)]
        prova(f"libro P2P, {nome}: il cambio si muove dello 0,3% e la presa va, dentro il massimo",
              [], [(m, e) for m, e in esiti if e[0] != 200 or not 0 < e[1] <= e[2]])

    print(f"\n{banco.PASSATE} passate, {banco.FALLITE} fallite")
    sys.exit(1 if banco.FALLITE else 0)


if __name__ == "__main__":
    main()
