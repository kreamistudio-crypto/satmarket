# -*- coding: utf-8 -*-
"""
L'INTERVALLO «DA… A…» NELLE MONETE, ON-CHAIN (7 dic 2026, cantiere
range-monete; un utente via Andrea: «mettere un range entro cui fare
l'ordine e non un importo fisso anche per tutte le altre crypto, non solo
per usdt», e Andrea: «Tutto su tutto») — il giro col SERVER VERO, per
HTTP: l'ordine in ETH e in USDC (piu' reti) coi due capi nel metodo, le
colonne in milionesimi, dove resta a cifra unica (prezzo fisso, leva
spenta), i metodi storti rifiutati; il libro coi due capi, la stima dei
due capi e il premio a fasce con la soglia nella moneta; la presa che
vuole la cifra dentro i capi coi decimali della moneta, riscrive il
metodo alla cifra scelta e conta i sats sulla sua fascia; la rinascita
coi due capi interi; il resto nel libro dopo il rilascio; la cauzione
contata sulla cifra scelta. La gabbia di collaudo_intervallo_onchain
(relay muti, mempool di cartone, cambio fermo: 50.000 €/BTC, 3.000 €/ETH,
1 €/USDC).

USO:  python collaudo_intervallo_monete.py
"""
import asyncio
import base64
import http.server
import json
import os
import sys
import threading
import time
import urllib.parse

import collaudo_lnbits_muto as banco

prova = banco.prova


