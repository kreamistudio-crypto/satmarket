# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELL'ORDINE ON-CHAIN (23 ott 2026, cantiere onchain-tappa3) —
il giro col SERVER VERO, per HTTP (TestClient, la app vera), delle tappe
3, 4 e 5: la cassa che al posto della fattura da' un indirizzo 2-di-3, la
sorveglianza che vede arrivare i sats, la prima firma di chi propone e la
seconda di chi co-firma, poi la trasmissione. E i no: chi non e' ammesso,
lo stock prenotato, i PSBT storti, la firma che manca, la seconda firma
della stessa persona.

IL «TELEFONO» QUI E' EMBIT, come nel collaudo della tappa 2: i semi sono
i vettori ufficiali del BIP-39, le firme si fanno con embit. Che il
telefono vero (il bundle) firmi PSBT che embit legge lo dice
prove_ordine_onchain. MEMPOOL E' DI CARTONE: le monete di un indirizzo,
la tariffa e la trasmissione sono tre funzioni sostituite. Nessuna rete,
nessun sats.

DAL 27 OTT 2026 (cantiere onchain-ordini, la strada A di Andrea: «gli
step devono essere uguali, cambia solo il metodo di pagamento») quando i
sats arrivano nasce l'ORDINE DI SEMPRE in `ordini`, cassaforte 'onchain':
qui si prova che e' in «Ordini», che lo chiude per la porta di sempre la
seconda firma, che il rimborso passa da «Annulla la vendita», e che dal
Lightning non esce niente.

