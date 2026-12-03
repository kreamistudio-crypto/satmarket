# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELLE ESTRAZIONI (26 nov 2026, cantiere estrazioni).

Chi vende mette in palio il SUO annuncio; partecipano i suoi invitati
della finestra o chi apre il link dedicato; alla chiusura il primo
blocco dopo la scadenza sceglie il numero. Qui girano le ROTTE VERE e il
giro VERO dell'orologio su un database usa-e-getta, con la catena finta
del collaudo (un blocco al minuto, hash = sha256("collaudo-blocco:h")):

  1. l'apertura e i suoi no (modo, durata, non tuo, piu' pezzi, doppia);
  2. il nastro e le guardie: in palio non si compra;
  3. il «Partecipo» del link: un numero a testa, in ordine d'arrivo, e
     mai a chi regala, a un Nostr o senza il codice giusto;
  4. la vista: il link solo a chi regala, il biglietto solo al suo, mai
     un nome;
  5. l'annullo: solo a lista vuota;
  6. la chiusura: lista congelata con la sua impronta, poi il blocco,
     il vincitore giusto, l'annuncio esaurito, gli avvisi coi contatti;
  7. il modo 'inviti': entra chi si collega DENTRO la finestra, e solo
     se e' Telegram; l'avviso «Sei dentro» parte una volta;
  8. la lista vuota e l'annuncio sparito.

USO:  python collaudo_estrazioni.py
"""

import asyncio
import base64
import hashlib
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova


def _db():
    return banco.SRV.db()


def persona(tg_id, nome, username=""):
    con = _db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                "negozio, registrato) VALUES(?,?,?,?,?)",
                (tg_id, nome, username, f"neg{abs(tg_id)}", int(time.time())))
    con.commit()
    con.close()


def annuncio(titolo, quantita=1, venditore=222):
    con = _db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(?,?,'una cosa',50000,'Altro','Pavia (PV)','attivo',1,"
        "'spedizione',?,'sats','nuovo')", (venditore, titolo, quantita))
    con.commit()
    con.close()
    return cur.lastrowid


def errore(fn, *args, corpo=None):
    """(codice, testo) di un no, o None se la rotta ha detto si'."""
    try:
        banco.chiama(fn, *args, corpo=corpo)
    except banco.SRV.HTTPException as e:
        return e.status_code, e.detail
    return None


def apri(aid, corpo, chi=222):
    banco.come(chi)
    return banco.chiama(banco.SRV.apri_estrazione, aid, None, "x", "",
                        corpo=corpo)


def vista(aid, chi):
    if chi is None:
        banco.SRV.utente_se_autenticato = lambda *a, **k: None
    else:
        banco.come(chi)
        banco.SRV.utente_se_autenticato = lambda *a, **k: {"id": chi}
    return banco.SRV.leggi_estrazione(aid, "x", "")["estrazione"]


def partecipa(codice, chi):
    banco.come(chi)
    return banco.chiama(banco.SRV.partecipa_estrazione, None, "x", "",
                        corpo={"codice": codice})


def riga(eid):
    con = _db()
    r = dict(con.execute("SELECT * FROM estrazioni WHERE id=?",
                         (eid,)).fetchone())
    con.close()
    return r


def stato_annuncio(aid):
    con = _db()
    r = con.execute("SELECT stato FROM annunci WHERE id=?", (aid,)).fetchone()
    con.close()
    return r["stato"]


async def _as_coro(fn, *args):
    """Una rotta sincrona dentro `errore`, che vuole una coroutine."""
    return fn(*args)


def detti_a(tg_id):
    return [t for chi, t in banco.DETTO if chi == tg_id]


