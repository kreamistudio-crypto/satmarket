# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI «$₿ARATTO: LA LIQUIDITA' BASTA?» (22 dic 2026, cantiere
sbaratto-liquidita, Andrea: «avere delle statistiche sull'utilizzo di
sbaratto, cioè quanta liquidità è necessaria») — il giro col SERVER VERO,
per HTTP (TestClient, la app vera):
- della cassa arrivano solo fascia, moneta ed esito; i moderatori no, le
  parole storte no, oltre i tetti si tace; con la leva spenta niente;
- nel database restano solo contatori, in memoria solo pseudonimi del giorno;
- una scrittura che non riesce non perde i colpi;
- il cassetto si apre solo ad Andrea e Alan (non ai moderatori), e degli
  acquisti dice importi e tempi solo da cinque in su, arrotondati, fino a ieri;
- la copertura di adesso: intervalli e salvadanai, cifra per cifra, e i
  nomi per la riga «Adesso mancano…» del salvadanaio;
- l'avviso ai moderatori: da tre persone in su, una volta ogni sei ore,
  senza dire chi;
- «i salvadanai sono vuoti» a chi vende anche quando in cassa non c'e'
  nessuna offerta, coi tetti di sempre;
- il paracadute del salvadanaio guarda il prezzo di adesso (#72): sotto la
  soglia niente offerte ne' acquisti nuovi, e chi sta gia' pagando finisce.

USO:  python collaudo_sbaratto_liquidita.py
"""
import asyncio
import json
import re
import time

import collaudo_lnbits_muto as banco
from collaudo_lnbits_muto import come, prova


def mezzogiorno():
    """L'OROLOGIO FINTO: le prove girano sempre da mezzogiorno di oggi (UTC).
    «Ieri» e «oggi» qui contano, e vicino a mezzanotte un acquisto di ieri
    finirebbe oggi."""
    vero = time.time
    partenza = vero()
    base = partenza // 86400 * 86400 + 43200
    time.time = lambda: base + (vero() - partenza)


def main():
    print("=" * 58)
    print("  $₿ARATTO: LA LIQUIDITA' BASTA? — il giro vero")
    print("=" * 58)
    mezzogiorno()
    banco.avvio()
    SRV = banco.SRV
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    SRV.ADMIN_IDS = [999, 888]          # 888: un moderatore e basta
    SRV.P2P_STATISTICHE_IDS = [999]
    SRV.via_euro_ammesso = lambda uid: uid != 555
    SRV.cambio_noto_ora = lambda *a: 100_000.0      # 1.000 sats = 1 euro

    async def tariffa_finta():
        return 2
    SRV.onchain_mempool_tariffa = tariffa_finta

    def cassa(chi, **corpo):
        come(chi, admin=chi in (999, 888))
        d = dict({"fascia": 50, "esito": "no", "moneta": "EUR"}, **corpo)
        # a mano: `json=` di httpx rifiuta l'infinito, un telefono storto no
        r = c.post("/api/sbaratto/cassa", content=json.dumps(d))
        return r.status_code, r.json()

    def leggi(chi=999):
        come(chi, admin=chi in (999, 888))
        r = c.get("/api/admin/sbaratto")
        return r.status_code, (r.json() if r.status_code == 200 else None)

    # ---- 1) chi vede il cassetto ------------------------------------------
    print("\n[il cassetto e' solo degli amministratori]")
    prova("un utente: 403", 403, leggi(111)[0])
    prova("un moderatore che non sta fra gli amministratori: 403", 403, leggi(888)[0])
    codice, d = leggi()
    prova("l'amministratore, prima di ogni cassa: si apre, tutto a zero",
          (200, "", {"si": 0, "altra": 0, "poco": 0, "no": 0}, 0, None),
          (codice, d["dal"], d["periodi"]["7"]["casse"]["totale"],
           d["periodi"]["0"]["acquisti"]["conclusi"], d["periodi"]["0"]["acquisti"]["sats"]))
    prova("...e senza il libro degli ordini la copertura e' «non si sa»", None, d["copertura"])

    # ---- 2) le casse ------------------------------------------------------
    print("\n[le casse: solo fascia, moneta ed esito]")
    prova("una cassa senza offerta si conta", (200, {"ok": True}), cassa(111))
    cassa(222)
    cassa(111, fascia=100, esito="si", moneta="xmr")
    cassa(111, fascia=0, esito="altra")                 # oltre 500 euro
    cassa(999), cassa(888), cassa(555)                  # moderatori, e chi non ha $₿aratto
    for storta in ({"esito": "forse"}, {"moneta": "<b>"}, {"fascia": 30}, {"fascia": -5},
                   {"fascia": [1]}, {"fascia": "50"}, {"fascia": None}, {"fascia": False}):
        prova(f"una cassa storta ({storta}) risponde uguale", (200, {"ok": True}),
              cassa(333, **storta))
    # (28 dic 2026, #122) «Infinity» e «NaN» non sono JSON: nessun telefono li
    # manda (`JSON.stringify` scrive null), e sono un corpo rotto per tutte le
    # rotte (`numeri_veri`). Nemmeno loro si contano: lo dice «contate quattro»
    for n in (float("inf"), float("nan")):
        prova(f"...e un numero che non e' un numero ({n}) e' una richiesta malformata",
              (400, {"detail": "Richiesta malformata"}), cassa(333, fascia=n))
    SRV.SBARATTO_CONTA_CASSE = False
    cassa(111)
    SRV.SBARATTO_CONTA_CASSE = True
    SRV.VIA_EURO_MAX_EURO = 100
    cassa(111, fascia=250), cassa(111, fascia=0)
    prova("col tetto a 100 € la fascia 50-100 vale, quelle sopra no", [True, False, False],
          [SRV.sbaratto_fascia_buona(f, 100) for f in (100, 250, 0)])
    SRV.VIA_EURO_MAX_EURO = 0
    prova("in memoria nessun id: solo contatori e pseudonimi del giorno", [], [
        x for x in ("111", "222") if x in repr(SRV._sbaratto_casse["conti"])
        or f"sbaratto_cassa:{x}" in SRV._SECCHI])
    prova("fin qui il database non e' stato toccato", [], [
        r[0] for r in SRV.db().execute("SELECT name FROM sqlite_master WHERE name='sbaratto_casse'")])
    _, d = leggi()
    casse = d["periodi"]["7"]["casse"]
    prova("contate quattro: due «niente», una trovata, una in un'altra moneta",
          {"si": 1, "altra": 1, "poco": 0, "no": 2}, casse["totale"])
    prova("...per cifra", [(50, 2), (100, 1), (0, 1)],
          [(x["fascia"], x["si"] + x["altra"] + x["poco"] + x["no"]) for x in casse["fasce"]])
    prova("...per moneta voluta", [("EUR", 3), ("XMR", 1)],
          [(x["moneta"], x["si"] + x["altra"] + x["poco"] + x["no"]) for x in casse["monete"]])
    con = SRV.db()
    prova("la tabella ha solo giorno, fascia, moneta, esito e quanti",
          ["giorno", "fascia", "moneta", "esito", "n"],
          [r[1] for r in con.execute("PRAGMA table_info(sbaratto_casse)")])
    prova("...e una seconda lettura non riscrive niente", 4,
          (leggi(), con.execute("SELECT SUM(n) FROM sbaratto_casse").fetchone()[0])[1])

    print("\n[il giorno dopo, i tetti, il disco che non scrive]")
    vero, ieri = SRV._giorno, SRV._sbaratto_chi(SRV._sbaratto_casse, 111)
    SRV._giorno = lambda *a: "2099-01-01"
    asyncio.run(SRV._giro_casse_sbaratto())
    prova("a mezzanotte, al primo battito, lo pseudonimo di ieri non vale piu'",
          (True, "2099-01-01"),
          (SRV._sbaratto_chi(SRV._sbaratto_casse, 111) != ieri, SRV._sbaratto_casse["giorno"]))
    cassa(111)
    prova("...e il giorno nuovo ha i suoi contatori", 1,
          SRV._sbaratto_casse["conti"].get(("2099-01-01", 50, "EUR", "no")))
    SRV._giorno = vero
    SRV._sbaratto_casse["conti"].clear()
    for i in range(60):
        cassa(444)
    prova("una persona (o uno script) non passa il suo tetto del giorno",
          SRV.SBARATTO_CASSE_PERSONA, sum(SRV._sbaratto_casse["conti"].values()))
    scrive = SRV._sbaratto_casse_scrivi

    def rotto(conti):
        raise OSError("disco pieno")
    SRV._sbaratto_casse_scrivi = rotto
    asyncio.run(SRV._giro_casse_sbaratto())
    prova("se il disco non scrive i colpi restano in memoria",
          SRV.SBARATTO_CASSE_PERSONA, sum(SRV._sbaratto_casse["conti"].values()))
    SRV._sbaratto_casse_scrivi = scrive
    asyncio.run(SRV._giro_casse_sbaratto())
    prova("...e il battito dopo li scrive tutti, una volta sola",
          (0, 4 + SRV.SBARATTO_CASSE_PERSONA),
          (len(SRV._sbaratto_casse["conti"]),
           con.execute("SELECT SUM(n) FROM sbaratto_casse").fetchone()[0]))
    SRV._SECCHI["sbaratto_cassa:tutti"] = [time.time(), SRV.SBARATTO_CASSE_TUTTI]
    cassa(446)
    prova("oltre il tetto di tutti insieme si tace", 0, len(SRV._sbaratto_casse["conti"]))
    SRV._SECCHI.pop("sbaratto_cassa:tutti")

    print("\n[l'avviso ai moderatori]")
    detti = []

    async def ai_moderatori(testo, *a, **k):
        detti.append((testo, k.get("argomento")))
    SRV.notifica_admin = ai_moderatori

    def giro(quando=None):
        return asyncio.run(SRV._avvisa_sbaratto_senza(int(quando or time.time())))
    SRV._sbaratto_casse["senza"] = set()
    cassa(601), cassa(601), cassa(601, fascia=0)
    cassa(602, fascia=10, esito="poco", moneta="XMR")
    cassa(603, esito="si")
    cassa(604, esito="altra")
    prova("due persone senza offerta (e altre che l'hanno trovata): si tace",
          (False, []), (giro(), detti))
    cassa(605)
    prova("la terza: un avviso, nella stanza della liquidità", (True, 1, "liquidita"),
          (giro(), len(detti), detti[0][1] if detti else None))
    testo = detti[0][0] if detti else ""
    prova("...con quante persone, monete e cifre", True, all(x in testo for x in (
        "oggi 3 persone", "euro, Monero", "fino a 10 €, 25–50 €, oltre 500 €")))
    # senza il sale e gli pseudonimi, che sono caratteri a caso: «605» ci
    # capitava dentro da solo, circa una volta su settanta (29 dic 2026)
    memoria = {k: v for k, v in SRV._sbaratto_casse.items() if k != "sale"}
    prova("...nemmeno in memoria", False,
          "605" in re.sub(r"\b[0-9a-f]{20}\b", "", repr(memoria)))
    prova("...e senza dire chi", [], [x for x in ("601", "602", "605") if x in testo])
    for chi in (606, 607, 608):
        cassa(chi)
    prova("altre tre subito dopo: niente, per sei ore", (False, 1), (giro(), len(detti)))
    fra_poco = time.time() + SRV.SBARATTO_SENZA_PAUSA_S + 1
    vero = SRV._giorno
    SRV._giorno = lambda *a: SRV._sbaratto_casse["giorno"]
    prova("...passate le sei ore partono, e dicono tutti quelli di oggi", (True, 2, True),
          (giro(fra_poco), len(detti), "oggi 6 persone" in detti[-1][0]))
    cassa(609), cassa(610)
    prova("...ma senza tre persone NUOVE non si ripete", (False, 2),
          (giro(fra_poco + SRV.SBARATTO_SENZA_PAUSA_S + 1), len(detti)))
    SRV._giorno = vero
    for chi in (616, 617, 618):
        cassa(chi)
    prova("...ma non il giorno dopo: non sarebbe piu' «oggi»", (False, 2),
          (giro(time.time() + 86400), len(detti)))
    asyncio.run(SRV._giro_casse_sbaratto())

    # ---- 2 bis) il messaggio a chi ha il salvadanaio -----------------------
    print("\n[«i salvadanai sono vuoti» anche quando non c'e' nessuna offerta]")
    prova("i sats che mancano di sicuro: il capo basso della fascia, 10 € nella prima",
          [10_000, 10_000, 50_000, 500_000, 0],
          [SRV.sbaratto_domanda_sats(f, e) for f, e in (
              (10, 1e5), (25, 1e5), (100, 1e5), (0, 1e5), (50, 0))])
    vuoti = []

    async def a_chi_vende(tg, testo, *a, **k):
        vuoti.append((tg, testo))
    SRV.notifica, notifica_vera = a_chi_vende, SRV.notifica
    SRV.salvadanaio_attivo = lambda: True
    SRV.salvadanaio_chi_vende = lambda tg: True
    SRV._P2P_INFO["fee"] = 0.006
    SRV._tabelle_salvadanaio(con)
    SRV._tabelle_riacquisto(con)
    for tg in (222, 333, 701):
        con.execute("INSERT INTO salvadanaio_conti(tg_id, acceso, metodi, recapiti) VALUES(?,1,?,?)",
                    (tg, '["SEPA Instant"]', '{"SEPA Instant": "IT60X0542811101000000123456"}'))
    con.execute("INSERT INTO salvadanaio_movimenti(tg_id, sats, tipo, rif) "
                "VALUES(333, 40000, 'versato', 'v')")
    con.commit()

    def riparti():
        SRV._riacquisto_freno["domanda"] = 0
        con.execute("UPDATE salvadanaio_conti SET domanda_ultimo=0")
        con.commit()
        vuoti.clear()
    riparti()
    for esito in ("si", "altra", "poco"):
        cassa(701, fascia=100, esito=esito)
    cassa(999, fascia=100), cassa(702, fascia=0), cassa(702, fascia=100, moneta="XMR")
    prova("trovata, in un'altra moneta, solo per cifre piu' grandi, un moderatore, chi paga in Monero, "
          "oltre il tetto del salvadanaio: nessuno riceve niente", [], vuoti)
    cassa(701, fascia=50)
    prova("un salvadanaio con 40.000 sats copre da 25 €: non si scrive «sono vuoti»", [], vuoti)
    prova("nessuna offerta, da 50 €: lo sa chi ha il salvadanaio, non chi compra",
          ((200, {"ok": True}), [222, 333], {SRV.TESTO_DOMANDA_NESSUNA}),
          (cassa(701, fascia=100), sorted(tg for tg, _t in vuoti), {t for _tg, t in vuoti}))
    cassa(703, fascia=100)
    SRV._riacquisto_freno["domanda"] = 0
    cassa(704, fascia=100)
    prova("...una volta ogni mezz'ora, e una al giorno a testa: il secondo giro "
          "raggiunge solo chi prima comprava", [222, 333, 701], sorted(tg for tg, _t in vuoti))
    riparti()
    ora_vera = time.time
    time.time = lambda: ora_vera() + 10 * 3600      # le 22 UTC: a Roma le 23, o mezzanotte
    cassa(707, fascia=100)
    time.time = ora_vera
    prova("...di notte non parte, e non consuma ne' il giro ne' l'avviso del giorno", ([], 0, 0),
          (vuoti, SRV._riacquisto_freno["domanda"],
           con.execute("SELECT MAX(domanda_ultimo) FROM salvadanaio_conti").fetchone()[0]))
    prova("...dalle 8 alle 23 di Roma, d'inverno e d'estate", [False, True, True, False, True],
          [SRV.domanda_di_giorno(t) for t in (
              1798095599, 1798095600, 1798149599, 1798149600, 1782885600)])
    con.execute("UPDATE salvadanaio_conti SET acceso=0 WHERE tg_id=333")
    con.commit()
    cassa(708, fascia=100)
    prova("...chi l'ha spento non riceve niente", [222, 701], sorted(tg for tg, _t in vuoti))
    con.execute("UPDATE salvadanaio_conti SET acceso=1")
    con.execute("UPDATE salvadanaio_conti SET para_fermo=1, para_su=5 WHERE tg_id=222")
    con.execute("UPDATE salvadanaio_conti SET metodi='[\"TWINT\"]', "
                "recapiti='{\"TWINT\": \"+41791234567\"}' WHERE tg_id=333")
    riparti()
    cassa(709, fascia=100)
    prova("...ne' chi e' in pausa col paracadute, ne' chi prende solo franchi", [701],
          sorted(tg for tg, _t in vuoti))
    # (23 dic 2026, #64) IL PARACADUTE A PREZZO, dalla rotta vera
    SRV.salvadanaio_per = lambda tg: True
    SRV.salvadanaio_metodi_ammessi = lambda tg=0: ["SEPA Instant"]

    def salva(para):
        come(222)
        r = c.post("/api/salvadanaio/impostazioni", json=dict(
            {"premio": 10, "metodi": ["SEPA Instant"],
             "recapiti": {"SEPA Instant": "IT60X0542811101000000123456"}}, paracadute=para))
        p = r.json().get("paracadute") or {}
        return r.status_code, p.get("prezzo"), p.get("su"), p.get("giu"), p.get("fermo")
    prova("a prezzo: «Non vendere sotto 90.000 €» con BTC a 100.000 vende, e un'app di prima "
          "non lo cancella", [(200, 90_000, 0, 0, False)] * 2,
          [salva({"su": 0, "giu": 0, "prezzo": 90_000}), salva({"su": 0, "giu": 0})])
    prova("...sopra il prezzo di adesso e' fermo da subito; una percentuale lo sostituisce",
          [(200, 110_000, 0, 0, True), (200, 0, 0, 15, False)],
          [salva({"su": 0, "giu": 0, "prezzo": 110_000}), salva({"su": 0, "giu": 15})])
    salva({"su": 0, "giu": 0, "prezzo": 110_000})
    riparti()
    cassa(710, fascia=100)
    prova("...e chi e' fermo a prezzo non riceve «sono vuoti»", False, 222 in [tg for tg, _t in vuoti])
    # (23 dic 2026, #72) IL PREZZO DI ADESSO, dalle rotte vere: con BTC che
    # balla sulla soglia la pausa non arriva mai (`para_fermo` resta 0), ma
    # sotto la cifra non si vende. Vende 333, compra 111
    con.execute("INSERT INTO salvadanaio_movimenti(tg_id, sats, tipo, rif) "
                "VALUES(333, 900000, 'versato', 'v72')")
    con.execute("UPDATE salvadanaio_conti SET metodi='[\"SEPA Instant\"]', premio=0, "
                "recapiti='{\"SEPA Instant\": \"IT60X0542811101000000123456\"}' WHERE tg_id=333")
    con.commit()
    conto = con.execute("SELECT id FROM salvadanaio_conti WHERE tg_id=333").fetchone()[0]
    oggetto = banco.semina()[0]
    veri = SRV.giroconto_attivo, SRV.cassaforte_nuova, SRV.crea_invoice_escrow, SRV.cambio_noto_ora
    fatture = []

    async def fattura(sats, memo, **k):
        fatture.append(sats)
        return {"payment_request": f"lnbc72n{len(fatture)}", "payment_hash": f"h72-{len(fatture)}"}
    SRV.giroconto_attivo = lambda: True
    SRV.cassaforte_nuova = lambda: SRV.CASSAFORTE_NODO
    SRV.crea_invoice_escrow = fattura

    def btc(euro):
        SRV.cambio_noto_ora = lambda *a: float(euro)

    def para(prezzo=0, giu=0):
        con.execute("UPDATE salvadanaio_conti SET para_fermo=0, para_su=0, para_giu=?, para_prezzo=?, "
                    "para_partenza=? WHERE id=?", (giu, prezzo, 100_000 if giu else 0, conto))
        con.commit()

    def in_vendita():
        """Lightning e on-chain."""
        return [conto in [o["conto"] for o in giro] for giro in (
            SRV.salvadanaio_offerte(con, 111, 0.006), SRV.salvadanaio_oc_offerte(con, 111, 0.006, 2))]

    def euro():
        return SRV.salvadanaio_euro(50_000, 0.006, 0, SRV.cambio_noto_ora(), cent=True)

    def compra():
        come(111)
        r = c.post("/api/orders", json={
            "annuncio_id": oggetto, "quantita": 1, "consegna": "ritiro", "metodo": "giroconto",
            "sats_giroconto": 50_000, "salvadanaio": conto, "metodo_euro": "SEPA Instant", "euro": euro()})
        return r.status_code, r.json().get("detail", "")

    def compra_oc():
        try:
            return 200, SRV.salvadanaio_oc_prepara(con, conto, 111, 50_000, euro(), "SEPA Instant",
                                                   0.006, 500, SRV.cambio_noto_ora)["sats"]
        except SRV.HTTPException as e:
            return e.status_code, e.detail

    def acquisti():
        return [tuple(r) for r in con.execute(
            "SELECT o.stato, i.stato FROM salvadanaio_impegni i JOIN ordini o ON o.id=i.ordine_id "
            "WHERE i.venditore_tg=333 ORDER BY i.id")]
    vendibili, SRV.salvadanaio_oc_vendibili = SRV.salvadanaio_oc_vendibili, lambda con, tg: 900_000
    no = (409, "Questa offerta non c'è più: riprova")
    para(prezzo=90_000)
    prova("ADESSO: BTC sopra «Non vendere sotto 90.000 €»: e' in vendita e si compra, Lightning e on-chain",
          ([True, True], (200, ""), (200, 50_000), [("creato", "attesa")]),
          (in_vendita(), compra(), compra_oc(), acquisti()))
    btc(89_999)
    prova("...sotto, a pausa non ancora scattata: niente offerta e niente acquisto, da subito",
          ([False, False], no, no, 0), (in_vendita(), compra(), compra_oc(), con.execute(
              "SELECT para_fermo FROM salvadanaio_conti WHERE id=?", (conto,)).fetchone()[0]))
    prova("...e chi aveva gia' un acquisto aperto se lo tiene, coi suoi sats bloccati e senza una "
          "fattura nuova", ([("creato", "attesa")], 1), (acquisti(), len(fatture)))
    btc(90_000)
    prova("...al filo si vende di nuovo, e l'acquisto rifatto prende il posto di quello di prima",
          ([True, True], (200, ""), [("annullato", "liberato"), ("creato", "attesa")]),
          (in_vendita(), compra(), acquisti()))
    btc(80_000)
    pagati = []

    async def paga(imp_id):
        pagati.append(imp_id)
        return True
    paga_vera, SRV._salvadanaio_paga = SRV._salvadanaio_paga, paga
    imp, oid = con.execute("SELECT id, ordine_id FROM salvadanaio_impegni WHERE stato='attesa'").fetchone()
    come(111)
    inviato = c.post(f"/api/salvadanaio/inviato/{oid}", json={}).status_code
    come(333)
    ricevuto = c.post(f"/api/salvadanaio/ricevuto/{imp}").status_code
    prova("CHI STA GIA' PAGANDO finisce, con BTC molto sotto: «Ho inviato», «Ho ricevuto», i sats escono",
          (200, 200, [imp]), (inviato, ricevuto, pagati))
    para(giu=10)
    btc(89_999)
    sotto = in_vendita(), compra_oc()
    btc(90_000)
    prova("...lo stesso con la percentuale: oltre il 10% no, al filo si'",
          (([False, False], no), [True, True]), (sotto, in_vendita()))
    SRV._salvadanaio_paga, SRV.salvadanaio_oc_vendibili = paga_vera, vendibili
    SRV.giroconto_attivo, SRV.cassaforte_nuova, SRV.crea_invoice_escrow, SRV.cambio_noto_ora = veri
    con.execute("DELETE FROM salvadanaio_impegni")
    con.commit()
    riparti()
    SRV.SALVADANAIO_AVVISO_DOMANDA = False
    cassa(705, fascia=100)
    SRV.SALVADANAIO_AVVISO_DOMANDA = True
    prova("...con la sua leva spenta, niente", [], vuoti)

    async def rotta(*a, **k):
        raise RuntimeError("telegram giu'")
    SRV.notifica = rotta
    prova("se il messaggio non parte, a chi compra non arriva un errore",
          (200, {"ok": True}), cassa(706, fascia=100))
    SRV.notifica = notifica_vera
    con.execute("DELETE FROM salvadanaio_movimenti WHERE rif='v'")
    con.execute("DELETE FROM salvadanaio_conti")
    con.commit()
    asyncio.run(SRV._giro_casse_sbaratto())

    # ---- 3) gli acquisti --------------------------------------------------
    print("\n[gli acquisti: somme, mai di uno solo]")
    ora = int(time.time())
    SRV._tabelle_salvadanaio(con)
    SRV._tabelle_salvadanaio_oc(con)
    SRV._tabella_via_euro(con)
    SRV._p2p_onchain_prepara(con)

    def impegno(n, chi, sats, stato="pagato", fiat="EUR", parte=1, giorni=1):
        nato = ora - giorni * 86400
        con.execute(
            "INSERT INTO salvadanaio_impegni(ordine_id, venditore_tg, compratore_tg, sats, "
            "commissione, euro, fiat, metodo, recapito, stato, creato, confermato_il, chiuso_il"
            + (", parte" if parte > 1 else "") + ") VALUES(?,222,?,?,0,1,?,'SEPA Instant','x',?,?,?,?"
            + (",?" if parte > 1 else "") + ")",
            (n, chi, sats, fiat, stato, nato, nato + 600 if stato == "pagato" else 0, nato + 900)
            + ((parte,) if parte > 1 else ()))
        con.commit()
    for i in range(4):
        impegno(9001 + i, 111, 12_345)
    impegno(9010, 999, 777_777)                       # la prova di un moderatore
    impegno(9011, 111, 50_000, stato="liberato")
    impegno(9012, 111, 50_000, stato="inviato")
    # il quinto, ma di oggi: gli importi restano muti fino a domani
    impegno(9013, 111, 12_345, giorni=0)
    a = leggi()[1]["periodi"]["7"]["acquisti"]
    prova("cinque conclusi, uno oggi: il numero si', importi e tempi no",
          (5, 1, 1, None, None, None),
          (a["conclusi"], a["caduti"], a["in_corso"], a["sats"], a["sats_tipico"],
           a["secondi_tipico"]))
    # il quinto arriva dal libro P2P, il sesto e' di un mese e mezzo fa
    annuncio = banco.semina()[0]
    come(111)
    oid = banco.ordine_pagato(annuncio)
    con.execute("INSERT INTO via_euro_scambi VALUES('ord-1', 111, ?, ?)", (oid, ora - 87600))
    colonne = {r[1] for r in con.execute("PRAGMA table_info(p2p_esiti)")}
    riga = {"tg_id": 111, "ordine": "ord-1", "giro": 1, "esito": "completato",
            "quando": ora - 86400, "ruolo": "compra", "dettaglio": ""}
    riga = {k: v for k, v in riga.items() if k in colonne}
    con.execute(f"INSERT INTO p2p_esiti({','.join(riga)}) VALUES({','.join('?' * len(riga))})",
                tuple(riga.values()))
    con.commit()
    impegno(9020, 111, 12_345, fiat="USDT", giorni=45)
    per = leggi()[1]["periodi"]
    a = per["7"]["acquisti"]
    prova("dal quinto di ieri si vedono, e quello di oggi non li muove, con due cifre buone (99.380 → 99.000)",
          (6, 99_000, 12_000, 600),
          (a["conclusi"], a["sats"], a["sats_tipico"], a["secondi_tipico"]))
    prova("...e da sempre c'e' anche quello vecchio, con la sua moneta",
          (7, [{"moneta": "EUR", "n": 6}, {"moneta": "USDT", "n": 1}]),
          (per["0"]["acquisti"]["conclusi"], per["0"]["acquisti"]["monete"]))
    prova("...ma i suoi importi tacciono: uno in piu' si leggerebbe per differenza",
          (None, None, None, 0), tuple(per["0"]["acquisti"][k] for k in
                                       ("sats", "sats_tipico", "secondi_tipico", "sommati")))
    tanti = [{"quando": 0, "secondi": 60, "sats": 1000, "esito": "concluso", "moneta": "EUR"}] * 10
    prova("...con zero in piu', o almeno cinque, si dicono", [None, 5000, 10_000], [
        SRV.sbaratto_acquisti_di(tanti[:n], 0, 86400, 5)["sats"] for n in (9, 5, 10)])
    testo = json.dumps(per)
    prova("nella risposta nessun id, nessun ordine, nessuna cifra esatta", [],
          [x for x in ("111", "222", "9001", "12345", "ord-1", "777777") if x in testo])
    con.execute("INSERT INTO p2p_onchain_ordini(ordine, lato, maker_id, ricevente_id, prezzo_sats,"
                " importo_sats, euro_cent, stato, preso_il, chiuso_il, scade, creato, aggiornato,"
                " via_euro_ordine) VALUES('oc-1','sell',222,111,20000,20000,2000,'rilasciato',"
                "?,?,?,?,?,9)", (ora - 3000, ora - 2400, ora, ora - 3000, ora))
    con.commit()
    prova("un acquisto on-chain del P2P si conta anche lui", 7,
          leggi()[1]["periodi"]["7"]["acquisti"]["conclusi"])

    # ---- 4) la copertura --------------------------------------------------
    print("\n[cosa si puo' pagare adesso]")

    def ordine(ident, capi, premio, metodo, fiat="EUR", stato="pending"):
        return {"kind": 38383, "created_at": ora, "tags": [
            ["d", ident], ["k", "sell"], ["s", stato], ["f", fiat], ["amt", "0"],
            ["fa", *[str(x) for x in capi]], ["pm", metodo], ["premium", str(premio)],
            ["expires_at", str(ora + 3600)]]}
    libro = [ordine("a", (20, 120), 3, "SEPA Instant"),
             ordine("b", (60, 300), 8, "Satispay"),
             ordine("c", (40,), 0, "Revolut"),                       # cifra fissa: fuori
             ordine("d", (5, 900), 0, "Revolut", stato="canceled")]  # ritirato: fuori
    SRV._P2P_FOTO.update(quando=ora, eventi=libro, ultimi={
        i: e for i, e in enumerate(libro)}, visto=ora)
    SRV._P2P_INFO["fee"] = 0.006
    cop = leggi()[1]["copertura"]
    eur = next((m for m in cop or [] if m["moneta"] == "EUR"), None)
    cifre = {x["euro"]: x["costo"] for x in (eur or {}).get("cifre", [])}
    prova("due offerte in euro, coi loro metodi", (2, ["SEPA Instant", "Satispay"]),
          ((eur or {}).get("offerte"), (eur or {}).get("metodi")))
    prova("10 € e 500 € non li copre nessuno, 25-250 si'",
          (None, True, True, True, True, None),
          (cifre.get(10), bool(cifre.get(25)), bool(cifre.get(50)), bool(cifre.get(100)),
           bool(cifre.get(250)), cifre.get(500)))
    prova("dove ci sono tutt'e due vince la piu' economica", True,
          cifre.get(100) == cifre.get(25) < cifre.get(250))
    SRV._sbaratto_coperti["quando"] = 0
    prova("per il salvadanaio: solo i nomi di quel che si accetta adesso",
          {"metodi": ["SEPA Instant", "Satispay"], "monete": ["EUR"]},
          asyncio.run(SRV.sbaratto_coperti(111)))
    SRV._P2P_FOTO["eventi"] = []
    prova("...tenuti un minuto", ["EUR"], asyncio.run(SRV.sbaratto_coperti(111))["monete"])
    SRV._sbaratto_coperti["quando"] = 0
    prova("...nessuna offerta e' una lista vuota (manca tutto), non «non si sa»",
          {"metodi": [], "monete": []}, asyncio.run(SRV.sbaratto_coperti(111)))
    SRV._P2P_FOTO["quando"] = ora - SRV.SBARATTO_FOTO_VECCHIA_S - 60
    SRV._sbaratto_coperti["quando"] = 0
    prova("...col libro vecchio non si sa, e la riga non c'e'", None,
          asyncio.run(SRV.sbaratto_coperti(111)))
    prova("un libro vecchio: meglio «non si sa»", None, leggi()[1]["copertura"])
    con.close()

    print("\n" + "=" * 58)
    print(f"  passate: {banco.PASSATE} · fallite: {banco.FALLITE}")
    print("=" * 58)
    raise SystemExit(1 if banco.FALLITE else 0)


if __name__ == "__main__":
    main()
