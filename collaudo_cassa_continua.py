# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI «CONTINUA SU BARATTOLO» (29 dic 2026, #143).

Chi ha pagato dalla cassa WooCommerce di un negozio porta l'ordine nel suo
account. Il server intero, un browser per persona coi suoi cookie, le firme
vere del plugin e di Nostr, database usa-e-getta. Le domande:

  · chi ignora l'invito resta come prima, e prima di pagare l'invito non c'e';
  · chi non ha un account lo fa nascere e ci trova l'ordine; chi lo ha non ne
    fa nascere un altro;
  · un gettone usato, scaduto, vecchio, inventato non aggancia niente, e un
    ordine e' di un account solo, anche con due tocchi insieme;
  · chi incassa quell'ordine non se lo prende; chi non e' entrato nemmeno;
  · al negozio non torna mai chi e' il cliente;
  · l'ordine segue l'unione con Telegram, e non si riaggancia dopo che
    l'account si e' cancellato.

USO:  python collaudo_cassa_continua.py
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import collaudo_accesso_di_casa as casa
import schnorr_puro
from collaudo_accesso_di_casa import firma_login, nuova_chiave, prova

NEGOZIO, VENDE_SATS, CLIENTE = 222, 555, 111
CHIAVE, ALTRA = "brt_bottega", "brt_altra"


