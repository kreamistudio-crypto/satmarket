# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEGLI AVVISI SU SIMPLEX (26 dic 2026, issue #104).

Qui gira il SERVER VERO (il blocco «GLI AVVISI SU SIMPLEX», `notifica()`,
le rotte) e il FILO VERO di simplex_bot.py, su un database usa-e-getta. Di
cartone c'e' solo il programma `simplex-chat`: un websocket in memoria che
tiene contatti e inviti e risponde con la forma di bots/api/COMMANDS.md
(7.1). Nessuna rete.

  1. senza bot (porta 0) non c'e' il tasto e il filo non nasce;
  2. all'avvio il bot rifiuta chiamate, file e vocali e dimentica i
     messaggi dopo un giorno;
  3. l'invito: uno per account, lo stesso finche' vale, col tetto;
  4. il link aperto collega QUELL'account, che riceve gli avvisi (anche
     se ha Telegram), e gli altri no;
  5. la prova, «Scollega», la chat eliminata di la';
  6. chi apre il link mentre il server e' spento si collega al ritorno;
  7. il database del bot rifatto da zero: un altro contatto prende lo
     stesso numero, e gli avvisi di prima NON gli arrivano;
  8. il bot giu': nessun errore a chi chiama, l'avviso aspetta il ritorno.

USO:  python collaudo_avvisi_simplex.py
"""

import asyncio
import json
import os
import queue
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


class Bot:
    """`simplex-chat` di cartone: lo stato resta fra un collegamento e
    l'altro, come il suo database."""

    def __init__(self):
        self.acceso, self.tenta = True, 0
        self.contatti, self.inviti = {}, {}     # numero -> contatto / conn -> segno
        self.n = self.giro = 0
        self.comandi, self.mandati = [], []     # [(numero, testo)]
        self.linea = None
        self.profilo = {"displayName": "Barattolo", "fullName": "",
                        "localAlias": "", "profileId": 1, "peerType": "bot",
                        "preferences": {"files": {"allow": "no"}}}

    def connetti(self, url, timeout=None):
        self.tenta += 1
        if not self.acceso:
            raise ConnectionRefusedError("bot di cartone spento")
        self.linea = Linea(self)
        return self.linea

    def cade(self):
        self.acceso = False
        self.linea.coda.put(ConnectionError("giu'"))

    def evento(self, tipo, **k):
        if self.linea:
            self.linea.coda.put({"resp": {"type": tipo, **k}})

    def apri(self, link, nome="Anna"):
        """Qualcuno apre il link: l'invito si consuma, nasce il contatto."""
        conn = next(c for c, s in self.inviti.items() if link.endswith("#" + s))
        segno = self.inviti.pop(conn)
        numero = max(self.contatti, default=1) + 1
        self.contatti[numero] = {
            "contactId": numero, "localDisplayName": nome,
            "contactStatus": "active",
            "activeConn": {"connId": conn, "agentConnId": segno}}
        self.evento("contactConnected", contact=self.contatti[numero])
        return numero

    def rispondi(self, cmd):
        self.comandi.append(cmd)
        if cmd == "/user":
            return {"type": "activeUser", "user": {"userId": 1, "profile": self.profilo}}
        if cmd.startswith("/_profile 1 "):
            self.profilo = {**json.loads(cmd[12:]), "localAlias": "", "profileId": 1}
            return {"type": "userProfileUpdated"}
        if cmd == "/_contacts 1":
            return {"type": "contactsList", "contacts": list(self.contatti.values())}
        if cmd == "/_connect 1":
            self.n += 1
            segno = f"segno-{self.giro}_{self.n}=="
            self.inviti[self.n] = segno
            return {"type": "invitation",
                    "connLinkInvitation": {"connFullLink": "https://simplex.chat/x#" + segno,
                                           "connShortLink": "https://smp1.simplex.im/i#" + segno},
                    "connection": {"pccConnId": self.n, "pccAgentConnId": segno}}
        if cmd.startswith("/_send @"):
            dest, resto = cmd[8:].split(" json ", 1)
            if int(dest) not in self.contatti:
                return {"type": "chatCmdError", "chatError": {"type": "errorStore"}}
            self.mandati.append((int(dest), json.loads(resto)[0]["msgContent"]["text"]))
            return {"type": "newChatItems", "chatItems": []}
        if cmd.startswith("/_delete @"):
            self.contatti.pop(int(cmd[10:].split()[0]), None)
            return {"type": "contactDeleted"}
        if cmd.startswith("/_delete :"):
            self.inviti.pop(int(cmd[10:].split()[0]), None)
            return {"type": "contactConnectionDeleted"}
        if cmd.startswith("/_ttl 1 "):
            return {"type": "cmdOk"}
        return {"type": "chatCmdError", "chatError": {"type": "sconosciuto", "cmd": cmd}}


