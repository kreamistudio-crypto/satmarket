# -*- coding: utf-8 -*-
"""
LE FERIE PROGRAMMATE CONTRO IL SERVER VERO (7 dic 2026, richiesta di
Andrea: «una data di inizio ferie, facoltativa, così chi visita il
negozio viene avvertito e fa l'ordine prima della chiusura»).

Il server vero (rotte, giudici, giri dell'orologio) su un database
usa-e-getta, col TestClient: niente uvicorn, niente rete, niente chiavi.
Si guarda quel che conta davvero:

  1. programmare: il negozio RESTA APERTO fino al giorno scelto, e chi
     passa vede l'avviso solo negli ultimi FERIE_AVVISO_GIORNI;
  2. un ordine da spedire NON ferma la programmazione (c'e' il tempo per
     spedirlo), mentre ferma la chiusura da subito, come prima;
  3. un'asta o una lampo che SCAVALCANO la partenza la fermano, e con le
     ferie in calendario non se ne aprono di nuove che la scavalchino;
  4. LA PARTENZA E' IN LETTURA: all'istante giusto il negozio e' chiuso
     anche se nessun giro dell'orologio e' passato;
  5. il giro della partenza fa decadere offerte e accordi non pagati
     (decisione di Andrea: si chiude lo stesso), lascia stare quelli con
     un pagamento in viaggio, e non ripete niente al turno dopo;
  6. il «domani chiudi» una volta sola, con gli ordini da spedire;
  7. la leva spenta: niente nuove programmazioni, ma chi ha gia'
     programmato non si ritrova chiuso in anticipo.

USO:  python collaudo_ferie_programmate.py
"""

import asyncio
import os
import sqlite3
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
CLIENT = None
DETTO = []
COMPRA, VENDE, ADMIN = 111, 222, 999
GIORNO = 86400


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}\n      avuto:  {avuto!r}")


def avvio():
    """Il config finto PRIMA di importare server."""
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-ferie-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [ADMIN]
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def notifica_finta(chi, testo, *a, **k):
        DETTO.append((chi, testo))

    async def notifica_ordine_finta(chi, oid, testo, *a, **k):
        DETTO.append((chi, testo))

    async def zitto(*a, **k):
        return None

    server.notifica = notifica_finta
    server.notifica_ordine = notifica_ordine_finta
    server.notifica_admin = zitto
    return db


def chiedi(chi, percorso, corpo=None, metodo="POST"):
    CLIENT.cookies.clear()
    h = {"X-Tg-Init-Data": f"collaudo:{chi}:U{chi}"}
    if corpo is not None:
        r = CLIENT.request(metodo, percorso, json=corpo, headers=h)
    else:
        r = CLIENT.request(metodo, percorso, headers=h)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, None


def sql(q, *p):
    con = SRV.db()
    cur = con.execute(q, p)
    righe = cur.fetchall()
    con.commit()
    con.close()
    return righe


def utente():
    return dict(sql("SELECT ferie_fino, ferie_dal, ferie_avvisato, "
                    "ferie_partenza_avvisata FROM utenti WHERE tg_id=?",
                    VENDE)[0])


def semina():
    con = SRV.db()
    for tg, nome in ((COMPRA, "Compra"), (VENDE, "Vende"), (ADMIN, "Admin")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                    "ln_address) VALUES(?,?,?,1,'')", (tg, nome, f"neg{tg}"))
    con.commit()
    con.close()


def annuncio(titolo, **campi):
    con = SRV.db()
    a = {"venditore_id": VENDE, "titolo": titolo, "descrizione": "una cosa vera",
         "prezzo_sats": 50000, "categoria": "Altro", "zona": "Pavia (PV)",
         "stato": "attivo", "creato": int(time.time()) - 7200,
         "consegna": "spedizione", "foto": "[]", "quantita": 1,
         "quantita_max": 1}
    a.update(campi)
    aid = con.execute(
        f"INSERT INTO annunci({','.join(a)}) VALUES({','.join('?' * len(a))})",
        tuple(a.values())).lastrowid
    con.commit()
    con.close()
    return aid


def ordine_locked(aid):
    con = SRV.db()
    adesso = int(time.time())
    oid = con.execute(
        "INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,prezzo_sats,"
        "stato,payment_hash,creato,aggiornato,consegna_scelta) "
        "VALUES(?,?,?,50000,'locked',?,?,?,'spedizione')",
        (aid, COMPRA, VENDE, f"hash{aid}{adesso}", adesso - 3600,
         adesso - 3600)).lastrowid
    con.commit()
    con.close()
    return oid


