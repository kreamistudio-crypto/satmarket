# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELL'ABBONAMENTO A UN CANALE TELEGRAM (20 nov 2026, cantiere
abbonamento-canale, idea e ok di Andrea).

IL CASO: il negozio AndreAI vende un mese del canale privato «Bitcoin
On». Chi paga riceve da solo un link d'invito personale; quando ENTRA
nel canale l'acquisto si chiude e i sats vanno a chi vende (Andrea: «uno
puo' entrare, guardarsi i video riservati e dopo 24 ore dire che non gli
piace»); chi non rinnova riceve due promemoria e poi esce, tolto dal bot.

Gira la STORIA sul SERVER VERO con un database usa-e-getta, il nodo di
cartone del banco di casa (`collaudo_lnbits_muto`) e un Telegram di
cartone che ricorda ogni chiamata del bot: compra, incasso, lettura,
richiesta d'ingresso, sblocco, rinnovo e ronda sono quelli veri.

Le domande a cui risponde:
  1. chi puo' vendere: la mappa del config, la leva, la forma (solo
     codice online, niente asta), le chiavi-testo del pannello;
  2. la cassa: un mese per acquisto, niente on-chain, niente carrello,
     niente acquisto se il canale non c'e' piu';
  3. l'incasso: il link nasce da solo, e' il contenuto dell'ordine, col
     nome vero del canale; lo stock non scala; niente «spedisci»;
  4. chi vende non riscrive il link;
  5. l'ingresso: un estraneo col link non entra e non lo consuma; chi ha
     pagato entra, il link si revoca, la scadenza e' fra 30 giorni, e i
     sats partono SUBITO; il link usato non apre piu' niente;
  6. il rinnovo di chi e' dentro: niente link, un mese in piu', sats
     subito; chi era uscito riceve un link nuovo;
  7. la ronda: promemoria prima e il giorno della scadenza, una volta
     sola; dopo la tolleranza fuori (ban + unban); se il bot non puo',
     un avviso solo ai moderatori e nessuno segnato come uscito;
  8. il guasto al pagamento: niente link, moderatori avvisati, la ronda
     lo rifa';
  9. la disputa prima di entrare: il link non apre;
 10. chi compra con la sola Nostr: entra il primo che usa il link;
 11. il campanello chiede le richieste d'ingresso solo con un canale;
 12. SATISPAY (7 dic 2026): il giudice del link, la cifra dall'annuncio,
     «Ho pagato» che arriva a chi vende una volta sola, i tasti che
     contano solo per chi vende, il «no», il link all'«arrivati» e
     l'ingresso SENZA sats che partono, il rinnovo di chi e' dentro, il
     guasto che la ronda rifa', i mesi pagati due volte prima di entrare,
     il sollecito dopo 48 ore una volta sola, la sola Nostr, la mappa
     vuota;
 20. «ARRIVATI» CHIUDE L'ORDINE IN SATS (10 dic 2026, caso #352): chi
     paga con Satispay dopo aver aperto un ordine in sats non lo trova
     piu' pagabile; quello di un altro e quello gia' pagato restano.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco). Nessuna rete,
nessuna chiave.

USO:  python collaudo_abbonamento_canale.py
"""

import asyncio
import time

import collaudo_lnbits_muto as banco
from prove import bolt11_finta

prova = banco.prova
SRV = None

CANALE = -1001234567890
PREZZO = 40_000
A_COMPRA, A_VENDE = "compra@wallet.tld", "vende@wallet.tld"

FATTURE = {}
CHIESTE = []          # (a chi, sats, esito) di ogni richiesta di PAGAMENTO
_coniate = [0]

# IL TELEGRAM DI CARTONE: ogni chiamata del bot, e le risposte decise qui
BOT = []                       # (metodo, dati)
TG = {"stato_membro": {}, "rifiuta": set(), "titolo": "Bitcoin On",
      "cede": {}}
_link_n = [0]
TASTI = []                     # (a chi, etichetta, indirizzo) dei tasti


def fattura(chi, sats):
    _coniate[0] += 1
    b = bolt11_finta(sats, 3600, int(time.time()), phash=900 + _coniate[0])
    FATTURE[b] = {"chi": chi, "sats": sats}
    return b


def uscite():
    return sorted((c, s) for c, s, e in CHIESTE if e == "success")


def alza(nome, fn, codice, dentro=""):
    try:
        fn()
    except Exception as e:
        cod = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        dice = (not dentro) or dentro.lower() in testo.lower()
        prova(nome, (codice, True), (cod, dice))
        if not (cod == codice and dice):
            print(f"      testo: {testo!r}")
        return
    prova(nome, codice, "nessun rifiuto")


async def bot_finto(metodo, dati):
    BOT.append((metodo, dict(dati)))
    # LE ATTESE VERE (7 dic 2026, revisione della promozione): Telegram
    # risponde in rete, e mentre aspetta gira altro. Il cartone risponde
    # subito; con `cede` un metodo lascia girare gli altri prima di
    # rispondere, e due giri insieme si incrociano davvero
    for _ in range(TG["cede"].get(metodo, 0)):
        await asyncio.sleep(0)
    if metodo in TG["rifiuta"]:
        return {"ok": False, "description": "Bad Request: not enough rights"}
    # i capi del canale Telegram non li banna (revisione finale, 7 dic)
    if metodo == "banChatMember" and TG["stato_membro"].get(
            dati.get("user_id")) in ("administrator", "creator"):
        return {"ok": False, "description":
                "Bad Request: user is an administrator of the chat"}
    if TG.get("vero_ban") and metodo == "banChatMember":
        TG["stato_membro"][dati.get("user_id")] = "kicked"
    if TG.get("vero_ban") and metodo == "unbanChatMember" and \
            TG["stato_membro"].get(dati.get("user_id")) == "kicked":
        TG["stato_membro"][dati.get("user_id")] = "left"
    if metodo == "createChatInviteLink":
        _link_n[0] += 1
        return {"ok": True, "result": {
            "invite_link": f"https://t.me/+cartone{_link_n[0]}",
            "name": dati.get("name", "")}}
    if metodo == "getChat":
        return {"ok": True, "result": {"title": TG["titolo"]}}
    if metodo == "getChatMember":
        st = TG["stato_membro"].get(dati.get("user_id"), "left")
        # LA RESTRIZIONE (revisione finale, 7 dic 2026): Telegram la
        # tiene anche a chi e' uscito, e lo dice `is_member`
        if st.startswith("restricted"):
            return {"ok": True, "result": {
                "status": "restricted", "is_member": st == "restricted"}}
        return {"ok": True, "result": {"status": st}}
    return {"ok": True, "result": True}


def avvio():
    global SRV
    banco.avvio()
    SRV = banco.SRV
    SRV.CANALI_ABBONAMENTO = {222: CANALE}
    SRV.ABBONAMENTI_CANALE = True
    SRV.bot_api = bot_finto
    SRV._onchain_compra_ammesso = lambda tg: None

    async def fattura_da_address(addr, sats):
        return fattura("compratore" if addr == A_COMPRA else "venditore",
                       sats)

    async def zitto(*a, **k):
        return None

    async def notifica_col_tasto(chi, testo, bottone=None, *a, **k):
        banco.DETTO.append((chi, testo))
        # anche il messaggio e' un'attesa vera (13. e 14., `cede`)
        for _ in range(TG["cede"].get("notifica", 0)):
            await asyncio.sleep(0)
        if bottone:
            TASTI.append((chi, bottone[0], bottone[1]))

    SRV.notifica = notifica_col_tasto
    SRV.invoice_da_ln_address = fattura_da_address
    SRV.annuncio_su_nostr = zitto
    SRV.promo_venduto = zitto

    vero_post = banco._FintoHttpx.AsyncClient.post

    async def post(self, url, **kw):
        j = kw.get("json") or {}
        b = j.get("data") or j.get("bolt11") or ""
        if b in FATTURE:
            banco.NODO["sats"] = FATTURE[b]["sats"]
            banco.NODO["esito"] = "success"
            if "decode" not in url:
                CHIESTE.append((FATTURE[b]["chi"], FATTURE[b]["sats"],
                                "success"))
        return await vero_post(self, url, **kw)

    banco._FintoHttpx.AsyncClient.post = post


def db_esegui(sql, *args):
    con = SRV.db()
    con.execute(sql, args)
    con.commit()
    con.close()


def db_uno(sql, *args):
    con = SRV.db()
    r = con.execute(sql, args).fetchone()
    con.close()
    return r


def semina():
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci", "payout_passi",
              "payout_tentati", "abbonamenti_link", "abbonati_canale",
              "abbonamenti_satispay"):
        try:
            con.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(222,'Vende','neg22222',1,?)", (A_VENDE,))
    for chi in (111, -5):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                    "registrato,ln_address) VALUES(?,'Compra',?,1,?)",
                    (chi, f"neg{abs(chi)}", A_COMPRA))
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,quantita_max,"
        "valuta,condizione,abbonamento) VALUES(222,'Bitcoin On, un mese',"
        "'desc',?,'Buoni ed esperienze','','attivo',1,'digitale',?,?,"
        "'sats','nuovo',1)",
        (PREZZO, SRV.MAX_QUANTITA_ANNUNCIO, SRV.MAX_QUANTITA_ANNUNCIO))
    aid = cur.lastrowid
    con.commit()
    con.close()
    return aid


def pulisci_giro():
    FATTURE.clear()
    CHIESTE.clear()
    BOT.clear()
    TASTI.clear()
    banco.PAGAMENTI.clear()
    banco.USCITE.clear()
    banco.NODO.update(codice=200, esito="success")
    banco.DETTO.clear()
    banco.AVVISI.clear()


def compra(aid, chi=111, pezzi=1):
    """Un ordine pagato, dai percorsi veri: la cassa e l'incasso."""
    banco.come(chi)
    c = banco.chiama(SRV.compra, None,
                     corpo={"annuncio_id": aid, "quantita": pezzi,
                            "consegna": "digitale"})
    oid = c["ordine_id"]
    pulisci_giro()
    banco.chiama(SRV._incassa_ordine, oid)
    return oid


def bussa(oid, chi):
    """La richiesta d'ingresso che Telegram manda al campanello."""
    r = db_uno("SELECT link FROM abbonamenti_link WHERE ordine_id=?", oid)
    upd = {"chat_join_request": {
        "chat": {"id": CANALE, "type": "channel"},
        "from": {"id": chi, "is_bot": False, "first_name": "X"},
        "invite_link": {"invite_link": r[0] if r else "",
                        "name": f"Barattolo ordine {oid}"}}}
    BOT.clear()
    asyncio.run(SRV.gestisci_update(upd))
    return [m for m, _d in BOT]


def detti_a(chi):
    return " || ".join(t for c, t in banco.DETTO if c == chi)


def abbonato(chi=111):
    return db_uno("SELECT * FROM abbonati_canale WHERE canale=? "
                  "AND compratore_id=?", CANALE, chi)


def stato(oid):
    return banco.riga(oid)["stato"]