class Linea:
    def __init__(self, bot):
        self.bot, self.coda, self.t = bot, queue.Queue(), 1

    def settimeout(self, t):
        self.t = 0.02

    def send(self, s):
        d = json.loads(s)
        self.coda.put({"corrId": d["corrId"], "resp": self.bot.rispondi(d["cmd"])})

    def recv(self):
        import simplex_bot
        try:
            cosa = self.coda.get(timeout=self.t)
        except queue.Empty:
            raise simplex_bot.WebSocketTimeoutException("timed out")
        if isinstance(cosa, Exception):
            raise cosa
        return json.dumps(cosa)

    def close(self):
        pass


def avvio():
    """Il config finto PRIMA di importare server."""
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato")
    cfg = types.ModuleType("config")
    for k, v in {"BOT_TOKEN": "0:collaudo", "ANTHROPIC_API_KEY": "INCOLLA_QUI",
                 "LNBITS_URL": "http://127.0.0.1:1",
                 "LNBITS_INVOICE_KEY": "INCOLLA_QUI",
                 "LNBITS_ADMIN_KEY": "INCOLLA_QUI", "ADMIN_IDS": [999],
                 "MODALITA_COLLAUDO": True, "COMMISSIONE_PERCENTO": 0,
                 "PROTEZIONE_PERCENTO": 0, "ORE_CONFERMA": 72,
                 "GIORNI_AUTO_SBLOCCO": 10,
                 "MODELLO_RICERCA": "claude-haiku-4-5-20251001",
                 "DB": os.path.join(tempfile.mkdtemp(prefix="barattolo-simplex-"),
                                    "usa-e-getta.db")}.items():
        setattr(cfg, k, v)
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    return server


