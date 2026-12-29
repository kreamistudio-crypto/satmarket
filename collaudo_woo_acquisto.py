# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL PLUGIN WOOCOMMERCE CHE SI COMPRA DA SOLI (29 dic 2026, #137).

Il server vero su un database usa-e-getta, con un sito WooCommerce di
cartone al posto della rete e le fatture finte:

  · la pagina la apre chiunque, il prezzo lo vede anche chi non e' entrato;
  · un sito senza WooCommerce, o di un altro, si rifiuta PRIMA della fattura;
  · la chiave nasce all'incasso, e la cassa si apre solo dopo che il plugin
    di quel sito ha risposto;
  · i 500 euro in giro di chi ha comprato da solo, il freno dei moderatori
    (che regge anche a scollegare e ricomprare), gli ordini grandi uno alla
    volta;
  · chi la chiave l'aveva gia' (gratis) non si accorge di niente, nemmeno
    su un database di prima.

USO:  python collaudo_woo_acquisto.py
"""
import asyncio
import json
import sys
import time

import collaudo_accesso_di_casa as casa
from collaudo_accesso_di_casa import prova

NEGOZIO, ALTRO = 222, 111


def main():
    SRV = casa.avvio()
    from fastapi.testclient import TestClient
    print("=" * 58 + "\n  IL PLUGIN WOOCOMMERCE SI COMPRA DA SOLI\n" + "=" * 58)
    fatture, pagate, admin, detti, bussate = [], set(), [], [], []
    vivi = {"https://www.bottega.example", "https://bottega2.example"}
    risponde = {"plugin": False}

    async def fattura(sats, memo, *a, **k):
        fatture.append(sats)
        n = len(fatture)
        return {"payment_request": f"lnbc{n}", "payment_hash": f"h{n}"}

    async def pagata(h, *a, **k):
        return h in pagate

    async def al_gruppo(testo, *a, **k):
        admin.append(testo)

    async def a_lui(tg, testo, *a, **k):
        detti.append((tg, testo))

    async def bot(metodo, dati=None, *a, **k):
        detti.append(("bot", str((dati or {}).get("text"))))
        return {"ok": True, "result": {}}

    def negozio(metodo, url, intestazioni, corpo=None, entro_s=None):
        bussate.append((url, entro_s))
        base = url.split("/wp-json/")[0]
        if metodo == "GET" and base in vivi:
            return 200, {"namespaces": ["wp/v2", "wc/v3"]}, {}
        if metodo == "POST" and base in vivi and risponde["plugin"]:
            return 200, {"ok": True}, {}
        if base == "https://blog.example":
            return 200, {"namespaces": ["wp/v2"]}, {}
        raise RuntimeError("redirect")

    SRV.crea_invoice_escrow, SRV.invoice_pagata = fattura, pagata
    SRV.notifica_admin, SRV.notifica, SRV.bot_api = al_gruppo, a_lui, bot
    SRV.chiama_api_negozio = negozio
    SRV.cambio_noto_ora = lambda v="eur": 100_000.0        # 1.000 sats = 1 euro
    SRV._fee_p2p_ora = lambda: 0.01
    SRV.salvadanaio_attivo = lambda: True
    SRV.FRENI = {k: (10_000, s) for k, (n, s) in SRV.FRENI.items()}
    c = TestClient(SRV.app)

    def chi(tg):
        return {"X-Tg-Init-Data": f"collaudo:{tg}:Prova{tg}"}

    def compra(sito, tg=NEGOZIO):
        r = c.post("/api/woo/acquista", json={"sito": sito}, headers=chi(tg))
        return r.status_code, r.json()

    def paga(d, tg=NEGOZIO):
        pagate.add(d["payment_hash"])
        return c.post(f"/api/pagamenti/{d['pagamento_id']}/verifica",
                      headers=chi(tg)).json().get("stato")

    def pagina(tg=None):
        return c.get("/api/woo/acquisto", headers=chi(tg) if tg else {}).json()

    def sql(q, *v):
        con = SRV.db()
        try:
            r = [tuple(x) for x in con.execute(q, v).fetchall()]
            con.commit()
            return r
        finally:
            con.close()

    def staff(testo):
        asyncio.run(SRV.comando_woo({"id": 999, "first_name": "A"}, "/woo " + testo))

    def cassa(chiave, **dati):
        corpo, t = json.dumps(dati).encode(), int(time.time())
        r = c.post("/api/woo/cassa", content=corpo, headers={
            "x-barattolo-chiave": SRV.woo_impronta(chiave), "x-barattolo-tempo": str(t),
            "x-barattolo-firma": SRV.woo_firma(chiave, t, corpo)})
        return r.status_code, r.json()

    def ordine(cid, n, cent, stato, **altro):
        campi = dict({"connettore_id": cid, "negozio_tg": NEGOZIO, "woo_ordine": str(n),
                      "venditore_tg": 555, "sats": cent * 10, "commissione": 0,
                      "euro": cent // 100, "totale_cent": cent, "metodi": "[]",
                      "stato": stato, "creato": int(time.time())}, **altro)
        sql(f"INSERT INTO woo_pagamenti({','.join(campi)}) "
            f"VALUES({','.join('?' * len(campi))})", *campi.values())

    print("\n[1) la pagina, e i no prima della fattura]")
    # la versione per i siti (#145): si annuncia solo se e' firmata, ed e'
    # l'impronta dello zip che si scarica
    import hashlib
    import zip_plugin_woo
    r, z = c.get("/plugin/barattolo-woocommerce.json"), c.get("/plugin/barattolo-woocommerce.zip?v=1")
    prova("la versione firmata e' quella dello zip; senza firma, 404",
          (200, hashlib.sha256(z.content).hexdigest()) if zip_plugin_woo.pubblicata() else (404, None),
          (r.status_code, r.json().get("sha256")))
    r = c.get("/plugin-woocommerce")
    prova("la pagina c'e', con la sua testa", (200, True),
          (r.status_code, SRV.TITOLO_PLUGIN_WOO in r.text))
    d = pagina()
    prova("chi non e' entrato vede il prezzo, e nessun sito",
          (True, 49.0, 49_000, []), (d["vendita"], d["euro"], d["sats"], d["siti"]))
    prova("senza entrare non si compra", 401,
          c.post("/api/woo/acquista", json={"sito": "bottega.example"}).status_code)
    prova("un sito WordPress senza WooCommerce, uno che non risponde e un indirizzo "
          "storto: 400, e nessuna fattura", ([400, 400, 400], 0),
          ([compra(s)[0] for s in ("blog.example", "niente.example", "http://127.0.0.1")],
           len(fatture)))
    prova("...le prove sullo stesso sito stanno tutte in un tempo solo", True,
          all(0 < s <= SRV.WOO_GUARDA_S for _u, s in bussate if s is not None)
          and any(s is not None for _u, s in bussate))

    print("\n[2) comprare: la chiave nasce all'incasso]")
    stato, f = compra("bottega.example/shop")
    prova("l'indirizzo scritto a modo suo si trova (col www), e parte la fattura",
          (200, 49_000), (stato, f.get("importo_sats")))
    prova("...prima di pagare niente chiave", [], pagina(NEGOZIO)["siti"])
    prova("...chiesta di nuovo, e' la stessa", f["pagamento_id"],
          compra("https://bottega.example")[1].get("pagamento_id"))
    prova("pagata", "pagato", paga(f))
    siti = pagina(NEGOZIO)["siti"]
    chiave = siti[0]["plugin"]["chiave"] if siti else ""
    cid = siti[0]["id"] if siti else 0
    prova("...la chiave e' li', solo $₿aratto, col suo tetto",
          (1, True, True, [0, 500]),
          (len(siti), chiave.startswith("brt_"), siti[0]["plugin"]["solo_cassa"],
           siti[0]["plugin"]["tetto"]))
    prova("...allo staff arriva il sito da guardare", True,
          any("Comprato da solo" in t and "bottega.example" in t for t in admin))
    prova("...ricomprarlo non fa pagare due volte", ({"attivo": True}, 1),
          (compra("bottega.example")[1], len(fatture)))
    prova("...e un altro account non lo prende", (400, 1),
          (compra("bottega.example", ALTRO)[0], len(fatture)))
    prova("non e' un catalogo collegato: la lista dei negozi non lo mostra", 0,
          len((c.get("/api/me/connettori", headers=chi(NEGOZIO)).json()
               or {}).get("connettori") or []))

    print("\n[3) la cassa si apre quando il plugin risponde]")
    prova("con la chiave ma senza prova la cassa e' chiusa", {"ok": False, "attiva": False},
          cassa(chiave, azione="preventivo", totale="50")[1])
    risponde["plugin"] = True
    c.post(f"/api/woo/prova/{cid}", headers=chi(NEGOZIO))
    prova("dopo «Prova il collegamento» e' aperta", True,
          cassa(chiave, azione="preventivo", totale="50")[1].get("attiva"))

    print("\n[4) il tetto di chi ha comprato da solo]")
    crea = lambda n, tot: cassa(chiave, azione="crea", woo_ordine=str(n), totale=tot)[0]
    # 409 = nessuno vende sats (nel cartone non c'e' nessuno), 429 = il freno
    prova("500 passa, 500,01 no", (409, 429), (crea(1, "500"), crea(2, "500.01")))
    ordine(cid, 100, 40_000, "garanzia", rilascio_il=1)
    prova("con 400 in garanzia ne restano 100", (409, 429), (crea(3, "100"), crea(4, "100.01")))
    ordine(cid, 101, 90_000, "rilasciato")
    prova("un ordine riuscito alza il tetto", [400, 1400], pagina(NEGOZIO)["siti"][0]["plugin"]["tetto"])
    ordine(cid, 102, 900_000, "rilasciato")
    prova("...ma da solo si ferma a 2.500", 2500, pagina(NEGOZIO)["siti"][0]["plugin"]["tetto"][1])

    print("\n[5) il freno dei moderatori]")
    staff(f"{NEGOZIO} ferma")
    prova("fermato: la cassa e' chiusa", False,
          cassa(chiave, azione="preventivo", totale="50")[1].get("attiva"))
    asyncio.run(SRV.woo_cassa_giro())
    prova("...e i sats con la garanzia finita restano dove sono", [("garanzia",)],
          sql("SELECT stato FROM woo_pagamenti WHERE woo_ordine='100'"))
    sql("UPDATE woo_pagamenti SET stato='rilasciato' WHERE woo_ordine='100'")
    sql("UPDATE woo_plugin SET ultimo_ok=0 WHERE connettore_id=?", cid)
    prova("...scollega, e ricomprando non riparte (ne' quel sito ne' un altro)",
          (200, 400, 400, 1),
          (c.post(f"/api/me/connettori/{cid}/scollega", headers=chi(NEGOZIO)).status_code,
           compra("bottega.example")[0], compra("bottega2.example")[0], len(fatture)))
    staff(f"{NEGOZIO} riparti")
    prova("«riparti» lo riapre anche da scollegato, e l'anno e' ancora suo",
          (200, {"attivo": True}), compra("bottega.example"))
    s = pagina(NEGOZIO)["siti"][0]
    cid, chiave = s["id"], s["plugin"]["chiave"]
    f = compra("bottega2.example")[1]
    staff(f"{NEGOZIO} ferma")
    prova("una fattura gia' aperta, pagata da fermo, non accende niente e lo staff lo sa",
          ("pagato", 1, True), (paga(f), len(pagina(NEGOZIO)["siti"]),
                                any("è chiuso" in t for t in admin)))
    staff(f"{NEGOZIO} riparti")
    c.post(f"/api/woo/prova/{cid}", headers=chi(NEGOZIO))
    ordine(cid, 200, 1_000, "garanzia", rilascio_il=1)
    asyncio.run(SRV.woo_cassa_giro())
    prova("...ripartito, la garanzia finita arriva al negozio una volta",
          ([("rilasciato",)], [(10_000,)]),
          (sql("SELECT stato FROM woo_pagamenti WHERE woo_ordine='200'"),
           sql("SELECT sats FROM salvadanaio_movimenti WHERE tg_id=?", NEGOZIO)))
    staff(f"{NEGOZIO} cassa")
    prova("un moderatore che lo ammette toglie il tetto", [],
          pagina(NEGOZIO)["siti"][0]["plugin"]["tetto"])

    print("\n[6) nessun massimo per ordine, ma i grandi uno alla volta]")
    prova("un ordine da 3.000 € non lo ferma nessun tetto", 409, crea(300, "3000"))
    ordine(cid, 301, 30_000, "attesa")
    prova("...con un grande aperto il secondo aspetta, uno da 250 no", (429, 409),
          (crea(302, "300"), crea(303, "250")))
    adesso = int(time.time())
    sql("UPDATE woo_pagamenti SET stato='annullato', deciso_da=999, chiuso_il=? "
        "WHERE woo_ordine='301'", adesso - 60)
    prova("...annullato (anche da un moderatore), un'ora di pausa per i grandi", (429, 409),
          (crea(304, "300"), crea(305, "250")))
    sql("UPDATE woo_pagamenti SET chiuso_il=? WHERE woo_ordine='301'", adesso - 4000)
    prova("...passata l'ora si riprova", 409, crea(306, "300"))
    ordine(cid, 307, 30_000, "annullato", chiuso_il=adesso - 5000)
    prova("...due in un giorno: fino al giorno dopo", 429, crea(308, "300"))
    prova("«Ho pagato» non confermato: i moderatori dopo 2 ore per un grande, un giorno "
          "per gli altri", (7200, 86400),
          (SRV.woo_cassa_moderatori_s(25_001), SRV.woo_cassa_moderatori_s(25_000)))

    print("\n[6b) il sito comprato e il catalogo collegato]")
    vivi.update({"https://terzo.example", "https://quarto.example"})
    SRV.CONNETTORI_NEGOZIO_APERTI = SRV.CONNETTORI_NEGOZIO_PER_TUTTI = True

    async def buono(fonte, url, cred):
        return url, ""

    async def niente(*a, **k):
        return None
    SRV._prova_indirizzo_negozio, SRV._sync_uno = buono, niente

    def collega(sito, tg):
        r = c.post("/api/me/connettori", headers=chi(tg), json={
            "fonte": "woo", "url_negozio": sito, "consegna": "ritiro", "zona": "Pavia (PV)",
            "credenziali": {"consumer_key": "ck_finta", "consumer_secret": "cs_finta"}})
        return r.status_code, r.json()
    paga(compra("terzo.example", ALTRO)[1], ALTRO)
    prova("un altro si e' comprato il tuo sito senza mai provarlo: con le chiavi di "
          "WooCommerce te lo riprendi", (1, 200, 0),
          (len(pagina(ALTRO)["siti"]), collega("https://terzo.example", NEGOZIO)[0],
           len(pagina(ALTRO)["siti"])))
    paga(compra("quarto.example")[1])
    suo = lambda: [(s_["id"], s_["plugin"]["chiave"]) for s_ in pagina(NEGOZIO)["siti"]
                   if "quarto" in s_["url_negozio"]]
    prima = suo()
    prova("chi ha comprato e poi collega il catalogo tiene la sua riga e la sua chiave",
          (1, 200, True, [("attivo",)]),
          (len(prima), collega("https://quarto.example", NEGOZIO)[0], suo() == prima,
           sql("SELECT stato FROM connettori WHERE url_negozio LIKE '%quarto%'")))

    print("\n[7) chi la chiave l'aveva gia', su un database di prima]")
    con = SRV.db()
    for q in ("DELETE FROM woo_plugin", "DELETE FROM connettori", "DROP TABLE woo_canone",
              "DROP TABLE woo_acquisti", "ALTER TABLE woo_plugin DROP COLUMN fermo",
              "INSERT INTO connettori(id,tg_id,fonte,url_negozio,credenziali,stato,creato) "
              "VALUES(70,222,'woo','https://www.vecchio.example','plain:{}','attivo',1)",
              "INSERT INTO woo_plugin(connettore_id,segreto,creato,da_admin,solo_cassa,"
              "fidato) VALUES(70,'plain:brt_vecchio',1,999,1,1)"):
        con.execute(q)
    con.commit()
    con.close()
    p = pagina(NEGOZIO)["siti"][0]["plugin"]
    prova("la chiave e' la sua, gratis, senza tetto e senza conto",
          ("brt_vecchio", None, []), (p["chiave"], p["canone"], p["tetto"]))
    prova("...e la cassa e' aperta senza rifare la prova", True,
          cassa("brt_vecchio", azione="preventivo", totale="50")[1].get("attiva"))
    prova("...un altro non puo' comprargli il sito", 400,
          (vivi.add("https://www.vecchio.example"), compra("vecchio.example", ALTRO)[0])[1])

    print("\n[8) le controprove]")
    vero = SRV._woo_da_provare
    sql("UPDATE woo_plugin SET da_admin=0")
    prima = cassa("brt_vecchio", azione="preventivo", totale="50")[1].get("attiva")
    SRV._woo_da_provare = lambda *a: False
    prova("senza il giudice della prova la cassa si aprirebbe a un sito mai provato",
          (False, True), (prima, cassa("brt_vecchio", azione="preventivo",
                                       totale="50")[1].get("attiva")))
    SRV._woo_da_provare = vero
    SRV.WOO_ACQUISTO_LIBERO = False
    prova("a leva spenta la pagina non vende e nessuno compra", (False, 400),
          (pagina()["vendita"], compra("bottega2.example")[0]))

    print(f"\n  {casa.PASSATE} passate, {casa.FALLITE} fallite")
    return 1 if casa.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