# ---------------------------------------------------------------
def scena_chi_vende():
    print("\n── 1. CHI PUO' VENDERE ──")
    prova("il venditore nella mappa ha il suo canale, gli altri no",
          (CANALE, 0), (SRV.canale_abbonamento_di(222),
                        SRV.canale_abbonamento_di(111)))
    SRV.CANALI_ABBONAMENTO = {"222": str(CANALE)}
    prova("chiavi e valori come testo (una leva dal pannello) valgono",
          CANALE, SRV.canale_abbonamento_di(222))
    SRV.CANALI_ABBONAMENTO = {222: CANALE}
    SRV.ABBONAMENTI_CANALE = False
    prova("a leva spenta nessuno ha un canale", 0,
          SRV.canale_abbonamento_di(222))
    SRV.ABBONAMENTI_CANALE = True
    f = SRV.abbonamento_da_payload
    prova("casella accesa, codice online da solo: 1", 1,
          f({"abbonamento": 1}, 222, "digitale", 0))
    prova("casella assente o spenta: 0", (0, 0),
          (f({}, 222, "digitale", 0), f({"abbonamento": 0}, 111, "", 0)))
    alza("chi non ha un canale non la accende",
         lambda: f({"abbonamento": 1}, 111, "digitale", 0), 400, "canale")
    alza("con la spedizione si rifiuta",
         lambda: f({"abbonamento": 1}, 222, "spedizione", 0), 400,
         "prezzo fisso")
    alza("col codice accanto a una strada fisica si rifiuta",
         lambda: f({"abbonamento": 1}, 222, "ritiro", 1), 400, "prezzo fisso")
    alza("all'asta si rifiuta",
         lambda: f({"abbonamento": 1}, 222, "digitale", 0, 86400), 400,
         "prezzo fisso")


def scena_cassa(aid):
    print("\n── 2. LA CASSA ──")
    banco.come(111)
    c = banco.chiama(SRV.compra, None, corpo={
        "annuncio_id": aid, "quantita": 3, "consegna": "digitale"})
    prova("chi chiede tre pezzi compra un mese", 1,
          banco.riga(c["ordine_id"])["quantita"])
    db_esegui("DELETE FROM ordini")
    # IL TETTO DEL PRIMO ACQUISTO NON TOCCA L'ABBONAMENTO (10 dic 2026,
    # cantiere codici-tetti): il suo «codice» e' l'invito che fa
    # Barattolo, e il primo abbonamento e' per forza di uno nuovo. Il
    # tetto abbassato SOTTO il prezzo, a 111 senza acquisti conclusi.
    vecchio = SRV.TETTO_DIGITALE_NUOVI
    SRV.TETTO_DIGITALE_NUOVI = PREZZO // 4
    try:
        c = banco.chiama(SRV.compra, None, corpo={
            "annuncio_id": aid, "quantita": 1, "consegna": "digitale"})
        prova("il tetto del primo acquisto non ferma un abbonamento",
              True, bool(c.get("ordine_id")))
    finally:
        SRV.TETTO_DIGITALE_NUOVI = vecchio
    db_esegui("DELETE FROM ordini")
    alza("on-chain si rifiuta", lambda: banco.chiama(SRV.compra, None, corpo={
        "annuncio_id": aid, "consegna": "digitale", "metodo": "onchain"}),
        400, "Lightning")
    alza("nel carrello si rifiuta", lambda: banco.chiama(
        SRV.compra, None, corpo={"righe": [
            {"annuncio_id": aid, "quantita": 1},
            {"annuncio_id": aid + 999, "quantita": 1}],
            "consegna": "digitale"}), 400)
    SRV.CANALI_ABBONAMENTO = {}
    alza("col canale tolto dal config non si compra",
         lambda: banco.chiama(SRV.compra, None, corpo={
             "annuncio_id": aid, "consegna": "digitale"}),
         400, "non è disponibile")
    SRV.CANALI_ABBONAMENTO = {222: CANALE}


def scena_incasso(aid):
    print("\n── 3. L'INCASSO ──")
    stock = db_uno("SELECT quantita FROM annunci WHERE id=?", aid)[0]
    oid = compra(aid)
    o = banco.riga(oid)
    prova("pagato: l'ordine e' gia' consegnato, col canale scritto",
          ("shipped", CANALE, "Consegna digitale"),
          (o["stato"], o["abbonamento_canale"], o["corriere"]))
    link = db_uno("SELECT link FROM abbonamenti_link WHERE ordine_id=?",
                  oid)[0]
    crea = [d for m, d in BOT if m == "createChatInviteLink"]
    prova("il link nasce col nome dell'ordine e la richiesta d'ingresso",
          (1, CANALE, f"Barattolo ordine {oid}", True),
          (len(crea), crea[0]["chat_id"], crea[0]["name"],
           crea[0]["creates_join_request"]))
    testo = SRV._decifra_contenuto(o["contenuto_digitale"])
    prova("il contenuto e' il link, col nome vero del canale",
          (True, True), (link in testo, "«Bitcoin On»" in testo))
    # IL LINK TOCCABILE (21 nov 2026): la lista degli ordini dice SI'
    # o NO, a chi compra e a chi vende, e l'id del canale non esce
    for chi in (111, 222):
        banco.come(chi)
        r = {x["id"]: x for x in SRV.miei_ordini(0, "", "")}.get(oid) or {}
        prova(f"la lista ordini di {chi}: abbonamento vero, senza l'id "
              f"del canale", (True, False),
              (r.get("abbonamento"), "abbonamento_canale" in r))
    prova("lo stock non scala", stock,
          db_uno("SELECT quantita FROM annunci WHERE id=?", aid)[0])
    prova("chi compra sa che e' pagato, e che entrare chiude l'acquisto",
          (True, True, False),
          ("Abbonamento a «Bitcoin On» pagato" in detti_a(111),
           "l'acquisto è definitivo" in detti_a(111),
           "Ordine pagato" in detti_a(111)))
    prova("chi vende sa che il link e' partito, e nessuno gli dice di "
          "spedire", (True, False),
          ("link d'invito è partito" in detti_a(222),
           "Hai venduto" in detti_a(222)))
    return oid


def scena_chi_vende_non_riscrive(oid):
    print("\n── 4. IL LINK NON SI RISCRIVE ──")
    banco.come(222)
    alza("chi vende non consegna un altro contenuto",
         lambda: banco.chiama(SRV.consegna_digitale, oid, None, "", "",
                              corpo={"contenuto": "un altro link"}),
         400, "da solo")


def scena_ingresso(oid):
    print("\n── 5. L'INGRESSO ──")
    banco.come(111)
    banco.chiama(SRV.leggi_contenuto_digitale, oid, "", "", None)
    prova("chi compra rivela il link: 'delivered'", "delivered", stato(oid))
    pulisci_giro()
    prova("un estraneo col link viene rifiutato",
          ["declineChatJoinRequest"], bussa(oid, 555))
    prova("...e il link resta di chi ha pagato", 0,
          db_uno("SELECT usato_da FROM abbonamenti_link WHERE ordine_id=?",
                 oid)[0])
    prima = int(time.time())
    metodi = bussa(oid, 111)
    prova("chi ha pagato entra, e il link si revoca",
          ["approveChatJoinRequest", "revokeChatInviteLink"],
          [m for m in metodi if m != "getChat"])
    a = abbonato()
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    prova("e' un abbonato, fino a fra 30 giorni",
          (111, True), (a["membro_tg"],
                        prima + trenta <= a["scade"] <= prima + trenta + 5))
    prova("entrare chiude l'acquisto: i sats a chi vende, subito",
          ("released", [("venditore", PREZZO)]), (stato(oid), uscite()))
    prova("chi compra legge «Sei dentro», chi vende che e' entrato",
          (True, True), ("Sei dentro «Bitcoin On»" in detti_a(111),
                         "entrato in «Bitcoin On»" in detti_a(222)))
    prova("il link usato non apre piu' niente",
          ["declineChatJoinRequest"], bussa(oid, 111))


def scena_rinnovo(aid):
    print("\n── 6. IL RINNOVO ──")
    TG["stato_membro"][111] = "member"
    prima = abbonato()["scade"]
    oid = compra(aid)
    prova("chi e' dentro non riceve un link, e l'ordine si chiude subito",
          ("released", [], [("venditore", PREZZO)]),
          (stato(oid), [m for m, _d in BOT if m == "createChatInviteLink"],
           uscite()))
    prova("...con un mese in piu' sulla scadenza di prima",
          prima + SRV.ABBONAMENTO_GIORNI * 86400, abbonato()["scade"])
    prova("...e chi compra lo legge", True,
          "Abbonamento a «Bitcoin On» rinnovato" in detti_a(111))
    TG["stato_membro"][111] = "left"
    oid2 = compra(aid)
    prova("chi e' uscito da solo riceve un link nuovo",
          ("shipped", 1), (stato(oid2), len(
              [m for m, _d in BOT if m == "createChatInviteLink"])))
    # ...e rientra col suo link: la ronda (7.) lo vuole dentro, senza un
    # mese pagato e mai usato in mano (quello ferma «ricompri», 18.)
    prova("...e col link rientra", "approveChatJoinRequest",
          bussa(oid2, 111)[0])
    TG["stato_membro"][111] = "member"
    return oid2


def ronda():
    pulisci_giro()
    asyncio.run(SRV.ronda_abbonamenti())
    return [m for m, _d in BOT if m != "getChat"]


def scena_ronda():
    print("\n── 7. LA RONDA ──")
    adesso = int(time.time())
    db_esegui("UPDATE abbonati_canale SET scade=?, avviso_prima_il=0, "
              "avviso_scaduto_il=0 WHERE compratore_id=111",
              adesso + 2 * 86400)
    ronda()
    prova("tre giorni prima: il promemoria, col tasto per rinnovare",
          (True, [(111, "🔑 Rinnova",
                   f"{SRV.URL_PUBBLICO}/annuncio/{AID[0]}")]),
          ("scade il" in detti_a(111), TASTI))
    ronda()
    prova("...una volta sola", "", detti_a(111))
    db_esegui("UPDATE abbonati_canale SET scade=? WHERE compratore_id=111",
              adesso - 3600)
    ronda()
    prova("il giorno della scadenza: il secondo promemoria", True,
          "è scaduto oggi" in detti_a(111))
    db_esegui("UPDATE abbonati_canale SET scade=? WHERE compratore_id=111",
              adesso - 4 * 86400)
    TG["rifiuta"].add("banChatMember")
    metodi = ronda()
    # (dopo un ban rifiutato si chiede chi e': un capo del canale non si
    # toglie e non si riprova, 19.)
    prova("il bot senza permessi: un avviso ai moderatori, nessuno fuori",
          (["banChatMember", "getChatMember"], 1, 0),
          (metodi, len(banco.AVVISI), abbonato()["espulso_il"]))
    ronda()
    prova("...e l'avviso non si ripete a ogni giro", 0, len(banco.AVVISI))
    TG["rifiuta"].discard("banChatMember")
    metodi = ronda()
    prova("dopo la tolleranza: fuori, ma libero di rientrare",
          ["banChatMember", "unbanChatMember"], metodi)
    prova("...e tolto solo lui, col suo numero Telegram",
          [111, 111], [d["user_id"] for m, d in BOT if m.endswith("ChatMember")])
    prova("chi esce e chi vende lo sanno",
          (True, True, True), (abbonato()["espulso_il"] > 0,
                               "sei uscito da «Bitcoin On»" in detti_a(111),
                               "uscito da «Bitcoin On»" in detti_a(222)))
    prova("un uscito la ronda non lo tocca piu'", [], ronda())


