# -*- coding: utf-8 -*-
"""
I PRIMI SATS DI $₿ARATTO, IL GIRO VERO (22 dic 2026, cantiere
cashback-sbaratto, #55).

Il server vero su un database usa-e-getta, con l'LNbits di cartone di
`collaudo_lnbits_muto` (che qui segna anche QUALE chiave paga). Dall'acquisto
concluso ai sats nel wallet: chi ne ha diritto e chi no, il massimo, il
budget e il saldo, il tetto del giorno, le strade storte del pagamento
(fallito, incerto, nodo muto), la scadenza, l'unione e la cancellazione
degli account. La regola che conta di piu': i sats escono dal solo
portafoglio «cashback», e una volta sola.

NON TOCCA NIENTE DI VERO: config di cartone, nessuna rete, nessuna chiave.

USO:  python collaudo_cashback_sbaratto.py
"""
import asyncio
import sys
import time

import collaudo_lnbits_muto as banco

prova, NODO = banco.prova, banco.NODO
CHIAVE = "chiave-cashback"
PAGATI = []          # la chiave di ogni pagamento uscito
FATTURE = {}         # indirizzo → quante fatture gli si sono chieste
S = None


class HttpxCheSegna(banco._FintoHttpx):
    class AsyncClient(banco._FintoHttpx.AsyncClient):
        async def post(self, url, **kw):
            if "decode" not in url:
                PAGATI.append((kw.get("headers") or {}).get("X-Api-Key"))
            return await super().post(url, **kw)


def sql(q, *v):
    con = S.db()
    try:
        r = [tuple(x) for x in con.execute(q, v).fetchall()]
        con.commit()
        return r
    finally:
        con.close()


def persona(tg, ammessa=True):
    sql("INSERT OR IGNORE INTO utenti(tg_id, nome) VALUES(?,?)", tg, f"U{tg}")
    if ammessa:
        con = S.db()
        S._tabella_sbaratto_ammessi(con)
        con.commit()
        con.close()
        sql("INSERT OR IGNORE INTO sbaratto_ammessi(tg_id, stato) "
            "VALUES(?,'ammesso')", tg)
        S._sbaratto_ammessi_cache["quando"] = 0.0


def acquisto(compra, sats=50_000, stato="released", euro=True, vende=222,
             disputata=0, gruppo=0, quando=None):
    ora = int(quando or time.time())
    oid = sql("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
              "prezzo_sats, stato, disputata, carrello_gruppo, creato, "
              "aggiornato) VALUES(1,?,?,?,?,?,?,?,?) RETURNING id",
              compra, vende, sats, stato, disputata, gruppo, ora, ora)[0][0]
    if euro:
        sql("INSERT INTO giroconti(ordine_id, fattura, garanzia, sats, stato) "
            "VALUES(?,?,?,?,'saldato')", oid, f"f{oid}", f"g{oid}", sats)
    return oid


def giro():
    asyncio.run(S.giro_cashback())


def suo(tg):
    r = sql("SELECT stato, sats FROM cashback_sbaratto WHERE tg_id=?", tg)
    return r[0] if r else None


def prendi(tg, **corpo):
    from fastapi import HTTPException
    banco.come(tg)
    try:
        return banco.chiama(S.cashback_prendi, None, corpo=corpo)["stato"]
    except HTTPException as e:
        return e.status_code


