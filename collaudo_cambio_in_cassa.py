# -*- coding: utf-8 -*-
"""
IL CAMBIO CHE SI MUOVE FRA LA CASSA E «CONTINUA» (23 dic 2026, cantiere
cambio-scende) — $₿aratto in Lightning, con le rotte VERE.

Un prezzo in euro vale in sats quel che dice il cambio di adesso. La cassa
fa il conto al preventivo, l'ordine nasce qualche secondo dopo: se bitcoin
nel frattempo scende, il prezzo in sats e' salito, e la cifra che il
telefono manda non basta piu'. Le domande, per un articolo solo, un
carrello e un carrello con due negozi, con e senza lo sconto di chi vende:
  · dal salvadanaio si compra lo stesso, per la stessa cifra in euro; chi
    vende l'oggetto riceve il prezzo di adesso, meno al massimo lo sconto
    che offre; la somma degli ordini e' la fattura e sono i sats bloccati
    a chi li vende;
  · chi chiede molto meno resta un no, e se gli euro non bastano piu' a chi
    vende i sats e' un no anche quello;
  · dal libro P2P i sats li dice Mostro, col margine che il telefono ha gia'
    messo negli euro: si muovono col cambio, e la presa vale.

USO:  python collaudo_cambio_in_cassa.py
"""
import sys
import time

import collaudo_carrello_piu_negozi as banco

prova = banco.prova
CAMBIO, FEE, PREMIO = 50_000.0, 0.03, 12
ALAN = 888          # vende i sats, dal salvadanaio o dal libro P2P
MOSSE = (0, -0.0005, -0.003, -0.012, 0.0005, 0.003, 0.012)