def scena_guasto(aid):
    print("\n── 8. IL GUASTO AL PAGAMENTO ──")
    TG["rifiuta"].add("createChatInviteLink")
    TG["stato_membro"][111] = "left"
    oid = compra(aid)
    prova("Telegram dice di no: l'ordine resta pagato, i moderatori sanno",
          ("locked", 1), (stato(oid), len(banco.AVVISI)))
    TG["rifiuta"].discard("createChatInviteLink")
    ronda()
    prova("la ronda rifa' il link", ("shipped", 1), (stato(oid), db_uno(
        "SELECT COUNT(*) FROM abbonamenti_link WHERE ordine_id=?", oid)[0]))
    return oid


def scena_disputa(oid):
    print("\n── 9. LA DISPUTA PRIMA DI ENTRARE ──")
    banco.come(111)
    banco.chiama(SRV.apri_disputa, oid, "", "")
    prova("in disputa il link non apre", ["declineChatJoinRequest"],
          bussa(oid, 111))


def scena_nostr(aid):
    print("\n── 10. CHI COMPRA CON LA SOLA NOSTR ──")
    oid = compra(aid, chi=-5)
    metodi = bussa(oid, 777)
    prova("entra il primo che usa il link",
          ["approveChatJoinRequest", "revokeChatInviteLink"],
          [m for m in metodi if m != "getChat"])
    prova("...e il suo numero Telegram e' quello che la ronda togliera'",
          777, abbonato(-5)["membro_tg"])


def scena_campanello():
    print("\n── 11. IL CAMPANELLO ──")
    prova("con un canale chiede anche le richieste d'ingresso", True,
          "chat_join_request" in SRV.aggiornamenti_chiesti())
    SRV.CANALI_ABBONAMENTO = {}
    prova("senza, la richiesta e' quella di ieri", False,
          "chat_join_request" in SRV.aggiornamenti_chiesti())
    SRV.CANALI_ABBONAMENTO = {222: CANALE}
    BOT.clear()
    asyncio.run(SRV.gestisci_update({"chat_join_request": {
        "chat": {"id": -100999}, "from": {"id": 111},
        "invite_link": {"invite_link": "https://t.me/+altro"}}}))
    prova("un canale che non conosciamo non si tocca", [], BOT)
    # I LINK DI CHI AMMINISTRA (20 nov 2026, Andrea: gli iscritti da
    # YouTube entrano coi suoi link): nel NOSTRO canale una richiesta
    # che non viene da un link nostro resta a lui — niente rifiuto
    BOT.clear()
    asyncio.run(SRV.gestisci_update({"chat_join_request": {
        "chat": {"id": CANALE}, "from": {"id": 777},
        "invite_link": {"invite_link": "https://t.me/+youtube",
                        "name": "Iscritti YouTube"}}}))
    prova("nel nostro canale il link di chi amministra non si tocca",
          [], BOT)
    BOT.clear()
    asyncio.run(SRV.gestisci_update({"chat_join_request": {
        "chat": {"id": CANALE}, "from": {"id": 777},
        "invite_link": {"invite_link": "https://t.me/+finto",
                        "name": "Barattolo ordine 999999"}}}))
    prova("...nemmeno col nome di un ordine che non c'e'", [], BOT)


# ---------------------------------------------------------------
# 12. SATISPAY (7 dic 2026, cantiere abbonamento-satispay)
LINK_SP = "https://web.satispay.com/app/match/link/user/S6Y-CON--PROVA?amount=2500&currency=EUR"


def satispay_pagato(aid, chi=111, corpo=None):
    """«✅ Ho pagato»; `corpo` e' quello che manda il client (dal 7 dic
    2026 la cifra vista, `cent`; il client di ieri manda {})."""
    banco.come(chi)
    return banco.chiama(SRV.abbonamento_satispay_pagato, aid, None,
                        corpo={} if corpo is None else corpo)


def satispay_foglio(aid, chi=111):
    banco.come(chi)
    return banco.chiama(SRV.abbonamento_satispay_foglio, aid)


def ultima_satispay(chi=111):
    return db_uno("SELECT * FROM abbonamenti_satispay WHERE compratore_id=? "
                  "ORDER BY id DESC LIMIT 1", chi)


def tocca(rid, azione, chi=222):
    """Il tocco su un tasto sotto il messaggio a chi vende."""
    BOT.clear()
    asyncio.run(SRV.gestisci_update({"callback_query": {
        "id": "q1", "from": {"id": chi}, "data": f"abs:{azione}:{rid}",
        "message": {"chat": {"id": chi}, "message_id": 7}}}))
    return " || ".join(d.get("text", "") for m, d in BOT
                       if m == "editMessageText")


def bussa_satispay(rid, chi, col_nome=False):
    r = db_uno("SELECT link FROM abbonamenti_satispay WHERE id=?", rid)
    upd = {"chat_join_request": {
        "chat": {"id": CANALE, "type": "channel"},
        "from": {"id": chi, "is_bot": False, "first_name": "X"},
        "invite_link": {"invite_link": "" if col_nome else (r[0] if r else ""),
                        "name": f"Barattolo Satispay {rid}"}}}
    BOT.clear()
    asyncio.run(SRV.gestisci_update(upd))
    return [m for m, _d in BOT if m != "getChat"]


def a_chi_vende():
    return [d for m, d in BOT if m == "sendMessage"
            and d.get("chat_id") == 222]