def main():
    print("=" * 58)
    print("  L'INTERVALLO NELLE MONETE, ON-CHAIN — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    import httpx as httpx_vero
    from embit import bip32, bip39
    from embit.networks import NETWORKS
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    N = NETWORKS["signet"]
    vett = json.load(open(os.path.join(banco.QUI, "vendor",
                                       "vettori-bip.json"), encoding="utf-8"))
    semi = {999: vett["bip39_english"][0]["parole"],
            888: vett["bip39_english"][1]["parole"]}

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
    for tg, nome in ((999, "Andrea"), (888, "Alan")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                    "registrato,ln_address) VALUES(?,?,?,1,'')",
                    (tg, nome, f"neg{tg}{tg}"))
    con.commit()
    con.close()
    SRV.ADMIN_IDS = [999, 888]
    SRV.ONCHAIN_ATTIVO = True
    SRV.P2P_ATTIVO = True
    SRV.P2P_ONCHAIN_ATTIVO = True
    SRV._P2P_INFO["fee"] = 0.0
    SRV.MOSTRO_HEX = "cd" * 32
    SRV.MOSTRO_RELAY = ["ws://127.0.0.1:9"]
    SRV.P2P_PROVA_IDS = []
    SRV.P2P_ONCHAIN_APERTI_MAX = 100
    SRV.P2P_ONCHAIN_MAX_EURO = 999
    for nome in ("p2p_onchain_pubblica", "p2p_onchain_prendi", "p2p_onchain_cauzione"):
        SRV.FRENI[nome] = (1000, 3600)
    # IL CAMBIO FERMO, mai la rete: 50.000 € per bitcoin, 3.000 per ETH, 1 per USDC
    SRV._cambio_cache["valori"]["eur"] = 50000.0
    SRV._cambio_cache["quando"] = time.time()

    async def coin_fermo():
        SRV._cambio_coin_cache["quando"] = time.time()
        return True
    SRV._rileggi_cambio_coin = coin_fermo
    SRV._cambio_coin_cache.update({"eth": 3000.0, "usdc": 1.0})
    SRV._cambio_coin_cache["quando"] = time.time()

    def come(tg):
        banco.come(tg, admin=tg in SRV.ADMIN_IDS)

    def pubblica(tg=888, **d):
        come(tg)
        base = {"lato": "sell", "tipo": "mercato", "premio": 10, "euro_cent": 90000,
                "metodi": ["ETH (Ethereum) 0.01-0.3"]}
        base.update(d)
        return c.post("/api/p2p/onchain/pubblica", json=base)

    def gesto(tg, oid, cosa, **d):
        come(tg)
        return c.post(f"/api/p2p/onchain/{oid}/{cosa}", json=d)

    def libro(tg=0):
        SRV._chi_guarda_p2p = lambda *a, **k: int(tg)
        SRV._p2p_onchain_rifai_foto()
        return c.get("/api/p2p/libro").json()

    def riga(oid):
        con = SRV.db()
        try:
            return dict(con.execute("SELECT * FROM p2p_onchain_ordini WHERE id=?",
                                    (oid,)).fetchone())
        finally:
            con.close()

    def colonne(o):
        return [json.loads(o["metodi"]), o["fascia_min_micro"], o["fascia_max_micro"],
                o["premio_soglia_micro"], o["premio_sopra"], o["prezzo_tipo"]]

    for tg in (999, 888):
        come(tg)
        c.post("/api/onchain/xpub", json={"xpub": conto(tg)})

    # ---- 1) la pubblicazione ------------------------------------------------
    print("\n[la pubblicazione coi due capi nella moneta]")
    r = pubblica(premio_soglia_moneta="0.1", premio_sopra=7)
    prova("da 0,01 a 0,3 ETH a mercato, +10% e +7% sopra 0,1 ETH: 200", 200, r.status_code)
    oid = r.json()["id"]
    o = riga(oid)
    prova("la riga: i capi nel metodo e nelle colonne in milionesimi, la soglia pure, "
          "`euro_cent` il controvalore del massimo (900 €)",
          [["ETH (Ethereum) 0.01-0.3"], 10000, 300000, 100000, 7, "mercato", 90000],
          colonne(o) + [o["euro_cent"]])
    prova("...e le colonne dell'euro restano a zero: un chiamante che non sa dei "
          "milionesimi non li legge come centesimi",
          [0, 0, 0], [o["fascia_min_cent"], o["fascia_max_cent"], o["premio_soglia_cent"]])
    u = pubblica(metodi=["USDC (Ethereum) 20-300", "USDC (Base) 20-300"], euro_cent=30000)
    prova("USDC su due reti, da 20 a 300: 200, i capi su tutte e due",
          (200, [["USDC (Ethereum) 20-300", "USDC (Base) 20-300"], 20000000, 300000000]),
          (u.status_code, colonne(riga(u.json()["id"]))[:3] if u.status_code == 200 else None))
    fisso = riga(pubblica(tipo="fisso", sats=100000).json()["id"])
    SRV.P2P_INTERVALLO_MONETE = False
    spenta = riga(pubblica().json()["id"])
    SRV.P2P_INTERVALLO_MONETE = True
    prova("a prezzo fisso e a leva spenta il «Da» non conta: cifra unica, il massimo",
          [[["ETH (Ethereum) 0.3"], 0, 0], [["ETH (Ethereum) 0.3"], 0, 0]],
          [colonne(fisso)[:3], colonne(spenta)[:3]])
    storti = [pubblica(metodi=m) for m in (
        ["ETH (Ethereum) 0.3-0.01"], ["ETH (Ethereum) 0.01-0.01"],
        ["ETH (Ethereum) 0.01-0.3-0.5"], ["ETH (Ethereum) 0.0000001-0.3"],
        ["ETH (Ethereum) ²-0.3"], ["USDC (Ethereum) 20-300", "USDC (Base) 30-300"])]
    prova("i capi storti (rovesciati, uguali, tre, sette decimali, «²», reti con capi "
          "diversi): tutti 400", [400] * 6, [x.status_code for x in storti])
    r = pubblica(metodi=["ETH (Ethereum) 0.000001-0.3"])
    prova("un «Da» che al cambio di adesso fa meno sats del minimo (0,000001 ETH, "
          "nemmeno un centesimo): 400 con la frase del minimo",
          (400, True), (r.status_code, "il minimo" in r.json().get("detail", "")))
    r = pubblica(metodi=["ETH (Ethereum) 0.01-0.5"], euro_cent=150000)
    prova("un «Fino a» sopra il tetto (1.500 € con 999): 400", 400, r.status_code)
    r = pubblica(premio_soglia_moneta="0.5", premio_sopra=7)
    prova("una soglia fuori dai capi: 400 con la frase approvata",
          (400, "La cifra deve stare fra il minimo e il massimo dell'ordine"),
          (r.status_code, r.json().get("detail")))
    r = pubblica(premio_soglia_moneta="0.1", premio_sopra=12)
    prova("sopra la soglia un premio che conviene meno a chi prende: 400", 400, r.status_code)

    # ---- 2) il libro ---------------------------------------------------------
    print("\n[il libro]")
    busta = libro(999)["onchain"]
    ev = [e for e in busta["eventi"] if int(e["id"]) == oid]
    e0 = ev[0] if ev else {}
    # 0,3 ETH = 900 € = 1.800.000 sats, al +7% della fascia alta 1.674.000;
    # 0,01 ETH = 30 € = 60.000 sats, al +10% 54.000
    prova("la busta dice la leva; la card ha i capi nel metodo, il «Da» nella moneta, "
          "la soglia nella moneta e la stima dei due capi con la loro fascia",
          [True, ["ETH (Ethereum) 0.01-0.3"], 0.01, 0.1, 7, 1674000, 54000],
          [busta.get("intervalloMonete"), e0.get("metodi"), e0.get("moneta_min"),
           e0.get("premio_soglia"), e0.get("premio_sopra"), e0.get("stima"), e0.get("stima_min")])
    prova("...e il 38383 porta i capi nel metodo, come il filo di Mostro",
          True, any("ETH (Ethereum) 0.01-0.3" in t for t in
                    [x for x in SRV.p2p_onchain_tags(riga(oid)) if x[0] == "pm"][0]))

    # ---- 3) la presa ------------------------------------------------------
    print("\n[la presa: la cifra dentro i capi, coi decimali della moneta]")
    frase = "Scegli una cifra fra 0,01 e 0,3 ETH"
    no = [gesto(999, oid, "prendi", **d) for d in (
        {}, {"moneta_scelta": "0.5"}, {"moneta_scelta": "0.005"},
        {"moneta_scelta": "0.0000001"}, {"moneta_scelta": "abc"}, {"moneta_scelta": "1e-1"},
        {"euro_cent": 3000})]
    prova("senza cifra, fuori, con sette decimali, storta, in centesimi: 400 con la frase",
          [(400, frase)] * 7, [(x.status_code, x.json().get("detail")) for x in no])
    r = gesto(999, oid, "prendi", moneta_scelta="0.05")
    o = riga(oid)
    # 0,05 ETH = 150 € = 300.000 sats, sotto la soglia: +10% → 270.000
    prova("0,05 ETH scelti: 200; il metodo dice la cifra scelta, `euro_cent` il suo "
          "controvalore, i sats col premio di sotto; i capi restano per la rinascita",
          [200, "preso", ["ETH (Ethereum) 0.05"], 15000, 270000, 10000, 300000],
          [r.status_code, o["stato"], json.loads(o["metodi"]), o["euro_cent"],
           o["prezzo_sats"], o["fascia_min_micro"], o["fascia_max_micro"]])
    prova("...e il libro non la mostra piu'", False,
          any(int(e["id"]) == oid for e in libro(999)["onchain"]["eventi"]))
    uid = u.json()["id"]
    r = gesto(999, uid, "prendi", moneta_scelta="150.001", metodo="USDC (Base)")
    prova("USDC con tre decimali: 400 (due soli, come l'USDT)", 400, r.status_code)
    r = gesto(999, uid, "prendi", moneta_scelta="150,5", metodo="USDC (Base)")
    ou = riga(uid)
    prova("USDC 150,50 sulla rete Base: 200; le reti dicono la cifra scelta e la rete "
          "scelta resta la sua",
          [200, ["USDC (Ethereum) 150.5", "USDC (Base) 150.5"], "USDC (Base)", 15050],
          [r.status_code, json.loads(ou["metodi"]), ou["metodo_scelto"], ou["euro_cent"]])

    # ---- 4) la rinascita e il resto -------------------------------------------
    print("\n[la rinascita: tornano i due capi]")
    r = gesto(999, oid, "annulla")
    prova("chi ha preso annulla prima del deposito: 200", 200, r.status_code)
    con = SRV.db()
    nuovo = con.execute("SELECT * FROM p2p_onchain_ordini WHERE rinato_da=?", (oid,)).fetchone()
    con.close()
    prova("l'ordine rinasce coi due capi nel metodo e nelle colonne, con le sue fasce, "
          "non coi 0,05 ETH di chi l'aveva preso",
          [["ETH (Ethereum) 0.01-0.3"], 10000, 300000, 100000, 7, "mercato", "pending", 90000],
          colonne(dict(nuovo)) + [nuovo["stato"], nuovo["euro_cent"]] if nuovo else None)

    print("\n[il resto nel libro dopo il rilascio]")
    nid = int(nuovo["id"])
    r = gesto(999, nid, "prendi", moneta_scelta="0.2")
    o = riga(nid)
    # 0,2 ETH = 600 € = 1.200.000 sats, sopra la soglia: +7% → 1.116.000
    prova("0,2 ETH (sopra la soglia): 200 e i sats col premio della fascia alta",
          [200, 1116000], [r.status_code, o["prezzo_sats"]])
    con = SRV.db()
    con.execute("UPDATE p2p_onchain_ordini SET stato='rilasciato' WHERE id=?", (nid,))
    con.commit()
    con.close()
    o = riga(nid)
    prova("i capi del resto, in milionesimi: da 0,01 a 0,1 ETH", (10000, 100000),
          SRV.p2p_onchain_capi_resto(o))
    vero_per = SRV.p2p_resto_intervallo_per
    SRV.p2p_resto_intervallo_per = lambda tg: True

    async def niente(*a, **k):
        return None
    vero_pub = SRV._p2p_onchain_pubblica
    SRV._p2p_onchain_pubblica = niente

    async def resto():
        return await SRV._p2p_onchain_resto_nel_libro(o)
    rid = asyncio.run(resto())
    SRV.p2p_resto_intervallo_per, SRV._p2p_onchain_pubblica = vero_per, vero_pub
    rr = riga(rid) if rid else {}
    prova("il resto torna nel libro: da 0,01 a 0,1 ETH, e la soglia (0,1) non sta piu' "
          "DENTRO i capi, quindi premio unico",
          [["ETH (Ethereum) 0.01-0.1"], 10000, 100000, 0, 0, "mercato", 30000],
          colonne(rr) + [rr.get("euro_cent")] if rr else None)
    piccolo = dict(o, metodi=json.dumps(["ETH (Ethereum) 0.295"]))
    prova("un resto sotto il «Da» non torna", (), SRV.p2p_onchain_capi_resto(piccolo))

    # ---- 5) la cauzione sulla cifra scelta -------------------------------------
    print("\n[la cauzione chiesta da chi pubblica, sulla cifra scelta]")
    MAC_C = "0201036c6e64" + "cd" * 40
    LND = {"fatture": {}, "visti": []}

    class FintoLnd(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _rispondi(self, codice, d):
            dati = json.dumps(d).encode()
            self.send_response(codice)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(dati)))
            self.end_headers()
            self.wfile.write(dati)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            f = LND["fatture"].get(u.path.rsplit("/", 1)[1])
            if self.headers.get("Grpc-Metadata-macaroon", "") != MAC_C or not f:
                return self._rispondi(404, {"code": 5, "message": "no"})
            return self._rispondi(200, {"state": f["state"], "value": str(f["value"])})

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            corpo = json.loads(self.rfile.read(n) or b"{}")
            LND["visti"].append((self.path, corpo))
            if self.headers.get("Grpc-Metadata-macaroon", "") != MAC_C:
                return self._rispondi(401, {"code": 16, "message": "permission denied"})
            if self.path == "/v2/invoices/hodl":
                h = base64.b64decode(corpo["hash"]).hex()
                LND["fatture"][h] = {"state": "OPEN", "value": int(corpo["value"])}
                return self._rispondi(200, {"payment_request": "lnbc1cauzione" + h[:24]})
            if self.path == "/v2/invoices/cancel":
                h = base64.b64decode(corpo["payment_hash"]).hex()
                if h in LND["fatture"]:
                    LND["fatture"][h]["state"] = "CANCELED"
                return self._rispondi(200, {})
            return self._rispondi(404, {"code": 5, "message": "Not Found"})

    lnd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FintoLnd)
    lnd.daemon_threads = True
    threading.Thread(target=lnd.serve_forever, daemon=True).start()
    SRV.httpx = httpx_vero
    SRV.LND_PONTE_URL = f"http://127.0.0.1:{lnd.server_address[1]}"
    SRV.P2P_ONCHAIN_CAUZIONE, SRV.LND_PONTE_MACAROON_CAUZIONE = True, MAC_C
    SRV.P2P_ONCHAIN_CAUZIONE_SOLO_ADMIN = True

    def cauz(tg, oc, **d):
        come(tg)
        return c.post(f"/api/p2p/onchain/{oc}/cauzione", json={"metodo": "ETH (Ethereum)", **d})

    cid = pubblica(cauzione=True).json()["id"]
    no = cauz(999, cid)
    prova("la cauzione senza cifra: 400 con la frase, e LND non conia niente",
          (400, frase, 0), (no.status_code, no.json().get("detail"), len(LND["visti"])))
    r = cauz(999, cid, moneta_scelta="0.05")
    cz = r.json().get("cauzione") or {}
    con = SRV.db()
    rc = dict(con.execute("SELECT * FROM p2p_onchain_cauzioni WHERE ordine_id=? ORDER BY id DESC",
                          (cid,)).fetchone())
    con.close()
    pct = SRV.P2P_ONCHAIN_CAUZIONE_PCT
    attesa = SRV.p2p_onchain_cauzione_sats(270000)
    prova(f"0,05 ETH: la cauzione si conta su 270.000 sats (il {pct}%), non sul "
          "massimo; la riga si ricorda la cifra in milionesimi",
          (200, attesa, str(attesa), 50000, 0),
          (r.status_code, cz.get("sats"), LND["visti"][-1][1].get("value"),
           rc.get("base_micro"), rc.get("base_cent")))
    LND["fatture"][rc["hash"]]["state"] = "ACCEPTED"
    su = cauz(999, cid, moneta_scelta="0.2")
    prova("con la cauzione tenuta su 0,05, chiederla per 0,2: 409, nessuna seconda hold",
          (409, 1), (su.status_code, sum(1 for p, _ in LND["visti"] if p == "/v2/invoices/hodl")))
    oltre = gesto(999, cid, "prendi", metodo="ETH (Ethereum)", moneta_scelta="0.2")
    prova("...e prendere a 0,2: 409; l'ordine resta nel libro",
          (409, "pending"), (oltre.status_code, riga(cid)["stato"]))
    r = gesto(999, cid, "prendi", metodo="ETH (Ethereum)", moneta_scelta="0.04")
    o = riga(cid)
    prova("a 0,04 (sotto la cifra della cauzione) si prende: 200, 120 € e 216.000 sats",
          (200, "preso", 12000, 216000), (r.status_code, o["stato"], o["euro_cent"], o["prezzo_sats"]))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