def main():
    print("=" * 58)
    print("  IL CAMBIO CHE SI MUOVE FRA LA CASSA E «CONTINUA»")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV

    def cambio(quanto):
        banco.CAMBIO = quanto
        SRV._cambio_cache["valori"]["eur"] = quanto
        SRV._cambio_cache["quando"] = time.time()

    def sql(q, *a):
        con = SRV.db()
        try:
            r = [tuple(x) for x in con.execute(q, a).fetchall()]
            con.commit()
            return r
        finally:
            con.close()

    async def premio(_oid):
        return PREMIO
    SRV._premio_ordine_p2p_fresco = premio
    SRV._fee_p2p_ora = lambda: FEE
    SRV.salvadanaio_attivo = lambda: True
    SRV.SALVADANAIO_DALL_ORDINE = False
    SRV.SALVADANAIO_SOLO_ADMIN = False
    SRV.salvadanaio_troppi_annulli = lambda *a: False
    SRV.FRENI["ordine"] = SRV.FRENI["ordini"] = (10_000, 3600)
    cambio(CAMBIO)

    # Anna: una chitarra da 100 € e un tavolo da 60 €; una sedia in sats.
    # Bruno: un vinile da 40 €. Spedizione zero: qui contano i prezzi
    ids = banco.semina()
    sql("UPDATE annunci SET spedizione_sats=0, spedizione_eur=0")
    for titolo, euro in (("Maglietta", 100), ("Monstera", 60), ("Vinile", 40)):
        sql("UPDATE annunci SET valuta='eur', prezzo_eur=? WHERE id=?", euro, ids[titolo])
    sedia = sql("INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,categoria,"
                "zona,stato,creato,consegna,quantita,valuta,condizione,foto) VALUES(?,'Sedia',"
                "'x',80000,'Altro','Torino (TO)','attivo',1,'spedizione',3,'sats','buono',"
                "'[\"cosa.jpg\"]') RETURNING id", banco.ANNA)[0][0]
    ids["Sedia"] = sedia
    con = SRV.db()
    SRV._tabelle_salvadanaio(con)
    conto = con.execute(
        "INSERT INTO salvadanaio_conti(tg_id,premio,metodi,recapiti,acceso,creato) "
        "VALUES(?,?,'[\"Revolut\"]','{\"Revolut\":\"@alan\"}',1,1)", (ALAN, PREMIO)).lastrowid
    con.execute("INSERT INTO salvadanaio_movimenti(tg_id,sats,tipo,rif,creato) "
                "VALUES(?,5000000,'versamento','prova',1)", (ALAN,))
    con.commit()
    con.close()

    def conto_di(titoli):
        """(totale, massimo sconto) al cambio di adesso, dal preventivo vero."""
        p = banco.chiama(SRV.preventivo_ordine, {"righe": banco.righe(ids, *titoli)}
                         if len(titoli) > 1 else {"annuncio_id": ids[titoli[0]], "quantita": 1})
        tot, mas = 0, 0
        for n in p.get("negozi") or [p]:
            t = int(n["totale_sats"] if "totale_sats" in n else next(
                s for s in n["strade"] if s["via"] == "casa")["totale_sats"])
            tot += t
            if len(titoli) > 1:
                mas += SRV.sbaratto_sconto_massimo_righe(
                    t, t, n.get("sbaratto_tetti"), PREMIO, FEE)
            else:
                con = SRV.db()
                a = con.execute("SELECT * FROM annunci WHERE id=?", (ids[titoli[0]],)).fetchone()
                mas += SRV.sbaratto_sconto_massimo(
                    t, t, SRV.sbaratto_percento_annuncio(con, a), PREMIO, FEE)
                con.close()
        return tot, mas

    def compra(titoli, sats, **piu):
        d = banco.corpo(ids, *titoli, sats=sats, **piu)
        if len(titoli) == 1:
            d.pop("righe")
            d.update(annuncio_id=ids[titoli[0]], quantita=1)
        return banco.errore(SRV.compra, d)

    def pulito():
        for t in ("ordine_righe", "ordini", "sbaratto_ordini", "salvadanaio_impegni"):
            sql(f"DELETE FROM {t}")
        sql("DELETE FROM salvadanaio_movimenti WHERE rif<>'prova'")
        sql("UPDATE annunci SET quantita=3")
        banco.INVOICES.clear()

    def dal_salvadanaio(titoli, mossa, euro_x=1.0, in_meno=0):
        """L'esito di «Continua» col conto fatto prima della `mossa`."""
        pulito()
        cambio(CAMBIO)
        tot, mas = conto_di(titoli)
        sats = tot - mas
        euro = SRV.salvadanaio_cifra(
            SRV.salvadanaio_euro(sats, FEE, PREMIO, CAMBIO, cent=True) * euro_x)
        cambio(CAMBIO * (1 + mossa))
        ora, ora_max = conto_di(titoli)
        r = compra(titoli, sats - in_meno, salvadanaio=conto, metodo_euro="Revolut", euro=euro)
        ordini = banco.ordini()
        fatto = {"esito": r[0], "detto": r[1] if r[0] != "OK" else "",
                 "prezzi": sum(o["prezzo_sats"] for o in ordini),
                 "sconto": sum(x[0] for x in sql("SELECT sconto_sats FROM sbaratto_ordini")),
                 "bloccati": sum(x[0] for x in sql("SELECT sats FROM salvadanaio_impegni")),
                 "fatture": [x[0] for x in banco.INVOICES], "ora": ora, "max": ora_max,
                 "mastro": banco.libro_mastro()}
        cambio(CAMBIO)
        return fatto

    def storto(f):
        """Cosa non va in un acquisto riuscito (vuoto = tutto a posto)."""
        if f["esito"] != "OK":
            return f"{f['esito']} {f['detto']}"
        if not (f["fatture"] == [f["prezzi"]] and f["bloccati"] == f["prezzi"]):
            return "la fattura, gli ordini e i sats bloccati non sono la stessa cifra"
        if f["sconto"] > f["max"] or f["prezzi"] < f["ora"] - f["max"]:
            return "chi vende copre piu' di quanto offre"
        if f["mastro"]:
            return "il libro mastro non torna"
        return ""

    CASI = (("un articolo da 100 €", ("Maglietta",)),
            ("un carrello, un pezzo in euro e uno in sats", ("Monstera", "Sedia")),
            ("un carrello con due negozi", ("Maglietta", "Sedia", "Vinile")))
    for sconto in (0, 3):
        con_sconto = "con lo sconto di Anna al suo tetto" if sconto else "senza sconti"
        banco.offre(ids, **({"Maglietta": sconto, "Monstera": sconto} if sconto else {}))
        print(f"\n[{1 if not sconto else 2}] DAL SALVADANAIO, {con_sconto}")
        for nome, titoli in CASI:
            esiti = [(m, dal_salvadanaio(titoli, m)) for m in MOSSE]
            prova(f"{nome}: il cambio si muove fino all'1,2% e si compra, coi conti a posto",
                  [], [(m, storto(f)) for m, f in esiti if storto(f)])
            if not sconto:
                prova("...chi vende l'oggetto riceve almeno il prezzo di adesso", [],
                      [m for m, f in esiti if f["prezzi"] < f["ora"]])
        prova("molto meno del dovuto resta un no, e non nasce niente",
              [(409, "Giroconto: cifra fuori misura", [])] * 3,
              [(f["esito"], f["detto"], f["fatture"]) for f in (
                  dal_salvadanaio(t, 0, in_meno=9_000) for _n, t in CASI)])
        prova("bitcoin giu' del 5% non e' piu' un soffio: no",
              [409] * 3, [dal_salvadanaio(t, -0.05)["esito"] for _n, t in CASI])
        prova("il deposito sale, ma gli euro si giudicano su quello: con meno euro del "
              "dovuto e' un no", [(409, "Il prezzo è cambiato: riprova")] * 3,
              [(f["esito"], f["detto"]) for f in (
                  dal_salvadanaio(t, -0.003, euro_x=0.97) for _n, t in CASI)])

        print(f"\n[{3 if not sconto else 4}] DAL LIBRO P2P, {con_sconto}: i sats li dice Mostro")
        for nome, titoli in CASI:
            male = []
            for mossa in (0, -0.0005, -0.003, 0.0005, 0.003):
                pulito()
                cambio(CAMBIO)
                tot, mas = conto_di(titoli)
                # il telefono: gli euro col mezzo punto di margine, interi all'insu'
                euro = SRV.salvadanaio_euro(tot - mas, FEE, PREMIO, CAMBIO)
                cambio(CAMBIO * (1 + mossa))
                ora, ora_max = conto_di(titoli)
                # Mostro: gli euro al cambio di adesso, meno premio e mezza commissione
                lordo = int(euro * (1 - PREMIO / 100) / (CAMBIO * (1 + mossa)) * 100_000_000)
                sats = lordo - int(lordo * FEE / 2)
                r = compra(titoli, sats)
                prezzi = sum(o["prezzo_sats"] for o in banco.ordini())
                if r[0] != "OK" or prezzi != sats or prezzi < ora - ora_max or banco.libro_mastro():
                    male.append((mossa, r[0], str(r[1])[:60], prezzi, sats, ora, ora_max))
            prova(f"{nome}: il cambio si muove dello 0,3% e l'ordine nasce per quei sats", [], male)

    print("\n[5] L'ACQUISTO DIVISO fra due salvadanai, e il tetto del giroconto")
    banco.offre(ids)
    conto2 = sql("INSERT INTO salvadanaio_conti(tg_id,premio,metodi,recapiti,acceso,creato) "
                 "VALUES(889,?,'[\"Revolut\"]','{\"Revolut\":\"@bea\"}',1,1) RETURNING id",
                 PREMIO)[0][0]
    sql("UPDATE salvadanaio_movimenti SET sats=130000 WHERE rif='prova'")
    sql("INSERT INTO salvadanaio_movimenti(tg_id,sats,tipo,rif,creato) "
        "VALUES(889,130000,'versamento','prova2',1)")
    meta = SRV.salvadanaio_euro(100_000, FEE, PREMIO, CAMBIO, cent=True)
    for mossa in (0, -0.003):
        pulito()
        sql("INSERT OR IGNORE INTO salvadanaio_movimenti(tg_id,sats,tipo,rif,creato) "
            "VALUES(889,130000,'versamento','prova2',1)")
        cambio(CAMBIO * (1 + mossa))
        ora, _m = conto_di(("Maglietta",))
        r = compra(("Maglietta",), 200_000, salvadanaio=conto, metodo_euro="Revolut", euro=meta,
                   salvadanaio2={"conto": conto2, "sats": 100_000, "euro": meta,
                                 "metodo_euro": "Revolut"})
        prova(f"diviso, cambio {mossa:+.1%}: si compra, e la prima parte copre quel che manca",
              ("OK", ora, [(100_000,), (ora - 100_000,)]),
              (r[0], sum(o["prezzo_sats"] for o in banco.ordini()),
               sorted(sql("SELECT sats FROM salvadanaio_impegni"))))
    cambio(CAMBIO)

    print("\n[6] COL PARACADUTE di chi vende i sats (#72): i due giudizi convivono")
    sql("UPDATE salvadanaio_movimenti SET sats=5000000 WHERE rif='prova'")
    # «Non vendere sotto»: la cifra sta fra bitcoin a -0,3% e bitcoin a -1,2%
    sql("UPDATE salvadanaio_conti SET para_prezzo=? WHERE id=?", int(CAMBIO * 0.995), conto)
    prova("bitcoin scende ma resta sopra la cifra: il deposito sale e si compra", [""] * 3,
          [storto(dal_salvadanaio(t, -0.003)) for _n, t in CASI])
    sotto = [dal_salvadanaio(t, -0.012) for _n, t in CASI]
    prova("sotto la cifra e' un no, anche se il deposito basterebbe: niente nasce",
          [(409, "Questa offerta non c'è più: riprova", 0, 0, [])] * 3,
          [(f["esito"], f["detto"], f["prezzi"], f["bloccati"], f["fatture"]) for f in sotto])
    # in percentuale: -5% da una partenza piu' alta, lo stesso filo a -0,5%
    sql("UPDATE salvadanaio_conti SET para_prezzo=0, para_giu=5, para_partenza=? WHERE id=?",
        CAMBIO * 0.995 / 0.95, conto)
    prova("in percentuale lo stesso: dentro si compra, fuori no", [("OK", 409)] * 3,
          [(dal_salvadanaio(t, -0.003)["esito"], dal_salvadanaio(t, -0.012)["esito"])
           for _n, t in CASI])
    sql("UPDATE salvadanaio_conti SET para_giu=0, para_partenza=0 WHERE id=?", conto)

    d = SRV.salvadanaio_deposito_di_adesso
    prova("il conto: sale al totale, o al totale meno lo sconto; non oltre il 2%, mai in giu'",
          [100_000, 97_000, 97_999, 101_000, 98_500, True],
          [d(100_000, 98_000), d(100_000, 96_000, 3_000), d(100_000, 97_999),
           d(100_000, 101_000), d(100_000, 98_500, 3_000), d(100_000, True)])
    SRV.GIROCONTO_TETTO_SATS = 99_000
    prova("sopra il tetto del giroconto non sale", 98_500, d(100_000, 98_500))
    SRV.GIROCONTO_TETTO_SATS = 0
    SRV.salvadanaio_deposito_di_adesso = lambda t, s, m=0: s
    prova("CONTROPROVA: senza la cura, bitcoin giu' dello 0,05% e dal salvadanaio e' un no",
          [(409, "Giroconto: cifra fuori misura")] * 3,
          [(f["esito"], f["detto"]) for f in (dal_salvadanaio(t, -0.0005) for _n, t in CASI)])

    print(f"\n{banco.PASSATE} passate, {banco.FALLITE} fallite")
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