async def giro(S):
    import simplex_bot
    bot = Bot()
    simplex_bot.create_connection = bot.connetti
    simplex_bot.RIPOSO_MIN_S = 0.05
    simplex_bot.RIPOSO_MAX_S = 0.05
    NOSTR = -7
    con = S.db()
    for tg, nome in ((111, "Anna"), (222, "Bruno"), (NOSTR, "Nostr")):
        con.execute("INSERT OR IGNORE INTO utenti(tg_id, nome) VALUES(?,?)",
                    (tg, nome))
    con.commit()
    con.close()

    vera = S.verifica_utente
    S.verifica_utente = lambda x, s="": {"id": int(x)}
    detti = []

    async def telegram(tg_id, testo, *a, **k):
        detti.append((tg_id, testo))
        return "consegnato"
    S._manda_telegram = telegram

    async def json_di(req):
        return req
    S.leggi_json = json_di

    async def aspetta(cond, s=4):
        fine = time.monotonic() + s
        while time.monotonic() < fine and not cond():
            await asyncio.sleep(0.02)
        return bool(cond())

    async def no(coro):
        try:
            await coro
        except S.HTTPException as e:
            return e.status_code
        return 200

    def righe():
        c = S.db()
        try:
            return {r["tg_id"]: r["indirizzo"] for r in c.execute(
                "SELECT tg_id, indirizzo FROM avvisi_recapiti WHERE canale='simplex'")}
        finally:
            c.close()
    quieto = lambda: aspetta(lambda: not S._SIMPLEX_LAVORI)

    print("\n[1. senza bot]")
    await S.avvia_simplex()
    prova("porta 0: niente filo, niente tasto, l'invito dice 503",
          (None, {"attivo": False}, 503, 0),
          (S._SIMPLEX["filo"], S.avvisi_simplex_stato(111),
           await no(S.avvisi_simplex_invito("111", "")), bot.tenta))

    print("\n[2. l'avvio]")
    S.SIMPLEX_PORTA = 5225
    await S.avvia_simplex()
    prova("il bot e' pronto", True, await aspetta(lambda: S._SIMPLEX["pronto"]))
    prova("rifiuta chiamate, file e vocali, e resta un bot",
          ({"calls": "no", "files": "no", "voice": "no"}, "bot", "Barattolo"),
          ({k: v["allow"] for k, v in bot.profilo["preferences"].items()},
           bot.profilo["peerType"], bot.profilo["displayName"]))
    prova("ha la sua foto, scritta una volta sola", (True, 1),
          (bot.profilo.get("image") == S.simplex_bot.foto_profilo() != None,
           sum(c.startswith("/_profile ") for c in bot.comandi)))
    prova("i messaggi si dimenticano dopo un giorno", True,
          "/_ttl 1 86400" in bot.comandi)
    prova("il tasto c'e', non collegato", {"attivo": True, "collegato": False},
          S.avvisi_simplex_stato(111))

    print("\n[3. l'invito]")
    a = await S.avvisi_simplex_invito("111", "")
    a2 = await S.avvisi_simplex_invito("111", "")
    prova("il link corto, valido un'ora, e chiesto due volte e' lo stesso",
          (True, 3600, True, 1),
          (a["link"].startswith("https://smp1.simplex.im/i#"),
           a["valida_secondi"], a["link"] == a2["link"], len(bot.inviti)))
    n = await S.avvisi_simplex_invito(str(NOSTR), "")
    prova("un altro account ha il suo", True, n["link"] != a["link"])
    await S.notifica(111, "<b>prima</b>")
    await quieto()
    prova("finche' nessuno lo apre non parte niente", [], bot.mandati)

    print("\n[4. il link aperto]")
    detti.clear()
    c1 = bot.apri(a["link"])
    prova("collegato", True, await aspetta(
        lambda: S.avvisi_simplex_stato(111)["collegato"]))
    await quieto()
    prova("il benvenuto arriva li', l'avviso di sicurezza su Telegram e NON li'",
          ([c1], True, True, [111]),
          ([x[0] for x in bot.mandati], bot.mandati[0][1].startswith("✅ Fatto"),
           "Un profilo SimpleX ora riceve" in detti[0][1], [d[0] for d in detti]))
    bot.mandati.clear()
    esito = await S.notifica(111, "<b>Ordine</b> pagato &amp; pronto",
                             ("📦 Apri l'ordine", "https://x/?ordine=5"))
    await S.notifica(222, "non e' per Anna")
    await quieto()
    prova("l'avviso arriva a lui solo, senza HTML e col link in coda; "
          "Telegram resta",
          ([(c1, "Ordine pagato & pronto\n\n📦 Apri l'ordine: https://x/?ordine=5")],
           True, True),
          (bot.mandati, "simplex in volo" in esito, "consegnato" in esito))
    prova("col link gia' aperto un invito nuovo e' un 409", 409,
          await no(S.avvisi_simplex_invito("111", "")))
    c2 = bot.apri(n["link"], "Nostr")
    await aspetta(lambda: S.avvisi_simplex_stato(NOSTR)["collegato"])
    await quieto()
    bot.mandati.clear()
    await S.notifica(NOSTR, "ciao", ("Apri", S.LINK_BOT + "?startapp=annuncio_7"))
    await quieto()
    prova("a chi e' entrato con Nostr il link e' quello del sito",
          [(c2, f"ciao\n\nApri: {S.URL_PUBBLICO}/?startapp=annuncio_7")], bot.mandati)

    print("\n[5. prova, scollega, chat eliminata]")
    bot.mandati.clear()
    await S.avvisi_simplex_scegli({"prova": True}, "111", "")
    prova("«Mandami una prova»", [(c1, "🔔 Prova riuscita: gli avvisi di "
                                       "Barattolo arrivano qui.")], bot.mandati)
    r = await S.avvisi_simplex_scegli({"scollega": True}, "111", "")
    await quieto()
    prova("«Scollega» toglie la riga e il contatto dal bot",
          (False, False, False), (r["collegato"], 111 in righe(), c1 in bot.contatti))
    prova("...e la prova dopo dice 503", 503,
          await no(S.avvisi_simplex_scegli({"prova": True}, "111", "")))
    bot.evento("contactDeletedByContact", contact=bot.contatti[c2])
    await aspetta(lambda: NOSTR not in righe())
    await quieto()
    prova("la chat eliminata di la' toglie il recapito di qua", ({}, {}),
          (righe(), bot.contatti))
    bot.evento("callInvitation", callInvitation={})
    bot.evento("newChatItems", chatItems=[{"strano": 1}])
    for _ in range(S.SIMPLEX_INVITI_ORA - 1):
        x = await S.avvisi_simplex_invito("111", "")
        await S.avvisi_simplex_scegli({"scollega": True}, "111", "")
    await quieto()
    prova("al sesto link in un'ora: 429, e quelli lasciati sono ritirati",
          (429, {}), (await no(S.avvisi_simplex_invito("111", "")), bot.inviti))

    print("\n[6. il link aperto a filo giu']")
    x = await S.avvisi_simplex_invito("222", "")
    bot.cade()
    await aspetta(lambda: not S._SIMPLEX["pronto"])
    bot.linea = None
    c3 = bot.apri(x["link"], "Bruno")
    bot.acceso = True
    prova("al ritorno si collega da solo", True, await aspetta(
        lambda: S.avvisi_simplex_stato(222)["collegato"] and S._SIMPLEX["pronto"]))
    await quieto()

    print("\n[7. il database del bot rifatto da zero]")
    bot.cade()
    await aspetta(lambda: not S._SIMPLEX["pronto"])
    bot.contatti, bot.inviti, bot.linea, bot.giro = {}, {}, None, 1
    bot.acceso = True
    await aspetta(lambda: S._SIMPLEX["pronto"])
    await quieto()
    prova("chi era collegato risulta da ricollegare",
          {"attivo": True, "collegato": False}, S.avvisi_simplex_stato(222))
    n = await S.avvisi_simplex_invito(str(NOSTR), "")
    c4 = bot.apri(n["link"], "Nostr")
    await aspetta(lambda: S.avvisi_simplex_stato(NOSTR)["collegato"])
    await quieto()
    bot.mandati.clear()
    await S.notifica(222, "il segreto di Bruno")
    await quieto()
    prova("lo stesso numero e' di un altro, e l'avviso di prima non gli arriva",
          (c3, []), (c4, bot.mandati))

    print("\n[8. il bot giu']")
    bot.cade()
    await aspetta(lambda: not S._SIMPLEX["pronto"])
    esito = await S.notifica(NOSTR, "mentre era giu'")
    prova("nessun errore a chi chiama", True, "simplex in volo" in esito)
    prova("...la prova e l'invito dicono 503", (503, 503),
          (await no(S.avvisi_simplex_scegli({"prova": True}, str(NOSTR), "")),
           await no(S.avvisi_simplex_invito("222", ""))))
    prova("...e chi e' collegato vede ancora «Scollega»",
          {"attivo": True, "collegato": True}, S.avvisi_simplex_stato(NOSTR))
    bot.acceso = True
    prova("al ritorno l'avviso arriva", True, await aspetta(
        lambda: bot.mandati == [(c4, "mentre era giu'")]))
    bot.cade()
    await aspetta(lambda: not S._SIMPLEX["pronto"])
    S.SIMPLEX_ATTESA_S = 0
    await S.notifica(NOSTR, "perso")
    await quieto()
    prova("oltre l'attesa si lascia, e il server va avanti", 1, len(bot.mandati))

    print("\n[9. la chat dell'ordine]")
    # (30 dic 2026) gli studenti: la vendita arriva su SimpleX, il
    # messaggio nella chat dell'ordine no. La pagina dell'ordine restava
    # aperta senza nessuno davanti, e ogni suo ritiro valeva «letto»
    S.SIMPLEX_ATTESA_S = 20
    bot.acceso = True
    await S.avvia_simplex()
    await aspetta(lambda: S._SIMPLEX["pronto"])
    x = await S.avvisi_simplex_invito("222", "")
    c5 = bot.apri(x["link"], "Bruno")
    await aspetta(lambda: S.avvisi_simplex_stato(222)["collegato"])
    await quieto()
    S.MERCATINO_CHAT_ORDINI = True
    S.P2P_CHAT_PRESENTE_S = 1
    con = S.db()
    con.execute("INSERT INTO annunci(venditore_id, titolo, prezzo_sats, stato) "
                "VALUES(222, 'Miele', 1000, 'attivo')")
    ann = con.execute("SELECT MAX(id) FROM annunci").fetchone()[0]
    # le due parti, e chi riceve entrato con Telegram e con Nostr: un ordine l'una
    prove = []
    for compra, vende in ((NOSTR, 222), (222, NOSTR)):
        for x, y in ((compra, vende), (vende, compra)):
            prove.append((x, y, "chi compra" if x == compra else "chi vende", con.execute(
                "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, prezzo_sats, "
                "stato) VALUES(?,?,?,1000,'locked')", (ann, compra, vende)).lastrowid))
    con.commit()
    con.close()
    contatto = {222: c5, NOSTR: c4}
    conta = [0]

    async def scrive(chi, n):
        conta[0] += 1
        r = await S.chat_invia_p2p({"ordine": f"m{n}", "tipo": "msg", "busta": (
            "B%03d" % conta[0]) * 20}, str(chi), "")
        return json.loads(r.body)["n"]

    async def ritira(chi, n, dopo, davanti):
        await S.chat_leggi_p2p(dict({"ordine": f"m{n}", "dopo": dopo}, **(
            {} if davanti is None else {"davanti": davanti})), str(chi), "")

    async def arrivati(chi, attesa=0.3):
        await asyncio.sleep(attesa)
        await quieto()
        r = [(c, "Hai un nuovo messaggio nell'ordine" in t and "Miele" in t)
             for c, t in bot.mandati if c == contatto[chi]]
        bot.mandati.clear()
        return r

    for x, y, chi, n in prove:
        chi = f"scrive {chi}, riceve {y}"
        bot.mandati.clear()
        await scrive(x, n)
        prova(f"{chi}: arriva su SimpleX", [(contatto[y], True)], await arrivati(y))
        m = await scrive(x, n)
        prova("...un secondo prima che abbia guardato no", [], await arrivati(y))
        await ritira(y, n, m, True)
        m = await scrive(x, n)
        await ritira(y, n, m, True)
        prova("...ha la chat davanti: nessun avviso", [], await arrivati(y, 2.6))
        # la pagina resta aperta, e nessuno la guarda
        await ritira(y, n, m, False)
        m = await scrive(x, n)
        await ritira(y, n, m, False)
        prova("...LA PAGINA APERTA SENZA NESSUNO DAVANTI: l'avviso arriva",
              [(contatto[y], True)], await arrivati(y, 2.6))
        m = await scrive(x, n)
        await ritira(y, n, m, False)
        prova("...e resta uno solo finche' non torna", [], await arrivati(y, 2.6))
        await ritira(y, n, m, True)
        await asyncio.sleep(2.1)
        m = await scrive(x, n)
        prova("...tornato e riandato: il prossimo avvisa di nuovo",
              [(contatto[y], True)], await arrivati(y))
        await ritira(y, n, m, False)
        await scrive(y, n)
        m = await scrive(x, n)
        prova("...chi risponde ha letto: il prossimo avvisa",
              [(contatto[y], True)], await arrivati(y, 2.6))
        # un telefono con la pagina di ieri non lo dice: vale come prima
        await ritira(y, n, m, None)
        m = await scrive(x, n)
        await ritira(y, n, m, None)
        prova("...una pagina di ieri, che non lo dice: com'era", [], await arrivati(y, 2.6))
    S._SIMPLEX["giro"].cancel()
    await S.ferma_simplex()
    S.verifica_utente = vera


def main():
    print("=" * 58)
    print("  GLI AVVISI SU SIMPLEX — il giro vero, bot di cartone")
    print("=" * 58)
    S = avvio()
    asyncio.run(giro(S))
    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    sys.exit(1 if FALLITE else 0)


if __name__ == "__main__":
    main()