USO:  python collaudo_onchain_ordine.py
"""
import hashlib
import json
import os
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova


def main():
    print("=" * 58)
    print("  L'ORDINE ON-CHAIN (tappe 3-5) — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    from embit import bip32, bip39, script
    from embit.finalizer import finalize_psbt
    from embit.networks import NETWORKS
    from embit.psbt import PSBT
    from embit.transaction import (Transaction, TransactionInput,
                                   TransactionOutput)
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    N = NETWORKS["signet"]
    vett = json.load(open(os.path.join(banco.QUI, "vendor",
                                       "vettori-bip.json"), encoding="utf-8"))
    semi = {999: vett["bip39_english"][0]["parole"],
            888: vett["bip39_english"][1]["parole"],
            # il wallet di chi vende, FUORI da Barattolo (27 ott 2026: il
            # conto `/1/n` di serie non riceve piu')
            "wallet": vett["bip39_english"][2]["parole"]}

    def radice(tg):
        return bip32.HDKey.from_seed(bip39.mnemonic_to_seed(semi[tg]),
                                     version=N["xprv"])

    def conto(tg):
        return radice(tg).derive("m/48h/1h/0h/2h").to_public().to_string(
            version=N["xpub"])

    def incasso_mio(tg, n):
        k = radice(tg).derive(f"m/48h/1h/0h/2h/1/{n}")
        return script.p2wpkh(k.key.get_public_key()).address(N)

    vpub = bip32.HDKey.from_seed(bip39.mnemonic_to_seed(semi["wallet"]),
                                 version=b"\x04\x5f\x18\xbc").derive(
        "m/84h/1h/0h").to_public().to_base58()

    def dal_wallet(i):
        k = radice("wallet").derive(f"m/84h/1h/0h/0/{i}")
        return script.p2wpkh(k.key.get_public_key()).address(N)

    def firma_dest(tg, tipo, valore):
        """La firma della destinazione come la fa il telefono (r||s)."""
        msg = SRV.onchain_messaggio_destinazione(tipo, valore)
        der = radice(tg).derive("m/48h/1h/0h/2h/2/0").key.sign(
            hashlib.sha256(msg).digest()).serialize()
        lr = der[3]
        r, s_ = der[4:4 + lr], der[6 + lr:]
        return (r[-32:].rjust(32, b"\0") + s_[-32:].rjust(32, b"\0")).hex()

    # --- mempool di cartone ------------------------------------------
    MONETE, INVIATE = {}, []

    async def utxo_finte(indirizzo):
        return list(MONETE.get(indirizzo, []))

    async def tariffa_finta():
        return 2.0

    async def invia_finta(tx_hex):
        INVIATE.append(tx_hex)
        return Transaction.from_string(tx_hex).txid().hex()

    SRV.onchain_mempool_utxo = utxo_finte
    SRV.onchain_mempool_tariffa = tariffa_finta
    # (3 nov 2026) la chiave di conto si legge sulla rete fino al primo
    # indirizzo mai usato: qui nessuno e' usato, e nessuna rete vera
    async def scheda_vuota(indirizzo):
        return {"chain_stats": {"tx_count": 0}, "mempool_stats": {"tx_count": 0}}
    SRV.onchain_mempool_indirizzo = scheda_vuota
    SRV.onchain_mempool_invia = invia_finta

    con = SRV.db()
    for tg, nome in ((999, "Andrea"), (888, "Alan"), (777, "Terzo"),
                     (111, "Compra")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                    "registrato,ln_address) VALUES(?,?,?,1,'')",
                    (tg, nome, f"neg{tg}{tg}"))
    annunci = []
    for n in range(6):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
            " VALUES(888,?,'una cosa',50000,'Altro','Pavia (PV)','attivo',1,"
            "'ritiro',1,'sats','nuovo')", (f"Cosa on-chain {n}",))
        annunci.append(cur.lastrowid)
    con.commit()
    con.close()
    SRV.ADMIN_IDS = [999, 888, 777]
    SRV.ONCHAIN_ATTIVO = True

    def come(tg):
        banco.come(tg, admin=tg in SRV.ADMIN_IDS)

    def compra(tg, aid, **piu):
        come(tg)
        return c.post("/api/orders", json={"annuncio_id": aid,
                                           "consegna": "ritiro", **piu})

    def ordine(tg, oid):
        come(tg)
        return next(o for o in c.get("/api/onchain/ordini").json()["ordini"]
                    if o["id"] == oid)

    def controlla(tg, oid):
        come(tg)
        return c.post(f"/api/onchain/ordini/{oid}/controlla")

    def paga(o, confermata=True, quanto=None):
        MONETE[o["indirizzo"]["indirizzo"]] = [{
            "txid": f"{o['id']:02x}" * 32, "vout": 0,
            "value": o["importo_sats"] if quanto is None else quanto,
            "status": {"confirmed": confermata}}]

    def psbt_di(o, uscite, firma=None, numero=None):
        """Il PSBT d'uscita di un ordine, come lo fa il telefono: le
        monete dell'ordine, il witness script dalle tre chiavi, e la
        firma di `firma` col SUO numero."""
        ch = o["indirizzo"]["chiavi"]
        from embit.ec import PublicKey
        pubs = sorted((PublicKey.parse(bytes.fromhex(ch[k]))
                       for k in ("compratore", "venditore", "barattolo")),
                      key=lambda p: p.sec())
        ws = script.multisig(2, pubs)
        tx = Transaction(
            vin=[TransactionInput(bytes.fromhex(u["txid"]), u["vout"])
                 for u in o["utxo"]],
            vout=[TransactionOutput(v, script.address_to_scriptpubkey(d))
                  for d, v in uscite])
        p = PSBT(tx)
        for i, u in zip(p.inputs, o["utxo"]):
            i.witness_utxo = TransactionOutput(u["value"], script.p2wsh(ws))
            i.witness_script = ws
        if firma:
            n = o["indirizzo"]["mio_numero"] if numero is None else numero
            p.sign_with(radice(firma).derive(f"m/48h/1h/0h/2h/0/{n}").key)
        return p

    def cofirma(tg, o):
        p = PSBT.from_string(o["proposta"]["psbt"])
        p.sign_with(radice(tg).derive(
            f"m/48h/1h/0h/2h/0/{o['indirizzo']['mio_numero']}").key)
        return finalize_psbt(p).serialize().hex()

    def proponi(tg, oid, verso, p):
        come(tg)
        return c.post(f"/api/onchain/ordini/{oid}/proposta",
                      json={"verso": verso, "psbt": p.to_string()})

    def firma(tg, oid, tx_hex):
        come(tg)
        return c.post(f"/api/onchain/ordini/{oid}/firma", json={"tx": tx_hex})

    # ---- 1) la cassa ---------------------------------------------------
    print("\n[la cassa: la scelta on-chain e i suoi no]")
    r = compra(111, annunci[0], metodo="onchain")
    prova("chi non e' ammesso: 400, e nessun ordine nasce", (400, True),
          (r.status_code, "non è disponibile" in r.json()["detail"]))
    come(999)
    prova("la cassa chiede se il venditore e' pronto: non ancora",
          (False, "il venditore non ha ancora acceso l'on-chain"),
          tuple(c.get("/api/onchain/pronto/888").json()[k]
                for k in ("pronto", "motivo")))
    r = compra(999, annunci[0], metodo="onchain")
    prova("...e se si prova lo stesso: 400 col perche'", (400, True),
          (r.status_code, "non ha ancora acceso" in r.json()["detail"]))
    for tg in (999, 888):
        come(tg)
        c.post("/api/onchain/xpub", json={"xpub": conto(tg)})
    come(999)
    # chi vende non ha ancora scelto dove ricevere: si paga lo stesso
    # (27 ott 2026, terzo giro), e il giro intero sta in
    # collaudo_onchain_incasso; qui si sceglie subito
    prova("accesi tutti e due, anche senza la scelta di dove ricevere: "
          "pronto", True, c.get("/api/onchain/pronto/888").json()["pronto"])
    come(888)
    prova("chi vende sceglie il suo wallet, firmato dal suo seme", 200,
          c.post("/api/onchain/incasso", json={
              "tipo": "xpub", "valore": vpub,
              "firma": firma_dest(888, "xpub", vpub)}).status_code)
    # (10 nov 2026, rimborso-wallet) anche chi compra sceglie il SUO
    # wallet: il rimborso e il resto tornano li', mai al seme
    RIMBORSO_999 = dal_wallet(50)
    come(999)
    prova("chi compra sceglie il suo wallet per i rimborsi, firmato dal "
          "suo seme", 200,
          c.post("/api/onchain/incasso", json={
              "tipo": "indirizzo", "valore": RIMBORSO_999,
              "firma": firma_dest(999, "indirizzo", RIMBORSO_999)}).status_code)
    prova("ora si': pronto", True,
          c.get("/api/onchain/pronto/888").json()["pronto"])
    prova("...e la cassa che dice la cifra sotto il tetto resta pronta",
          True, c.get("/api/onchain/pronto/888?sats=50000").json()["pronto"])
    r = compra(999, annunci[0], metodo="onchain", offerta_id=0)
    o = r.json().get("onchain") or {}
    prova("l'ordine on-chain nasce: 200, in attesa, niente fattura", (200, "attesa", False),
          (r.status_code, o.get("stato"), "invoice" in r.json()))
    prova("...il prezzo e' quello del Lightning, piu' il margine di rete "
          "(3 x 2 sat/vB x 180 vB = 1080)", (50000, 1080, 51080),
          (o["prezzo_sats"], o["margine_sats"], o["importo_sats"]))
    prova("...l'indirizzo e' un 2-di-3 di signet, e chi compra e' il "
          "compratore", (True, "compratore"),
          (o["indirizzo"]["indirizzo"].startswith("tb1q"),
           o["indirizzo"]["ruolo"]))
    prova("...chi vende incassa sul SUO wallet, chi compra riprende sul "
          "SUO wallet (mai sul seme)", (dal_wallet(0), RIMBORSO_999),
          (o["incasso"], o["rimborso"]))
    prova("...e nessuna xpub esce", [False, False],
          [conto(888) in r.text, conto(999) in r.text])
    r = compra(777, annunci[0])
    prova("lo stock e' prenotato: un altro al Lightning trova 409", 409,
          r.status_code)
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (annunci[1],))
    con.commit()
    con.close()
    r = compra(999, annunci[1])
    prova("...e il Lightning di sempre non e' cambiato: una fattura", (200, True),
          (r.status_code, r.json().get("invoice", "").startswith("lnbc")))

    # ---- 2) la sorveglianza ------------------------------------------------
    print("\n[la sorveglianza: mempool vede, una conferma decide]")
    oid = o["id"]
    prova("niente sull'indirizzo: resta in attesa", "attesa",
          controlla(999, oid).json()["stato"])
    banco.DETTO.clear()
    paga(o, confermata=False)
    d = controlla(999, oid).json()
    prova("visti ma non confermati: ancora attesa, e lo si vede",
          ("attesa", 51080, 0), (d["stato"], d["visti_sats"], d["ricevuti_sats"]))
    # (9 nov 2026, Andrea nella prova da 5 €) chi vende lo sa SUBITO, una
    # volta sola, e non come un «venduto»
    controlla(888, oid)
    arrivo = [t for chi, t in banco.DETTO if chi == 888]
    prova("...e chi vende lo sa subito, una volta sola (due controlli): "
          "«Pagamento in arrivo», non spedire ancora; a chi compra niente",
          (1, True, True, False, []),
          (len(arrivo), "Pagamento in arrivo" in "".join(arrivo),
           "Non spedire" in "".join(arrivo), "Hai venduto" in "".join(arrivo),
           [chi for chi, _ in banco.DETTO if chi != 888]))
    come(999)
    prova("...e ora annullare non si puo' piu': 409", 409,
          c.post(f"/api/onchain/ordini/{oid}/annulla").status_code)
    paga(o, quanto=50000)
    prova("confermati ma meno del dovuto: ancora attesa", "attesa",
          controlla(888, oid).json()["stato"])
    banco.DETTO.clear()
    paga(o)
    d = controlla(888, oid).json()
    prova("confermati tutti: pagato, con la sua moneta", ("pagato", 1),
          (d["stato"], len(d["utxo"])))
    con = SRV.db()
    a = con.execute("SELECT quantita, stato FROM annunci WHERE id=?",
                    (annunci[0],)).fetchone()
    nato = con.execute("SELECT o.* FROM ordini o JOIN onchain_ordini c "
                       "ON c.ordine_id=o.id WHERE c.id=?", (oid,)).fetchone()
    con.close()
    prova("...lo stock e' sceso e l'annuncio e' venduto", (0, "venduto"),
          (a["quantita"], a["stato"]))
    # LA STRADA A: l'ordine di sempre, passato a 'locked' da _incassa_ordine
    prova("...ed e' nato l'ordine di sempre: locked, cassaforte onchain, "
          "senza fattura", ("locked", "onchain", "", 999, 888, 50000, "ritiro"),
          (nato["stato"], nato["cassaforte"], nato["payment_hash"],
           nato["compratore_id"], nato["venditore_id"], nato["prezzo_sats"],
           nato["consegna_scelta"]))
    ord_id = nato["id"]
    prova("...e lo sanno tutti e due, con gli avvisi del Lightning "
          "(«Hai venduto»)", ([888, 999], True),
          (sorted({chi for chi, _ in banco.DETTO}),
           any("Hai venduto" in t for chi, t in banco.DETTO if chi == 888)))
    come(999)
    mio = next((x for x in c.get("/api/orders").json() if x["id"] == ord_id), {})
    prova("in «Ordini» di chi compra, col riassunto della sua cassaforte",
          ("locked", oid, "pagato", None),
          (mio.get("stato"), (mio.get("onchain") or {}).get("id"),
           (mio.get("onchain") or {}).get("stato"),
           (mio.get("onchain") or {}).get("proposta")))
    come(888)
    prova("...e in quelli di chi vende", True,
          any(x["id"] == ord_id for x in c.get("/api/orders").json()))
    prova("il foglio On-chain dice l'ordine di sempre", ord_id,
          ordine(999, oid)["ordine_id"])
    prova("un secondo «controlla» non fa nascere un secondo ordine", 1,
          (controlla(999, oid), SRV.db().execute(
              "SELECT COUNT(*) FROM ordini WHERE cassaforte='onchain' "
              "AND annuncio_id=?", (annunci[0],)).fetchone()[0])[1])
    come(999)
    r = c.post(f"/api/orders/{ord_id}/conferma")
    prova("«conferma» per la porta del Lightning: niente esce, e lo dice",
          (200, True, "locked"),
          (r.status_code, r.json().get("onchain"),
           SRV.db().execute("SELECT stato FROM ordini WHERE id=?",
                            (ord_id,)).fetchone()[0]))
    come(777)
    prova("chi non c'entra: 404", 404,
          c.post(f"/api/onchain/ordini/{oid}/controlla").status_code)

    # (30 dic 2026, #154) il voto si apre quando chi compra libera i sats,
    # non quando chi vende apre l'app
    def vota(chi, stelle=5):
        come(chi)
        r = c.post(f"/api/orders/{ord_id}/feedback", json={"voto": stelle})
        return r.status_code, r.json().get("detail", "")

    def aperto(chi):
        come(chi)
        return next(x for x in c.get("/api/orders").json()
                    if x["id"] == ord_id).get("fb_liberato")

    CHIUSO = (400, "Il feedback si lascia a affare concluso")
    prova("prima di liberare i sats il voto resta chiuso", (False, CHIUSO),
          (aperto(999), vota(999)))

    # ---- 3) la prima firma ------------------------------------------------
    print("\n[la prima firma: Libera i sats]")
    o = ordine(999, oid)
    giusto = [(o["incasso"], 50000), (o["rimborso"], 51080 - 50000 - 300)]
    prova("il venditore non libera a se stesso: 403", 403,
          proponi(888, oid, "venditore", psbt_di(o, giusto, 888)).status_code)
    r = proponi(999, oid, "venditore", psbt_di(o, giusto))
    prova("senza la firma di chi propone: 400", (400, True),
          (r.status_code, "manca la tua firma" in r.json()["detail"]))
    r = proponi(999, oid, "venditore",
                psbt_di(o, [(o["incasso"], 49000), giusto[1]], 999))
    prova("al venditore meno del prezzo: 400", (400, True),
          (r.status_code, "esattamente il prezzo" in r.json()["detail"]))
    r = proponi(999, oid, "venditore",
                psbt_di(o, [giusto[0], (incasso_mio(888, 5), 780)], 999))
    prova("un'uscita verso un indirizzo estraneo: 400", (400, True),
          (r.status_code, "non conosce" in r.json()["detail"]))
    r = proponi(999, oid, "venditore",
                psbt_di(o, [giusto[0], (o["rimborso"], 10)], 999))
    prova("un resto sotto la polvere: 400", (400, True),
          (r.status_code, "polvere" in r.json()["detail"]))
    banco.DETTO.clear()
    r = proponi(999, oid, "venditore", psbt_di(o, giusto, 999))
    prova("la proposta giusta: 200, e il venditore e' avvisato", (200, [888]),
          (r.status_code, [chi for chi, _ in banco.DETTO]))
    come(999)
    mio = next(x for x in c.get("/api/orders").json() if x["id"] == ord_id)
    prova("...e in «Ordini» chi compra vede la sua firma", {"verso": "venditore",
                                                          "mia": True,
                                                          "barattolo": ""},
          mio["onchain"]["proposta"])

    # ---- 3b) il voto, coi sats liberati e l'ordine ancora aperto (#154) ---
    print("\n[il voto di chi ha appena liberato i sats]")
    prova("chi compra puo' votare, chi vende non ancora", (True, False),
          (aperto(999), aperto(888)))
    prova("...e il server a chi vende dice di no", CHIUSO, vota(888))
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='dispute', disputata=1 WHERE id=?",
                (ord_id,))
    con.commit()
    prova("a disputa aperta il voto nuovo e' chiuso", (False, CHIUSO),
          (aperto(999), vota(999)))
    con.execute("UPDATE ordini SET stato='locked', disputata=0 WHERE id=?",
                (ord_id,))
    con.commit()
    con.close()
    prova("chi compra vota, prima della firma di chi vende", (200, ""),
          vota(999))
    prova("...una volta sola",
          (400, "Hai già lasciato il feedback per questo ordine"), vota(999))

    # ---- 4) la seconda firma ------------------------------------------------
    print("\n[la seconda firma e la trasmissione]")
    o9, o8 = ordine(999, oid), ordine(888, oid)
    prova("la proposta la vedono tutti e due, ciascuno dal suo lato",
          (True, False, "venditore"),
          (o9["proposta"]["mia"], o8["proposta"]["mia"], o8["ruolo"]))
    prova("...e il venditore ritrova il suo incasso nel suo wallet",
          dal_wallet(o8["destinazione"]["indice"]), o8["incasso"])
    pronta = cofirma(888, o8)
    prova("la transazione completa, mandata da chi ha proposto: 409 (le "
          "due firme sono di due persone)", 409,
          firma(999, oid, pronta).status_code)
    # una disputa aperta fra le due firme ferma la seconda
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='dispute' WHERE id=?", (ord_id,))
    con.commit()
    con.close()
    prova("a disputa aperta la seconda firma non passa: 409", 409,
          firma(888, oid, pronta).status_code)
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='locked' WHERE id=?", (ord_id,))
    con.commit()
    con.close()
    altra = psbt_di(o8, [(o["incasso"], 50000), (o["rimborso"], 700)], 888)
    altra.sign_with(radice(999).derive(
        f"m/48h/1h/0h/2h/0/{o9['indirizzo']['mio_numero']}").key)
    prova("una transazione diversa da quella proposta: 400", 400,
          firma(888, oid, finalize_psbt(altra).serialize().hex()).status_code)
    prova("...e niente e' partito", [], INVIATE)
    r = firma(888, oid, pronta)
    prova("la co-firma del venditore: 200, rilasciato, trasmessa", (200, "rilasciato", 1),
          (r.status_code, r.json().get("stato"), len(INVIATE)))
    t = Transaction.from_string(INVIATE[0])
    prova("...la transazione paga il prezzo al venditore e il resto torna",
          [(o["incasso"], 50000), (o["rimborso"], 780)],
          [(u.script_pubkey.address(N), u.value) for u in t.vout])
    prova("...e l'ordine porta il txid", r.json()["txid"],
          ordine(999, oid)["txid_uscita"])
    con = SRV.db()
    chiuso = con.execute("SELECT stato, payout_stato FROM ordini WHERE id=?",
                         (ord_id,)).fetchone()
    conti = [con.execute(f"SELECT {k} FROM utenti WHERE tg_id=?",
                         (tg,)).fetchone()[0]
             for k, tg in (("vendite_ok", 888), ("acquisti_ok", 999))]
    con.close()
    prova("l'ordine di sempre si chiude per la sua porta: released, coi "
          "conti delle due parti", ("released", "uscito", [1, 1]),
          (chiuso["stato"], chiuso["payout_stato"], conti))

    come(999)
    mio = next(x for x in c.get("/api/orders").json() if x["id"] == ord_id)
    prova("il voto dato prima resta, e adesso vota anche chi vende",
          (5, False, (200, "")),
          (mio["mio_voto"], bool(mio.get("fb_liberato")), vota(888)))

    # ---- 5) il rimborso -------------------------------------------------
    print("\n[il rimborso: lo stesso gesto a parti invertite]")
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo', quantita=1 WHERE id=?",
                (annunci[2],))
    con.commit()
    con.close()
    # (10 nov 2026, rimborso-wallet) chi compra SENZA un wallet suo: il
    # rimborso nasce vuoto e aspetta la sua scelta, mai il seme
    con = SRV.db()
    con.execute("DELETE FROM onchain_incasso WHERE tg_id=999")
    con.commit()
    con.close()
    o = compra(999, annunci[2], metodo="onchain").json()["onchain"]
    prova("senza un wallet suo, il rimborso di chi compra nasce vuoto", "",
          o["rimborso"])
    paga(o)
    controlla(999, o["id"])
    o8 = ordine(888, o["id"])
    ord2 = o8["ordine_id"]
    indietro = [(RIMBORSO_999, o8["importo_sats"] - 400)]
    # (10 nov 2026, Andrea: «il rilascio aspetta il suo wallet») senza il
    # wallet di chi compra, dove torna il resto, i sats non escono
    o9v = ordine(999, o["id"])
    r = proponi(999, o["id"], "venditore",
                psbt_di(o9v, [(o9v["incasso"], o9v["prezzo_sats"])], 999))
    prova("senza il wallet di chi compra anche il rilascio aspetta", (False, True),
          (r.status_code == 200, "il rilascio aspetta il suo wallet"
           in r.json()["detail"]))
    prova("il rimborso non si propone a ordine vivo: parte da «Annulla la "
          "vendita»", (409, True),
          (lambda r: (r.status_code, "Annulla" in r.json()["detail"]))(
              proponi(888, o["id"], "compratore", psbt_di(o8, indietro, 888))))
    banco.DETTO.clear()
    come(888)
    r = c.post(f"/api/orders/{ord2}/annulla-vendita", json={"motivo": "spedizione"})
    prova("«Annulla la vendita»: refund, il Lightning non paga, e chi "
          "compra sa che firma il suo telefono", (200, "refund", True, True),
          (r.status_code, r.json().get("stato"),
           (r.json().get("rimborso") or {}).get("onchain"),
           any("seconda firma" in t for chi, t in banco.DETTO if chi == 999)))
    r = proponi(888, o["id"], "compratore", psbt_di(o8, indietro, 888))
    prova("a rimborso vuoto il venditore non lo propone: aspetta il wallet "
          "di chi ha comprato", (False, True),
          (r.status_code == 200, "aspetta il suo wallet" in r.json()["detail"]))
    come(999)
    prova("chi compra sceglie il suo wallet", 200,
          c.post("/api/onchain/incasso", json={
              "tipo": "indirizzo", "valore": RIMBORSO_999,
              "firma": firma_dest(999, "indirizzo", RIMBORSO_999)}).status_code)
    o8 = ordine(888, o["id"])
    prova("...e l'ordine che aspettava prende quel wallet come rimborso, "
          "con la firma del suo seme", (RIMBORSO_999, "indirizzo"),
          (o8["rimborso"], (o8.get("destinazione_rimborso") or {}).get("tipo")))
    prova("chi compra non si propone il rimborso da solo: 403", 403,
          proponi(999, o["id"], "compratore",
                  psbt_di(ordine(999, o["id"]), indietro, 999)).status_code)
    r = proponi(888, o["id"], "compratore",
                psbt_di(o8, [(o8["rimborso"], 40000)], 888))
    prova("un rimborso che lascia alla rete piu' del margine: 400",
          (400, True), (r.status_code, "margine" in r.json()["detail"]))
    r = proponi(888, o["id"], "compratore", psbt_di(o8, indietro, 888))
    prova("il venditore propone il rimborso: 200", 200, r.status_code)
    o9 = ordine(999, o["id"])
    r = firma(999, o["id"], cofirma(999, o9))
    prova("chi compra co-firma: rimborsato, tutto a lui meno la rete",
          (200, "rimborsato", [(o9["rimborso"], o9["importo_sats"] - 400)]),
          (r.status_code, r.json().get("stato"),
           [(u.script_pubkey.address(N), u.value)
            for u in Transaction.from_string(INVIATE[-1]).vout]))
    prova("...i due ordini hanno chiavi nuove (numeri 1, non 0)", (1, 1),
          (o9["indirizzo"]["mio_numero"], o8["indirizzo"]["mio_numero"]))
    con = SRV.db()
    prova("...e l'ordine di sempre e' refunded", "refunded",
          con.execute("SELECT stato FROM ordini WHERE id=?",
                      (ord2,)).fetchone()[0])
    con.close()

    # ---- 5b) la disputa: decide un moderatore, firma Barattolo --------------
    # (27 ott 2026, cantiere onchain-disputa). Finche' la chiave sul VPS
    # non nasce, firma quella di cartone (vettori BIP-32, privata nota):
    # e' la stessa strada, con una chiave che tutti conoscono.
    print("\n[la disputa: il moderatore decide, Barattolo firma, chi vince co-firma]")
    from embit.ec import PublicKey

    def nuovo_pagato(aid):
        con = SRV.db()
        con.execute("UPDATE annunci SET stato='attivo', quantita=1 WHERE id=?",
                    (aid,))
        con.commit()
        con.close()
        o = compra(999, aid, metodo="onchain").json()["onchain"]
        paga(o)
        controlla(999, o["id"])
        return o["id"], ordine(999, o["id"])["ordine_id"]

    def risolvi(tg, ord_id, esito):
        come(tg)
        return c.post(f"/api/admin/orders/{ord_id}/risolvi", json={"esito": esito})

    def firmata_da_barattolo(o):
        p = PSBT.from_string(o["proposta"]["psbt"])
        k = o["indirizzo"]["chiavi"]["barattolo"]
        return all(k in {x.sec().hex() for x in i.partial_sigs} for i in p.inputs)

    def stato_di(ord_id):
        return SRV.db().execute("SELECT stato FROM ordini WHERE id=?",
                                (ord_id,)).fetchone()[0]

    oc3, ord3 = nuovo_pagato(annunci[4])
    come(999)
    prova("chi compra apre la disputa, come sul Lightning", 200,
          c.post(f"/api/orders/{ord3}/disputa").status_code)
    r = risolvi(999, ord3, "rimborso")
    prova("un moderatore che e' parte dell'ordine non lo decide: 403", 403,
          r.status_code)
    r = risolvi(777, ord3, "meno_spese")
    prova("«meno le spese» on-chain non c'e' ancora: 409 col perche'", (409, True),
          (r.status_code, "meno le spese" in r.json().get("detail", "")))
    banco.DETTO.clear()
    banco.AVVISI.clear()
    r = risolvi(777, ord3, "rimborso")
    prova("il moderatore da' ragione a chi compra: Barattolo firma, l'ordine "
          "resta in disputa", (200, True, "compratore", "dispute"),
          (r.status_code, r.json().get("onchain"), r.json().get("attesa_firma"),
           stato_di(ord3)))
    prova("...lo sanno le due parti e gli admin", ([888, 999], 1),
          (sorted({chi for chi, _ in banco.DETTO}),
           sum("Barattolo ha firmato" in t for t in banco.AVVISI)))
    o9 = ordine(999, oc3)
    prova("...la proposta e' di Barattolo, verso chi compra, con la sua firma",
          ("compratore", "disputa", False, True),
          (o9["proposta"]["verso"], o9["proposta"]["barattolo"],
           o9["proposta"]["mia"], firmata_da_barattolo(o9)))
    prova("...e tutto va al rimborso di chi compra, la rete dentro il margine",
          (True, True),
          (lambda t: (all(u.script_pubkey.address(N) == o9["rimborso"] for u in t.vout),
                      0 < o9["importo_sats"] - sum(u.value for u in t.vout)
                      <= o9["margine_sats"]))(PSBT.from_string(o9["proposta"]["psbt"]).tx))
    come(999)
    mio = next(x for x in c.get("/api/orders").json() if x["id"] == ord3)
    prova("...in «Ordini» si vede che manca la firma di chi vince",
          {"verso": "compratore", "mia": False, "barattolo": "disputa"},
          mio["onchain"]["proposta"])
    r = risolvi(777, ord3, "venditore")
    prova("una firma data non si ritira: dare poi ragione all'altro e' 409",
          (409, True), (r.status_code, "non si ritira" in r.json().get("detail", "")))
    prova("...la stessa decisione due volte non firma di nuovo", (200, True),
          (lambda r: (r.status_code, r.json().get("gia_firmata")))(
              risolvi(777, ord3, "rimborso")))
    o8 = ordine(888, oc3)
    prova("chi vende non sostituisce la proposta di Barattolo: 409", 409,
          proponi(888, oc3, "compratore",
                  psbt_di(o8, [(o8["rimborso"], o8["importo_sats"] - 400)],
                          888)).status_code)
    r = firma(999, oc3, cofirma(999, o9))
    prova("chi compra co-firma: rimborsato, e l'ordine di sempre e' refunded",
          (200, "rimborsato", "refunded"),
          (r.status_code, r.json().get("stato"), stato_di(ord3)))

    # a favore di chi vende, con la quota fissa di Barattolo nel conto
    SRV.ONCHAIN_QUOTA_FISSA_SATS = 1000
    oc4, ord4 = nuovo_pagato(annunci[5])
    SRV.ONCHAIN_QUOTA_FISSA_SATS = 0
    come(999)
    c.post(f"/api/orders/{ord4}/disputa")
    r = risolvi(777, ord4, "venditore")
    o8 = ordine(888, oc4)
    uscite = [(u.script_pubkey.address(N), u.value)
              for u in PSBT.from_string(o8["proposta"]["psbt"]).tx.vout]
    prova("ragione a chi vende: il prezzo a lui, la quota a Barattolo, il "
          "resto a chi compra", (200, [(o8["incasso"], 50000),
                                       (o8["quota_indirizzo"], 1000)], True),
          (r.status_code, uscite[:2],
           len(uscite) == 2 or uscite[2][0] == o8["rimborso"]))
    r = firma(888, oc4, cofirma(888, o8))
    prova("chi vende co-firma: rilasciato, e l'ordine e' released",
          (200, "rilasciato", "released"),
          (r.status_code, r.json().get("stato"), stato_di(ord4)))

    # ---- 5c) la chiave sul VPS, e il reso ------------------------------------
    print("\n[la chiave di Barattolo sul VPS, e il reso]")
    come(888)
    prova("la chiave la vede e la crea solo un moderatore... (888 lo e')", 200,
          c.get("/api/admin/onchain/chiave").status_code)
    come(111)
    prova("...chi non lo e': 403", (403, 403),
          (c.get("/api/admin/onchain/chiave").status_code,
           c.post("/api/admin/onchain/chiave").status_code))
    come(777)
    prova("prima del gesto la terza chiave e' di cartone", "cartone",
          c.get("/api/admin/onchain/chiave").json()["dove"])
    r = c.post("/api/admin/onchain/chiave")
    k = r.json()
    f = SRV._onchain_file_chiave()
    prova("«Crea la chiave»: sul VPS, tpub, impronta, non ancora nel backup",
          (200, "vps", True, 8, False),
          (r.status_code, k.get("dove"), k.get("xpub", "").startswith("tpub"),
           len(k.get("impronta", "")), k.get("nel_backup")))
    parole = json.load(open(f, encoding="utf-8"))["parole"]
    prova("...le dodici parole stanno nel file 0600, e nella risposta no",
          (12, "0o600", False),
          (len(parole.split()), oct(os.stat(f).st_mode & 0o777),
           parole.split()[0] in r.text and parole in r.text))
    prova("...si crea una volta sola: 409", 409,
          c.post("/api/admin/onchain/chiave").status_code)
    prova("...e la terza chiave nuova e' lei", k["xpub"],
          SRV.onchain_xpub_barattolo()[0])
    SRV.ONCHAIN_XPUB = conto(999)
    try:
        SRV.onchain_xpub_barattolo()
        due = False
    except ValueError:
        due = True
    SRV.ONCHAIN_XPUB = ""
    prova("...una ONCHAIN_XPUB diversa nel config: due terze chiavi, si ferma",
          True, due)
    fuori = os.path.join(os.path.dirname(os.path.abspath(SRV.DB)), "backup", "fuori")
    os.makedirs(fuori, exist_ok=True)
    with open(os.path.join(fuori, ".ultimo-successo"), "w") as h:
        h.write(str(int(time.time()) + 1))
    come(777)
    # (7 dic 2026, revisione della promozione) il solo «successo» non basta:
    # conta l'ora in cui il backup ha COPIATO le chiavi, dopo la nascita
    prova("...il solo segno del successo non basta (la copia delle chiavi "
          "poteva essere fallita)", False,
          c.get("/api/admin/onchain/chiave").json()["nel_backup"])
    with open(os.path.join(fuori, ".chiavi-nel-backup"), "w") as h:
        h.write(str(int(time.time()) + 1))
    prova("...dopo un backup fuori sede riuscito, il pannello dice che c'e'",
          True, c.get("/api/admin/onchain/chiave").json()["nel_backup"])

    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo', quantita=1 WHERE id=?",
                (annunci[4],))
    con.commit()
    con.close()
    oc5, ord5 = nuovo_pagato(annunci[4])
    o9 = ordine(999, oc5)
    prova("l'ordine nuovo ha la chiave del VPS come terza", k["xpub"],
          SRV.db().execute("SELECT i.xpub_barattolo FROM onchain_indirizzi i "
                           "JOIN onchain_ordini o ON o.indirizzo_id=i.id "
                           "WHERE o.id=?", (oc5,)).fetchone()[0])
    come(999)
    c.post(f"/api/orders/{ord5}/disputa")
    r = risolvi(777, ord5, "reso")
    prova("il reso on-chain fa la strada di sempre: return_pending", (200, "return_pending"),
          (r.status_code, stato_di(ord5)))
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='return_shipped' WHERE id=?", (ord5,))
    con.commit()
    con.close()
    banco.DETTO.clear()
    come(888)
    r = c.post(f"/api/orders/{ord5}/reso-ricevuto")
    o9 = ordine(999, oc5)
    prova("chi vende riceve il reso: Barattolo (dal VPS) firma il rimborso",
          (200, True, "compratore", "reso", True, [999]),
          (r.status_code, r.json().get("onchain"), o9["proposta"]["verso"],
           o9["proposta"]["barattolo"], firmata_da_barattolo(o9),
           [chi for chi, _ in banco.DETTO]))
    r = firma(999, oc5, cofirma(999, o9))
    prova("...chi compra co-firma: refunded", (200, "refunded"),
          (r.status_code, stato_di(ord5)))
    os.remove(f)

    # ---- 6) annullare, scadere ---------------------------------------------
    print("\n[annullare prima di pagare, e la scadenza]")
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo', quantita=1 WHERE id=?",
                (annunci[3],))
    con.commit()
    con.close()
    o = compra(999, annunci[3], metodo="onchain").json()["onchain"]
    come(888)
    prova("annulla solo chi compra: 403", 403,
          c.post(f"/api/onchain/ordini/{o['id']}/annulla").status_code)
    come(999)
    prova("chi compra annulla: 200, e lo stock torna libero", (200, 200),
          (c.post(f"/api/onchain/ordini/{o['id']}/annulla").status_code,
           compra(777, annunci[3]).status_code))
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE annuncio_id=?",
                (annunci[3],))
    con.commit()
    con.close()
    o = compra(999, annunci[3], metodo="onchain").json()["onchain"]
    con = SRV.db()
    con.execute("UPDATE onchain_ordini SET scade=? WHERE id=?",
                (int(time.time()) - 1, o["id"]))
    con.commit()
    con.close()
    prova("scaduto senza un sats: scaduto", "scaduto",
          controlla(999, o["id"]).json()["stato"])

    # il tetto della beta (27 ott 2026, cantiere onchain-tetto): 250 € sul
    # prezzo; qui il cambio finto e' 100.000 €/BTC, quindi 250.000 sats.
    # Dal 22 nov 2026 il codice non ha piu' un tetto di serie (Andrea: «per
    # l'onchain nel mercatino non mettiamo tetti»): qui lo si accende a mano
    prova("il codice, senza riga, non ha un tetto per il mercatino", 0,
          SRV.ONCHAIN_MAX_EURO)
    SRV.ONCHAIN_MAX_EURO = 250
    con = SRV.db()
    caro = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(888,'Cosa cara','una cosa',300000,'Altro','Pavia (PV)',"
        "'attivo',1,'ritiro',1,'sats','nuovo')").lastrowid
    con.commit()
    con.close()
    come(999)
    x = c.get("/api/onchain/pronto/888?sats=300000").json()
    prova("la cassa che dice la cifra lo sa PRIMA: la porta ⛓️ e' spenta, "
          "col perche'", (False, True),
          (x["pronto"], "fino a 250 €" in x.get("motivo", "")))
    r = compra(999, caro, metodo="onchain")
    prova("sopra i 250 € della beta: 400 col perche', e nessun ordine nasce",
          (400, True, 0),
          (r.status_code, "fino a 250 €" in r.json().get("detail", ""),
           SRV.db().execute("SELECT COUNT(*) FROM onchain_ordini WHERE "
                            "annuncio_id=?", (caro,)).fetchone()[0]))
    SRV.ONCHAIN_MAX_EURO = 0
    prova("...a tetto spento si paga on-chain anche la cosa cara", 200,
          compra(999, caro, metodo="onchain").status_code)
    SRV.ONCHAIN_MAX_EURO = 250
    prova("...e senza cambio, a tetto acceso, l'on-chain dice di no",
          True, "non sappiamo il cambio" in SRV.onchain_sopra_il_tetto(1000, 0))

    # l'on-chain consigliato per gli acquisti grossi (17 nov 2026, cantiere
    # onchain-importi-grossi): sopra la soglia la cassa lo propone. Al cambio
    # finto 300.000 sats sono 300 €: sotto i 500 di serie no, sotto 200 si'.
    # Il consiglio legge il cambio che si sa ADESSO, senza la rete
    # (`cambio_noto_ora`, 17 nov 2026 sera): qui lo stesso numero finto
    cambio_vero = SRV.cambio_noto_ora
    SRV.cambio_noto_ora = lambda valuta="eur": 100_000.0
    come(999)
    x = c.get("/api/onchain/pronto/888?sats=300000").json()
    prova("300 € sotto la soglia di serie: nessun consiglio, la soglia detta",
          (False, 500), (x["consigliato"], x["consigliato_sopra_euro"]))
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 200
    x = c.get("/api/onchain/pronto/888?sats=300000").json()
    prova("...a soglia 200 il consiglio c'e' anche se l'on-chain qui no (tetto)",
          (True, False, 200), (x["consigliato"], x["pronto"], x["consigliato_sopra_euro"]))
    prova("...senza la cifra nessun consiglio", False,
          c.get("/api/onchain/pronto/888").json()["consigliato"])
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (caro,))
    con.execute("UPDATE onchain_ordini SET stato='annullato' WHERE annuncio_id=? "
                "AND stato='attesa'", (caro,))
    con.commit()
    con.close()
    r = compra(999, caro)
    prova("la fattura Lightning sopra la soglia lo dice: importo_grosso e la soglia",
          (200, True, True, 200),
          (r.status_code, r.json().get("invoice", "").startswith("lnbc"),
           r.json().get("importo_grosso"), r.json().get("consigliato_sopra_euro")))
    r2 = compra(999, caro)
    prova("...anche la fattura ripresa", (True, True),
          (r2.json().get("ripresa"), r2.json().get("importo_grosso")))
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 0
    prova("...a soglia 0 nessun avviso", False, compra(999, caro).json().get("importo_grosso"))
    # SOPRA LA SOGLIA, SOLO ON-CHAIN (22 nov 2026, cantiere
    # onchain-prodotti-costosi): a porta aperta (tetto spento) la fattura
    # Lightning non nasce, /onchain/pronto lo dice, l'on-chain si paga
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 200
    SRV.ONCHAIN_MAX_EURO = 0
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE annuncio_id=? "
                "AND stato='creato'", (caro,))
    con.commit()
    con.close()
    come(999)
    x = c.get("/api/onchain/pronto/888?sats=300000").json()
    prova("sopra la soglia, a porta aperta: /onchain/pronto dice «solo on-chain» "
          "e la soglia", (True, True, 200),
          (x["pronto"], x.get("solo_onchain"), x.get("solo_onchain_sopra_euro")))
    prova("...sotto la soglia no", False,
          c.get("/api/onchain/pronto/888?sats=100000").json().get("solo_onchain"))
    r = compra(999, caro)
    prova("...la cassa del Lightning dice 409 con la frase, e nessuna fattura nasce",
          (409, "Sopra 200 € si paga solo on-chain.", 0),
          (r.status_code, r.json().get("detail"),
           SRV.db().execute("SELECT COUNT(*) FROM ordini WHERE annuncio_id=? "
                            "AND stato='creato'", (caro,)).fetchone()[0]))
    prova(".../api/me dice la soglia a chi vede l'on-chain", 200,
          c.get("/api/me").json().get("onchain_solo_sopra_euro"))
    SRV.ONCHAIN_SOLO_SOPRA_SOGLIA = False
    x = c.get("/api/onchain/pronto/888?sats=300000").json()
    r = compra(999, caro)
    prova("...a leva spenta il Lightning torna (fattura, avviso), e niente «solo»",
          (200, True, False, 0),
          (r.status_code, r.json().get("importo_grosso"), x.get("solo_onchain"),
           c.get("/api/me").json().get("onchain_solo_sopra_euro")))
    SRV.ONCHAIN_SOLO_SOPRA_SOGLIA = True
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE annuncio_id=? "
                "AND stato='creato'", (caro,))
    con.commit()
    con.close()
    SRV.ONCHAIN_MAX_EURO = 250
    r = compra(999, caro)
    prova("...a porta chiusa (qui il tetto) il Lightning resta, con l'avviso",
          (200, True), (r.status_code, r.json().get("importo_grosso")))
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 500
    SRV.cambio_noto_ora = cambio_vero
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 200
    come(999)
    prova("...e senza un cambio conosciuto nessun consiglio, e nessuna "
          "domanda alla rete (la gabbia la fermerebbe)", False,
          c.get("/api/onchain/pronto/888?sats=300000").json()["consigliato"])
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO = 500

    # ---- 6b) l'offerta accettata e il codice sconto, on-chain ---------------
    # (9 dic 2026, cantiere offerta-onchain; il caso di Michele: «vorrei
    # pagare l'ordine per cui ho fatto l'offerta e che è stata accettata in
    # btc on chain, ma mi dice che posso pagare unicamente con lightning»)
    print("\n[l'offerta accettata e il codice sconto si pagano anche on-chain]")
    adesso = int(time.time())
    con = SRV.db()
    nuovi = []
    for n in range(2):
        cur = con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
            " VALUES(888,?,'dieci pezzi',50000,'Altro','Pavia (PV)','attivo',1,"
            "'ritiro',3,'sats','nuovo')", (f"Cosa trattata {n}",))
        nuovi.append(cur.lastrowid)
    off_id = con.execute(
        "INSERT INTO offerte(annuncio_id,compratore_id,venditore_id,valuta,"
        "importo_sats,stato,scadenza,quantita,creato,aggiornato) "
        "VALUES(?,999,888,'sats',40000,'accettata',?,1,?,?)",
        (nuovi[0], adesso + 24 * 3600, adesso, adesso)).lastrowid
    cod_id = con.execute(
        "INSERT INTO codici_sconto(venditore_id,codice,percento,tipo,usi_max,"
        "attivo,creato) VALUES(888,'ONCHAIN10',10,'percento',1,1,?)",
        (adesso,)).lastrowid
    con.commit()
    con.close()
    # un'offerta vale per un ordine solo, anche se l'indirizzo on-chain
    # nasce mentre la fattura Lightning della stessa offerta e' in arrivo
    vera_fattura, nati = SRV.crea_invoice_escrow, []

    async def fattura_e_intanto_onchain(*x, **k):
        nati.append(await SRV.compra({"annuncio_id": nuovi[0],
                                      "consegna": "ritiro",
                                      "metodo": "onchain",
                                      "offerta_id": off_id}))
        return await vera_fattura(*x, **k)

    async def leggi_dict(req):
        return req if isinstance(req, dict) else await vero_leggi(req)
    vero_leggi = SRV.leggi_json
    SRV.crea_invoice_escrow = fattura_e_intanto_onchain
    SRV.leggi_json = leggi_dict
    prima = SRV.db().execute("SELECT COUNT(*) FROM ordini").fetchone()[0]
    r = compra(999, nuovi[0], offerta_id=off_id)
    SRV.crea_invoice_escrow, SRV.leggi_json = vera_fattura, vero_leggi
    prova("fattura e indirizzo on-chain chiesti insieme sulla stessa offerta: "
          "resta l'indirizzo, la fattura non diventa un ordine",
          (409, SRV.MSG_OFFERTA_ONCHAIN_IN_CORSO, 1, 0),
          (r.status_code, r.json().get("detail"), len(nati),
           SRV.db().execute("SELECT COUNT(*) FROM ordini").fetchone()[0] - prima))
    con = SRV.db()
    con.execute("UPDATE onchain_ordini SET stato='annullato' WHERE id=?",
                (nati[0]["onchain"]["id"],))
    con.commit()
    con.close()
    r = compra(999, nuovi[0], metodo="onchain", offerta_id=off_id)
    oo = r.json().get("onchain") or {}
    prova("con l'offerta accettata nasce l'ordine on-chain, alla cifra pattuita "
          "(40.000 e non i 50.000 del listino)", (200, "attesa", 40000),
          (r.status_code, oo.get("stato"), oo.get("prezzo_sats")))
    prova("...e l'ordine on-chain ricorda l'offerta", off_id,
          SRV.db().execute("SELECT offerta_id FROM onchain_ordini WHERE id=?",
                           (oo.get("id"),)).fetchone()[0])
    r = compra(999, nuovi[0], offerta_id=off_id)
    prova("l'accordo e' UNO: con l'indirizzo in attesa, una fattura sulla "
          "stessa offerta dice di no (c'e' ancora stock)",
          (400, SRV.MSG_OFFERTA_ONCHAIN_IN_CORSO),
          (r.status_code, r.json().get("detail")))
    r = compra(999, nuovi[0], metodo="onchain", offerta_id=off_id)
    prova("...e anche un secondo indirizzo", (400, SRV.MSG_OFFERTA_ONCHAIN_IN_CORSO),
          (r.status_code, r.json().get("detail")))
    # il giro delle scadenze: l'orologio dell'offerta e' passato, ma i
    # bitcoin sono per strada — l'offerta resta accettata
    con = SRV.db()
    con.execute("UPDATE offerte SET scadenza=? WHERE id=?", (adesso - 60, off_id))
    con.commit()
    con.close()
    banco.DETTO.clear()
    banco.asyncio.run(SRV.scadenze_offerte())
    prova("il giro delle scadenze non chiude l'offerta che un indirizzo sta "
          "aspettando, e non dice «tempo finito» a nessuno", ("accettata", []),
          (SRV.db().execute("SELECT stato FROM offerte WHERE id=?",
                            (off_id,)).fetchone()[0],
           [t for _, t in banco.DETTO if "finito" in t]))
    banco.DETTO.clear()
    paga(oo)
    d = controlla(999, oo["id"]).json()
    con = SRV.db()
    nato = con.execute("SELECT o.* FROM ordini o JOIN onchain_ordini c "
                       "ON c.ordine_id=o.id WHERE c.id=?", (oo["id"],)).fetchone()
    off = con.execute("SELECT stato, ordine_id FROM offerte WHERE id=?",
                      (off_id,)).fetchone()
    con.close()
    prova("pagato: nasce l'ordine di sempre alla cifra pattuita, che ricorda "
          "l'accordo, e l'offerta e' conclusa e legata a lui",
          ("pagato", "locked", 40000, str(off_id), "conclusa", nato["id"]),
          (d["stato"], nato["stato"], nato["prezzo_sats"], nato["da_offerte"],
           off["stato"], off["ordine_id"]))
    r = compra(999, nuovi[0], offerta_id=off_id)
    prova("...e l'offerta conclusa non compra una seconda volta", 404, r.status_code)
    # IL CODICE SCONTO
    r = compra(999, nuovi[1], metodo="onchain", codice_sconto="onchain10")
    oc = r.json().get("onchain") or {}
    con = SRV.db()
    usi_attesa = SRV._usi_codice(con, cod_id)
    con.close()
    prova("col codice sconto nasce l'ordine on-chain scontato (−10%), e l'uso "
          "conta gia' nel tetto mentre l'indirizzo aspetta",
          (200, 45000, cod_id, 1),
          (r.status_code, oc.get("prezzo_sats"),
           SRV.db().execute("SELECT codice_sconto_id FROM onchain_ordini WHERE id=?",
                            (oc.get("id"),)).fetchone()[0], usi_attesa))
    come(888)
    lista = {x["codice"]: x for x in c.get("/api/me/codici-sconto").json()["codici"]}
    prova("...e la lista di chi vende dice lo stesso numero", 1,
          (lista.get("ONCHAIN10") or {}).get("usi"))
    paga(oc)
    controlla(999, oc["id"])
    con = SRV.db()
    nato = con.execute("SELECT o.* FROM ordini o JOIN onchain_ordini c "
                       "ON c.ordine_id=o.id WHERE c.id=?", (oc["id"],)).fetchone()
    usi_dopo = SRV._usi_codice(con, cod_id)
    con.close()
    prova("pagato: l'ordine di sempre porta la ricevuta dello sconto, come il "
          "Lightning, e l'uso resta uno (niente doppio conto)",
          (45000, 5000, 10, "ONCHAIN10", cod_id, 1),
          (nato["prezzo_sats"], nato["sconto_sats"], nato["sconto_percento"],
           nato["codice_sconto"], nato["codice_sconto_id"], usi_dopo))

    # ...e sopra la soglia l'offerta si paga SOLO on-chain, come il listino
    # (la regola del 22 nov 2026; prima l'offerta restava fuori)
    SRV.cambio_noto_ora = lambda valuta="eur": 100_000.0
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO, SRV.ONCHAIN_MAX_EURO = 200, 0
    con = SRV.db()
    caro2 = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(888,'Cosa cara trattata','x',400000,'Altro','Pavia (PV)',"
        "'attivo',1,'ritiro',3,'sats','nuovo')").lastrowid
    off2 = con.execute(
        "INSERT INTO offerte(annuncio_id,compratore_id,venditore_id,valuta,"
        "importo_sats,stato,scadenza,quantita,creato,aggiornato) "
        "VALUES(?,999,888,'sats',300000,'accettata',?,1,?,?)",
        (caro2, adesso + 24 * 3600, adesso, adesso)).lastrowid
    con.commit()
    con.close()
    r = compra(999, caro2, offerta_id=off2)
    prova("un'offerta accettata sopra la soglia: niente fattura Lightning, la "
          "frase di sempre", (409, "Sopra 200 € si paga solo on-chain."),
          (r.status_code, r.json().get("detail")))
    r = compra(999, caro2, metodo="onchain", offerta_id=off2)
    prova("...e on-chain si paga, alla cifra pattuita", (200, 300000),
          (r.status_code, (r.json().get("onchain") or {}).get("prezzo_sats")))
    SRV.cambio_noto_ora = cambio_vero
    SRV.ONCHAIN_CONSIGLIATO_SOPRA_EURO, SRV.ONCHAIN_MAX_EURO = 500, 250

    # ---- 6b) il carrello di un negozio on-chain (9 dic 2026) ----------------
    # (cantiere carrello-onchain, piano approvato da Andrea): UN 2-di-3 per
    # tutte le righe, i pezzi prenotati riga per riga, e al pagamento
    # l'ordine del carrello di sempre (testata + righe), lo stock scalato
    print("\n[il carrello di un negozio pagato on-chain]")
    con = SRV.db()
    carr = []
    for n, (prezzo, pezzi) in enumerate(((30000, 2), (20000, 3))):
        carr.append(con.execute(
            "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
            "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
            " VALUES(888,?,'nel carrello',?,'Altro','Pavia (PV)','attivo',1,"
            "'ritiro',?,'sats','nuovo')", (f"Pezzo {'AB'[n]}", prezzo, pezzi)).lastrowid)
    con.commit()
    con.close()

    def compra_set(tg, righe, **piu):
        come(tg)
        return c.post("/api/orders", json={
            "righe": [{"annuncio_id": a, "quantita": q, "offerta_id": 0}
                      for a, q in righe], "consegna": "ritiro", **piu})

    SRV.CARRELLO_ONCHAIN = False
    r = compra_set(999, [(carr[0], 2), (carr[1], 1)], metodo="onchain")
    prova("a leva spenta il carrello on-chain dice di no, come ieri",
          (400, "On-chain per ora si compra un oggetto alla volta"),
          (r.status_code, r.json().get("detail")))
    SRV.CARRELLO_ONCHAIN = True
    lordo_ln = compra_set(777, [(carr[0], 2), (carr[1], 1)]).json()
    con = SRV.db()
    con.execute("DELETE FROM ordine_righe WHERE ordine_id=?", (lordo_ln["ordine_id"],))
    con.execute("DELETE FROM ordini WHERE id=?", (lordo_ln["ordine_id"],))
    con.commit()
    con.close()
    r = compra_set(999, [(carr[0], 2), (carr[1], 1)], metodo="onchain")
    os_ = r.json().get("onchain") or {}
    prova("il carrello on-chain nasce: 200, in attesa, niente fattura, la cifra "
          "del carrello Lightning, il titolo del primo pezzo «+1»",
          (200, "attesa", False, lordo_ln["prezzo_sats"], "Pezzo A +1"),
          (r.status_code, os_.get("stato"), "invoice" in r.json(),
           os_.get("prezzo_sats"), os_.get("titolo")))
    r = compra(777, carr[0])
    r2 = compra_set(777, [(carr[0], 1), (carr[1], 1)])
    prova("i pezzi sono prenotati riga per riga: il pezzo A (2 su 2) non si "
          "compra ne' da solo ne' in un altro carrello", (409, 409),
          (r.status_code, r2.status_code))
    con = SRV.db()
    prenotati = (SRV._riservati(con, carr[0]), SRV._riservati(con, carr[1]))
    con.close()
    prova("...e la prenotazione conta i pezzi giusti (2 e 1)", (2, 1), prenotati)
    paga(os_)
    d = controlla(999, os_["id"]).json()
    con = SRV.db()
    nato = con.execute("SELECT o.* FROM ordini o JOIN onchain_ordini c "
                       "ON c.ordine_id=o.id WHERE c.id=?", (os_["id"],)).fetchone()
    righe_nate = [tuple(x) for x in con.execute(
        "SELECT annuncio_id, quantita, unitario_sats, titolo FROM ordine_righe "
        "WHERE ordine_id=? ORDER BY annuncio_id", (nato["id"],))]
    stock = [tuple(x) for x in con.execute(
        "SELECT quantita, stato FROM annunci WHERE id IN (?,?) ORDER BY id",
        tuple(carr))]
    prenotati = (SRV._riservati(con, carr[0]), SRV._riservati(con, carr[1]))
    con.close()
    prova("pagato: nasce l'ordine del carrello di sempre (testata 0, 3 pezzi, "
          "on-chain, in garanzia) con le sue due righe",
          ("pagato", 0, 3, "onchain", "locked",
           [(carr[0], 2, 30000, "Pezzo A"), (carr[1], 1, 20000, "Pezzo B")]),
          (d["stato"], nato["annuncio_id"], nato["quantita"], nato["cassaforte"],
           nato["stato"], righe_nate))
    prova("...lo stock scala riga per riga (A esaurito, B 2), e le "
          "prenotazioni si sciolgono", ([(0, "venduto"), (2, "attivo")], (0, 0)),
          (stock, prenotati))
    # con un'offerta accettata su un pezzo il carrello resta Lightning
    adesso = int(time.time())
    con = SRV.db()
    off3 = con.execute(
        "INSERT INTO offerte(annuncio_id,compratore_id,venditore_id,valuta,"
        "importo_sats,stato,scadenza,quantita,creato,aggiornato) "
        "VALUES(?,999,888,'sats',15000,'accettata',?,1,?,?)",
        (carr[1], adesso + 3600, adesso, adesso)).lastrowid
    terzo = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(888,'Pezzo C','nel carrello',10000,'Altro','Pavia (PV)',"
        "'attivo',1,'ritiro',1,'sats','nuovo')").lastrowid
    con.commit()
    con.close()
    come(999)
    r = c.post("/api/orders", json={"righe": [
        {"annuncio_id": carr[1], "quantita": 1, "offerta_id": off3},
        {"annuncio_id": terzo, "quantita": 1, "offerta_id": 0}],
        "consegna": "ritiro", "metodo": "onchain"})
    prova("...con un accordo su un pezzo il carrello on-chain dice di no",
          (400, "Il pagamento on-chain non è disponibile"),
          (r.status_code, r.json().get("detail")))

    # ---- 7) la leva ---------------------------------------------------------
    SRV.ONCHAIN_ATTIVO = False
    come(999)
    prova("leva spenta: le porte nuove dicono 404, la cassa 400",
          [404, 404, 404, 400],
          [c.get("/api/onchain/ordini").status_code,
           c.get("/api/onchain/pronto/888").status_code,
           c.post(f"/api/onchain/ordini/{oid}/controlla").status_code,
           compra(999, annunci[3], metodo="onchain").status_code])

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