def main():
    print("=" * 58)
    print("  LE ESTRAZIONI — il giro vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    persona(222, "Jj", "jj_regala")
    persona(111, "Primo", "primo_tg")
    persona(333, "Seconda", "")
    persona(-5, "Nostrano")

    # ---- 0) le pure -------------------------------------------------
    print("\n[le pure]")
    prova("hash 0 su 5 partecipanti: il numero 1", 1,
          SRV.estrazione_vincitore("00" * 32, 5))
    prova("hash 7 su 5: il numero 3 (7 mod 5 + 1)", 3,
          SRV.estrazione_vincitore("00" * 31 + "07", 5))
    prova("nessun partecipante, nessun numero", 0,
          SRV.estrazione_vincitore("ff" * 32, 0))
    prova("l'impronta e' lo sha256 delle righe numero:biglietto",
          hashlib.sha256(b"1:AAAA\n2:BBBB").hexdigest(),
          SRV.estrazione_impronta([(1, "AAAA"), (2, "BBBB")]))

    # ---- 1) l'apertura ----------------------------------------------
    print("\n[l'apertura]")
    ps4 = annuncio("PS4 Slim")
    tre = annuncio("Tre tazze", quantita=3)
    banco.come(222)
    prova("un modo che non c'e' e' un no", 400,
          (errore(SRV.apri_estrazione, ps4, None, "x", "",
                  corpo={"modo": "boh", "giorni": 30}) or [0])[0])
    prova("zero giorni e' un no", 400,
          (errore(SRV.apri_estrazione, ps4, None, "x", "",
                  corpo={"modo": "link", "giorni": 0}) or [0])[0])
    prova("sessantuno giorni e' un no", 400,
          (errore(SRV.apri_estrazione, ps4, None, "x", "",
                  corpo={"modo": "link", "giorni": 61}) or [0])[0])
    banco.come(111)
    prova("l'annuncio di un altro non si mette in palio", 400,
          (errore(SRV.apri_estrazione, ps4, None, "x", "",
                  corpo={"modo": "link", "giorni": 30}) or [0])[0])
    banco.come(222)
    no = errore(SRV.apri_estrazione, tre, None, "x", "",
                corpo={"modo": "link", "giorni": 30})
    prova("con tre pezzi si chiede di duplicare con quantita' 1", True,
          bool(no) and "pezzo solo" in no[1])
    esito = apri(ps4, {"modo": "link", "giorni": 30,
                       "regolamento": "spedisco io"})
    e = esito["estrazione"]
    codice = riga(e["id"])["codice"]
    prova("si apre, e il codice ha la sua forma", True,
          bool(SRV._FORMA_CODICE_ESTRAZIONE.fullmatch(codice or "")))
    prova("il link porta annuncio, codice d'invito e codice dell'estrazione",
          True, e.get("link", "").startswith(
              f"{SRV.URL_PUBBLICO}/annuncio/{ps4}?invito=")
          and e["link"].endswith(f"&estrazione={codice}"))
    prova("chiude fra trenta giorni", 30 * 86400,
          e["chiude_il"] - e["aperta_il"])
    banco.come(222)
    prova("una seconda estrazione viva sullo stesso annuncio e' un 409", 409,
          (errore(SRV.apri_estrazione, ps4, None, "x", "",
                  corpo={"modo": "inviti", "giorni": 3}) or [0])[0])

    # ---- 2) il nastro e le guardie ----------------------------------
    print("\n[in palio non si compra]")
    prova("il nastro: l'annuncio e' fra quelli in palio", {ps4},
          SRV._annunci_in_palio([ps4, tre]))
    con = _db()
    try:
        SRV.guardia_estrazione(con, ps4)
        detto = None
    except SRV.HTTPException as x:
        detto = (x.status_code, "in palio" in x.detail)
    prova("la guardia dice no all'acquisto", (400, True), detto)
    con = _db()
    SRV.guardia_estrazione(con, tre)        # nessun no: niente eccezione
    con.close()
    src = open("server.py", encoding="utf-8").read()
    for nome in ("async def compra(", "async def _compra_set(",
                 "async def preventivo_ordine(", "async def fai_offerta("):
        if nome not in src:
            continue
        i = src.index(nome)
        prova(f"{nome[10:-1]} chiama la guardia", True,
              "guardia_estrazione(con" in src[i:src.index("\n\n\n", i)])

    # ---- 3) il Partecipo --------------------------------------------
    print("\n[il Partecipo del link]")
    v = partecipa(codice, 111)["estrazione"]
    prova("il primo che entra ha il numero 1", 1, v["mio"]["numero"])
    v2 = partecipa(codice, 111)["estrazione"]
    prova("rientrare non da' un secondo biglietto", (1, v["mio"]["biglietto"]),
          (v2["mio"]["numero"], v2["mio"]["biglietto"]))
    prova("la seconda persona ha il 2", 2,
          partecipa(codice, 333)["estrazione"]["mio"]["numero"])
    # dalla pagina dell'annuncio, senza il codice (28 nov 2026: «tutti
    # possano partecipare»): la stessa estrazione, lo stesso biglietto
    banco.come(111)
    v3 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": ps4})["estrazione"]
    prova("dall'annuncio senza codice si entra (stesso biglietto)",
          (1, v["mio"]["biglietto"]),
          (v3["mio"]["numero"], v3["mio"]["biglietto"]))
    banco.come(222)
    no = errore(SRV.partecipa_estrazione, None, "x", "",
                corpo={"codice": codice})
    prova("chi regala non partecipa", True, bool(no) and no[0] == 400)
    banco.come(-5)
    no = errore(SRV.partecipa_estrazione, None, "x", "",
                corpo={"codice": codice})
    prova("un account Nostr non partecipa", True,
          bool(no) and "Telegram" in no[1])
    banco.come(111)
    prova("un codice storto non trova niente", 404,
          (errore(SRV.partecipa_estrazione, None, "x", "",
                  corpo={"codice": "ZZZZZZZZZZ"}) or [0])[0])

    # ---- 4) la vista ------------------------------------------------
    print("\n[la vista]")
    a_lui = vista(ps4, 111)
    prova("a chi partecipa: il suo numero, e nessun link", (1, None),
          (a_lui["mio"]["numero"], a_lui.get("link")))
    a_jj = vista(ps4, 222)
    prova("a chi regala: il link e il conto, mai chi", (True, 2, False),
          ("link" in a_jj, a_jj["partecipanti"], "Primo" in str(a_jj)))
    anonimo = vista(ps4, None)
    prova("a chi guarda senza entrare: il conto, niente biglietto suo", (2, None),
          (anonimo["partecipanti"], anonimo.get("mio")))
    # la lista pubblica dal primo biglietto (27 nov 2026): righe
    # «numero:biglietto» in ordine, e nessun id o nome dentro
    prova("la lista anonima si vede gia' a estrazione aperta",
          ["1:" + v["mio"]["biglietto"], 2],
          [anonimo["biglietti"][0], len(anonimo["biglietti"])])
    prova("...senza id ne' nomi", False,
          any(x in str(anonimo["biglietti"]) for x in ("111", "333", "Primo")))

    # ---- 5) l'annullo -----------------------------------------------
    print("\n[l'annullo]")
    banco.come(222)
    no = errore(SRV.annulla_estrazione, e["id"], "x", "")
    prova("con dei biglietti non si annulla", True,
          bool(no) and "partecipanti" in no[1])

    # ---- 6) la chiusura e il sorteggio ------------------------------
    print("\n[la chiusura]")
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, e["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    # lo stesso giro avvisa i biglietti nuovi e POI chiude la scaduta
    prova("chi entra col link riceve in chat la ricevuta del suo numero",
          True, any("Sei dentro" in t and "numero è <b>1</b>" in t
                    for t in detti_a(111)))
    r = riga(e["id"])
    prova("alla chiusura ognuno riceve in chat impronta e suo numero", True,
          all(any("🔒" in t and r["impronta"] in t and f"numero è <b>{k}</b>"
                  in t for t in detti_a(tg)) for tg, k in ((111, 1), (333, 2))))
    prova("...e chi regala l'impronta", True,
          any(r["impronta"] in t for t in detti_a(222)))
    prova("scaduta: la lista si ferma e aspetta il blocco dopo la cima",
          ("attesa_blocco", 2, int(time.time()) // 60 + 1),
          (r["stato"], r["n_partecipanti"], r["blocco_altezza"]))
    con = _db()
    righe = [(x["numero"], x["biglietto"]) for x in con.execute(
        "SELECT numero, biglietto FROM estrazioni_partecipanti WHERE "
        "estrazione_id=? ORDER BY numero", (e["id"],))]
    con.close()
    prova("...con l'impronta della lista vera", SRV.estrazione_impronta(righe),
          r["impronta"])
    banco.come(333)
    no = errore(SRV.partecipa_estrazione, None, "x", "",
                corpo={"codice": codice})
    prova("a lista ferma non si entra piu'", True,
          bool(no) and "chiusa" in no[1])
    prova("la vista mostra i biglietti e il blocco atteso", (2, r["blocco_altezza"]),
          (len(vista(ps4, None)["biglietti"]), vista(ps4, None)["blocco_altezza"]))
    # il blocco minato: si porta l'altezza attesa sotto la cima finta
    altezza = int(time.time()) // 60 - 1
    con = _db()
    con.execute("UPDATE estrazioni SET blocco_altezza=? WHERE id=?",
                (altezza, e["id"]))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    r = riga(e["id"])
    h = hashlib.sha256(f"collaudo-blocco:{altezza}".encode()).hexdigest()
    atteso = SRV.estrazione_vincitore(h, 2)
    vincitore, perdente = (111, 333) if atteso == 1 else (333, 111)
    prova("estratta col numero che dice il blocco",
          ("estratta", h, atteso, vincitore),
          (r["stato"], r["blocco_hash"], r["vincitore_numero"],
           r["vincitore_id"]))
    prova("l'annuncio diventa esaurito", "venduto", stato_annuncio(ps4))
    prova("e il nastro se ne va", set(), SRV._annunci_in_palio([ps4]))
    prova("il vincitore sente che ha vinto, col contatto di chi regala",
          True, any("Hai vinto" in t and "@jj_regala" in t
                    for t in detti_a(vincitore)))
    contatto = "@primo_tg" if vincitore == 111 else "Seconda"
    prova("chi regala sente il numero e il contatto del vincitore", True,
          any(f"numero {atteso}" in t and contatto in t
              for t in detti_a(222)))
    prova("chi non ha vinto sente com'e' andata, col conto e l'hash", True,
          any("Non era il tuo" in t and h in t for t in detti_a(perdente)))
    vg = vista(ps4, None)
    prova("la scheda mostra il conto intero: hash, resto, biglietto vincente",
          (h, int(h, 16) % 2, atteso),
          (vg["blocco_hash"], vg["resto"], int(vg["vincitore_numero"])))
    prova("...e il biglietto vincente e' quello della sua riga", True,
          f"{atteso}:{vg['vincitore_biglietto']}" in vg["biglietti"])
    vv = vista(ps4, vincitore)
    prova("la scheda del vincitore: ha vinto, e il contatto di chi regala",
          (True, "jj_regala"), (vv["ho_vinto"], vv["contatto"]["username"]))
    prova("la scheda di chi ha perso: nessun contatto", None,
          vista(ps4, perdente).get("contatto"))
    asyncio.run(SRV.giro_estrazioni())
    prova("un giro dopo non si estrae una seconda volta", "estratta",
          riga(e["id"])["stato"])

    # ---- 7) il modo inviti ------------------------------------------
    print("\n[i miei invitati]")
    bici = annuncio("Bici")
    con = _db()
    # un collegamento di PRIMA dell'apertura: non conta
    persona(440, "Vecchio")
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(440, 222, ?, 'link')", (int(time.time()) - 3600,))
    con.commit()
    con.close()
    ei = apri(bici, {"modo": "inviti", "giorni": 2})["estrazione"]
    prova("al modo inviti il link e' quello d'invito di sempre", True,
          ei["link"].startswith(f"{SRV.URL_PUBBLICO}/?invito="))
    persona(444, "Nuovo")
    persona(-9, "NostrNuovo")
    con = _db()
    adesso = int(time.time())
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(444, 222, ?, 'link')", (adesso + 1,))
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(-9, 222, ?, 'nostr')", (adesso + 2,))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("entra solo chi si e' collegato dentro la finestra, ed e' "
          "Telegram", {444: 1}, {
              x["tg_id"]: x["numero"] for x in _db().execute(
                  "SELECT tg_id, numero FROM estrazioni_partecipanti WHERE "
                  "estrazione_id=?", (ei["id"],))})
    prova("...e sente che e' dentro, col suo numero", True,
          any("Sei dentro" in t and "<b>1</b>" in t for t in detti_a(444)))
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("l'avviso parte una volta sola", [], detti_a(444))

    # ---- 8) lista vuota, annuncio sparito, annullo a lista vuota ---
    print("\n[le chiusure senza vincitore]")
    vaso = annuncio("Vaso")
    ev = apri(vaso, {"modo": "link", "giorni": 1})["estrazione"]
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, ev["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("senza partecipanti: vuota, e l'annuncio resta in vendita",
          ("vuota", "attivo"), (riga(ev["id"])["stato"], stato_annuncio(vaso)))
    prova("...e chi regala lo sa", True,
          any("senza partecipanti" in t for t in detti_a(222)))
    ev2 = apri(vaso, {"modo": "link", "giorni": 1})["estrazione"]
    prova("chiusa la prima, se ne riapre un'altra", "aperta", ev2["stato"])
    partecipa(riga(ev2["id"])["codice"], 111)
    con = _db()
    con.execute("UPDATE annunci SET stato='rimosso' WHERE id=?", (vaso,))
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, ev2["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("annuncio sparito: annullata, e chi partecipava lo sa",
          ("annullata", True),
          (riga(ev2["id"])["stato"],
           any("annullata" in t for t in detti_a(111))))
    lampada = annuncio("Lampada")
    el = apri(lampada, {"modo": "link", "giorni": 5})["estrazione"]
    banco.come(222)
    banco.chiama(SRV.annulla_estrazione, el["id"], "x", "")
    prova("a lista vuota si annulla, e l'annuncio torna comprabile",
          ("annullata", set()),
          (riga(el["id"])["stato"], SRV._annunci_in_palio([lampada])))

    # ---- 6) il biglietto a pagamento (30 nov 2026) -------------------
    print("\n[il biglietto a pagamento]")
    radio = annuncio("Radio")
    banco.come(222)
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = False
    prova("a leva spenta il prezzo e' un no", True,
          "solo gratis" in str(errore(SRV.apri_estrazione, radio, None, "x",
                                      "", corpo={"modo": "link", "giorni": 5,
                                                 "prezzo_sats": 500})))
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = True
    prova("senza Lightning address e' un no", True,
          "Lightning address" in str(errore(
              SRV.apri_estrazione, radio, None, "x", "",
              corpo={"modo": "link", "giorni": 5, "prezzo_sats": 500})))
    con = _db()
    con.execute("UPDATE utenti SET ln_address='jj@wallet.example' "
                "WHERE tg_id=222")
    con.commit()
    con.close()
    # il wallet finto di chi regala: una fattura per cifra, LUD-21 a
    # comando, e l'hash e' il suo nome
    wallet = {"lud21": False, "pagate": set(), "n": 0}

    async def finta_fattura(ln, sats, extra=None):
        wallet["n"] += 1
        if extra is not None and wallet["lud21"]:
            extra["verify"] = "https://wallet.example/verify/x"
        return f"lnbcfinta{wallet['n']}x{sats}"

    async def finto_lud21(verify, ph):
        return ph in wallet["pagate"]
    SRV.invoice_da_ln_address = finta_fattura
    SRV.mancia_verifica_lud21 = finto_lud21
    SRV.zap_leggi_bolt11 = lambda b: {"payment_hash": "h-" + b}
    prova("un wallet senza LUD-21 non vende biglietti", True,
          "LUD-21" in str(errore(SRV.apri_estrazione, radio, None, "x", "",
                                 corpo={"modo": "link", "giorni": 5,
                                        "prezzo_sats": 500})))
    wallet["lud21"] = True
    prova("col modo inviti il prezzo e' un no", True,
          "link nuovo" in str(errore(SRV.apri_estrazione, radio, None, "x",
                                     "", corpo={"modo": "inviti", "giorni": 5,
                                                "prezzo_sats": 500})))
    er = apri(radio, {"modo": "link", "giorni": 5,
                      "prezzo_sats": 500})["estrazione"]
    prova("si apre col prezzo, e la vista lo dice", 500, er["prezzo_sats"])
    banco.come(111)
    d = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                     corpo={"annuncio": radio})
    prova("chi preme Partecipo riceve la fattura, non ancora il numero",
          (500, None), (d["da_pagare"]["sats"],
                        (d.get("estrazione") or {}).get("mio")))
    d2 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": radio})
    prova("ripremere ridà la stessa fattura", d["da_pagare"]["id"],
          d2["da_pagare"]["id"])
    pid = d["da_pagare"]["id"]
    v = banco.chiama(SRV.esito_biglietto, pid, None, "x", "", corpo={})
    prova("non pagata: niente numero", ("chiesta", None),
          (v["stato"], v["estrazione"].get("mio")))
    banco.come(333)
    prova("la fattura di un altro non si guarda", 400,
          (errore(SRV.esito_biglietto, pid, None, "x", "", corpo={}) or [0])[0])
    banco.come(111)
    wallet["pagate"].add("h-" + d["da_pagare"]["invoice"])
    v = banco.chiama(SRV.esito_biglietto, pid, None, "x", "", corpo={})
    prova("pagata (LUD-21): il numero 1", ("pagata", 1),
          (v["stato"], (v["estrazione"].get("mio") or {}).get("numero")))
    banco.come(222)
    prova("con un biglietto pagato l'annuncio non si toglie", True,
          "biglietto" in str(errore(SRV.rimuovi_annuncio, radio, "x", "")))
    # chi paga col foglio chiuso entra lo stesso alla chiusura
    banco.come(333)
    d3 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": radio})
    wallet["pagate"].add("h-" + d3["da_pagare"]["invoice"])
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, er["id"]))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("il giro di chiusura guarda le fatture in volo: due biglietti",
          ("attesa_blocco", 2),
          (riga(er["id"])["stato"], riga(er["id"])["n_partecipanti"]))

    # ---- 6b) il minimo di biglietti, con le hold (3 dic 2026) ---------
    print("\n[il minimo di biglietti]")
    nodo = {"stati": {}, "saldate": [], "annullate": [], "pagati": []}

    async def finto_lnd(metodo, percorso, corpo=None, params=None):
        if percorso == "/v2/invoices/hodl":
            h = base64.b64decode(corpo["hash"]).hex()
            nodo["stati"][h] = "OPEN"
            return {"payment_request": "lnbchold" + h[:16]}, ""
        return None, "strada non prevista"

    async def finto_stato(h):
        return nodo["stati"].get(h, "")

    async def finto_annulla(h):
        nodo["stati"][h] = "CANCELED"
        nodo["annullate"].append(h)
        return True

    async def finto_salda(pre):
        h = hashlib.sha256(bytes.fromhex(pre)).hexdigest()
        nodo["stati"][h] = "SETTLED"
        nodo["saldate"].append(h)
        return True, ""

    async def finto_rimborso(rid):
        nodo["pagati"].append(rid)
        return {"ok": True}
    SRV._lnd_cauzione = finto_lnd
    SRV._p2p_onchain_cauzione_lnd = finto_stato
    SRV._p2p_onchain_cauzione_annulla = finto_annulla
    SRV._p2p_onchain_cauzione_salda = finto_salda
    SRV._paga_rimborso = finto_rimborso
    SRV._p2p_onchain_cauzione_macaroon = lambda: False
    bici = annuncio("Bici")
    banco.come(222)
    prova("senza il macaroon delle hold il minimo e' un no", True,
          "non è disponibile" in str(errore(
              SRV.apri_estrazione, bici, None, "x", "",
              corpo={"modo": "link", "giorni": 5, "prezzo_sats": 300,
                     "minimo": 2})))
    SRV._p2p_onchain_cauzione_macaroon = lambda: True
    prova("il minimo senza prezzo e' un no", True,
          "pagamento" in str(errore(
              SRV.apri_estrazione, bici, None, "x", "",
              corpo={"modo": "link", "giorni": 5, "minimo": 2})))
    prova("col minimo servono almeno 3 giorni", True,
          "3 giorni" in str(errore(
              SRV.apri_estrazione, bici, None, "x", "",
              corpo={"modo": "link", "giorni": 2, "prezzo_sats": 300,
                     "minimo": 2})))
    eb = apri(bici, {"modo": "link", "giorni": 5, "prezzo_sats": 300,
                     "minimo": 2})["estrazione"]
    prova("si apre col minimo, e la vista lo dice", (2, False),
          (eb["minimo"], eb["minimo_raggiunto"]))

    def hash_di(pid):
        con = _db()
        r = con.execute("SELECT payment_hash FROM estrazioni_pagamenti "
                        "WHERE id=?", (pid,)).fetchone()
        con.close()
        return r["payment_hash"]

    def stato_pag(pid):
        con = _db()
        r = con.execute("SELECT stato FROM estrazioni_pagamenti WHERE id=?",
                        (pid,)).fetchone()
        con.close()
        return r["stato"]
    banco.come(111)
    db1 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                       corpo={"annuncio": bici})["da_pagare"]
    prova("la fattura e' una hold del nostro nodo", (True, True),
          (db1["hold"], db1["invoice"].startswith("lnbchold")))
    nodo["stati"][hash_di(db1["id"])] = "ACCEPTED"
    v = banco.chiama(SRV.esito_biglietto, db1["id"], None, "x", "", corpo={})
    prova("pagata in sospeso: numero dato, sats ancora fermi",
          ("tenuta", 1, []),
          (v["stato"], (v["estrazione"].get("mio") or {}).get("numero"),
           nodo["saldate"]))
    banco.come(333)
    db2 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                       corpo={"annuncio": bici})["da_pagare"]
    nodo["stati"][hash_di(db2["id"])] = "ACCEPTED"
    v = banco.chiama(SRV.esito_biglietto, db2["id"], None, "x", "", corpo={})
    prova("al secondo biglietto il minimo c'e': tutte e due saldate",
          (True, 2, "pagata", "pagata"),
          (bool(riga(eb["id"])["minimo_raggiunto_il"]), len(nodo["saldate"]),
           stato_pag(db1["id"]), stato_pag(db2["id"])))
    # il sorteggio: i sats saldati vanno a chi regala, una riga sola
    altezza_b = int(time.time()) // 60 - 1
    con = _db()
    con.execute("UPDATE estrazioni SET stato='attesa_blocco', "
                "n_partecipanti=2, blocco_altezza=? WHERE id=?",
                (altezza_b, eb["id"]))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    con = _db()
    inc = con.execute("SELECT tg_id, importo_sats, motivo FROM rimborsi_asta "
                      "WHERE motivo='estrazione_incasso' AND annuncio_id=?",
                      (bici,)).fetchall()
    con.close()
    prova("estratta: 600 sats a chi regala, in una riga, e partiti",
          ("estratta", [(222, 600)], 1),
          (riga(eb["id"])["stato"],
           [(r["tg_id"], r["importo_sats"]) for r in inc],
           len(nodo["pagati"])))
    asyncio.run(SRV.giro_estrazioni())
    con = _db()
    n_inc = con.execute("SELECT COUNT(*) FROM rimborsi_asta WHERE "
                        "motivo='estrazione_incasso' AND annuncio_id=?",
                        (bici,)).fetchone()[0]
    con.close()
    prova("un giro dopo non si paga una seconda volta", 1, n_inc)
    # il minimo mancato: le 48 ore passano con un biglietto solo
    sedia = annuncio("Sedia")
    banco.come(222)
    es = apri(sedia, {"modo": "link", "giorni": 5, "prezzo_sats": 300,
                      "minimo": 3})["estrazione"]
    banco.come(111)
    ds = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": sedia})["da_pagare"]
    nodo["stati"][hash_di(ds["id"])] = "ACCEPTED"
    banco.chiama(SRV.esito_biglietto, ds["id"], None, "x", "", corpo={})
    con = _db()
    con.execute("UPDATE estrazioni SET minimo_entro=? WHERE id=?",
                (int(time.time()) - 5, es["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("48 ore sotto il minimo: non si fa, la hold torna, l'annuncio "
          "resta in vendita",
          ("sotto_minimo", "annullata", "attivo", True),
          (riga(es["id"])["stato"], stato_pag(ds["id"]),
           stato_annuncio(sedia), hash_di(ds["id"]) in nodo["annullate"]))
    prova("...e chi aveva pagato lo sa", True,
          any("minimo" in t for t in detti_a(111)))
    banco.come(333)
    prova("a minimo mancato non si comprano biglietti", 400,
          (errore(SRV.partecipa_estrazione, None, "x", "",
                  corpo={"annuncio": sedia}) or [0])[0])
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = False

    # ---- 10) «In palio»: il filtro, il riquadro e le soglie ----------
    print("\n[«In palio»]")
    prova("le soglie: 3, poi 10 e il doppio (0 sotto le tre)",
          [0, 0, 3, 3, 10, 10, 20, 20, 40, 160],
          [SRV.estrazione_soglia(n) for n in
           (0, 2, 3, 9, 10, 19, 20, 39, 40, 170)])
    tazza = annuncio("Tazza in palio")
    gufo = annuncio("Gufo su invito")
    sparito = annuncio("Annuncio tolto")
    et = apri(tazza, {"modo": "link", "giorni": 3})["estrazione"]
    eg = apri(gufo, {"modo": "inviti", "giorni": 3})["estrazione"]
    es = apri(sparito, {"modo": "link", "giorni": 3})["estrazione"]
    con = _db()
    con.execute("UPDATE annunci SET stato='rimosso' WHERE id=?", (sparito,))
    con.commit()
    con.close()
    banco.come(111)
    partecipa(et["codice"] if et.get("codice") else riga(et["id"])["codice"],
              111)

    def palio(**kw):
        """La vetrina col filtro «In palio»: gli id e il flag della busta."""
        r = asyncio.run(SRV.lista_annunci(limit=200, solo_palio=1,
                                          x_tg_init_data="x",
                                          barattolo_sessione="", **kw))
        return {x["id"] for x in r["annunci"]}, r.get("occasioni", {}).get("palio")

    ids, flag = palio()
    prova("il filtro mostra l'oggetto col tocco, non quello su invito "
          "ne' quello sull'annuncio tolto, e la busta accende il riquadro",
          (True, False, False, 1),
          (tazza in ids, gufo in ids, sparito in ids, flag))
    prova("...e solo oggetti in palio (ogni riga ha il nastro)", True,
          all(x.get("in_palio") for x in asyncio.run(SRV.lista_annunci(
              limit=200, solo_palio=1, x_tg_init_data="x",
              barattolo_sessione=""))["annunci"]))
    tutti = asyncio.run(SRV.lista_annunci(limit=200, x_tg_init_data="x",
                                          barattolo_sessione=""))
    prova("senza filtro la vetrina resta quella di sempre (il gufo c'e')",
          True, gufo in {x["id"] for x in tutti["annunci"]})
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, et["id"]))
    con.commit()
    con.close()
    prova("scaduta (prima del giro): il filtro non la mostra piu'", False,
          tazza in palio()[0])
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) + 86400, et["id"]))
    con.commit()
    con.close()
    SRV.ESTRAZIONI_IN_HOME = False
    ids, flag = palio()
    prova("leva spenta: il filtro non filtra e il riquadro non si accende",
          (True, 0), (gufo in ids, flag))
    SRV.ESTRAZIONI_IN_HOME = True

    # le soglie a chi regala, col «🔕» sotto
    mandati = []

    async def finto_bot(metodo, dati):
        mandati.append((metodo, dati))
        return {"ok": True, "result": {"message_id": 1}}
    vero_bot = SRV.bot_api
    SRV.bot_api = finto_bot

    def entra(eid, *tgs):
        con = _db()
        for tg in tgs:
            SRV._iscrivi_estrazione(con, eid, tg)
        con.commit()
        con.close()

    def a_jj():
        return [d for m, d in mandati if m == "sendMessage"
                and d.get("chat_id") == 222]
    entra(et["id"], 901)
    asyncio.run(SRV._avvisa_soglie_estrazioni())
    prova("due partecipanti: nessun avviso", [], a_jj())
    entra(et["id"], 902)
    asyncio.run(SRV._avvisa_soglie_estrazioni())
    m = a_jj()
    prova("al terzo: l'avviso a chi regala, col tasto «🔕» della sua "
          "estrazione", (1, True, f"estr:muto:{et['id']}"),
          (len(m), bool(m) and "<b>3</b> partecipanti" in m[0]["text"],
           m[0]["reply_markup"]["inline_keyboard"][-1][0]["callback_data"]
           if m else None))
    asyncio.run(SRV._avvisa_soglie_estrazioni())
    prova("un giro dopo, senza ingressi nuovi: niente doppione", 1,
          len(a_jj()))
    entra(et["id"], *range(903, 913))
    asyncio.run(SRV._avvisa_soglie_estrazioni())
    prova("da 3 a 13 in un giro: un avviso solo, quello dei 10", (2, True),
          (len(a_jj()), "<b>10</b> partecipanti" in a_jj()[-1]["text"]))
    cb = {"from": {"id": 111}, "message": {"chat": {"id": 111},
          "message_id": 7, "reply_markup": m[0]["reply_markup"]}}
    asyncio.run(SRV.callback_estrazione(cb, f"muto:{et['id']}"))
    prova("il «🔕» di un altro non spegne niente", 0,
          riga(et["id"])["avvisi_muti"])
    cb["from"]["id"] = 222
    cb["message"]["chat"]["id"] = 222
    mandati.clear()
    asyncio.run(SRV.gestisci_callback(dict(cb, id="q1",
                                           data=f"estr:muto:{et['id']}")))
    tolti = [d for mt, d in mandati if mt == "editMessageReplyMarkup"]
    prova("il «🔕» di chi regala: spento, e il tasto se ne va (resta "
          "«Apri l'annuncio»)", (1, 1, True),
          (riga(et["id"])["avvisi_muti"], len(tolti),
           bool(tolti) and all("callback_data" not in str(r) for r in
                               tolti[0]["reply_markup"]["inline_keyboard"])))
    mandati.clear()
    entra(et["id"], *range(913, 925))
    asyncio.run(SRV._avvisa_soglie_estrazioni())
    prova("spento: a 24 partecipanti nessun avviso", [], a_jj())
    SRV.bot_api = vero_bot

    # ---- CHI PARTECIPA: SOLO TELEGRAM O TUTTI (30 nov 2026) ----------
    # Andrea: «durante la creazione del premio si può scegliere se solo
    # utenti telegram o tutti». Di serie Telegram, com'era.
    print("\n[chi partecipa: solo Telegram o tutti]")
    banco.come(222)
    prova("una scelta storta non apre niente", 400,
          (errore(SRV.apri_estrazione, annuncio("Storta"), None, "x", "",
                  corpo={"modo": "link", "giorni": 2, "chi": "nostr"})
           or [0])[0])
    banco.come(222)
    pz = annuncio("Pezzo per tutti")
    et2 = apri(pz, {"modo": "link", "giorni": 2, "chi": "tutti"})["estrazione"]
    prova("aperta per tutti: scritto, e la scheda lo dice", ("tutti", False),
          (riga(et2["id"])["chi"], et2["solo_telegram"]))
    prova("di serie resta solo Telegram", ("telegram", True),
          (_db().execute("SELECT chi FROM estrazioni WHERE annuncio_id=? "
                         "ORDER BY id LIMIT 1", (ps4,)).fetchone()[0],
           vista(ps4, 111)["solo_telegram"]))
    v = partecipa(riga(et2["id"])["codice"], -5)["estrazione"]
    prova("...e un account Nostr entra, col suo numero", 1, v["mio"]["numero"])
    banco.come(2 ** 52 + 7)
    prova("un account cancellato non entra nemmeno lì", 400,
          (errore(SRV.partecipa_estrazione, None, "x", "",
                  corpo={"codice": riga(et2["id"])["codice"]}) or [0])[0])
    bi2 = annuncio("Bici per tutti")
    banco.come(222)
    ei2 = apri(bi2, {"modo": "inviti", "giorni": 2, "chi": "tutti"})["estrazione"]
    con = _db()
    adesso = int(time.time())
    persona(-19, "NostrInvitato")
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(-19, 222, ?, 'nostr')", (adesso + 1,))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("a inviti «tutti»: entra anche l'invitato Nostr", True,
          bool(_db().execute("SELECT 1 FROM estrazioni_partecipanti WHERE "
                             "estrazione_id=? AND tg_id=-19",
                             (ei2["id"],)).fetchone()))
    con = _db()
    con.execute("UPDATE utenti SET npub=? WHERE tg_id=-5", ("npub1" + "q" * 58,))
    con.commit()
    c = SRV._contatto_telegram(con, -5)
    con.close()
    prova("il contatto di chi vince da Nostr e' la sua npub",
          (True, True), (c.get("npub", "").startswith("npub1"),
                         "su Nostr" in SRV._chi_contattare(c)))

    print("\n[le mie estrazioni in «Ordini»]")
    banco.come(-5)
    mie = SRV.estrazioni_mie("x", "")["estrazioni"]
    m = next((x for x in mie if x["id"] == et2["id"]), None)
    prova("chi ha il biglietto ritrova l'estrazione col suo numero e codice",
          (True, 1, True, "Pezzo per tutti", "aperta", 1),
          (m is not None, m and m["numero"], bool(m and m["biglietto"]),
           m and m["titolo"], m and m["stato"], m and m["partecipanti"]))
    prova("...e non porta mai chi sono gli altri", set(),
          set(m or {}) & {"biglietti", "contatto", "vincitore_id", "tg_id"})
    banco.come(222)
    prova("chi regala non la vede fra le sue (non ha il biglietto)", False,
          any(x["id"] == et2["id"] for x in SRV.estrazioni_mie("x", "")["estrazioni"]))
    banco.come(4444)
    prova("chi non partecipa a niente ha la lista vuota", [],
          SRV.estrazioni_mie("x", "")["estrazioni"])
    banco.come(222)
    pz3 = annuncio("Secondo pezzo per tutti")
    et3 = apri(pz3, {"modo": "link", "giorni": 3, "chi": "tutti"})["estrazione"]
    partecipa(riga(et3["id"])["codice"], -5)
    con = _db()
    con.execute("UPDATE estrazioni SET stato='estratta', vincitore_id=-5, "
                "n_partecipanti=1 WHERE id=?", (et2["id"],))
    con.commit()
    con.close()
    banco.come(-5)
    mie = SRV.estrazioni_mie("x", "")["estrazioni"]
    prova("prima le vive, poi le chiuse", [et3["id"], et2["id"]],
          [x["id"] for x in mie if x["id"] in (et2["id"], et3["id"])])
    prova("a estrazione fatta dice se hai vinto", (True, False),
          tuple(x["ho_vinto"] for x in mie if x["id"] in (et2["id"], et3["id"]))[::-1])
    con = _db()
    con.execute("UPDATE estrazioni SET vincitore_id=111 WHERE id=?", (et2["id"],))
    con.commit()
    con.close()
    prova("...e non lo dice a chi non ha vinto", False,
          next(x for x in SRV.estrazioni_mie("x", "")["estrazioni"]
               if x["id"] == et2["id"])["ho_vinto"])

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
