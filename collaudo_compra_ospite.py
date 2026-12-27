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
    esito = SRV.esegui_fusione(777, me["tg_id"])
    prova("un Telegram con la sua chiave Nostr puo' ricevere l'ospite", (True, ""),
          (isinstance(esito, dict), esito["npub"] if isinstance(esito, dict) else esito))
    prova("l'ordine e' suo, e la sua chiave resta la sua", (777, "npub1sua"), (
        con.execute("SELECT compratore_id FROM ordini WHERE id=?", (oid,)).fetchone()[0],
        con.execute("SELECT npub_accesso FROM utenti WHERE tg_id=777").fetchone()[0]))
    prova("IL VECCHIO LINK NON APRE L'ACCOUNT TELEGRAM", 404,
          entra(browser(), sk, solo_aperto=True).status_code)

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
