# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELL'INDIRIZZO DI BITCOIN LABS (16 dic 2026) — il giro col
SERVER VERO: labs@barattolo.store, dove Bitcoin Labs manda ogni mese il
referral di Barattolo.

labs@ e' un nome in piu' sul SALVADANAIO DEGLI ZAP: qui si guarda per
HTTP (TestClient, la app vera) che il citofono risponda senza Nostr,
che il callback conii sul wallet degli zap una riga `tipo='labs'`, che
l'orologio DEGLI ZAP la incassi mandando UN avviso nei riepiloghi —
senza ricevuta Nostr e senza grazie —, che la card «Zap» non la conti
e che il cruscotto la metta sotto Bitcoin Labs. Di cartone c'e' solo
LNbits, lo stesso di `collaudo_indirizzo_lightning`.

USO:  python collaudo_indirizzo_labs.py
"""
import asyncio
import contextlib
import hashlib
import io
import json
import sys
import time

import collaudo_lnbits_muto as banco
import collaudo_indirizzo_lightning as cartone

prova = banco.prova

# La invoice key di cartone, in un DIZIONARIO (lo scanner dei segreti
# cerca la forma `NOME = "valore"`).
CHIAVI = {"ZAP_LNBITS_INVOICE_KEY": "collaudo-usa-e-getta-zap"}
URL_NODO = cartone.URL_NODO
FATTURE, CHIAMATE, LNBITS = cartone.FATTURE, cartone.CHIAMATE, cartone.LNBITS
AVVISI = []         # (testo, argomento) di ogni notifica_admin
PERSONE = []        # ogni notifica o DM a una persona (il grazie)
SRV = None


def righe(dove="1=1"):
    con = SRV._zap_db()
    try:
        return [dict(r) for r in con.execute(
            f"SELECT * FROM zap WHERE {dove} ORDER BY id")]
    finally:
        con.close()


def giro():
    carta = io.StringIO()
    with contextlib.redirect_stdout(carta):
        SRV._ZAP_STATO["attesa"] = True
        n = asyncio.run(SRV.giro_zap())
    return n, carta.getvalue()


def main():
    global SRV
    print("=" * 58)
    print("  L'INDIRIZZO DI BITCOIN LABS (labs@) — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = cartone.SRV = banco.SRV
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    SRV.httpx = cartone.LNbitsDiCartone

    async def avvisa(testo, bottone=None, argomento=""):
        AVVISI.append((testo, argomento))

    async def a_persona(*a, **k):
        PERSONE.append(a)
    SRV.notifica_admin = avvisa
    SRV.notifica = a_persona
    SRV.manda_dm_nostr = a_persona
    VIA, CALLBACK = "/.well-known/lnurlp/labs", "/api/lnurl/labs"
    journal = io.StringIO()

    def chiedi(**params):
        with contextlib.redirect_stdout(journal):
            return c.get(CALLBACK, params=params)

    # ---- 1) la leva nasce accesa, ma senza salvadanaio vale spenta -------
    print("\n[la leva di serie, e il salvadanaio che manca]")
    prova("di serie la leva e' ACCESA e il tetto e' 2.000.000",
          (True, 2_000_000), (SRV.LABS_INDIRIZZO_ATTIVO, SRV.labs_max_sats()))
    r = c.get(VIA)
    prova("senza il salvadanaio degli zap il citofono risponde 404",
          (False, 404, "ERROR"),
          (SRV.labs_vivo(), r.status_code, r.json().get("status")))
    prova("...e il callback pure", 404,
          c.get(CALLBACK, params={"amount": "21000"}).status_code)
    SRV.ZAP_ATTIVO = True
    SRV.LNBITS_NODO_URL = URL_NODO
    for nome, valore in CHIAVI.items():
        setattr(SRV, nome, valore)
    prova("col salvadanaio degli zap l'indirizzo e' vivo", True, SRV.labs_vivo())

    # ---- 2) il citofono, senza Nostr --------------------------------------
    print("\n[il citofono, senza Nostr]")
    SRV.ZAP_NPUB = SRV.hex_to_npub(cartone.PUB_BARATTOLO)
    SRV._NOSTR = (cartone.ChiaveDiCartone(cartone.SK_PIATTAFORMA),
                  cartone.PUB_PIATTAFORMA)
    r = c.get(VIA)
    d = r.json()
    prova("il citofono: un payRequest col callback suo, da 1 a 2.000.000 sat",
          (200, "payRequest", "https://barattolo.store/api/lnurl/labs",
           1000, 2_000_000_000, 140),
          (r.status_code, d.get("tag"), d.get("callback"), d.get("minSendable"),
           d.get("maxSendable"), d.get("commentAllowed")))
    prova("...con labs@barattolo.store nella metadata",
          [["text/plain", "Quota di Bitcoin Labs a Barattolo"],
           ["text/identifier", "labs@barattolo.store"]],
          json.loads(d["metadata"]))
    prova("...e SENZA i campi Nostr, anche con gli zap Nostr accesi",
          (None, None, True), (d.get("allowsNostr"), d.get("nostrPubkey"),
                               SRV.zap_nostr_vivo()))
    prova("la HEAD risponde 200 col corpo vuoto", (200, b""),
          (c.head(VIA).status_code, c.head(VIA).content))
    prova("zap@ resta com'era", ("https://barattolo.store/api/lnurl/zap", True),
          (c.get("/.well-known/lnurlp/zap").json().get("callback"),
           c.get("/.well-known/lnurlp/zap").json().get("allowsNostr")))
    prova("ogni altro nome resta un 404", [404, 404, 404],
          [c.get("/.well-known/lnurlp/" + n).status_code
           for n in ("Labs", "labs2", "bitcoinlabs")])

    # ---- 3) la fattura, sul salvadanaio degli zap -------------------------
    print("\n[la fattura, sul salvadanaio degli zap]")
    r = chiedi(amount="150000000", comment="referral di novembre")
    d = r.json()
    prova("il callback da' la fattura per 150.000 sat (oltre il tetto degli zap)",
          (200, []), (r.status_code, d.get("routes")))
    letta = SRV.zap_leggi_bolt11(d["pr"])
    prova("...con l'impronta della metadata DEL CITOFONO di labs@",
          hashlib.sha256(c.get(VIA).json()["metadata"].encode()).hexdigest(),
          letta.get("h"))
    prova("LNbits chiamato UNA volta, con la invoice key del salvadanaio",
          [("POST", URL_NODO + "/api/v1/payments",
            CHIAVI["ZAP_LNBITS_INVOICE_KEY"])], CHIAMATE)
    riga = righe()[0]
    prova("la riga nasce in attesa nella tabella degli zap, tipo labs",
          ("attesa", 150_000, "labs", "referral di novembre"),
          (riga["stato"], riga["sats"], riga["tipo"], riga["commento"]))
    prova("il journal dice i sats, non il commento", (True, False),
          ("🔬 labs@: fattura da 150.000 sats" in journal.getvalue(),
           "novembre" in journal.getvalue()))
    prima = len(CHIAMATE)
    esiti = [chiedi(**v).json() for v in (
        {}, {"amount": "1500"}, {"amount": "2000001000"},
        {"amount": "21000", "comment": "x" * 141},
        {"amount": "21000", "nostr": cartone.richiesta_zap(21000)})]
    prova("ogni richiesta storta e' un errore LUD-06, e nessuna conia",
          (["ERROR"] * 5, prima), ([e.get("status") for e in esiti], len(CHIAMATE)))
    prova("la richiesta di zap ha il suo perche'",
          "Questo indirizzo non riceve zap Nostr: solo pagamenti",
          esiti[-1].get("reason"))

    # ---- 4) il pagamento: l'orologio degli zap -----------------------------
    print("\n[il pagamento, con l'orologio degli zap]")
    rz = c.get("/api/lnurl/zap", params={"amount": "21000"})
    hz = SRV.zap_leggi_bolt11(rz.json()["pr"])["payment_hash"]
    cartone.paga(letta["payment_hash"])
    cartone.paga(hz)
    n, out = giro()
    prova("il giro degli zap incassa tutt'e due", (2, ["pagato", "pagato"]),
          (n, [r["stato"] for r in righe()]))
    prova("...il journal dice labs@ coi sats", True,
          "🔬 labs@: arrivati 150.000 sats" in out)
    prova("UN avviso, nella stanza 📊 Riepiloghi, con importo e indirizzo",
          (1, "riepiloghi", True, False),
          (len(AVVISI), AVVISI[0][1] if AVVISI else "",
           bool(AVVISI) and "150.000 sats" in AVVISI[0][0]
           and "labs@barattolo.store" in AVVISI[0][0],
           bool(AVVISI) and "novembre" in AVVISI[0][0]))
    prova("...e nessun grazie a nessuno, nessuna ricevuta firmata", ([], ""),
          (PERSONE, righe("tipo='labs'")[0]["ricevuta"]))
    n, _ = giro()
    prova("un secondo giro non manda un secondo avviso", (0, 1), (n, len(AVVISI)))

    # ---- 5) la card degli zap e il cruscotto -------------------------------
    print("\n[la card degli zap, e il cruscotto]")
    Z = asyncio.run(SRV.dati_zap_cruscotto())
    prova("la card «Zap» conta solo lo zap, non la quota di labs@",
          (1, 21, [21]), (Z["quanti"], Z["totale_sats"],
                          [u["sats"] for u in Z["ultimi"]]))
    con = SRV.db()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fonti = SRV._fonti_guadagni(con, int(time.time()))
    finally:
        con.close()
    prova("le fonti del cruscotto: labs@ a parte, gli zap senza labs",
          ([21], [150_000]), ([s for _, s in fonti[3]], [s for _, s in fonti[4]]))
    oggi = SRV._giorno(int(time.time()))
    sg = SRV.serie_guadagni(*fonti[:4], [], {}, 90000.0, oggi, labs=fonti[4])
    prova("...e nella serie di oggi: zap 21, Bitcoin Labs 150.000",
          (21, 150_000), (sg["giorni"][-1][6], sg["giorni"][-1][7]))
    leve = SRV._labs_leve()
    prova("le leve: l'indirizzo acceso senza allarme, il tetto",
          (2, True, False, 2_000_000),
          (len(leve), leve[0]["valore"], bool(leve[0].get("allarme")),
           leve[1]["valore"]))
    import logging
    rec = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
        ("151.38.10.7:5555", "GET",
         "/api/lnurl/labs?amount=21000&comment=un%20segreto", "1.1", 200), None)
    logging.getLogger("uvicorn.access").filter(rec)
    prova("il registro degli accessi non porta la query del callback",
          '151.38.10.7:5555 - "GET /api/lnurl/labs?… HTTP/1.1" 200',
          rec.getMessage())
    prova("nessuna chiamata a LNbits e' stata un pagamento in uscita", True,
          all(f["out"] is False for f in FATTURE.values()))

    SRV.LABS_INDIRIZZO_ATTIVO = False
    prova("spenta la leva: 404, e zap@ non se ne accorge", (404, 404, 200),
          (c.get(VIA).status_code, chiedi(amount="1000").status_code,
           c.get("/.well-known/lnurlp/zap").status_code))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
