# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI CHI COMPRA SENZA ACCOUNT (27 dic 2026, #117).

Andrea: chi apre il link di un negozio e non ha ne' Telegram ne' Nostr deve
poter comprare, senza email. La chiave nasce nella pagina, l'ospite entra con
lei, e il link personale e' la stessa chiave dopo il `#`.

Il server intero, un browser per persona coi suoi cookie, firme vere, database
usa-e-getta (`collaudo_accesso_di_casa.avvio`). Le domande:

  · l'ospite compra, e da un altro browser col suo link ritrova l'ordine;
  · un link che non apre piu' niente non fa nascere un account vuoto;
  · fuori dal suo elenco non scrive niente, qualunque rotta sia;
  · un oggetto alla volta, fino al tetto, mai codici, 18+, prestiti, carrelli;
  · gli euro solo dai salvadanai, e pochi ospiti insieme tengono fermi i sats;
  · unito a Telegram, il vecchio link non apre l'account Telegram;
  · a leva spenta non ne nascono e non comprano, ma l'ordine si segue.

USO:  python collaudo_compra_ospite.py
"""
import asyncio
import sys

import collaudo_accesso_di_casa as casa
import schnorr_puro
from collaudo_accesso_di_casa import firma_login, nuova_chiave, prova, pubblica_hex


def main():
    SRV = casa.avvio()
    from fastapi.testclient import TestClient
    print("=" * 58 + "\n  COMPRARE SENZA ACCOUNT: il giro vero\n" + "=" * 58)
    if SRV.ChiavePubblicaNostr is None:
        SRV.ChiavePubblicaNostr = schnorr_puro.ChiaveXOnly
        print("   (coincurve assente: monto schnorr_puro.ChiaveXOnly, come in CI)")
    fatture = []

    async def fattura(sats, memo, *a, **k):
        fatture.append(sats)
        return {"payment_request": f"lnbc{len(fatture)}", "payment_hash": f"h{len(fatture)}"}

    async def cambio():
        return 100_000.0        # 1.000 sats = 1 euro

    async def zitto(*a, **k):
        return None
    SRV.crea_invoice_escrow, SRV.cambio_btc_eur = fattura, cambio
    SRV.notifica_admin = SRV.notifica = zitto

    con = SRV.db()

    def annuncio(titolo, sats=20_000, **altro):
        campi = dict({"venditore_id": 222, "titolo": titolo, "descrizione": "x", "prezzo_sats": sats,
                      "categoria": "Altro", "zona": "Pavia (PV)", "stato": "attivo", "creato": 1,
                      "consegna": "ritiro", "quantita": 5, "valuta": "sats",
                      "condizione": "nuovo"}, **altro)
        n = con.execute(f"INSERT INTO annunci({','.join(campi)}) VALUES({','.join('?' * len(campi))})",
                        tuple(campi.values())).lastrowid
        con.commit()
        return n
    con.execute("INSERT INTO utenti(tg_id,nome,negozio,registrato,ln_address) "
                "VALUES(222,'Vende','neg22222',1,'v@wallet.tld')")
    lampada, libro = annuncio("Lampada"), annuncio("Libro")

    def browser():
        return TestClient(SRV.app)

    def entra(c, sk, **extra):
        sfida = c.get("/api/login/nostr/sfida").json()["sfida"]
        return c.post("/api/login/nostr", json=dict(
            {"evento": firma_login(sk, sfida, "http://testserver")}, **extra))

    def compra(c, cosa, **altro):
        r = c.post("/api/orders", json=dict(
            {"annuncio_id": cosa, "quantita": 1, "consegna": "ritiro"}, **altro))
        return r.status_code, r.json()

    def quanti():
        return con.execute("SELECT COUNT(*) FROM utenti").fetchone()[0]

    print("\n[la nascita, e il ritorno dal link]")
    c, sk = browser(), nuova_chiave()
    r = entra(c, sk, ospite=True)
    me = c.get("/api/me").json()
    prova("entra, e /api/me dice che e' un ospite", (200, True, True),
          (r.status_code, me["ospite"], me["tg_id"] < 0))
    prova("...senza distintivi", [], [x for x in me.get("distintivi") or [] if x.get("ottenuto")])
    stato, d = compra(c, lampada)
    prova("compra un oggetto", (200, 20_000), (stato, fatture[-1] if fatture else None))
    oid = d.get("ordine_id") or d.get("id")
    c2 = browser()
    r = entra(c2, sk, solo_aperto=True)
    SRV.push_iscrivi(me["tg_id"], "https://push.example/altro", "p", "a")
    prova("DA UN ALTRO BROWSER, COL LINK, ritrova il suo ordine", (200, True),
          (r.status_code, oid in [o["id"] for o in c2.get("/api/orders").json()]))
    prima, r = quanti(), entra(browser(), nuova_chiave(), solo_aperto=True)
    prova("un link che non apre niente: 404, e nessun account nuovo",
          (404, SRV.MSG_OSPITE_LINK_MORTO, prima), (r.status_code, r.json().get("detail", ""), quanti()))
    altro = browser()
    entra(altro, nuova_chiave(), ospite=True)
    prova("un altro ospite quell'ordine non lo vede e non lo tocca", (True, True),
          (altro.get("/api/orders").json() == [],
           altro.post(f"/api/orders/{oid}/conferma", json={}).status_code >= 400))

    print("\n[quel che non puo' fare]")
    vietate = ("/api/listings", "/api/me/npub", "/api/p2p/prendi", "/api/offerte", "/api/richieste",
               "/api/preferiti", "/api/salvadanaio/impostazioni", "/api/contatta/apri",
               "/api/me/profilo", "/api/orders/set", "/api/admin/leve/COMPRA_DA_OSPITE",
               "/api/orders/1/spedito")
    prova("fuori dal suo elenco ogni scrittura si ferma prima della rotta", [], [
        (v, SRV.ospite_scrive("POST", v)) for v in vietate if SRV.ospite_scrive("POST", v)])
    r = c.post("/api/listings", json={"titolo": "Vendo"})
    prova("...per davvero: pubblicare e' 403", (403, SRV.MSG_OSPITE_NO), (r.status_code, r.json().get("detail", "")))
    normale = browser()
    entra(normale, nuova_chiave())
    r = normale.post("/api/listings", json={"titolo": "Vendo"})
    prova("...e chi e' entrato con Nostr da se' non lo tocca nessuno", (False, False),
          (r.status_code == 403, normale.get("/api/me").json()["ospite"]))

    print("\n[la cassa]")
    prova("un secondo oggetto col primo da pagare: no", (429, SRV.MSG_OSPITE_UNO),
          (lambda x: (x[0], x[1].get("detail", "")))(compra(c, libro)))
    con.execute("UPDATE ordini SET stato='locked' WHERE id=?", (oid,))
    con.commit()
    prova("...pagato il primo si'", 200, compra(c, libro)[0])
    con.execute("UPDATE ordini SET stato='annullato' WHERE compratore_id=? AND stato='creato'", (me["tg_id"],))
    con.commit()
    for cosa, n in (("un codice", annuncio("Codice", consegna="digitale")),
                    ("un 18+", annuncio("Vino", adulti=1)),
                    ("un prestito", annuncio("Trapano", prestito=1))):
        for scelta in ("ritiro", "digitale"):
            prova(f"{cosa} ({scelta}): no", True, compra(c, n, consegna=scelta)[0] >= 400)
    caro = annuncio("Bici", 101_000)
    stato, d = compra(c, caro)
    prova("oltre 100 €: no, e si dice perche'", (400, True), (stato, "fino a 100 €" in d.get("detail", "")))
    prova("un carrello, o gli euro del libro P2P: no", [400, 400], [
        c.post("/api/orders", json={"righe": [{"annuncio_id": libro, "quantita": 1}],
                                    "consegna": "ritiro"}).status_code,
        compra(c, libro, metodo="giroconto", sats_giroconto=20_000)[0]])
    prova("fin qui nessuna fattura in piu'", 2, len(fatture))

    print("\n[i sats dei salvadanai]")
    SRV._tabelle_salvadanaio(con)
    SRV._tabelle_salvadanaio_oc(con)
    for tabella in ("salvadanaio_impegni", "salvadanaio_oc_impegni"):
        obbligati = [r[1] for r in con.execute(f"PRAGMA table_info({tabella})")
                     if r[3] and r[4] is None and not r[5]]
        campi = {k: 1 for k in obbligati}
        campi.update({"compratore_tg": me["tg_id"], "stato": "attesa"})
        for _ in range(2 if tabella == "salvadanaio_impegni" else 1):
            campi.update({k: con.execute(f"SELECT COUNT(*)+1 FROM {tabella}").fetchone()[0]
                          for k in obbligati if k not in ("compratore_tg", "stato")})
            con.execute(f"INSERT INTO {tabella}({','.join(campi)}) VALUES({','.join('?' * len(campi))})",
                        tuple(campi.values()))
        con.commit()

    def euro_porta():
        try:
            SRV._ospite_euro_porta(con)
            return 200
        except SRV.HTTPException as e:
            return e.status_code
    prova("con tre pagamenti di ospiti in corso il quarto aspetta", 429, euro_porta())
    con.execute("UPDATE salvadanaio_oc_impegni SET stato='liberato'")
    con.commit()
    prova("...liberato uno si passa", 200, euro_porta())

    con.execute("DELETE FROM salvadanaio_impegni")
    con.execute("DELETE FROM salvadanaio_oc_impegni")
    # UN ACQUISTO IN EURO VERO, dal salvadanaio di chi vende i sats
    SRV.giroconto_attivo = SRV.salvadanaio_attivo = lambda: True
    SRV.via_euro_ammesso = SRV.salvadanaio_per = SRV.salvadanaio_chi_vende = lambda uid: True
    SRV.cambio_noto_ora = lambda *a: 100_000.0
    SRV.cassaforte_nuova = lambda: SRV.CASSAFORTE_NODO
    SRV._P2P_INFO["fee"] = 0.006
    con.execute("INSERT INTO utenti(tg_id,nome,negozio,registrato) VALUES(333,'Rudy','neg33333',1)")
    con.execute("INSERT INTO salvadanaio_conti(tg_id,acceso,metodi,premio,recapiti) VALUES(333,1,"
                "'[\"SEPA Instant\"]',0,'{\"SEPA Instant\": \"IT60X0542811101000000123456\"}')")
    con.execute("INSERT INTO salvadanaio_movimenti(tg_id,sats,tipo,rif) VALUES(333,900000,'versato','v')")
    con.commit()
    conto = con.execute("SELECT id FROM salvadanaio_conti WHERE tg_id=333").fetchone()[0]

    def in_euro(chi):
        return compra(chi, libro, metodo="giroconto", sats_giroconto=20_000, salvadanaio=conto,
                      metodo_euro="SEPA Instant",
                      euro=SRV.salvadanaio_euro(20_000, 0.006, 0, 100_000.0, cent=True))
    stato, d = in_euro(c)
    prova("in euro dal salvadanaio si'", (200, None), (stato, d.get("detail")))
    n = con.execute("SELECT id FROM ordini WHERE compratore_id=? AND stato='creato'", (me["tg_id"],)).fetchone()
    prova("...e «Ho inviato gli euro» e' fra i suoi gesti", 200,
          c.post(f"/api/salvadanaio/inviato/{n[0] if n else 0}", json={}).status_code)
    SRV._SECCHI["ospite_euro:9.9.9.9"] = [SRV.time.time(), 4]
    ladro = TestClient(SRV.app, headers={"x-forwarded-for": "9.9.9.9"})
    entra(ladro, nuova_chiave(), ospite=True)
    prima = con.execute("SELECT COUNT(*) FROM salvadanaio_impegni").fetchone()[0]
    stato, d = in_euro(ladro)
    prova("IL QUINTO IN SEI ORE DALLO STESSO INDIRIZZO: 429, nessun sats fermo e nessun ordine appeso",
          (429, prima, 0), (stato, con.execute("SELECT COUNT(*) FROM salvadanaio_impegni").fetchone()[0],
           con.execute("SELECT COUNT(*) FROM ordini WHERE stato='creato' AND id>?", (n[0] if n else 0,)).fetchone()[0]))
    con.execute("UPDATE salvadanaio_impegni SET stato='liberato'")
    con.commit()

    print("\n[unito a Telegram, il link muore]")
    con.execute("INSERT INTO utenti(tg_id,nome,negozio,registrato,npub,npub_verificata,npub_accesso) "
                "VALUES(777,'Tizio','neg77777',1,'npub1sua',1,'npub1sua')")
    con.commit()
    codice = c.post("/api/me/collega-telegram", json={}).json()["codice"]
    esito = SRV.esegui_fusione(777, me["tg_id"], SRV.CODICI_FUSIONE.pop(codice)[1])
    prova("un Telegram con la sua chiave Nostr puo' ricevere l'ospite", (True, ""),
          (isinstance(esito, dict), esito["npub"] if isinstance(esito, dict) else esito))
    prova("l'ordine e' suo, e la sua chiave resta la sua", (777, "npub1sua"), (
        con.execute("SELECT compratore_id FROM ordini WHERE id=?", (oid,)).fetchone()[0],
        con.execute("SELECT npub_accesso FROM utenti WHERE tg_id=777").fetchone()[0]))
    prova("IL VECCHIO LINK NON APRE L'ACCOUNT TELEGRAM", 404,
          entra(browser(), sk, solo_aperto=True).status_code)
    prova("chi ha chiesto l'unione resta dentro", 777, c.get("/api/me").json().get("tg_id"))
    prova("...un altro browser entrato prima dal link no", (401, 0), (
        c2.get("/api/me").status_code,
        con.execute("SELECT COUNT(*) FROM push_iscrizioni WHERE tg_id=777").fetchone()[0]))

    print("\n[niente punti da un acquisto senza account (#131)]")

    async def pagato(*a, **k):
        return SRV.PAGATO

    async def bolt(*a, **k):
        return "lnbcfinta"
    SRV.paga_venditore, SRV.invoice_da_ln_address = pagato, bolt
    SRV._SECCHI.clear()

    def chi_vende():
        u = con.execute("SELECT vendite_ok, xp, n_feedback FROM utenti WHERE tg_id=222").fetchone()
        return (*u, SRV._dati_distintivi(con, 222)["vendite"], SRV._vendite_concluse(con, 222),
                SRV._dati_classifica(con)[3].get(222, 0), len(SRV._conta_settimana(con, 0)[2]))

    def concluso(chi, cosa):
        n = compra(chi, cosa)[1]["ordine_id"]
        con.execute("UPDATE ordini SET stato='delivered' WHERE id=?", (n,))
        con.commit()
        chi.post(f"/api/orders/{n}/conferma", json={})
        return n, con.execute("SELECT stato FROM ordini WHERE id=?", (n,)).fetchone()[0]

    def voto(chi, n):
        r = chi.post(f"/api/orders/{n}/feedback", json={"voto": 5, "commento": "Ottimo"})
        return r.status_code, r.json().get("detail", "")
    con.execute("UPDATE ordini SET stato='annullato'")
    con.commit()
    partenza = chi_vende()
    osp, sk_osp = browser(), nuova_chiave()
    entra(osp, sk_osp, ospite=True)
    id_osp = osp.get("/api/me").json()["tg_id"]
    n1, stato = concluso(osp, libro)
    prova("un ospite conferma: l'ordine si chiude e i sats escono", "released", stato)
    prova("...e il profilo di chi vende non si muove di un punto", partenza, chi_vende())
    prova("...ne' quello di chi compra", (0, 0), tuple(con.execute(
        "SELECT acquisti_ok, xp FROM utenti WHERE tg_id=?", (id_osp,)).fetchone()))
    SRV.DIGITALE_MIN_VENDITE = 1     # spenta di serie (#133): qui accesa
    prova("niente codici digitali da una vendita cosi'", False, SRV.venditore_puo_digitale(222))
    prova("la recensione no, e si dice perche'", (400, SRV.MSG_FEEDBACK_OSPITE), voto(osp, n1))
    prova("...l'ordine lo dice alla pagina", 1,
          [o["da_ospite"] for o in osp.get("/api/orders").json() if o["id"] == n1][0])

    print("[...ne' dai sats del salvadanaio]")

    def vendita_sats(ordine, compratore):
        con.execute("DELETE FROM salvadanaio_impegni")
        campi = {r[1]: 1 for r in con.execute("PRAGMA table_info(salvadanaio_impegni)")
                 if r[3] and r[4] is None and not r[5]}
        campi.update({"ordine_id": ordine, "venditore_tg": 333, "compratore_tg": compratore,
                      "sats": 20_000, "stato": "pagato", "chiuso_il": int(SRV.time.time())})
        con.execute(f"INSERT INTO salvadanaio_impegni({','.join(campi)}) VALUES({','.join('?' * len(campi))})",
                    tuple(campi.values()))
        con.commit()
        asyncio.run(SRV.giro_xp_salvadanaio())
        return (SRV.riacquisto_credito_di(con, 333)["residuo"], len(SRV.ricarica_vendite(con, 333, 0)),
                con.execute("SELECT xp FROM utenti WHERE tg_id=333").fetchone()[0] > 0)
    prova("a un ospite: niente credito, niente ricarica, niente XP", (0, 0, False), vendita_sats(n1, id_osp))

    print("[chi si cancella non si porta via il segno]")
    via, sk_via = browser(), nuova_chiave()
    entra(via, sk_via, ospite=True)
    id_via = via.get("/api/me").json()["tg_id"]
    n2, _ = concluso(via, libro)
    SRV.esegui_cancellazione(id_via)
    prova("cancellato l'ospite, chi vende resta com'era", partenza, chi_vende())
    prova("...e il salvadanaio anche", (0, 0, False), vendita_sats(n2, id_via))

    print("[collegato a Telegram torna un ordine come gli altri]")
    con.execute("INSERT INTO utenti(tg_id,nome,negozio,registrato) VALUES(888,'Caio','neg88888',1)")
    con.commit()
    SRV.esegui_fusione(888, id_osp)
    segno = lambda n: con.execute("SELECT da_ospite FROM ordini WHERE id=?", (n,)).fetchone()[0]
    prova("il segno se ne va", 0, segno(n1))
    furbo, sk_furbo = browser(), nuova_chiave()
    entra(furbo, sk_furbo, ospite=True)
    n3, _ = concluso(furbo, libro)
    SRV.esegui_fusione(222, furbo.get("/api/me").json()["tg_id"])
    prova("MA NON SE A COLLEGARLO E' CHI GLI HA VENDUTO", 1, segno(n3))

    print("[gli ordini nati prima del segno lo prendono all'avvio]")
    con.execute("DROP TRIGGER ordini_da_ospite")
    con.execute("ALTER TABLE ordini DROP COLUMN da_ospite")
    con.commit()
    tardi = browser()
    entra(tardi, nuova_chiave(), ospite=True)
    n5, n6 = compra(tardi, libro)[1]["ordine_id"], compra(normale, libro)[1]["ordine_id"]
    SRV.init_db()
    prova("quello dell'ospite si', quello di chi ha un account no", (1, 0), (segno(n5), segno(n6)))

    print("[chi ha un account conta come sempre]")
    con.execute("UPDATE ordini SET stato='annullato'")
    con.commit()
    n4, _ = concluso(normale, libro)
    prima, dopo = partenza, chi_vende()
    prova("vendite, XP, distintivi, link, classifica, podio", [True] * 6,
          [dopo[i] > prima[i] for i in (0, 1, 3, 4, 5, 6)])
    prova("...il feedback, e i codici digitali", (200, True), (voto(normale, n4)[0], SRV.venditore_puo_digitale(222)))
    prova("...e il salvadanaio: credito, ricarica, XP", (20_000, 1, True),
          vendita_sats(n4, normale.get("/api/me").json()["tg_id"]))

    print("\n[la leva, e il freno]")
    SRV.COMPRA_DA_OSPITE = False
    prova("spenta: non ne nascono, chi c'e' non compra ma vede i suoi ordini", (403, 403, 200),
          (entra(browser(), nuova_chiave(), ospite=True).status_code, compra(altro, libro)[0],
           altro.get("/api/orders").status_code))
    SRV.COMPRA_DA_OSPITE = True
    SRV._SECCHI.clear()
    nati = [entra(TestClient(SRV.app, headers={"x-forwarded-for": "9.9.9.9"}),
                  nuova_chiave(), ospite=True).status_code for _ in range(6)]
    prova("dallo stesso indirizzo, oltre cinque all'ora: no", [200] * 5 + [429], nati)
    con.close()
    print(f"\n  {casa.PASSATE} passate, {casa.FALLITE} fallite")
    return 1 if casa.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
