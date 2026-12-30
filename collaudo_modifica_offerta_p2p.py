# -*- coding: utf-8 -*-
"""
MODIFICARE UN'OFFERTA P2P PUBBLICATA (30 dic 2026, #107) — la meta'
on-chain, col SERVER VERO per HTTP: `sostituisce` in
/api/p2p/onchain/pubblica toglie la vecchia e mette la nuova nella stessa
scrittura. Le due cose che non devono MAI succedere: toccare uno scambio
gia' preso, e modificare l'offerta di un altro. Mempool di cartone, relay
muti, la gabbia di collaudo_intervallo_onchain.

USO:  python collaudo_modifica_offerta_p2p.py
"""
import json
import os
import sqlite3
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova


def main():
    print("=" * 58)
    print("  MODIFICARE UN'OFFERTA P2P — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    from embit import bip32, bip39
    from embit.networks import NETWORKS
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    N = NETWORKS["signet"]
    vett = json.load(open(os.path.join(banco.QUI, "vendor", "vettori-bip.json"), encoding="utf-8"))
    semi = {tg: vett["bip39_english"][i]["parole"] for i, tg in enumerate((999, 888, 777))}

    def conto(tg):
        r = bip32.HDKey.from_seed(bip39.mnemonic_to_seed(semi[tg]), version=N["xprv"])
        return r.derive("m/48h/1h/0h/2h").to_public().to_string(version=N["xpub"])

    async def utxo_finte(indirizzo):
        return []

    async def tariffa_finta():
        return 2.0

    async def scheda_vuota(indirizzo):
        return {"chain_stats": {"tx_count": 0}, "mempool_stats": {"tx_count": 0}}
    SRV.onchain_mempool_utxo = utxo_finte
    SRV.onchain_mempool_tariffa = tariffa_finta
    SRV.onchain_mempool_indirizzo = scheda_vuota

    con = SRV.db()
    for tg, nome in ((999, "Prende"), (888, "Pubblica"), (777, "Terzo")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,ln_address)"
                    " VALUES(?,?,?,1,'')", (tg, nome, f"neg{tg}{tg}"))
    con.commit()
    con.close()
    SRV.ADMIN_IDS = [999, 888, 777]
    SRV.ONCHAIN_ATTIVO = SRV.P2P_ATTIVO = SRV.P2P_ONCHAIN_ATTIVO = True
    SRV._P2P_INFO["fee"] = 0.0
    SRV.MOSTRO_HEX = "cd" * 32
    SRV.MOSTRO_RELAY = ["ws://127.0.0.1:9"]
    SRV.P2P_PROVA_IDS = []
    SRV.P2P_ONCHAIN_APERTI_MAX = 100
    for nome in ("p2p_onchain_pubblica", "p2p_onchain_prendi", "p2p_onchain_controlla"):
        SRV.FRENI[nome] = (1000, 3600)
    SRV._cambio_cache["valori"]["eur"] = 50000.0
    SRV._cambio_cache["quando"] = time.time()

    def come(tg):
        banco.come(tg, admin=True)

    def pubblica(tg=888, **d):
        come(tg)
        base = {"lato": "sell", "tipo": "mercato", "premio": 3, "euro_min_cent": 2000,
                "euro_cent": 10000, "metodi": ["Revolut"], "recapito": "@prova"}
        base.update(d)
        return c.post("/api/p2p/onchain/pubblica", json=base)

    def gesto(tg, oid, cosa, **d):
        come(tg)
        return c.post(f"/api/p2p/onchain/{oid}/{cosa}", json=d)

    def riga(oid):
        con = SRV.db()
        try:
            return dict(con.execute("SELECT * FROM p2p_onchain_ordini WHERE id=?", (oid,)).fetchone())
        finally:
            con.close()

    def quanti():
        con = SRV.db()
        try:
            return con.execute("SELECT COUNT(*) FROM p2p_onchain_ordini").fetchone()[0]
        finally:
            con.close()

    def nel_libro():
        SRV._chi_guarda_p2p = lambda *a, **k: 0
        SRV._p2p_onchain_rifai_foto()
        return {int(e["id"]) for e in c.get("/api/p2p/libro").json()["onchain"]["eventi"]}

    for tg in (999, 888, 777):
        come(tg)
        c.post("/api/onchain/xpub", json={"xpub": conto(tg)})

    # ---- 1) la modifica buona ----------------------------------------------
    print("\n[la modifica: una sola offerta nel libro, con un link nuovo]")
    fuori = []
    vera_pubblica = SRV._p2p_onchain_pubblica

    async def spia(oid):
        fuori.append(int(oid))
        return await vera_pubblica(oid)
    SRV._p2p_onchain_pubblica = spia
    vecchia = pubblica().json()
    prova("chi l'ha pubblicata rilegge i valori per il foglio: i due capi, il premio, il recapito",
          [20.0, 100.0, 3, "@prova", ["Revolut"]],
          [vecchia.get("euro_min"), vecchia["euro"], vecchia["premio"], vecchia.get("recapito"),
           vecchia["metodi"]])
    fuori.clear()
    SRV.P2P_ONCHAIN_APERTI_MAX = 1          # la vecchia non conta fra le aperte
    r = pubblica(premio=1, euro_cent=20000, sostituisce=vecchia["id"])
    SRV.P2P_ONCHAIN_APERTI_MAX = 100
    nuova = r.json()
    v = riga(vecchia["id"])
    prova("200: la vecchia e' annullata come «modificata», la nuova ha i valori nuovi e un nome suo, "
          "anche al limite degli scambi aperti",
          [200, "annullato", "modificato", "pending", 1, 20000, True],
          [r.status_code, v["stato"], v["chiuso_perche"], riga(nuova["id"])["stato"],
           riga(nuova["id"])["premio"], riga(nuova["id"])["euro_cent"],
           nuova["ordine"] != vecchia["ordine"]])
    prova("nel libro c'e' solo la nuova, e verso i relay partono tutte e due",
          [{nuova["id"]}, {vecchia["id"], nuova["id"]}], [nel_libro(), set(fuori)])
    r = gesto(999, vecchia["id"], "prendi", euro_cent=3000)
    prova("chi aveva ancora davanti la vecchia non la prende: 409, e la nuova resta libera",
          [409, "annullato", "pending"],
          [r.status_code, riga(vecchia["id"])["stato"], riga(nuova["id"])["stato"]])
    n = quanti()
    r = pubblica(sostituisce=vecchia["id"])
    prova("un secondo tocco sulla stessa modifica: 409, nessuna offerta in piu'",
          [409, n], [r.status_code, quanti()])

    # ---- 2) solo il proprietario -------------------------------------------
    print("\n[solo chi l'ha pubblicata]")
    prima, n = riga(nuova["id"]), quanti()
    r = pubblica(tg=777, premio=-20, sostituisce=nuova["id"])
    prova("un altro (anche moderatore) che la vuole modificare: 403, l'offerta resta identica e non "
          "nasce niente", [403, True, n], [r.status_code, riga(nuova["id"]) == prima, quanti()])
    storti = [pubblica(sostituisce=x).status_code for x in ("1", 0, -1, True, 1.5, [1], 2 ** 70)]
    prova("un numero storto e' 400, uno che non c'e' 404, e non nasce niente",
          [[400] * 7, 404, n], [storti, pubblica(sostituisce=999999).status_code, quanti()])
    r = pubblica(premio=900, sostituisce=nuova["id"])
    prova("valori nuovi che il server rifiuta: la vecchia resta nel libro com'era",
          [True, True, n], [r.status_code >= 400, riga(nuova["id"]) == prima, quanti()])
    SRV.P2P_ONCHAIN_APERTI_MAX = 0          # un no DOPO che la vecchia e' uscita, nella stessa scrittura
    r = pubblica(sostituisce=nuova["id"])
    SRV.P2P_ONCHAIN_APERTI_MAX = 100
    prova("...anche se il no arriva all'ultimo: la scrittura si butta via intera",
          [409, True, n], [r.status_code, riga(nuova["id"]) == prima, quanti()])

    # ---- 3) uno scambio preso non si tocca ----------------------------------
    print("\n[uno scambio preso tiene i suoi patti]")
    r = gesto(999, nuova["id"], "prendi", euro_cent=3000)
    presa = riga(nuova["id"])
    prova("qualcuno la prende a 30 €", [200, "preso", 3000], [r.status_code, presa["stato"], presa["euro_cent"]])
    r = pubblica(premio=10, euro_cent=50000, sostituisce=nuova["id"])
    prova("la modifica si ferma e lo dice: 409, lo scambio e' identico in ogni colonna, nessuna offerta "
          "nuova", [409, True, True, n],
          [r.status_code, "preso" in str(r.json().get("detail")), riga(nuova["id"]) == presa, quanti()])
    for stato in ("depositato", "euro_inviati", "disputa", "concluso", "annullato"):
        con = SRV.db()
        con.execute("UPDATE p2p_onchain_ordini SET stato=? WHERE id=?", (stato, nuova["id"]))
        con.commit()
        con.close()
        ferma = riga(nuova["id"])
        r = pubblica(sostituisce=nuova["id"])
        prova(f"...e lo stesso da «{stato}»", [409, True, n],
              [r.status_code, riga(nuova["id"]) == ferma, quanti()])

    # ---- 4) presa nello stesso istante --------------------------------------
    print("\n[la presa nello stesso istante]")
    oid = pubblica().json()["id"]
    vero = SRV.p2p_onchain_giudica_modifica
    visto = []

    def in_mezzo(con, o, tg, adesso):
        esito = vero(con, o, tg, adesso)
        altra = sqlite3.connect(con.execute("PRAGMA database_list").fetchone()[2], timeout=0)
        try:
            altra.execute("UPDATE p2p_onchain_ordini SET stato='preso' WHERE id=?", (o,))
            altra.commit()
            visto.append("scritto")
        except sqlite3.OperationalError:
            visto.append("chiuso")
        finally:
            altra.close()
        return esito
    SRV.p2p_onchain_giudica_modifica = in_mezzo
    r = pubblica(sostituisce=oid)
    SRV.p2p_onchain_giudica_modifica = vero
    prova("fra il giudizio e la scrittura una presa non ci passa: il lucchetto e' gia' chiuso",
          [200, ["chiuso"], "annullato"], [r.status_code, visto, riga(oid)["stato"]])

    # ---- 5) l'offerta accettata e la cauzione pagata --------------------------
    print("\n[tenuta per qualcuno]")
    adesso = int(time.time())
    oid = pubblica().json()["id"]
    nome = riga(oid)["ordine"]
    n = quanti()
    con = SRV.db()
    con.execute("INSERT INTO p2p_onchain_cauzioni(ordine_id,tg_id,hash,preimage,bolt11,sats,stato,creata,"
                "scade,tenuta_il) VALUES(?,999,'aa','bb','cc',1000,'tenuta',?,?,?)",
                (oid, adesso, adesso + 600, adesso))
    con.commit()
    con.close()
    r = pubblica(sostituisce=oid)
    prova("la cauzione di chi sta prendendo e' gia' pagata: 409, resta nel libro",
          [409, "pending", n], [r.status_code, riga(oid)["stato"], quanti()])
    con = SRV.db()
    con.execute("DELETE FROM p2p_onchain_cauzioni")
    con.commit()
    con.close()
    riserva = SRV._riserva_p2p
    SRV._riserva_p2p = lambda con, ordini, ora: {o: (999, ora + 60) for o in ordini if o == nome}
    r = pubblica(sostituisce=oid)
    SRV._riserva_p2p = riserva
    prova("tenuta per chi si e' visto accettare un'offerta: 409, resta nel libro",
          [409, True, "pending", n],
          [r.status_code, "accettato un'offerta" in str(r.json().get("detail")), riga(oid)["stato"], quanti()])
    prova("...e libera di nuovo si modifica", 200, pubblica(sostituisce=oid).status_code)

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