def main():
    global S
    print("=" * 58 + "\n  I PRIMI SATS DI $₿ARATTO — il giro vero\n" + "=" * 58)
    banco.avvio()
    S = banco.SRV
    S.httpx = HttpxCheSegna
    S.LNBITS_NODO_URL = "http://127.0.0.1:1"
    S.LNBITS_NODO_ADMIN_KEY = "chiave-dei-depositi"
    S.giroconto_attivo = lambda: True
    S._p2p_per = lambda t: {"attivo": True}
    S.VIA_EURO_SOLO_ADMIN = True

    async def indirizzo(addr, sats, extra=None):
        FATTURE[addr] = FATTURE.get(addr, 0) + 1
        NODO["sats"] = sats
        return f"lnbc-{addr}-{FATTURE[addr]}"
    S.invoice_da_ln_address = indirizzo
    asyncio.run(_tabelle())
    persona(222)

    print("\n[la porta: senza leva o senza chiave non nasce niente]")
    persona(1)
    acquisto(1, quando=time.time() - 60)     # prima dell'accensione
    prova("di serie la leva e' spenta e la chiave manca", (False, False),
          (S.CASHBACK_SBARATTO_ATTIVO, S._cashback_chiave()))
    S.CASHBACK_SBARATTO_ATTIVO = True
    S.LNBITS_CASHBACK_ADMIN_KEY = "INCOLLA_QUI_LA_ADMIN_KEY_DEL_CASHBACK"
    prova("leva accesa col segnaposto: spento lo stesso", False, S.cashback_attivo())
    S.LNBITS_CASHBACK_ADMIN_KEY = CHIAVE
    persona(10)
    prova("saldo mai letto: nessuna promessa in cassa", False, S.cashback_promesso(10))
    giro()
    prova("chi aveva gia' comprato prima dell'accensione: niente", None, suo(1))
    prova("chi non ha mai comprato: la promessa c'e'", True, S.cashback_promesso(10))
    prova("...a chi $₿aratto non lo vede: no", False, S.cashback_promesso(77))

    print("\n[nasce una volta sola, l'1% fino a 1.000]")
    acquisto(10, 50_000)
    giro()
    prova("50.000 sats → 500", ("da_prendere", 500), suo(10))
    prova("il bot lo dice, col tasto", 1,
          sum(1 for c, t in banco.DETTO if c == 10 and "500 sats" in t))
    acquisto(10, 90_000)
    giro()
    giro()
    prova("il secondo acquisto e altri due giri: sempre uno", [(1, 500)],
          sql("SELECT COUNT(*), SUM(sats) FROM cashback_sbaratto WHERE tg_id=10"))
    prova("...e la promessa in cassa non c'e' piu'", False, S.cashback_promesso(10))
    persona(11)
    acquisto(11, 900_000)
    giro()
    prova("900.000 sats → il massimo, 1.000", ("da_prendere", 1000), suo(11))
    prova("il conto, per difetto", [0, 0, 1, 999, 1000, 1000],
          [S.cashback_sats(n) for n in (0, 99, 199, 99_999, 100_000, 10 ** 9)])
    persona(-12)
    acquisto(-12, 30_000)
    giro()
    prova("chi e' entrato con Nostr (id negativo) vale come gli altri",
          ("da_prendere", 300), suo(-12))

    print("\n[chi non ne ha diritto]")
    casi = {20: dict(stato="annullato"), 21: dict(stato="refunded"),
            22: dict(disputata=1), 23: dict(euro=False), 24: dict(stato="locked")}
    for tg, come in casi.items():
        persona(tg)
        acquisto(tg, **come)
    persona(25, ammessa=False)
    acquisto(25)
    persona(26)
    acquisto(26, vende=26)
    persona(27)
    sql("INSERT INTO account_insieme(chi, altro, cosa, quando) VALUES(27,10,'ordine',1)")
    acquisto(27)
    persona(28)
    sql("INSERT INTO account_insieme(chi, altro, cosa, quando) VALUES(222,28,'ordine',1)")
    acquisto(28)
    giro()
    prova("annullato, rimborsato, in disputa, pagato in sats, non concluso",
          [None] * 5, [suo(t) for t in casi])
    prova("$₿aratto non lo vede; compra da se'; account collegato a chi l'ha "
          "gia' avuto; account collegato a chi vende", [None] * 4,
          [suo(t) for t in (25, 26, 27, 28)])
    persona(29)
    a = acquisto(29, 20_000)
    sql("UPDATE ordini SET carrello_gruppo=? WHERE id=?", a, a)
    b = acquisto(29, 30_000, stato="shipped", euro=False, gruppo=a)
    giro()
    prova("carrello con un ordine ancora aperto: si aspetta", None, suo(29))
    sql("UPDATE ordini SET stato='released' WHERE id=?", b)
    giro()
    prova("...tutto chiuso: l'1% della somma", ("da_prendere", 500), suo(29))

    print("\n[il tetto del giorno, il budget, il saldo: si rimanda]")
    persona(30)
    acquisto(30, 100_000)
    nati = sql("SELECT COUNT(*) FROM cashback_sbaratto")[0][0]
    S.CASHBACK_AL_GIORNO = nati
    giro()
    prova("tetto del giorno pieno: niente, e nessuna promessa", (None, False),
          (suo(30), S.cashback_promesso(77) or S.cashback_promesso(222)))
    S.CASHBACK_AL_GIORNO = 0
    S.CASHBACK_BUDGET_SATS = sql("SELECT SUM(sats) FROM cashback_sbaratto")[0][0] + 999
    giro()
    prova("budget sotto un cashback intero: niente, e nessuna promessa",
          (None, False), (suo(30), S.cashback_promesso(222)))
    S.CASHBACK_BUDGET_SATS = 100_000
    NODO["saldo"] = 900
    giro()
    prova("portafoglio vuoto: niente, e nessuna promessa", (None, False),
          (suo(30), S.cashback_promesso(222)))
    NODO["saldo"] = None
    giro()
    prova("saldo che non si legge: come vuoto", (None, False),
          (suo(30), S.cashback_promesso(222)))
    NODO["saldo"] = 50_000
    giro()
    prova("tornano i sats: nasce, nessuno l'ha perso, e la promessa torna",
          ("da_prendere", 1000, True), (*suo(30), S.cashback_promesso(222)))

    print("\n[si prende con un indirizzo Lightning]")
    PAGATI.clear()
    prova("indirizzo storto", 400, prendi(10, ln_address="mario"))
    prova("chi non ne ha uno", 404, prendi(23, ln_address="x@wallet.test"))
    prova("preso", "preso", prendi(10, ln_address="Mario@wallet.test"))
    prova("un pagamento solo, con la chiave del portafoglio cashback", [CHIAVE], PAGATI)
    prova("la seconda volta no", (409, 1), (prendi(10, ln_address="mario@wallet.test"), len(PAGATI)))
    prova("lo stesso indirizzo per un'altra persona no", (409, 1),
          (prendi(11, ln_address="mario@wallet.test"), len(PAGATI)))
    NODO["sats"] = 999
    prova("fattura dalla cifra sbagliata: rifiutata", (400, 1),
          (prendi(11, invoice="lnbc-999"), len(PAGATI)))
    NODO["sats"] = 0
    prova("fattura senza cifra: rifiutata", 400, prendi(11, invoice="lnbc-0"))
    NODO["sats"] = 1000
    S.CASHBACK_SBARATTO_ATTIVO = False
    prova("a leva spenta quel che e' nato si prende, con la fattura esatta",
          ("preso", [CHIAVE] * 2), (prendi(11, invoice="lnbc-1000"), list(PAGATI)))
    S.CASHBACK_SBARATTO_ATTIVO = True

    print("\n[le strade storte del pagamento]")
    NODO["codice"] = 520
    prova("nodo muto: 503, e resta da prendere", (503, "da_prendere"),
          (prendi(29, ln_address="anna@wallet.test"), suo(29)[0]))
    NODO["codice"] = 200
    NODO["esito"] = "failed"
    prova("pagamento fallito: torna da prendere", "da_prendere",
          prendi(29, ln_address="anna@wallet.test"))
    NODO["esito"] = "success"
    prova("...e col secondo tentativo arriva", "preso",
          prendi(29, ln_address="anna@wallet.test"))
    n = len(PAGATI)
    NODO["esito"] = "pending"
    vero = S._stato_pagamento
    prova("esito incerto: si ferma", "incerto", prendi(30, ln_address="luca@wallet.test"))
    prova("...e non si puo' richiedere", 409, prendi(30, ln_address="luca@wallet.test"))
    sql("UPDATE cashback_sbaratto SET scade=1, chiesto_il=chiesto_il-300, "
        "payout_ultimo=payout_ultimo-300 WHERE tg_id=30")
    giro()
    prova("...scaduto il tempo NON scade: e' in viaggio", "incerto", suo(30)[0])
    for h in [h for h, e in banco.PAGAMENTI.items() if e == "pending"]:
        banco.PAGAMENTI[h] = "success"
    giro()
    prova("...il giro chiede e lo chiude, senza ripagare", ("preso", n + 1),
          (suo(30)[0], len(PAGATI)))
    NODO["esito"] = "success"
    assert S._stato_pagamento is vero
    persona(31)
    acquisto(31, 100_000)
    giro()
    sql("UPDATE cashback_sbaratto SET stato='in_corso', bolt11='x', "
        "chiesto_il=? WHERE tg_id=31", int(time.time()) - 900)
    giro()
    prova("server morto prima di pagare: dopo dieci minuti torna da prendere",
          "da_prendere", suo(31)[0])

    print("\n[la scadenza]")
    prima = sql("SELECT SUM(sats) FROM cashback_sbaratto WHERE stato<>'scaduto'")[0][0]
    sql("UPDATE cashback_sbaratto SET scade=? WHERE tg_id=31", int(time.time()) - 1)
    prova("scaduto: non si prende piu', anche prima del giro", 410,
          prendi(31, ln_address="tardi@wallet.test"))
    giro()
    prova("...e i sats tornano nel budget", ("scaduto", prima - 1000),
          (suo(31)[0], sql("SELECT SUM(sats) FROM cashback_sbaratto WHERE "
                           "stato<>'scaduto'")[0][0]))
    acquisto(31, 80_000)
    giro()
    prova("...ma non ne nasce un altro", "scaduto", suo(31)[0])
    prova("dura 30 giorni", [(30 * 86400,)],
          sql("SELECT DISTINCT scade-creato FROM cashback_sbaratto WHERE tg_id=-12"))

    print("\n[account uniti e account cancellati]")
    persona(40)
    con = S.db()
    S._cashback_unisci(con, 40, -12, int(time.time()))
    con.commit()
    con.close()
    prova("l'unione porta il cashback su chi resta", (("da_prendere", 300), None),
          (suo(40), suo(-12)))
    persona(41)
    acquisto(41)
    giro()
    con = S.db()
    S._cashback_unisci(con, 10, 41, int(time.time()))
    con.commit()
    con.close()
    prova("chi resta l'aveva gia' avuto: quello dell'altro torna nel budget",
          ("preso", "scaduto"), (suo(10)[0], suo(41)[0]))
    S.esegui_cancellazione(40)
    persona(40)
    acquisto(40, 70_000)
    giro()
    prova("cancellato e rientrato: niente secondo cashback", (None, False),
          (suo(40), S.cashback_promesso(40)))
    persona(42)
    acquisto(42)
    giro()
    sql("UPDATE cashback_sbaratto SET stato='incerto' WHERE tg_id=42")
    from fastapi import HTTPException
    try:
        S.esegui_cancellazione(42)
        detto = ""
    except HTTPException as e:
        detto = str(e.detail)
    prova("in viaggio: l'account non si cancella", True, "in viaggio" in detto)

    prova("in tutto il giro ha pagato solo il portafoglio cashback", {CHIAVE}, set(PAGATI))
    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


async def _tabelle():
    con = S.db()
    S._tabella_cashback(con)
    S._tabella_giroconti(con)
    con.commit()
    con.close()


if __name__ == "__main__":
    sys.exit(main())