def scena_satispay(aid):
    print("\n── 12. SATISPAY ──")
    f = SRV.link_satispay_di
    SRV.SATISPAY_ABBONAMENTO = {}
    prova("senza la riga nel config niente Satispay", "", f(222))
    SRV.SATISPAY_ABBONAMENTO = {"222": LINK_SP, 111: LINK_SP}
    prova("chi vende abbonamenti ha il suo link (chiave anche come testo); "
          "chi non ha un canale no", (LINK_SP, ""), (f(222), f(111)))
    SRV.ABBONAMENTI_CANALE = False
    prova("a leva degli abbonamenti spenta, niente Satispay", "", f(222))
    SRV.ABBONAMENTI_CANALE = True
    buono = SRV.link_satispay_buono
    prova("solo link di Satispay, in https, senza credenziali ne' porte",
          ("", "", "", "", "", LINK_SP),
          (buono("http://web.satispay.com/app/x"),
           buono("https://web.satispay.com.truffa.it/app/x"),
           buono("https://u:p@web.satispay.com/app/x"),
           buono("https://web.satispay.com:8443/app/x"),
           buono('https://web.satispay.com/app/x"><script>'), buono(LINK_SP)))
    con_cifra = SRV.link_satispay_con_cifra(LINK_SP, 4000)
    prova("la cifra la dice l'annuncio: amount riscritto, una volta",
          (True, 1, True),
          ("amount=4000" in con_cifra, con_cifra.count("amount="),
           con_cifra.startswith("https://web.satispay.com/app/match/link/"
                                "user/S6Y-CON--PROVA?")))
    prova("gli euro come li legge una persona", ("25 €", "24,50 €"),
          (SRV.euro_satispay(2500), SRV.euro_satispay(2450)))
    SRV.SATISPAY_ABBONAMENTO = {222: LINK_SP}
    righe = SRV.arricchisci_righe_vetrina([{"id": aid, "abbonamento": 1}])
    prova("la vetrina dice che c'e' anche Satispay, e il link non esce",
          (True, False), (righe[0].get("abbonamento_satispay"),
                          any("satispay.com" in str(v)
                              for v in righe[0].values())))

    pulisci_giro()
    d = satispay_foglio(aid)
    prova("il foglio: annuncio in sats, la cifra al cambio di adesso",
          (True, "40 €", False), ("amount=4000" in d["link"], d["euro"],
                                  d["in_attesa"]))
    db_esegui("UPDATE annunci SET valuta='eur', prezzo_eur=25 WHERE id=?", aid)
    d = satispay_foglio(aid)
    prova("annuncio in euro: la cifra del listino", (True, "25 €"),
          ("amount=2500" in d["link"], d["euro"]))

    alza("chi vende non paga il suo abbonamento",
         lambda: satispay_pagato(aid, chi=222), 400, "stessi annunci")
    pulisci_giro()
    satispay_pagato(aid)
    s = ultima_satispay()
    msg = a_chi_vende()
    prova("«Ho pagato»: una richiesta in attesa, e chi vende ha il messaggio "
          "coi due tasti",
          ("", 2500, 1, True, [f"abs:ok:{s['id']}", f"abs:no:{s['id']}"]),
          (s["esito"], s["euro_cent"], len(msg),
           "💶 Compra dice di averti mandato 25 € su Satispay per "
           "«Bitcoin On»." == msg[0]["text"],
           [b["callback_data"]
            for b in msg[0]["reply_markup"]["inline_keyboard"][0]]))
    BOT.clear()
    satispay_pagato(aid)
    prova("un secondo tocco non manda un secondo messaggio",
          (0, 1, True), (len(a_chi_vende()), db_uno(
              "SELECT COUNT(*) FROM abbonamenti_satispay")[0],
              satispay_foglio(aid)["in_attesa"]))
    prova("il tocco di un altro non conta", ("", ""),
          (tocca(s["id"], "ok", chi=555), ultima_satispay()["esito"]))

    pulisci_giro()
    detto = tocca(s["id"], "no")
    prova("«Non arrivati»: chi compra lo sa, col tasto per l'annuncio",
          ("non_arrivati", "👌 Ok: gli abbiamo scritto che non lo trovi.",
           True, [(111, "Apri l'annuncio",
                   f"{SRV.URL_PUBBLICO}/annuncio/{aid}")]),
          (ultima_satispay()["esito"], detto,
           "Vende non ha trovato il tuo pagamento Satispay. Scrivigli "
           "dall'annuncio con «💬 Contatta»." in detti_a(111), TASTI))
    prova("...e un secondo tocco dice che e' gia' deciso", "Già deciso.",
          tocca(s["id"], "ok"))

    # chi era uscito (la ronda l'ha tolto): l'«arrivati» manda il link
    TG["stato_membro"][111] = "left"
    pulisci_giro()
    satispay_pagato(aid)
    s = ultima_satispay()
    pulisci_giro()
    detto = tocca(s["id"], "ok")
    s = ultima_satispay()
    crea = [d for m, d in BOT if m == "createChatInviteLink"]
    prova("«Arrivati»: il link nasce col suo nome e la richiesta d'ingresso",
          ("✅ Fatto: il link è partito.", 1, f"Barattolo Satispay {s['id']}",
           True, True),
          (detto, len(crea), crea[0]["name"], crea[0]["creates_join_request"],
           s["consegnato_il"] > 0))
    prova("...e arriva a chi compra, col nome del canale", (True, True),
          ("Pagamento Satispay arrivato!" in detti_a(111),
           s["link"] in detti_a(111) and "«Bitcoin On»" in detti_a(111)))
    prova("un estraneo col link Satispay viene rifiutato, e non lo consuma",
          (["declineChatJoinRequest"], 0),
          (bussa_satispay(s["id"], 555), ultima_satispay()["usato_da"]))
    pulisci_giro()
    prima = int(time.time())
    metodi = bussa_satispay(s["id"], 111, col_nome=True)
    a = abbonato()
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    prova("chi ha pagato entra (anche col link troncato), il link si revoca",
          ["approveChatJoinRequest", "revokeChatInviteLink"], metodi)
    prova("...e' di nuovo abbonato, fino a fra 30 giorni", (0, 111, True),
          (a["espulso_il"], a["membro_tg"],
           prima + trenta <= a["scade"] <= prima + trenta + 5))
    prova("...e NESSUN sats si muove: gli euro sono gia' di chi vende",
          [], uscite())
    prova("chi compra e chi vende lo leggono", (True, True),
          ("Sei dentro «Bitcoin On»" in detti_a(111),
           "entrato in «Bitcoin On»:</b> ha pagato con Satispay."
           in detti_a(222)))
    prova("il link usato non apre piu' niente", ["declineChatJoinRequest"],
          bussa_satispay(s["id"], 111))

    TG["stato_membro"][111] = "member"
    prima = abbonato()["scade"]
    satispay_pagato(aid)
    s = ultima_satispay()
    pulisci_giro()
    detto = tocca(s["id"], "ok")
    scade = prima + trenta
    prova("chi e' dentro: niente link, un mese in piu', e lo sanno tutti e due",
          ([], scade, True,
           f"✅ Fatto: abbonamento rinnovato fino al "
           f"{SRV._giorno_abbonamento(scade)}."),
          ([m for m, _d in BOT if m == "createChatInviteLink"],
           abbonato()["scade"],
           "Abbonamento a «Bitcoin On» rinnovato" in detti_a(111), detto))

    TG["stato_membro"][111] = "left"
    TG["rifiuta"].add("createChatInviteLink")
    satispay_pagato(aid)
    s1 = ultima_satispay()
    pulisci_giro()
    detto = tocca(s1["id"], "ok")
    prova("Telegram dice di no: chi vende lo sa, i moderatori pure, niente "
          "consegnato",
          ("⚠️ Confermato, ma Telegram non ha creato il link: riprovo da solo.",
           1, 0),
          (detto, len(banco.AVVISI), ultima_satispay()["consegnato_il"]))
    TG["rifiuta"].discard("createChatInviteLink")
    ronda()
    s1 = ultima_satispay()
    prova("la ronda rifa' il link, e chi compra lo riceve",
          (True, True), (s1["consegnato_il"] > 0 and bool(s1["link"]),
                         "Pagamento Satispay arrivato!" in detti_a(111)))

    # pagato due volte prima di entrare: entrando con uno, i mesi sono due
    satispay_pagato(aid)
    s2 = ultima_satispay()
    tocca(s2["id"], "ok")
    prima = abbonato()["scade"]
    pulisci_giro()
    metodi = bussa_satispay(ultima_satispay()["id"], 111)
    prova("due mesi pagati e mai usati: entrando si sommano, e i due link "
          "si revocano",
          (["approveChatJoinRequest", "revokeChatInviteLink",
            "revokeChatInviteLink"], prima + 2 * trenta, 2),
          (metodi, abbonato()["scade"], db_uno(
              "SELECT COUNT(*) FROM abbonamenti_satispay WHERE id IN (?,?) "
              "AND usato_da=111", s1["id"], s2["id"])[0]))
    prova("...e il primo link, ormai usato, non apre piu'",
          ["declineChatJoinRequest"], bussa_satispay(s1["id"], 111))

    satispay_pagato(aid)
    s = ultima_satispay()
    db_esegui("UPDATE abbonamenti_satispay SET dichiarato_il=? WHERE id=?",
              int(time.time()) - 49 * 3600, s["id"])
    ronda()
    msg = a_chi_vende()
    giorno = SRV._giorno_abbonamento(int(time.time()) - 49 * 3600)
    # chi vende ha gia' confermato altri pagamenti di Compra: il
    # sollecito lo ricorda (13. le cure della revisione)
    ultimo = SRV._giorno_abbonamento(db_uno(
        "SELECT MAX(deciso_il) FROM abbonamenti_satispay WHERE "
        "compratore_id=111 AND esito='arrivati'")[0])
    prova("dopo 48 ore senza risposta: UN sollecito a chi vende, coi tasti",
          (1, f"⏰ Compra aspetta ancora: dice di averti mandato 25 € su "
              f"Satispay il {giorno}.\n\nL'ultimo pagamento che hai "
              f"confermato è del {ultimo}: controlla che questo sia nuovo.",
           f"abs:ok:{s['id']}"),
          (len(msg), msg[0]["text"] if msg else "",
           msg[0]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
           if msg else ""))
    ronda()
    prova("...una volta sola", [], a_chi_vende())
    tocca(s["id"], "no")

    pulisci_giro()
    satispay_pagato(aid, chi=-5)
    s = ultima_satispay(-5)
    tocca(s["id"], "ok")
    prova("con la sola Nostr entra il primo che usa il link",
          ["approveChatJoinRequest", "revokeChatInviteLink"],
          bussa_satispay(s["id"], 888))

    SRV.SATISPAY_ABBONAMENTO = {}
    alza("tolta la riga dal config, il foglio non si apre",
         lambda: satispay_foglio(aid), 404, "Satispay")
    alza("...e «Ho pagato» non passa",
         lambda: satispay_pagato(aid), 404, "Satispay")
    righe = SRV.arricchisci_righe_vetrina([{"id": aid, "abbonamento": 1}])
    prova("...e la vetrina non mostra il tasto", False,
          righe[0].get("abbonamento_satispay"))
    SRV.SATISPAY_ABBONAMENTO = {222: LINK_SP}


# ---------------------------------------------------------------
# 13. SATISPAY, LE CURE DELLA REVISIONE (7 dic 2026: la revisione della
# promozione; le scritte nuove approvate da Andrea)
async def insieme(*giri):
    return await asyncio.gather(*giri)


def confermata(aid, chi=111):
    """Una richiesta che chi vende ha gia' confermato, non consegnata
    (come dopo un Telegram muto): la consegna la fa chi la chiama."""
    adesso = int(time.time())
    con = SRV.db()
    rid = con.execute(
        "INSERT INTO abbonamenti_satispay(annuncio_id, canale, "
        "compratore_id, venditore_id, euro_cent, dichiarato_il, esito, "
        "deciso_il) VALUES(?,?,?,222,4000,?,'arrivati',?)",
        (aid, CANALE, chi, adesso, adesso)).lastrowid
    con.commit()
    con.close()
    return rid


def dentro(si=True):
    """111 dentro (abbonato fino a fra dieci giorni), o tolto dalla ronda."""
    adesso = int(time.time())
    TG["stato_membro"][111] = "member" if si else "left"
    db_esegui("UPDATE abbonati_canale SET espulso_il=?, scade=? "
              "WHERE canale=? AND compratore_id=111",
              0 if si else adesso, adesso + 10 * 86400, CANALE)