def main():
    SRV = casa.avvio()
    from fastapi.testclient import TestClient
    print("=" * 58 + "\n  DALLA CASSA DI UN SITO A BARATTOLO\n" + "=" * 58)
    if SRV.ChiavePubblicaNostr is None:
        SRV.ChiavePubblicaNostr = schnorr_puro.ChiaveXOnly

    async def zitto(*a, **k):
        return None
    SRV.notifica_admin = SRV.notifica = zitto
    SRV.FRENI = {k: (10_000, s) for k, (n, s) in SRV.FRENI.items()}
    con = SRV.db()
    SRV._tabelle_woo_cassa(con)
    for tg, nome in ((NEGOZIO, "Bottega"), (VENDE_SATS, "Rudy"), (CLIENTE, "Carla"), (777, "Tizio")):
        con.execute("INSERT INTO utenti(tg_id,nome,negozio,registrato) VALUES(?,?,?,1)",
                    (tg, nome, f"neg{tg}"))
    for cid, sito, chiave in ((1, "https://www.bottega.example", CHIAVE),
                              (2, "https://altra.example", ALTRA)):
        campi = {r[1]: "" for r in con.execute("PRAGMA table_info(connettori)")
                 if r[3] and r[4] is None and not r[5]}
        campi.update({"id": cid, "tg_id": NEGOZIO, "fonte": "woo", "url_negozio": sito})
        con.execute(f"INSERT INTO connettori({','.join(campi)}) VALUES({','.join('?' * len(campi))})",
                    tuple(campi.values()))
        con.execute("INSERT INTO woo_plugin(connettore_id,segreto,creato,impronta) VALUES(?,?,1,?)",
                    (cid, SRV._cifra_contenuto(chiave), SRV.woo_impronta(chiave)))
    con.commit()

    def ordine(n, stato="inviato", cid=1):
        con.execute("INSERT INTO woo_pagamenti(connettore_id,negozio_tg,woo_ordine,venditore_tg,sats,"
                    "commissione,euro,totale_cent,metodi,stato,creato,inviato_il) "
                    "VALUES(?,?,?,?,13000,0,13.5,1350,?,?,?,?)",
                    (cid, NEGOZIO, str(n), VENDE_SATS, json.dumps([["Satispay", "333"]]), stato,
                     int(time.time()), int(time.time())))
        con.commit()

    def sito(azione, n, chiave=CHIAVE, **altro):
        corpo = json.dumps({"azione": azione, "woo_ordine": str(n), **altro}).encode()
        t = int(time.time())
        r = TestClient(SRV.app).post("/api/woo/cassa", content=corpo, headers={
            "x-barattolo-chiave": SRV.woo_impronta(chiave), "x-barattolo-tempo": str(t),
            "x-barattolo-firma": SRV.woo_firma(chiave, t, corpo)})
        return r.status_code, r.json()

    def gettone(n, **altro):
        return sito("continua", n, numero=f"BT-{n}", **altro)[1].get("vai", "").partition("#cassa=")[2]

    def tg(chi):
        return {"X-Tg-Init-Data": f"collaudo:{chi}:Prova{chi}"}

    def aggancia(g, c=None, chi=None):
        r = (c or TestClient(SRV.app)).post("/api/woo/passaggio/aggancia", json={"gettone": g},
                                            headers=tg(chi) if chi else {})
        return r.status_code, r.json()

    def guarda(g):
        r = TestClient(SRV.app).post("/api/woo/passaggio", json={"gettone": g})
        return r.status_code, r.json()

    def miei(c=None, chi=None):
        return [(x["negozio"], x["numero"], x["stato"]) for x in (c or TestClient(SRV.app)).get(
            "/api/me/acquisti-siti", headers=tg(chi) if chi else {}).json()]

    def entra(c, sk, **extra):
        sfida = c.get("/api/login/nostr/sfida").json()["sfida"]
        return c.post("/api/login/nostr", json=dict(
            {"evento": firma_login(sk, sfida, "http://testserver")}, **extra)).status_code

    def uno(q, *v):
        return con.execute(q, v).fetchone()[0]
    di_chi = lambda n: uno("SELECT cliente_tg FROM woo_pagamenti WHERE woo_ordine=?", str(n))

    print("\n[1) chi ignora l'invito]")
    ordine(1, "attesa")
    s, d = sito("stato", 1)
    prova("prima di «Ho pagato» l'invito non c'e', e il gettone non si ottiene",
          (False, False, ""), (d["continua"], d["agganciato"], gettone(1)))
    s, d = sito("inviato", 1, metodo="Satispay")
    prova("detto «Ho pagato» l'invito c'e'", ("inviato", True, False),
          (d["stato"], d["continua"], d["agganciato"]))
    prova("...chi non lo tocca: nessun account sull'ordine, e la pagina va avanti", (0, 200),
          (di_chi(1), sito("stato", 1)[0]))
    ordine(2, "annullato")
    prova("un ordine annullato non si aggancia", (False, ""),
          (sito("stato", 2)[1]["continua"], gettone(2)))

    print("\n[2) chi non ha un account]")
    g = gettone(1)
    prova("il gettone: 256 bit, e nel database solo la sua impronta", (43, 0),
          (len(g), uno("SELECT COUNT(*) FROM woo_passaggi WHERE impronta=?", g)))
    prova("prima del si' legge negozio, numero e cifra; il gettone resta buono",
          (200, "bottega.example", "BT-1", 13.5),
          (lambda x: (x[0], x[1].get("negozio"), x[1].get("numero"), x[1].get("euro")))(guarda(g)))
    prova("senza essere entrato non si aggancia niente", (401, 0), (aggancia(g)[0], di_chi(1)))
    c, sk = TestClient(SRV.app), nuova_chiave()
    entra(c, sk, ospite=True)
    osp = c.get("/api/me").json()["tg_id"]
    s, d = aggancia(g, c)
    prova("l'account nato adesso ha l'ordine, col numero del negozio",
          (200, osp, [("bottega.example", "BT-1", "inviato")]), (s, di_chi(1), miei(c)))
    s, d = sito("stato", 1)
    prova("la pagina del negozio lo sa, e l'invito se ne va", (False, True),
          (d["continua"], d["agganciato"]))
    prova("AL NEGOZIO NON TORNA MAI CHI E'", False,
          str(osp) in json.dumps([d, sito("continua", 1)[1]]) or "Ospite" in json.dumps(d))
    prova("...e nemmeno un altro gettone", {"ok": False, "vai": "", "agganciato": True},
          sito("continua", 1)[1])

    print("\n[3) il gettone riusato, scaduto, vecchio, inventato]")
    prova("USATO DUE VOLTE: no, nemmeno per un altro, e l'ordine non cambia mano",
          (404, 404, osp), (aggancia(g, chi=CLIENTE)[0], guarda(g)[0], di_chi(1)))
    ordine(3)
    vecchio = gettone(3)
    nuovo = gettone(3)
    prova("chiesto un gettone nuovo quello di prima muore", 404, aggancia(vecchio, chi=CLIENTE)[0])
    storto = ("A" if nuovo[0] != "A" else "B") + nuovo[1:]
    prova("alterato, inventato, vuoto, non una stringa: no", [404] * 5,
          [aggancia(x, chi=CLIENTE)[0] for x in (storto, "x" * 43, "", None, ["a"])])
    con.execute("UPDATE woo_passaggi SET scade=?", (int(time.time()),))
    con.commit()
    prova("dopo dieci minuti: no", (404, 404, 0),
          (guarda(nuovo)[0], aggancia(nuovo, chi=CLIENTE)[0], di_chi(3)))
    prova("senza la firma del negozio un gettone non si chiede", 403,
          TestClient(SRV.app).post("/api/woo/cassa", json={"azione": "continua", "woo_ordine": "3"},
                                   headers={"x-barattolo-chiave": SRV.woo_impronta(CHIAVE),
                                            "x-barattolo-firma": "0" * 64}).status_code)
    prova("...e la chiave di un altro negozio non vede l'ordine", 404,
          sito("continua", 3, chiave=ALTRA)[0])
    g = gettone(3)
    con.execute("UPDATE woo_pagamenti SET stato='annullato' WHERE woo_ordine='3'")
    con.commit()
    prova("annullato dopo aver chiesto il gettone: no", 404, aggancia(g, chi=CLIENTE)[0])

    print("\n[4) chi ha gia' un account]")
    ordine(4, "garanzia")
    prima = uno("SELECT COUNT(*) FROM utenti")
    g = gettone(4)
    prova("chi incassa quell'ordine non se lo prende: ne' il negozio ne' chi vende i sats",
          (403, 403, 0), (aggancia(g, chi=NEGOZIO)[0], aggancia(g, chi=VENDE_SATS)[0], di_chi(4)))
    prova("il suo account lo prende (il gettone regge i due no), e non ne nasce un altro",
          (200, CLIENTE, prima), (aggancia(g, chi=CLIENTE)[0], di_chi(4), uno("SELECT COUNT(*) FROM utenti")))
    prova("lo vede lui e nessun altro", ([("bottega.example", "BT-4", "garanzia")], [], 401),
          (miei(chi=CLIENTE), miei(chi=777),
           TestClient(SRV.app).get("/api/me/acquisti-siti").status_code))
    ordine(5)
    g = gettone(5)
    with ThreadPoolExecutor(6) as fili:
        esiti = sorted(e[0] for e in fili.map(lambda i: aggancia(g, chi=(CLIENTE, 777)[i % 2]), range(6)))
    prova("SEI TOCCHI INSIEME DA DUE ACCOUNT: ne riesce uno", [200] + [404] * 5, esiti)

    print("\n[5) niente soldi, punti, recensioni]")
    prova("saldi, voti e ordini restano quelli di prima", (0, 0, 0, 0), (
        uno("SELECT COUNT(*) FROM ordini"), uno("SELECT COUNT(*) FROM feedback"),
        uno("SELECT COALESCE(SUM(xp),0) FROM utenti WHERE tg_id IN (?,?)", CLIENTE, osp),
        uno("SELECT COUNT(*) FROM woo_pagamenti WHERE woo_ordine='4' AND stato<>'garanzia'")))

    print("\n[6) l'unione con Telegram, e chi si cancella]")
    esito = SRV.esegui_fusione(777, osp)
    prova("l'ordine segue l'account", (True, 777, True),
          (isinstance(esito, dict), di_chi(1), ("bottega.example", "BT-1", "inviato") in miei(chi=777)))
    SRV.esegui_cancellazione(CLIENTE)
    prova("cancellato l'account, l'ordine resta al negozio senza di lui", 0, di_chi(4))
    prova("...e nessun altro se lo prende", "", gettone(4))

    print("\n[7) un database di ieri]")
    con.execute("DROP TABLE woo_passaggi")
    for col in ("cliente_tg", "cliente_il", "cliente_sito", "woo_numero"):
        con.execute(f"ALTER TABLE woo_pagamenti DROP COLUMN {col}")
    con.commit()
    prova("senza le colonne nuove la lista e' vuota, non un errore", [], miei(chi=777))
    ordine(6)
    g = gettone(6)
    prova("...e al primo messaggio del sito nascono", (200, 777), (aggancia(g, chi=777)[0], di_chi(6)))
    con.close()
    print(f"\n  {casa.PASSATE} passate, {casa.FALLITE} fallite")
    return 1 if casa.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