def offerta(aid, stato, ordine_id=0):
    con = SRV.db()
    adesso = int(time.time())
    oid = con.execute(
        "INSERT INTO offerte(annuncio_id,compratore_id,venditore_id,"
        "importo_sats,stato,scadenza,ordine_id,creato,aggiornato) "
        "VALUES(?,?,?,40000,?,?,?,?,?)",
        (aid, COMPRA, VENDE, stato, adesso + GIORNO, ordine_id, adesso,
         adesso)).lastrowid
    con.commit()
    con.close()
    return oid


def chiuso_per_chi_compra():
    """La guardia vera dei varchi di chi compra: True se rifiuta."""
    con = SRV.db()
    try:
        SRV.guardia_ferie(con, VENDE)
    except SRV.HTTPException as e:
        return e.status_code == 400
    con.close()
    return False


def main():
    global CLIENT
    print("=" * 60)
    print("  LE FERIE PROGRAMMATE — il server vero, database usa-e-getta")
    print("=" * 60)
    avvio()
    semina()
    from fastapi.testclient import TestClient
    CLIENT = TestClient(SRV.app)
    giro = asyncio.new_event_loop()
    adesso = int(time.time())
    aid = annuncio("Cuffie wireless")

    # ============ 1) PROGRAMMARE: APERTO FINO AL GIORNO SCELTO ============
    print("\n[1. programmare: il negozio resta aperto, l'avviso arriva per tempo]")
    dal, fino = adesso + 3 * GIORNO, adesso + 10 * GIORNO
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino, "dal": dal})
    prova("programmare risponde 200 e rimanda le due date", (200, fino, dal),
          (c, d.get("ferie_fino"), d.get("ferie_dal")))
    prova("...nel database: rientro e partenza, timbri a zero",
          {"ferie_fino": fino, "ferie_dal": dal, "ferie_avvisato": 0,
           "ferie_partenza_avvisata": 0}, utente())
    prova("...e chi compra NON trova la porta chiusa", False, chiuso_per_chi_compra())
    c, a = chiedi(COMPRA, f"/api/listings/{aid}", metodo="GET")
    prova("la scheda porta il giorno della partenza e l'avviso (3 giorni: dentro i 14)",
          (200, dal, dal, fino), (c, a.get("venditore_ferie_dal"),
                                  a.get("venditore_ferie_avviso"), a.get("venditore_ferie")))
    c, n = chiedi(COMPRA, f"/api/negozio/neg{VENDE}", metodo="GET")
    prova("...e la pagina del negozio porta lo stesso avviso", (200, dal),
          (c, (n.get("venditore") or {}).get("ferie_avviso")))
    c, me = chiedi(VENDE, "/api/me", metodo="GET")
    prova("/api/me: il giorno della partenza e la leva per il cassetto",
          (dal, True), (me.get("ferie_dal"), (me.get("ferie_leve") or {}).get("programmate")))
    # LA FINESTRA: a 20 giorni dalla partenza l'avviso tace (14 di serie)
    lontano = adesso + 20 * GIORNO
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": lontano + 5 * GIORNO, "dal": lontano})
    c, a = chiedi(COMPRA, f"/api/listings/{aid}", metodo="GET")
    prova("a 20 giorni la scheda sa la partenza ma NON avvisa ancora",
          (lontano, 0), (a.get("venditore_ferie_dal"), a.get("venditore_ferie_avviso")))
    c, n = chiedi(COMPRA, f"/api/negozio/neg{VENDE}", metodo="GET")
    prova("...e nemmeno il negozio", 0, (n.get("venditore") or {}).get("ferie_avviso"))

    # ============ 2) LE DATE STORTE ============
    print("\n[2. le date storte si dicono con le parole approvate]")
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": dal, "dal": dal + GIORNO})
    prova("chiudere DOPO il rientro: 400", (400, "Il giorno in cui chiudi deve venire "
          "prima del rientro."), (c, d.get("detail")))
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 120 * GIORNO,
                                           "dal": adesso + 100 * GIORNO})
    prova("programmare oltre i 90 giorni: 400", (400, "Puoi programmare le ferie al "
          "massimo 90 giorni prima."), (c, d.get("detail")))
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 95 * GIORNO,
                                           "dal": adesso + 2 * GIORNO})
    prova("ferie programmate piu' lunghe di 90 giorni: 400", 400, c)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 91 * GIORNO,
                                           "dal": adesso + 2 * GIORNO})
    prova("...ma 89 giorni a partire dalla partenza si': il tetto si conta da li'", 200, c)

    # ============ 3) UN ORDINE DA SPEDIRE NON FERMA LA PROGRAMMAZIONE ============
    print("\n[3. l'ordine da spedire: programmare si', chiudere da subito no]")
    aid2 = annuncio("Radio d'epoca", stato="venduto", quantita=0)
    o_locked = ordine_locked(aid2)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino, "dal": dal})
    prova("con un ordine da spedire si programma lo stesso", 200, c)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino})
    prova("...ma chiudere DA SUBITO resta fermo, come prima", 400, c)
    prova("...e il 400 non ha cancellato la programmazione", dal, utente()["ferie_dal"])

    # ============ 4) ASTA E LAMPO CHE SCAVALCANO LA PARTENZA ============
    print("\n[4. l'asta e la lampo che scavalcano la partenza]")
    aid3 = annuncio("Vaso antico", asta_base_sats=1000,
                    asta_scadenza=dal + 2 * GIORNO)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino, "dal": dal})
    prova("un'asta che finisce dopo la partenza ferma la programmazione", 400, c)
    prova("...e il messaggio la nomina", True,
          "asta «Vaso antico»" in (d.get("detail") or ""))
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino + 5 * GIORNO,
                                           "dal": dal + 3 * GIORNO})
    prova("...una partenza DOPO la fine dell'asta invece passa", 200, c)
    sql("DELETE FROM annunci WHERE id=?", aid3)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino, "dal": adesso + 12 * 3600})
    prova("partenza fra 12 ore", 200, c)
    c, d = chiedi(VENDE, f"/api/listings/{aid}/lampo", {"percento": 10, "ore": 24})
    prova("una lampo di 24 ore scavalca la partenza: 400 con la frase approvata",
          (400, True), (c, (d.get("detail") or "").endswith(
              "l'offerta lampo deve finire prima.")))
    prova("...la frase dice il giorno della partenza", True,
          (d.get("detail") or "").startswith("Il tuo negozio chiude per ferie "))
    c, d = chiedi(VENDE, f"/api/listings/{aid}/lampo", {"percento": 10, "ore": 6})
    prova("...una lampo di 6 ore finisce prima: si lancia", 200, c)
    sql("UPDATE annunci SET lampo_percento=0, lampo_scadenza=0 WHERE id=?", aid)

    # ============ 4b) LE STRADE CHE SPOSTANO LA FINE DI UN'ASTA ============
    # (8 dic 2026, revisione di 27070e6a) l'approvazione dopo la revisione
    # e la proroga anti-cecchino non passano dalla guardia: la partenza
    # fa da tetto, o l'asta finisce a negozio chiuso
    print("\n[4b. l'asta approvata dopo la revisione e la proroga: mai oltre la partenza]")
    adesso = int(time.time())
    dal_b = adesso + GIORNO
    # un'asta da 3 giorni nata 2 giorni e mezzo fa: oggi finisce PRIMA della
    # partenza, quindi programmare passa...
    aid4 = annuncio("Orologio da taschino", stato="revisione",
                    asta_base_sats=1000, asta_creato=adesso - 60 * 3600,
                    asta_scadenza=adesso + 12 * 3600)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": dal_b + 5 * GIORNO,
                                           "dal": dal_b})
    prova("l'asta in revisione che finisce prima della partenza lascia programmare",
          200, c)
    # ...ma l'approvazione rimette il cronometro a 3 giorni da adesso
    ok, _ = giro.run_until_complete(SRV.decidi_revisione(aid4, "pubblica", ADMIN))
    scad = sql("SELECT asta_scadenza FROM annunci WHERE id=?", aid4)[0]["asta_scadenza"]
    prova("approvata: il cronometro riparte, ma si ferma a mezzogiorno del giorno "
          "prima della partenza", (True, dal_b - 12 * 3600), (ok, scad))
    prova("...e senza ferie programmate riparte per tutti i 3 giorni (la regola di sempre)",
          True, SRV.tetto_partenza(SRV.db(), COMPRA, adesso + 72 * 3600, adesso)
          == adesso + 72 * 3600)
    con = SRV.db()
    prova("la proroga anti-cecchino: un rilancio negli ultimi minuti non scavalca la "
          "mezza giornata prima della partenza", dal_b - 12 * 3600,
          SRV.tetto_partenza(con, VENDE, SRV.nuova_scadenza(
              dal_b - 12 * 3600 - 60, dal_b - 12 * 3600 - 120,
              SRV.ASTA_PROROGA_MINUTI * 60), adesso))
    prova("...una proroga che resta prima del tetto passa intera", dal_b - 13 * 3600,
          SRV.tetto_partenza(con, VENDE, dal_b - 13 * 3600, adesso))
    prova("...nelle ultime 12 ore prima della partenza il tetto e' la partenza "
          "(niente asta nata scaduta)", dal_b,
          SRV.tetto_partenza(con, VENDE, dal_b + 3600, dal_b - 6 * 3600))
    prova("...a ferie gia' cominciate il tetto non c'e' (la porta e' gia' chiusa)",
          dal_b + 7200, SRV.tetto_partenza(con, VENDE, dal_b + 7200, dal_b + 1))
    con.close()
    sql("DELETE FROM annunci WHERE id=?", aid4)
    chiedi(VENDE, "/api/me/ferie", {"fino": 0})
    adesso = int(time.time())
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": fino, "dal": adesso + 12 * 3600})

    # ============ 5) LA PARTENZA E' IN LETTURA ============
    print("\n[5. la partenza: in lettura, senza aspettare l'orologio]")
    p_viva = offerta(aid, "proposta")
    p_acc = offerta(aid, "accettata")
    p_legata = offerta(aid, "accettata", ordine_id=o_locked)
    sql("UPDATE utenti SET ferie_dal=? WHERE tg_id=?", int(time.time()) - 5, VENDE)
    prova("passata l'ora della partenza, chi compra trova chiuso SUBITO", True,
          chiuso_per_chi_compra())
    c, a = chiedi(COMPRA, f"/api/listings/{aid}", metodo="GET")
    prova("...e la scheda non avvisa piu': ora sono ferie e basta", 0,
          a.get("venditore_ferie_avviso"))

    # ============ 6) IL GIRO DELLA PARTENZA ============
    print("\n[6. il giro della partenza: offerte e accordi decadono, il resto no]")
    DETTO.clear()
    giro.run_until_complete(SRV.parti_per_ferie())
    stati = {r["id"]: r["stato"] for r in
             sql("SELECT id, stato FROM offerte WHERE id IN (?,?,?)",
                 p_viva, p_acc, p_legata)}
    prova("la proposta e l'accordo non pagato decadono, quello col pagamento in "
          "viaggio resta", {p_viva: "decaduta", p_acc: "decaduta",
                            p_legata: "accettata"}, stati)
    prova("...l'ordine da spedire resta da spedire", "locked",
          sql("SELECT stato FROM ordini WHERE id=?", o_locked)[0]["stato"])
    testi = [t for chi, t in DETTO if chi == COMPRA]
    prova("...due 🕊 a chi aveva offerto: uno per l'offerta, uno per l'accordo",
          [1, 1], [sum("la tua offerta decade" in t for t in testi),
                   sum("l'accordo decade" in t for t in testi)])
    prova("...la partenza torna a zero: da qui sono ferie e basta", 0,
          utente()["ferie_dal"])
    prova("...e il negozio resta chiuso", True, chiuso_per_chi_compra())
    DETTO.clear()
    giro.run_until_complete(SRV.parti_per_ferie())
    prova("il turno dopo non ripete niente", [], DETTO)

    # ============ 7) «DOMANI CHIUDI» ============
    print("\n[7. il promemoria del giorno prima]")
    chiedi(VENDE, "/api/me/ferie", {"fino": 0})
    adesso = int(time.time())
    # LA FINESTRA DA MEZZOGIORNO (8 dic 2026): a 18 ore dalla partenza
    # (la mezzanotte, per chi parte alle 6 del mattino dopo) tace ancora
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 8 * GIORNO,
                                           "dal": adesso + 18 * 3600})
    DETTO.clear()
    giro.run_until_complete(SRV.avvisa_partenza_ferie())
    prova("a 18 ore dalla partenza il «Domani chiudi» non parte ancora "
          "(arriva da mezzogiorno del giorno prima)", [], DETTO)
    # ...e con un preavviso fra 13 e 23 ore la finestra non crolla: con 18
    # ore, a 10 ore dalla partenza il messaggio parte gia'
    ore_prima = SRV.FERIE_PREAVVISO_ORE
    SRV.FERIE_PREAVVISO_ORE = 18
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 8 * GIORNO,
                                           "dal": adesso + 10 * 3600})
    DETTO.clear()
    giro.run_until_complete(SRV.avvisa_partenza_ferie())
    SRV.FERIE_PREAVVISO_ORE = ore_prima
    prova("preavviso di 18 ore: a 10 ore dalla partenza il «Domani chiudi» parte",
          1, len([t for chi, t in DETTO if chi == VENDE]))
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 8 * GIORNO,
                                           "dal": adesso + 6 * 3600})
    ordine_locked(annuncio("Lampada", stato="venduto", quantita=0))
    DETTO.clear()
    giro.run_until_complete(SRV.avvisa_partenza_ferie())
    a_lui = [t for chi, t in DETTO if chi == VENDE]
    prova("un messaggio solo a chi parte", 1, len(a_lui))
    prova("...con gli ordini da spedire contati", True,
          bool(a_lui) and "Domani il tuo negozio va in ferie fino al" in a_lui[0]
          and "Hai ancora 2 ordini da spedire: spediscili prima di partire." in a_lui[0])
    prova("...il timbro e' scritto", 1, utente()["ferie_partenza_avvisata"])
    DETTO.clear()
    giro.run_until_complete(SRV.avvisa_partenza_ferie())
    prova("...e il giro dopo tace", [], DETTO)
    giro.run_until_complete(SRV.avvisa_rientro_ferie())
    prova("il «domani riapri» non parte per chi non e' ancora partito", [], DETTO)
    sql("UPDATE ordini SET stato='shipped' WHERE venditore_id=?", VENDE)
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 8 * GIORNO,
                                           "dal": adesso + 5 * 3600})
    prova("cambiare le date rimette a zero il timbro", 0,
          utente()["ferie_partenza_avvisata"])
    giro.run_until_complete(SRV.avvisa_partenza_ferie())
    a_lui = [t for chi, t in DETTO if chi == VENDE]
    prova("...e senza ordini da spedire: buone vacanze", True,
          bool(a_lui) and a_lui[0].endswith(
              "Buone vacanze! Puoi cambiare le date dal Profilo."))

    # ============ 8) ANNULLARE E LA LEVA ============
    print("\n[8. annullare, e la leva spenta]")
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": 0})
    prova("annullare le ferie programmate: tutto a zero", (200, 0, 0),
          (c, utente()["ferie_fino"], utente()["ferie_dal"]))
    adesso = int(time.time())
    c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 8 * GIORNO,
                                           "dal": adesso + 2 * GIORNO})
    SRV.FERIE_PROGRAMMATE = False
    try:
        prova("a leva spenta chi aveva gia' programmato resta APERTO", False,
              chiuso_per_chi_compra())
        c, d = chiedi(VENDE, "/api/me/ferie", {"fino": adesso + 9 * GIORNO,
                                               "dal": adesso + 3 * GIORNO})
        prova("...ma non si programma di nuovo", 400, c)
        c, me = chiedi(VENDE, "/api/me", metodo="GET")
        prova("...e il cassetto lo sa", False,
              (me.get("ferie_leve") or {}).get("programmate"))
    finally:
        SRV.FERIE_PROGRAMMATE = True

    # ============ 9) LA SCOPA ============
    print("\n[9. la scopa a fine ferie]")
    sql("UPDATE utenti SET ferie_fino=?, ferie_dal=?, ferie_partenza_avvisata=1 "
        "WHERE tg_id=?", int(time.time()) - 10, int(time.time()) - 100, VENDE)
    SRV.scadenze_ferie()
    prova("la scopa azzera anche la partenza e il suo timbro",
          {"ferie_fino": 0, "ferie_dal": 0, "ferie_avvisato": 0,
           "ferie_partenza_avvisata": 0}, utente())

    giro.close()
    print(f"\n{PASSATE} ok, {FALLITE} NO")
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