def scena_satispay_cure(aid):
    print("\n── 13. SATISPAY, LE CURE DELLA REVISIONE ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    giorno = SRV._giorno_abbonamento
    db_esegui("UPDATE annunci SET valuta='sats', prezzo_eur=0 WHERE id=?", aid)
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()

    # 1) LA SCADENZA SI LEGGE DOPO LE ATTESE DI TELEGRAM: due giri che
    # si incrociano (`cede`) sommano i loro mesi
    dentro()
    prima = abbonato()["scade"]
    r1, r2 = confermata(aid), confermata(aid)
    pulisci_giro()
    TG["cede"] = {"getChatMember": 3}
    esiti = asyncio.run(insieme(SRV._satispay_consegna(r1),
                                SRV._satispay_consegna(r2)))
    TG["cede"] = {}
    prova("due conferme insieme di chi e' dentro: i due mesi si sommano",
          (prima + 2 * trenta,
           [f"rinnovato:{prima + trenta}", f"rinnovato:{prima + 2 * trenta}"]),
          (abbonato()["scade"], sorted(esiti)))
    # nei due ordini: scrive per primo chi ha cominciato prima, e la
    # lettura vecchia da curare e' quella dell'ALTRO
    for sats_prima in (True, False):
        prima = abbonato()["scade"]
        r3 = confermata(aid)
        banco.come(111)
        oid = banco.chiama(SRV.compra, None, corpo={
            "annuncio_id": aid, "quantita": 1,
            "consegna": "digitale"})["ordine_id"]
        pulisci_giro()
        TG["cede"] = {"getChatMember": 3}
        giri = [SRV._incassa_ordine(oid), SRV._satispay_consegna(r3)]
        esiti = asyncio.run(insieme(*(giri if sats_prima else giri[::-1])))
        TG["cede"] = {}
        prova("una conferma Satispay insieme a un rinnovo in sats ("
              + ("i sats cominciano prima" if sats_prima else
                 "Satispay comincia prima")
              + "): due mesi, e l'ordine in sats si chiude",
              (prima + 2 * trenta, "released", True),
              (abbonato()["scade"], stato(oid),
               str(esiti[1 if sats_prima else 0]).startswith("rinnovato:")))
    prima = abbonato()["scade"]
    rid = confermata(aid)
    pulisci_giro()
    TG["cede"] = {"getChatMember": 3}
    esiti = asyncio.run(insieme(SRV._satispay_consegna(rid),
                                SRV._satispay_consegna(rid)))
    TG["cede"] = {}
    prova("la STESSA conferma consegnata due volte insieme: un mese solo, "
          "e tutti e due i giri dicono il rinnovo (niente «riprovo»)",
          ([f"rinnovato:{prima + trenta}"] * 2, prima + trenta),
          (esiti, abbonato()["scade"]))
    con = SRV.db()
    db_esegui("UPDATE abbonati_canale SET espulso_il=1 WHERE canale=? "
              "AND compratore_id=111", CANALE)
    prova("chi e' stato tolto nel frattempo non si allunga: gli serve il "
          "link", 0, SRV._allunga_abbonato(con, CANALE, 111, aid,
                                           int(time.time())))
    con.rollback()
    con.close()

    # 2) IL TOCCO E LA RONDA INSIEME, sul link: uno solo resta, e chi
    # arriva secondo dice com'e' andata
    dentro(False)
    rid = confermata(aid)
    pulisci_giro()
    TG["cede"] = {"createChatInviteLink": 2}
    esiti = asyncio.run(insieme(SRV._satispay_consegna(rid),
                                SRV._satispay_consegna(rid)))
    TG["cede"] = {}
    prova("lo stesso «arrivati» consegnato due volte insieme: due link "
          "nati, uno revocato, un messaggio solo, e tutti e due dicono «link»",
          (["link", "link"], 2, 1, 1),
          (esiti, len([m for m, _d in BOT if m == "createChatInviteLink"]),
           len([m for m, _d in BOT if m == "revokeChatInviteLink"]),
           detti_a(111).count("Pagamento Satispay arrivato!")))

    # 3) CHI VENDE SA DELL'ULTIMO PAGAMENTO CHE HA CONFERMATO
    db_esegui("DELETE FROM abbonamenti_satispay")
    dentro()
    pulisci_giro()
    satispay_pagato(aid, corpo={"cent": 4000})
    s = ultima_satispay()
    prova("la prima richiesta: il messaggio di sempre, senza nota",
          "💶 Compra dice di averti mandato 40 € su Satispay per "
          "«Bitcoin On».", (a_chi_vende() or [{}])[0].get("text"))
    tocca(s["id"], "ok")
    deciso = ultima_satispay()["deciso_il"]
    nota = (f"\n\nL'ultimo pagamento che hai confermato è del "
            f"{giorno(deciso)}: controlla che questo sia nuovo.")
    pulisci_giro()
    satispay_pagato(aid, corpo={"cent": 4000})
    s = ultima_satispay()
    prova("la seconda: chi vende legge il giorno dell'ultimo pagamento "
          "che ha confermato", "💶 Compra dice di averti mandato 40 € su "
          "Satispay per «Bitcoin On»." + nota,
          (a_chi_vende() or [{}])[0].get("text"))
    db_esegui("UPDATE abbonamenti_satispay SET dichiarato_il=? WHERE id=?",
              int(time.time()) - 49 * 3600, s["id"])
    ronda()
    prova("...e anche nel sollecito", True,
          str((a_chi_vende() or [{}])[0].get("text")).endswith(nota))
    tocca(s["id"], "no")

    # 4) LA CIFRA VISTA NEL FOGLIO arriva a chi vende
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    d = satispay_foglio(aid)
    prova("il foglio dice anche la cifra in centesimi", (4000, "40 €"),
          (d.get("cent"), d["euro"]))
    pulisci_giro()
    satispay_pagato(aid, corpo={"cent": 3990})
    prova("«Ho pagato» col cambio mosso di poco: vale la cifra vista, ed "
          "e' quella che legge chi vende", (3990, True),
          (ultima_satispay()["euro_cent"],
           "39,90 €" in (a_chi_vende() or [{}])[0].get("text", "")))
    tocca(ultima_satispay()["id"], "no")
    cifre = []
    for corpo in ({"cent": 3000}, {"cent": "3990"}, {"cent": True}, {}):
        satispay_pagato(aid, corpo=corpo)
        cifre.append(ultima_satispay()["euro_cent"])
        tocca(ultima_satispay()["id"], "no")
    prova("lontana, scritta come testo, un booleano o assente (il client "
          "di ieri): vale la cifra di adesso", [4000] * 4, cifre)
    f = SRV.cent_satispay_detto
    prova("il margine: il 2%, almeno 2 centesimi; senza cambio niente",
          (3920, 4000, 3, 0), (f(4000, 3920), f(4000, 3919), f(1, 3),
                               f(0, 3990)))

    # 5) A CHE PUNTO SEI, NEL FOGLIO: «Ho pagato» non torna finche' il
    # pagamento confermato non e' diventato un ingresso
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    dentro()
    d = satispay_foglio(aid)
    prova("chi e' abbonato legge fino a quando, sopra le istruzioni del "
          "mese dopo", (giorno(abbonato()["scade"]), False, False, "", True),
          (d.get("fino_al"), d["in_attesa"], d.get("confermato"),
           d.get("invito"), "amount=4000" in d["link"]))
    satispay_pagato(aid, corpo={"cent": 4000})
    d = satispay_foglio(aid)
    prova("detto «Ho pagato»: in attesa", (True, False, ""),
          (d["in_attesa"], d.get("confermato"), d.get("invito")))
    tocca(ultima_satispay()["id"], "no")
    dentro(False)
    TG["rifiuta"].add("createChatInviteLink")
    satispay_pagato(aid, corpo={"cent": 4000})
    tocca(ultima_satispay()["id"], "ok")
    d = satispay_foglio(aid)
    prova("confermato, ma il link non e' ancora nato: il foglio lo dice "
          "(e non chiede di pagare di nuovo)", (True, False, "", ""),
          (d.get("confermato"), d["in_attesa"], d.get("invito"),
           d.get("fino_al")))
    TG["rifiuta"].discard("createChatInviteLink")
    ronda()
    d = satispay_foglio(aid)
    s = ultima_satispay()
    prova("il link nato e mai usato si ritrova nel foglio, con le parole "
          "del messaggio in chat", (False, True, True),
          (d.get("confermato"), bool(s["link"]) and s["link"] in
           str(d.get("invito")),
           "Pagamento Satispay arrivato!</b> " + str(d.get("invito"))
           in detti_a(111)))
    SRV._SECCHI.clear()
    prova("...solo nel foglio di chi ha pagato", "",
          satispay_foglio(aid, chi=555).get("invito"))
    bussa_satispay(s["id"], 111)
    d = satispay_foglio(aid)
    prova("entrato: il link sparisce dal foglio, che dice fino a quando",
          ("", giorno(abbonato()["scade"])), (d.get("invito"),
                                              d.get("fino_al")))

    # 6) IL CANALE SPENTO: niente «riprovo da solo» a vuoto, e la ronda
    # consegna quando il canale torna
    SRV._SECCHI.clear()
    dentro(False)
    for nome, spegni, riaccendi in (
            ("leva spenta", lambda: setattr(SRV, "ABBONAMENTI_CANALE", False),
             lambda: setattr(SRV, "ABBONAMENTI_CANALE", True)),
            ("canale tolto dal config",
             lambda: setattr(SRV, "CANALI_ABBONAMENTO", {}),
             lambda: setattr(SRV, "CANALI_ABBONAMENTO", {222: CANALE}))):
        satispay_pagato(aid, corpo={"cent": 4000})
        s = ultima_satispay()
        spegni()
        pulisci_giro()
        detto = tocca(s["id"], "ok")
        prova(f"{nome}: chi vende legge che il link parte alla "
              f"riaccensione, e i moderatori non sono disturbati",
              ("⚠️ Confermato, ma l'abbonamento al canale adesso è spento: "
               "il link parte quando lo riaccendi.", 0, 0, []),
              (detto, len(banco.AVVISI), ultima_satispay()["consegnato_il"],
               [m for m, _d in BOT if m == "createChatInviteLink"]))
        ronda()
        prova("...la ronda non lo consegna finche' e' spento", 0,
              ultima_satispay()["consegnato_il"])
        riaccendi()
        ronda()
        s = ultima_satispay()
        prova("...riacceso, la ronda lo consegna e chi compra lo riceve",
              (True, True), (s["consegnato_il"] > 0 and bool(s["link"]),
                             "Pagamento Satispay arrivato!" in detti_a(111)))


# ---------------------------------------------------------------
# 14. LA RONDA E I RINNOVI CHE ARRIVANO MENTRE GIRA, E IL LINK CHE NON
# SERVE (7 dic 2026, la seconda revisione della promozione)
def riga_abbonato(chi, scade):
    """Un abbonato entrato coi nostri link, con la sua scadenza."""
    db_esegui("INSERT INTO abbonati_canale(canale, compratore_id, membro_tg, "
              "annuncio_id, ultimo_ordine, scade) VALUES(?,?,?,?,0,?) "
              "ON CONFLICT(canale, compratore_id) DO UPDATE SET "
              "scade=excluded.scade, espulso_il=0, avviso_prima_il=0, "
              "avviso_scaduto_il=0, guasto_il=0", CANALE, chi, chi, AID[0],
              scade)


def scena_ronda_e_rinnovi(aid):
    print("\n── 14. LA RONDA E I RINNOVI CHE ARRIVANO MENTRE GIRA ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    adesso = int(time.time())
    vecchia = adesso - 4 * 86400          # tolleranza finita: si esce
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()

    # 1) chi rinnova mentre la ronda e' su un altro abbonato: le righe
    # lette a inizio giro sono vecchie, quella riletta no
    riga_abbonato(111, vecchia)
    riga_abbonato(333, vecchia)
    TG["stato_membro"].update({111: "member", 333: "member"})
    r333 = confermata(aid, chi=333)
    pulisci_giro()
    TG["cede"] = {"banChatMember": 3, "getChatMember": 1}
    esiti = asyncio.run(insieme(SRV.ronda_abbonamenti(),
                                SRV._satispay_consegna(r333)))
    TG["cede"] = {}
    tolti = [d["user_id"] for m, d in BOT if m == "banChatMember"]
    prova("chi rinnova mentre la ronda gira non viene tolto: la ronda "
          "rilegge la sua riga prima del ban",
          ([111], 0, vecchia + trenta, f"rinnovato:{vecchia + trenta}"),
          (tolti, abbonato(333)["espulso_il"], abbonato(333)["scade"],
           esiti[1]))
    prova("...e non legge «sei uscito»", False,
          "sei uscito" in detti_a(333))
    # lo stesso coi promemoria: chi ha rinnovato non legge «è scaduto»
    riga_abbonato(111, vecchia)
    riga_abbonato(333, adesso - 3600)
    TG["stato_membro"].update({111: "member", 333: "member"})
    r333 = confermata(aid, chi=333)
    pulisci_giro()
    TG["cede"] = {"banChatMember": 3, "getChatMember": 1}
    asyncio.run(insieme(SRV.ronda_abbonamenti(),
                        SRV._satispay_consegna(r333)))
    TG["cede"] = {}
    prova("...e chi rinnova nei giorni di tolleranza non riceve «è scaduto "
          "oggi» per il mese gia' pagato", (False, True),
          ("è scaduto oggi" in detti_a(333),
           "rinnovato</b> fino al" in detti_a(333)))

    # 2) chi paga MENTRE il bot lo toglie: niente mese buttato dal ban,
    # riceve il link per rientrare
    riga_abbonato(111, vecchia)
    TG["stato_membro"][111] = "member"
    r111 = confermata(aid)
    pulisci_giro()
    TG["cede"] = {"banChatMember": 3}
    esiti = asyncio.run(insieme(SRV.ronda_abbonamenti(),
                                SRV._satispay_consegna(r111)))
    TG["cede"] = {}
    s = db_uno("SELECT link, consegnato_il FROM abbonamenti_satispay "
               "WHERE id=?", r111)
    prova("chi paga mentre il bot lo toglie: fuori, ma col link per "
          "rientrare (il mese non si perde)",
          ("link", True, vecchia, True),
          (esiti[1], abbonato()["espulso_il"] > 0, abbonato()["scade"],
           bool(s["link"]) and "Pagamento Satispay arrivato!" in detti_a(111)))
    pulisci_giro()
    metodi = bussa_satispay(r111, 111)
    prova("...e col link rientra, un mese da adesso",
          (["approveChatJoinRequest", "revokeChatInviteLink"], 0, True),
          (metodi, abbonato()["espulso_il"],
           abbonato()["scade"] >= int(time.time()) + trenta - 5))

    # 3) il promemoria e il rinnovo insieme: i promemoria del mese nuovo
    # restano da mandare
    riga_abbonato(111, int(time.time()) + 2 * 86400)
    TG["stato_membro"][111] = "member"
    prima = abbonato()["scade"]
    r111 = confermata(aid)
    pulisci_giro()
    TG["cede"] = {"notifica": 2}
    asyncio.run(insieme(SRV.ronda_abbonamenti(),
                        SRV._satispay_consegna(r111)))
    TG["cede"] = {}
    prova("promemoria e rinnovo insieme: il mese nuovo ha ancora il suo "
          "promemoria", (prima + trenta, 0),
          (abbonato()["scade"], abbonato()["avviso_prima_il"]))

    # 4) IL LINK CHE NON SERVE: chi e' gia' nel canale senza la riga
    # (entrato da YouTube) non puo' usarlo, e il foglio non resta fermo
    print("\n── 14b. IL LINK CHE NON SERVE ──")
    db_esegui("DELETE FROM abbonamenti_satispay")
    db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=444")
    db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
              "ln_address) VALUES(444,'Tubo','neg444',1,?)", A_COMPRA)
    SRV._SECCHI.clear()
    TG["stato_membro"][444] = "left"
    satispay_pagato(aid, chi=444, corpo={"cent": 4000})
    rid = ultima_satispay(444)["id"]
    tocca(rid, "ok")
    d = satispay_foglio(aid, chi=444)
    prova("fuori dal canale: il foglio mostra il suo link", True,
          bool(ultima_satispay(444)["link"])
          and ultima_satispay(444)["link"] in str(d.get("invito")))
    TG["stato_membro"][444] = "member"
    link444 = ultima_satispay(444)["link"]
    pulisci_giro()
    adesso = int(time.time())
    d = satispay_foglio(aid, chi=444)
    a = abbonato(444)
    prova("gia' nel canale (da YouTube, senza riga): il link non gli "
          "serve, e il mese fermo nel link conta adesso (terza revisione)",
          (True, 444, 0, "", False, False),
          (bool(a) and adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5,
           a["membro_tg"] if a else 0, a["espulso_il"] if a else -1,
           d.get("invito"), d["in_attesa"], d.get("confermato")))
    prova("...il foglio dice fino a quando, e «Ho pagato» e' quello del "
          "mese dopo", (SRV._giorno_abbonamento(a["scade"]), True),
          (d.get("fino_al"), "amount=" in d.get("link", "")))
    prova("...il link e' preso e revocato",
          (444, [link444]),
          (ultima_satispay(444)["usato_da"],
           [x["invite_link"] for m, x in BOT if m == "revokeChatInviteLink"]))
    prima = a["scade"]
    satispay_foglio(aid, chi=444)
    prova("...e il mese si conta una volta sola", prima, abbonato(444)["scade"])
    # un link consegnato da piu' di un mese, a chi e' fuori
    db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=444")
    TG["stato_membro"][444] = "left"
    rid = confermata(aid, chi=444)
    asyncio.run(SRV._satispay_consegna(rid))
    db_esegui("UPDATE abbonamenti_satispay SET consegnato_il=? WHERE id=?",
              int(time.time()) - trenta - 60, rid)
    d = satispay_foglio(aid, chi=444)
    prova("un link consegnato da piu' di un mese non tiene fermo il foglio",
          "", d.get("invito"))
    pulisci_giro()
    prova("...e resta buono: entrando si usa",
          ["approveChatJoinRequest", "revokeChatInviteLink"],
          bussa_satispay(rid, 444))


# ---------------------------------------------------------------
# 15. LE USCITE RIMASTE A META' (7 dic 2026, terza revisione della
# promozione): la prenotazione e' «in corso» (espulso_il negativo) finche'
# l'uscita non e' finita, e un giro interrotto lo riprende quello dopo
def in_corso(chi, da=600):
    """La prenotazione di un giro di `da` secondi fa, rimasta a meta'."""
    db_esegui("UPDATE abbonati_canale SET espulso_il=? WHERE canale=? "
              "AND compratore_id=?", -(int(time.time()) - da), CANALE, chi)


def scena_uscite_a_meta(aid):
    print("\n── 15. LE USCITE RIMASTE A META' ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    vecchia = int(time.time()) - 4 * 86400
    db_esegui("DELETE FROM abbonati_canale")
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    TG["vero_ban"] = True

    def tolti(chi):
        return [m for m, d in BOT if m.endswith("ChatMember")
                and m != "getChatMember" and d.get("user_id") == chi]

    # 1) fermo tra la prenotazione e il ban: era rimasto nel canale
    riga_abbonato(771, vecchia)
    in_corso(771)
    TG["stato_membro"][771] = "member"
    ronda()
    prova("un riavvio tra prenotazione e ban: il giro dopo lo toglie "
          "davvero, e chi esce e chi vende lo leggono una volta",
          (["banChatMember", "unbanChatMember"], "left", True, 1, 1),
          (tolti(771), TG["stato_membro"][771],
           abbonato(771)["espulso_il"] > 0,
           detti_a(771).count("sei uscito"),
           sum(1 for c, t in banco.DETTO if c == 222 and "uscito" in t)))
    prova("...e una volta chiusa non si riprende piu'", [], (ronda(), tolti(771))[1])

    # 2) fermo tra il ban e l'unban: era rimasto bandito
    riga_abbonato(772, vecchia)
    in_corso(772)
    TG["stato_membro"][772] = "kicked"
    ronda()
    prova("un riavvio tra ban e unban: il giro dopo lo sbanna, e potra' "
          "rientrare col link", ("left", True, 1),
          (TG["stato_membro"][772], abbonato(772)["espulso_il"] > 0,
           detti_a(772).count("sei uscito")))

    # 3) l'unban che non riesce: resta «in corso», si riprova
    riga_abbonato(773, vecchia)
    TG["stato_membro"][773] = "member"
    TG["rifiuta"].add("unbanChatMember")
    ronda()                     # (la ronda del collaudo azzera gli avvisi)
    prova("l'unban non riesce: resta «in corso» (bandito), nessun «sei "
          "uscito», i moderatori lo sanno",
          (True, "kicked", False, 1, True),
          (abbonato(773)["espulso_il"] < 0, TG["stato_membro"][773],
           "sei uscito" in detti_a(773), len(banco.AVVISI),
           abbonato(773)["guasto_il"] > 0))
    ronda()
    prova("...al giro dopo ci riprova, senza un secondo avviso",
          (["banChatMember", "unbanChatMember"], 0, True),
          (tolti(773), len(banco.AVVISI),
           abbonato(773)["espulso_il"] < 0))
    TG["rifiuta"].discard("unbanChatMember")
    ronda()
    prova("...e quando Telegram risponde l'uscita si chiude, una volta",
          ("left", True, 1),
          (TG["stato_membro"][773], abbonato(773)["espulso_il"] > 0,
           detti_a(773).count("sei uscito")))

    # 4) il ban che non riesce nella ripresa: la prenotazione torna indietro
    riga_abbonato(774, vecchia)
    in_corso(774)
    TG["stato_membro"][774] = "member"
    TG["rifiuta"].add("banChatMember")
    ronda()
    TG["rifiuta"].discard("banChatMember")
    prova("il ban che non riesce nella ripresa: la prenotazione torna "
          "indietro, e il giro dopo la rifa'", (0, "member", True),
          (abbonato(774)["espulso_il"], TG["stato_membro"][774],
           abbonato(774)["guasto_il"] > 0))
    ronda()
    prova("...e al giro dopo esce", ("left", True),
          (TG["stato_membro"][774], abbonato(774)["espulso_il"] > 0))

    # 5) chi paga mentre l'uscita aspetta ed e' ancora dentro (quarta
    # revisione): il pagamento annulla l'uscita e il mese si somma alla
    # scadenza di prima — i giorni in piu' li ha avuti, dentro
    db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
              "ln_address) VALUES(775,'Resta','neg775',1,?)", A_COMPRA)
    riga_abbonato(775, vecchia)
    in_corso(775)
    TG["stato_membro"][775] = "member"
    rid = confermata(aid, chi=775)
    pulisci_giro()
    esito = asyncio.run(SRV._satispay_consegna(rid))
    s = db_uno("SELECT link FROM abbonamenti_satispay WHERE id=?", rid)
    prova("chi paga con l'uscita in corso ed e' ancora dentro: l'uscita si "
          "annulla, il mese si somma, niente link",
          (f"rinnovato:{vecchia + trenta}", "", vecchia + trenta, 0, []),
          (esito, s["link"], abbonato(775)["scade"],
           abbonato(775)["espulso_il"],
           [m for m, d in BOT if m == "createChatInviteLink"]))
    d = satispay_foglio(aid, chi=775)
    prova("...il foglio dice fino a quando, e nessun link",
          (SRV._giorno_abbonamento(vecchia + trenta), ""),
          (d.get("fino_al"), d.get("invito")))
    ronda()
    prova("...e la ronda non lo toglie: nessun ban, nessun «sei uscito»",
          ([], 0, False),
          (tolti(775), abbonato(775)["espulso_il"],
           "sei uscito" in detti_a(775)))

    # 6) rientrato col link mentre la prenotazione aspettava: la ripresa
    # non lo tocca
    riga_abbonato(776, vecchia)
    in_corso(776)
    TG["stato_membro"][776] = "left"
    rid = confermata(aid, chi=776)
    asyncio.run(SRV._satispay_consegna(rid))
    bussa_satispay(rid, 776)
    ronda()
    prova("chi e' rientrato col link mentre l'uscita aspettava: la ripresa "
          "non lo toglie", ([], 0), (tolti(776), abbonato(776)["espulso_il"]))

    # 7) ...anche se rientra MENTRE la ronda riprende un altro: la riga si
    # rilegge subito prima del ban
    riga_abbonato(777, vecchia)
    in_corso(777)
    TG["stato_membro"][777] = "member"
    riga_abbonato(778, vecchia)
    in_corso(778)
    TG["stato_membro"][778] = "left"
    rid = confermata(aid, chi=778)
    asyncio.run(SRV._satispay_consegna(rid))
    pulisci_giro()
    TG["cede"] = {"banChatMember": 3}
    asyncio.run(insieme(SRV.ronda_abbonamenti(),
                        SRV._satispay_ingresso(rid, CANALE, 778)))
    TG["cede"] = {}
    prova("...anche se rientra mentre la ronda riprende un altro: tolto "
          "solo l'altro", (["banChatMember", "unbanChatMember"], [], 0),
          (tolti(777), [m for m in tolti(778) if m != "approveChatJoinRequest"],
           abbonato(778)["espulso_il"]))
    TG["vero_ban"] = False


# ---------------------------------------------------------------
# 16. CHI E' GIA' NEL CANALE E PAGA CON SATISPAY (7 dic 2026, terza
# revisione): il mese conta subito, e il foglio lo dice
def scena_gia_dentro_paga(aid):
    print("\n── 16. CHI E' GIA' NEL CANALE E PAGA CON SATISPAY ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    giorno = SRV._giorno_abbonamento
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    for chi in (781, 782, 783):
        db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=?", chi)
        db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                  "registrato,ln_address) VALUES(?,'Tubo',?,1,?)", chi,
                  f"neg{chi}", A_COMPRA)

    # 1) da YouTube, senza riga: il mese conta adesso, niente link
    TG["stato_membro"][781] = "member"
    satispay_pagato(aid, chi=781, corpo={"cent": 2500})
    rid = ultima_satispay(781)["id"]
    pulisci_giro()
    adesso = int(time.time())
    detto = tocca(rid, "ok")
    a = abbonato(781)
    s = ultima_satispay(781)
    prova("gia' nel canale senza riga: «Arrivati» fa contare il mese "
          "adesso, senza link",
          (True, 781, 0, [], "", True),
          (bool(a) and adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5,
           a["membro_tg"] if a else 0, a["espulso_il"] if a else -1,
           [m for m, d in BOT if m == "createChatInviteLink"], s["link"],
           s["consegnato_il"] > 0))
    prova("...chi vende e chi compra leggono il rinnovo, con la data",
          (f"✅ Fatto: abbonamento rinnovato fino al {giorno(a['scade'])}.",
           True),
          (detto, f"rinnovato</b> fino al {giorno(a['scade'])}"
           in detti_a(781)))
    d = satispay_foglio(aid, chi=781)
    prova("...e il foglio lo dice: «abbonato fino al», e «Ho pagato» e' "
          "quello del mese dopo",
          (giorno(a["scade"]), "", False, False, True),
          (d.get("fino_al"), d.get("invito"), d["in_attesa"],
           d.get("confermato"), "amount=" in d.get("link", "")))
    # il mese dopo, ancora dentro: si somma
    SRV._SECCHI.clear()
    satispay_pagato(aid, chi=781, corpo={"cent": 2500})
    prima = abbonato(781)["scade"]
    tocca(ultima_satispay(781)["id"], "ok")
    prova("...e il mese dopo si somma", prima + trenta, abbonato(781)["scade"])

    # 2) tolto dalla ronda, poi rimesso dentro a mano: la riga torna viva
    adesso = int(time.time())
    riga_abbonato(782, adesso - 10 * 86400)
    db_esegui("UPDATE abbonati_canale SET espulso_il=? WHERE compratore_id=?",
              adesso - 6 * 86400, 782)
    TG["stato_membro"][782] = "member"
    rid = confermata(aid, chi=782)
    pulisci_giro()
    esito = asyncio.run(SRV._satispay_consegna(rid))
    a = abbonato(782)
    prova("tolto e rimesso dentro a mano: il mese conta adesso, la riga "
          "torna viva", (True, 0, []),
          (esito == f"rinnovato:{a['scade']}"
           and adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5,
           a["espulso_il"], [m for m, d in BOT if m == "createChatInviteLink"]))

    # 3) un link fermo (pagato da fuori) e poi un mese pagato da dentro:
    # contano tutti e due, e il link si revoca
    TG["stato_membro"][783] = "left"
    rid1 = confermata(aid, chi=783)
    asyncio.run(SRV._satispay_consegna(rid1))
    link1 = db_uno("SELECT link FROM abbonamenti_satispay WHERE id=?", rid1)[0]
    TG["stato_membro"][783] = "member"
    rid2 = confermata(aid, chi=783)
    pulisci_giro()
    adesso = int(time.time())
    asyncio.run(SRV._satispay_consegna(rid2))
    a = abbonato(783)
    prova("un link fermo e un mese pagato da dentro: due mesi, e il link "
          "si revoca", (True, [link1], 783),
          (adesso + 2 * trenta - 5 <= a["scade"] <= adesso + 2 * trenta + 5,
           [x["invite_link"] for m, x in BOT if m == "revokeChatInviteLink"],
           db_uno("SELECT usato_da FROM abbonamenti_satispay WHERE id=?",
                  rid1)[0]))

    # 4) chi compra con la sola Nostr: niente numero Telegram da guardare,
    # il link come prima
    rid = confermata(aid, chi=-5)
    pulisci_giro()
    prova("con la sola Nostr: il link come prima",
          ("link", []),
          (asyncio.run(SRV._satispay_consegna(rid)),
           [d for m, d in BOT if m == "getChatMember"]))


# ---------------------------------------------------------------
# 17. CHI E' GIA' NEL CANALE E COMPRA IN SATS (7 dic 2026, quarta
# revisione della promozione): come con Satispay, il mese conta subito e
# l'ordine si chiude come un rinnovo, senza un link che non puo' usare
def scena_gia_dentro_sats(aid):
    print("\n── 17. CHI E' GIA' NEL CANALE E COMPRA IN SATS ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    for chi in (791, 792, 793, 794):
        db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=?", chi)
        db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                  "registrato,ln_address) VALUES(?,'Compra',?,1,?)", chi,
                  f"neg{chi}", A_COMPRA)

    def link_creati():
        return [m for m, d in BOT if m == "createChatInviteLink"]

    # 1) da YouTube, senza riga
    TG["stato_membro"][791] = "member"
    adesso = int(time.time())
    oid = compra(aid, chi=791)
    a = abbonato(791)
    prova("gia' nel canale senza riga, compra in sats: niente link, "
          "l'ordine si chiude come un rinnovo e i sats arrivano",
          ("released", [], [("venditore", PREZZO)]),
          (stato(oid), link_creati(), uscite()))
    prova("...il mese conta da adesso, ed e' un abbonato come gli altri",
          (True, 791, 0, oid),
          (bool(a) and adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5,
           a["membro_tg"] if a else 0, a["espulso_il"] if a else -1,
           a["ultimo_ordine"] if a else 0))
    prova("...e chi compra legge il rinnovo, con la data", True,
          f"rinnovato</b> fino al {SRV._giorno_abbonamento(a['scade'])}"
          in detti_a(791))

    # 2) tolto dalla ronda e rimesso dentro a mano
    adesso = int(time.time())
    riga_abbonato(792, adesso - 10 * 86400)
    db_esegui("UPDATE abbonati_canale SET espulso_il=? WHERE compratore_id=?",
              adesso - 6 * 86400, 792)
    TG["stato_membro"][792] = "member"
    oid = compra(aid, chi=792)
    a = abbonato(792)
    prova("tolto e rimesso dentro a mano: il mese conta adesso, la riga "
          "torna viva", ("released", [], 0, True),
          (stato(oid), link_creati(), a["espulso_il"],
           adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5))

    # 3) un link Satispay fermo (pagato da fuori), poi un mese in sats da
    # dentro: contano tutti e due, e il link si revoca
    TG["stato_membro"][793] = "left"
    rid = confermata(aid, chi=793)
    asyncio.run(SRV._satispay_consegna(rid))
    link1 = db_uno("SELECT link FROM abbonamenti_satispay WHERE id=?", rid)[0]
    TG["stato_membro"][793] = "member"
    adesso = int(time.time())
    oid = compra(aid, chi=793)
    a = abbonato(793)
    prova("un link Satispay fermo e un mese in sats da dentro: due mesi, e "
          "il link si revoca", ("released", True, [link1], 793),
          (stato(oid),
           adesso + 2 * trenta - 5 <= a["scade"] <= adesso + 2 * trenta + 5,
           [x["invite_link"] for m, x in BOT if m == "revokeChatInviteLink"],
           db_uno("SELECT usato_da FROM abbonamenti_satispay WHERE id=?",
                  rid)[0]))

    # 4) con l'uscita in corso ma ancora dentro (quarta revisione): il
    # pagamento la annulla, e l'ordine si chiude come un rinnovo
    adesso = int(time.time())
    vecchia = adesso - 4 * 86400
    riga_abbonato(794, vecchia)
    db_esegui("UPDATE abbonati_canale SET espulso_il=? WHERE compratore_id=?",
              -(adesso - 60), 794)
    TG["stato_membro"][794] = "member"
    oid = compra(aid, chi=794)
    a = abbonato(794)
    prova("con l'uscita in corso ma ancora dentro: l'uscita si annulla, "
          "l'ordine si chiude come un rinnovo, il mese si somma",
          ("released", [], 0, vecchia + trenta, oid),
          (stato(oid), link_creati(), a["espulso_il"], a["scade"],
           a["ultimo_ordine"]))


# ---------------------------------------------------------------
# 18. IL PAGAMENTO DURANTE L'USCITA (7 dic 2026, quarta revisione della
# promozione): chi paga mentre il ban e' in rete riceve il link (il ban
# butterebbe il mese); chi esce con un mese gia' pagato in mano non legge
# «non rinnovato... ricompri», ne' chi vende «non ha rinnovato»
def scena_paga_durante_uscita(aid):
    print("\n── 18. IL PAGAMENTO DURANTE L'USCITA ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    vecchia = int(time.time()) - 4 * 86400
    db_esegui("DELETE FROM abbonati_canale")
    db_esegui("DELETE FROM abbonamenti_satispay")
    SRV._SECCHI.clear()
    TG["vero_ban"] = True
    for chi in range(801, 807):
        db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                  "registrato,ln_address) VALUES(?,'Esce',?,1,?)", chi,
                  f"neg{chi}", A_COMPRA)

    def link_creati():
        return [m for m, d in BOT if m == "createChatInviteLink"]

    def zitti(chi):
        """(«sei uscito» a lui, «uscito» a chi vende)"""
        return ("sei uscito" in detti_a(chi),
                any(c == 222 and "uscito" in t for c, t in banco.DETTO))

    # 1) il Satispay confermato mentre il ban e' in rete: il link, e
    # l'uscita si chiude senza «ricompri»
    riga_abbonato(801, vecchia)
    TG["stato_membro"][801] = "member"
    rid = confermata(aid, chi=801)
    pulisci_giro()
    TG["cede"] = {"banChatMember": 3}
    esiti = asyncio.run(insieme(SRV.ronda_abbonamenti(),
                                SRV._satispay_consegna(rid)))
    TG["cede"] = {}
    s = db_uno("SELECT link FROM abbonamenti_satispay WHERE id=?", rid)
    prova("pagato mentre il ban e' in rete: niente mese che il ban "
          "butterebbe, il link per rientrare",
          ("link", True, "left", True),
          (esiti[1], bool(s["link"]), TG["stato_membro"][801],
           abbonato(801)["espulso_il"] > 0))
    prova("...e l'uscita si chiude senza «ricompri», ne' a lui ne' a chi "
          "vende", (False, False), zitti(801))
    pulisci_giro()
    adesso = int(time.time())
    prova("...col link rientra, un mese da adesso",
          (["approveChatJoinRequest", "revokeChatInviteLink"], 0, True),
          (bussa_satispay(rid, 801), abbonato(801)["espulso_il"],
           adesso + trenta - 5 <= abbonato(801)["scade"] <= adesso + trenta + 5))

    # 2) bandito per un unban non riuscito: il segno resta finche' e'
    # bandito, anche se una risposta vecchia di Telegram lo dice dentro
    riga_abbonato(802, vecchia)
    TG["stato_membro"][802] = "member"
    TG["rifiuta"].add("unbanChatMember")
    ronda()
    TG["rifiuta"].discard("unbanChatMember")
    prova("l'unban non riesce: resta bandito, con l'uscita in corso",
          ("kicked", True), (TG["stato_membro"][802],
                             abbonato(802)["espulso_il"] < 0))
    TG["stato_membro"][802] = "member"
    rid = confermata(aid, chi=802)
    pulisci_giro()
    esito = asyncio.run(SRV._satispay_consegna(rid))
    TG["stato_membro"][802] = "kicked"
    prova("...chi paga intanto non annulla l'uscita di un bandito: il link",
          ("link", True), (esito, abbonato(802)["espulso_il"] < 0))
    ronda()
    prova("...al giro dopo l'unban riesce, e l'uscita si chiude senza "
          "«ricompri»", ("left", True, False, False),
          (TG["stato_membro"][802], abbonato(802)["espulso_il"] > 0)
          + zitti(802))

    # 3) fuori con l'uscita a meta' (ban e unban fatti, giro fermato
    # prima di chiudere), compra in sats: il link, e niente «ricompri»
    riga_abbonato(803, vecchia)
    in_corso(803)
    TG["stato_membro"][803] = "left"
    oid = compra(aid, chi=803)
    prova("fuori con l'uscita in corso, compra in sats: il link per "
          "rientrare", ("shipped", 1, True),
          (stato(oid), len(link_creati()), abbonato(803)["espulso_il"] < 0))
    ronda()
    prova("...il giro dopo chiude l'uscita senza «ricompri», ne' a lui ne' "
          "a chi vende", (True, False, False),
          (abbonato(803)["espulso_il"] > 0,) + zitti(803))
    pulisci_giro()
    adesso = int(time.time())
    prova("...e col link rientra, un mese da adesso",
          ("approveChatJoinRequest", 0, True),
          (bussa(oid, 803)[0], abbonato(803)["espulso_il"],
           adesso + trenta - 5 <= abbonato(803)["scade"] <= adesso + trenta + 5))

    # 4) un «Ho pagato» che aspetta chi vende non e' un mese pagato
    # (revisione finale): l'uscita dice «ricompri» come sempre; se chi
    # vende conferma dopo, il link arriva lo stesso
    riga_abbonato(804, vecchia)
    TG["stato_membro"][804] = "member"
    satispay_pagato(aid, chi=804, corpo={"cent": 2500})
    ronda()
    prova("esce con un «Ho pagato» che aspetta chi vende: il messaggio di "
          "scadenza parte, a lui e a chi vende", ("left", True, True, True),
          (TG["stato_membro"][804], abbonato(804)["espulso_il"] > 0)
          + zitti(804))
    pulisci_giro()
    tocca(ultima_satispay(804)["id"], "ok")
    prova("...e quando chi vende conferma, il link per rientrare", True,
          bool(ultima_satispay(804)["link"]))
    # ...e con «Non arrivati» dopo l'uscita chi compra sa gia' di essere
    # fuori, e legge che il pagamento non c'e'
    riga_abbonato(806, vecchia)
    TG["stato_membro"][806] = "member"
    satispay_pagato(aid, chi=806, corpo={"cent": 2500})
    ronda()
    uscito = "sei uscito" in detti_a(806)
    pulisci_giro()
    tocca(ultima_satispay(806)["id"], "no")
    prova("...e se dopo l'uscita chi vende dice «Non arrivati»: chi compra "
          "ha letto di essere fuori, e ora che il pagamento non c'e'",
          (True, True), (uscito, "non ha trovato il tuo pagamento"
                         in detti_a(806)))

    # 5) pagato in sats ma il link non e' ancora nato: niente «ricompri»
    riga_abbonato(805, vecchia)
    in_corso(805)
    TG["stato_membro"][805] = "left"
    TG["rifiuta"].add("createChatInviteLink")
    oid = compra(aid, chi=805)
    ronda()
    TG["rifiuta"].discard("createChatInviteLink")
    prova("pagato in sats col link non ancora nato: l'uscita si chiude "
          "senza «ricompri»", ("locked", True, False, False),
          (stato(oid), abbonato(805)["espulso_il"] > 0) + zitti(805))
    ronda()
    prova("...e al giro dopo il link nasce", ("shipped", True),
          (stato(oid), "pagato!" in detti_a(805)))
    TG["vero_ban"] = False


# ---------------------------------------------------------------
# 19. LA REVISIONE FINALE DELLA PROMOZIONE (7 dic 2026): la restrizione
# di chi e' uscito, e i capi del canale che Telegram non toglie
def scena_revisione_finale(aid):
    print("\n── 19. LA REVISIONE FINALE ──")
    trenta = SRV.ABBONAMENTO_GIORNI * 86400
    vecchia = int(time.time()) - 4 * 86400
    SRV._SECCHI.clear()
    TG["vero_ban"] = True
    for chi in range(811, 816):
        db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=?", chi)
        db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                  "registrato,ln_address) VALUES(?,'Capo',?,1,?)", chi,
                  f"neg{chi}", A_COMPRA)

    def link_creati():
        return [m for m, d in BOT if m == "createChatInviteLink"]

    def tolti(chi):
        return [m for m, d in BOT if m.endswith("ChatMember")
                and m != "getChatMember" and d.get("user_id") == chi]

    def zitti(chi):
        return ("sei uscito" in detti_a(chi),
                any(c == 222 and "uscito" in t for c, t in banco.DETTO))

    # 1) la restrizione resta anche a chi e' uscito: lui riceve il link
    TG["stato_membro"][811] = "restricted-fuori"
    oid = compra(aid, chi=811)
    prova("con una restrizione ma fuori dal canale: compra in sats e "
          "riceve il link, non e' «gia' dentro»", ("shipped", 1, None),
          (stato(oid), len(link_creati()), abbonato(811)))
    TG["stato_membro"][812] = "restricted"
    adesso = int(time.time())
    oid = compra(aid, chi=812)
    a = abbonato(812)
    prova("...con una restrizione e ancora dentro: il mese conta subito",
          ("released", [], 0, True),
          (stato(oid), link_creati(), a["espulso_il"] if a else -1,
           bool(a) and adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5))

    # 2) un amministratore scaduto: Telegram non lo toglie, e la ronda
    # non ci riprova a ogni giro
    riga_abbonato(813, vecchia)
    TG["stato_membro"][813] = "administrator"
    ronda()
    prova("un amministratore scaduto: l'abbonamento si chiude senza ban, "
          "senza avvisi ai moderatori e senza messaggi",
          ("administrator", True, 0, False, False),
          (TG["stato_membro"][813], abbonato(813)["espulso_il"] > 0,
           len(banco.AVVISI)) + zitti(813))
    prova("...e al giro dopo la ronda non ci riprova", [],
          (ronda(), tolti(813))[1])
    riga_abbonato(814, vecchia)
    TG["stato_membro"][814] = "creator"
    ronda()
    prova("...lo stesso per chi ha creato il canale",
          ("creator", True, 0, False),
          (TG["stato_membro"][814], abbonato(814)["espulso_il"] > 0,
           len(banco.AVVISI), "sei uscito" in detti_a(814)))
    adesso = int(time.time())
    oid = compra(aid, chi=813)
    a = abbonato(813)
    prova("...e se l'amministratore ripaga, il mese conta come a tutti",
          ("released", 0, True),
          (stato(oid), a["espulso_il"],
           adesso + trenta - 5 <= a["scade"] <= adesso + trenta + 5))

    # 3) promosso amministratore dopo l'abbonamento: il giorno della
    # scadenza niente «poi esci dal canale», e il promemoria si segna
    adesso = int(time.time())
    riga_abbonato(815, adesso - 3600)
    TG["stato_membro"][815] = "administrator"
    ronda()
    prova("un amministratore promosso dopo l'abbonamento: il giorno della "
          "scadenza niente «poi esci dal canale», e il promemoria si segna",
          (False, True), ("esci dal canale" in detti_a(815),
                          abbonato(815)["avviso_scaduto_il"] > 0))
    ronda()
    prova("...e al giro dopo Telegram non si richiede", [],
          [d for m, d in BOT if m == "getChatMember"
           and d.get("user_id") == 815])
    TG["vero_ban"] = False


def scena_satispay_chiude_ordini(aid):
    print("\n── 20. «ARRIVATI» CHIUDE L'ORDINE IN SATS LASCIATO A META' ──")
    # il caso #352 (10 dic 2026): chi compra apre «Acquista» in sats e poi
    # paga con Satispay; l'ordine 'creato' restava «In attesa del
    # pagamento» e si poteva ancora pagare
    SRV.SATISPAY_ABBONAMENTO = {222: LINK_SP}
    SRV._SECCHI.clear()
    for chi in (821, 822, 823):
        db_esegui("DELETE FROM abbonati_canale WHERE compratore_id=?", chi)
        db_esegui("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                  "registrato,ln_address) VALUES(?,'Compra',?,1,?)", chi,
                  f"neg{chi}", A_COMPRA)
        TG["stato_membro"][chi] = "left"

    def aperto(chi):
        banco.come(chi)
        return banco.chiama(SRV.compra, None, corpo={
            "annuncio_id": aid, "quantita": 1,
            "consegna": "digitale"})["ordine_id"]

    def arrivati(chi, pagata=""):
        pulisci_giro()
        if pagata:      # dopo la pulizia, che svuota anche i pagamenti
            banco.PAGAMENTI[pagata] = "success"
        satispay_pagato(aid, chi=chi)
        return tocca(ultima_satispay(chi)["id"], "ok")

    lasciato, altrui = aperto(821), aperto(822)
    prova("prima: due ordini in sats aperti e non pagati",
          ("creato", "creato"), (stato(lasciato), stato(altrui)))
    detto = arrivati(821)
    prova("«Arrivati»: l'ordine in sats di chi ha pagato con Satispay si "
          "annulla, e il link parte lo stesso",
          ("annullato", "✅ Fatto: il link è partito."),
          (stato(lasciato), detto))
    prova("...l'ordine di un altro sullo stesso annuncio resta com'e'",
          "creato", stato(altrui))

    # se la fattura in sats risulta pagata, l'ordine NON si annulla: fa
    # il suo mese (la strada di sempre del pagamento arrivato)
    pagato = aperto(823)
    arrivati(823, pagata=banco.riga(pagato)["payment_hash"])
    prova("...ma un ordine in sats gia' pagato non si annulla",
          "creato", stato(pagato))
    db_esegui("UPDATE ordini SET stato='annullato' WHERE id IN (?,?)",
              altrui, pagato)


AID = [0]


def main():
    avvio()
    aid = semina()
    AID[0] = aid
    scena_chi_vende()
    scena_cassa(aid)
    oid = scena_incasso(aid)
    scena_chi_vende_non_riscrive(oid)
    scena_ingresso(oid)
    scena_rinnovo(aid)
    scena_ronda()
    oid = scena_guasto(aid)
    scena_disputa(oid)
    scena_nostr(aid)
    scena_campanello()
    scena_satispay(aid)
    scena_satispay_cure(aid)
    scena_ronda_e_rinnovi(aid)
    scena_uscite_a_meta(aid)
    scena_gia_dentro_paga(aid)
    scena_gia_dentro_sats(aid)
    scena_paga_durante_uscita(aid)
    scena_revisione_finale(aid)
    scena_satispay_chiude_ordini(aid)
    print(f"\n{banco.PASSATE} passate, {banco.FALLITE} fallite")
    raise SystemExit(1 if banco.FALLITE else 0)


if __name__ == "__main__":
    main()
