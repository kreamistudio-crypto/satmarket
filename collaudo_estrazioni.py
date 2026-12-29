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
  7. il modo 'inviti': entra OGNI invitato di chi regala, anche di prima
     dell'apertura (3 dic 2026, Jj: «nel passato, presente o futuro»),
     e solo se e' Telegram; l'avviso «Sei dentro» parte una volta; il
     mese dopo un'estrazione nuova riprende gli stessi invitati;
  8. la lista vuota e l'annuncio sparito.

USO:  python collaudo_estrazioni.py
"""

import asyncio
import base64
import hashlib
import json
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
    # il premio in sats (4 dic 2026) guarda anche la strada VERA della
    # riscossione, che la sezione del minimo poi sostituisce
    global PAGA_RIMBORSO_VERO
    PAGA_RIMBORSO_VERO = SRV._paga_rimborso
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
    # un collegamento di PRIMA dell'apertura: conta anche lui (3 dic 2026)
    persona(440, "Vecchio")
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(440, 222, ?, 'link')", (int(time.time()) - 3600,))
    con.commit()
    con.close()
    ei = apri(bici, {"modo": "inviti", "giorni": 2})["estrazione"]
    # UN LINK SOLO (3 dic 2026): l'annuncio, col codice d'invito sopra
    prova("al modo inviti il link e' l'annuncio col codice d'invito", True,
          ei["link"].startswith(f"{SRV.URL_PUBBLICO}/annuncio/{bici}?invito="))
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
    prova("entra chi si e' collegato prima e chi dopo l'apertura, solo "
          "Telegram", {440: 1, 444: 2}, {
              x["tg_id"]: x["numero"] for x in _db().execute(
                  "SELECT tg_id, numero FROM estrazioni_partecipanti WHERE "
                  "estrazione_id=?", (ei["id"],))})
    prova("...e sente che e' dentro, col suo numero", True,
          any("Sei dentro" in t and "<b>2</b>" in t for t in detti_a(444)))
    prova("...anche l'invitato di prima, col suo", True,
          any("Sei dentro" in t and "<b>1</b>" in t for t in detti_a(440)))
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("l'avviso parte una volta sola", [], detti_a(444) + detti_a(440))
    # il mese dopo (Jj la fa ogni mese): un'estrazione NUOVA su un altro
    # annuncio, che chiude piu' tardi, riprende gli stessi invitati; chi
    # si iscrive DOPO la chiusura della vecchia entra solo nella nuova
    bici2 = annuncio("Bici del mese dopo")
    ei2m = apri(bici2, {"modo": "inviti", "giorni": 3})["estrazione"]
    persona(445, "Tardi")
    con = _db()
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(445, 222, ?, 'link')", (riga(ei["id"])["chiude_il"] + 5,))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("il mese dopo: la nuova riprende tutti gli invitati", {440, 444, 445},
          {x[0] for x in _db().execute(
              "SELECT tg_id FROM estrazioni_partecipanti WHERE "
              "estrazione_id=?", (ei2m["id"],))})
    prova("chi si iscrive dopo la chiusura non entra nella vecchia", {440, 444},
          {x[0] for x in _db().execute(
              "SELECT tg_id FROM estrazioni_partecipanti WHERE "
              "estrazione_id=?", (ei["id"],))})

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
        if percorso.startswith("/v1/invoice/"):
            # (29 dic 2026, #142) la lettura cruda: un saldo partito e non
            # confermato (LND 0.22) qui si distingue da uno incassato
            s = nodo["stati"].get(percorso.rsplit("/", 1)[1], "")
            return ({"state": "ACCEPTED", "preimage_released": True}
                    if nodo.get("saldando") else {"state": s}), ""
        return None, "strada non prevista"

    async def finto_stato(h):
        return nodo["stati"].get(h, "")

    async def finto_annulla(h):
        if nodo.get("muto"):
            return False         # LND che non risponde al cancel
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
    # LA REVISIONE DELLA PROMOZIONE (3 dic 2026), primo dei due: le 48
    # ore passano mentre LND non risponde al cancel. La hold non resta
    # ferma fino al CLTV: la scioglie il giro dopo, a estrazione chiusa
    lampada = annuncio("Lampada")
    banco.come(222)
    el_ = apri(lampada, {"modo": "link", "giorni": 5, "prezzo_sats": 300,
                         "minimo": 3})["estrazione"]
    banco.come(111)
    dl = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": lampada})["da_pagare"]
    nodo["stati"][hash_di(dl["id"])] = "ACCEPTED"
    banco.chiama(SRV.esito_biglietto, dl["id"], None, "x", "", corpo={})
    con = _db()
    con.execute("UPDATE estrazioni SET minimo_entro=? WHERE id=?",
                (int(time.time()) - 5, el_["id"]))
    con.commit()
    con.close()
    nodo["muto"] = True
    asyncio.run(SRV.giro_estrazioni())
    prova("sotto il minimo con LND muto: chiusa, la hold ancora tenuta",
          ("sotto_minimo", "tenuta"),
          (riga(el_["id"])["stato"], stato_pag(dl["id"])))
    nodo["muto"] = False
    asyncio.run(SRV.giro_estrazioni())
    prova("...LND risponde: il giro dopo la scioglie", ("annullata", True),
          (stato_pag(dl["id"]), hash_di(dl["id"]) in nodo["annullate"]))
    # (29 dic 2026, #142) la hold di una estrazione chiusa non si scrive
    # «annullata» se LND non l'ha annullata: resta da guardare
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET stato='chiesta' WHERE id=?",
                (dl["id"],))
    con.commit()
    con.close()
    nodo["stati"][hash_di(dl["id"])] = "ACCEPTED"
    nodo["muto"] = True
    prova("pagata a estrazione chiusa, il cancel non passa: resta da guardare",
          "chiesta", asyncio.run(SRV._guarda_hold(dl["id"])))
    nodo["stati"][hash_di(dl["id"])] = "OPEN"
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET scade=? WHERE id=?",
                (int(time.time()) - 600, dl["id"]))
    con.commit()
    con.close()
    prova("...e cosi' una scaduta mai pagata", "chiesta",
          asyncio.run(SRV._guarda_hold(dl["id"])))
    nodo["muto"] = False
    prova("...LND risponde: annullata", "annullata",
          asyncio.run(SRV._guarda_hold(dl["id"])))
    # col minimo raggiunto e l'estrazione annullata, idem
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET stato='tenuta' WHERE id=?",
                (dl["id"],))
    con.execute("UPDATE estrazioni SET stato='annullata', "
                "minimo_raggiunto_il=1 WHERE id=?", (el_["id"],))
    con.commit()
    con.close()
    nodo["stati"][hash_di(dl["id"])] = "ACCEPTED"
    nodo["muto"] = True
    prova("minimo raggiunto, estrazione annullata, il cancel non passa: resta "
          "tenuta", "tenuta", asyncio.run(SRV._guarda_hold(dl["id"])))
    nodo["muto"] = False
    prova("...LND risponde: annullata", "annullata",
          asyncio.run(SRV._guarda_hold(dl["id"])))
    # il secondo: il minimo e' raggiunto (biglietti SALDATI) e l'annuncio
    # esce da «attivo» prima della chiusura. I sats tornano a chi ha
    # pagato, una riga per biglietto, e una volta sola
    divano = annuncio("Divano")
    banco.come(222)
    ed = apri(divano, {"modo": "link", "giorni": 5, "prezzo_sats": 300,
                       "minimo": 2})["estrazione"]
    pag_d = []
    for chi in (111, 333):
        banco.come(chi)
        d = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                         corpo={"annuncio": divano})["da_pagare"]
        nodo["stati"][hash_di(d["id"])] = "ACCEPTED"
        banco.chiama(SRV.esito_biglietto, d["id"], None, "x", "", corpo={})
        pag_d.append(d["id"])
    prova("divano: minimo raggiunto, tutte e due saldate",
          ["pagata", "pagata"], [stato_pag(x) for x in pag_d])
    con = _db()
    con.execute("UPDATE annunci SET stato='revisione' WHERE id=?", (divano,))
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, ed["id"]))
    con.commit()
    con.close()
    pagati_prima = len(nodo["pagati"])
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    asyncio.run(SRV.giro_estrazioni())
    con = _db()
    rim = con.execute("SELECT tg_id, importo_sats FROM rimborsi_asta WHERE "
                      "motivo='estrazione_rimborso' AND annuncio_id=? "
                      "ORDER BY tg_id", (divano,)).fetchall()
    n_inc_d = con.execute("SELECT COUNT(*) FROM rimborsi_asta WHERE "
                          "motivo='estrazione_incasso' AND annuncio_id=?",
                          (divano,)).fetchone()[0]
    con.close()
    prova("annuncio uscito a biglietti saldati: 300 sats a testa tornano, "
          "partiti, niente a chi regala, una volta sola",
          ("annullata", [(111, 300), (333, 300)], 2, 0),
          (riga(ed["id"])["stato"],
           [(r["tg_id"], r["importo_sats"]) for r in rim],
           len(nodo["pagati"]) - pagati_prima, n_inc_d))
    prova("...e chi aveva pagato sa che i sats tornano", True,
          any("ti tornano" in t for t in detti_a(111)))
    # IL BIGLIETTO PAGATO A ESTRAZIONE FINITA (29 dic 2026, #142): la
    # risposta del settle si e' persa, l'estrazione finisce, e solo dopo si
    # scopre che i sats sono sul nodo. Il conto della chiusura e' passato:
    # la riga la fa chi lo scopre, una volta sola
    def finita(titolo, stato):
        """Due biglietti a minimo raggiunto: uno saldato, uno «tenuta» che
        LND ha saldato senza riuscire a dirlo. L'estrazione finisce."""
        aid = annuncio(titolo)
        banco.come(222)
        e = apri(aid, {"modo": "link", "giorni": 5, "prezzo_sats": 300,
                       "minimo": 2})["estrazione"]
        pid = []
        for chi in (111, 333):
            banco.come(chi)
            d = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                             corpo={"annuncio": aid})["da_pagare"]
            nodo["stati"][hash_di(d["id"])] = "ACCEPTED"
            banco.chiama(SRV.esito_biglietto, d["id"], None, "x", "", corpo={})
            pid.append(d["id"])
        con = _db()
        con.execute("UPDATE estrazioni_pagamenti SET stato='tenuta' WHERE "
                    "id=?", (pid[1],))
        con.execute("UPDATE annunci SET stato='revisione' WHERE id=?", (aid,))
        con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                    (int(time.time()) - 5, e["id"]))
        con.commit()
        con.close()
        # la chiusura vera, senza l'occhiata di prima (LND era muto)
        chiusa = SRV._congela_estrazione(e["id"], 1)
        con = _db()
        con.execute("UPDATE estrazioni SET stato=? WHERE id=?", (stato, e["id"]))
        con.commit()
        con.close()
        return aid, pid, chiusa

    def righe_di(aid):
        con = _db()
        r = con.execute("SELECT tg_id, importo_sats, motivo FROM rimborsi_asta "
                        "WHERE annuncio_id=? ORDER BY id", (aid,)).fetchall()
        con.close()
        return [tuple(x) for x in r]
    reso = SRV.MOTIVO_ESTRAZIONE_RIMBORSO
    tavolo, pt, chiusa = finita("Tavolo", "annullata")
    prova("annullata: la chiusura rende il biglietto che sapeva saldato, "
          "l'altro no", ([(111, 300, reso)], 1),
          (righe_di(tavolo), len(chiusa["rimborsi"])))
    nodo["saldando"] = True
    prova("il saldo e' partito ma non confermato: i sats non escono, si "
          "riguarda", ("tenuta", "tenuta", 1),
          (asyncio.run(SRV._guarda_hold(pt[1])), stato_pag(pt[1]),
           len(righe_di(tavolo))))
    nodo["saldando"] = False
    pagati_prima = len(nodo["pagati"])
    banco.AVVISI.clear()
    asyncio.run(SRV.giro_minimi_estrazioni())
    asyncio.run(SRV.giro_minimi_estrazioni())
    asyncio.run(SRV._guarda_hold(pt[1]))
    asyncio.run(SRV._biglietto_saldato(pt[1], True))
    prova("incassato davvero: 300 sats tornano a chi l'ha pagato, partiti, "
          "UNA volta sola, e i moderatori sanno di non mandarli a mano",
          ("pagata", [(111, 300, reso), (333, 300, reso)], 1, 1),
          (stato_pag(pt[1]), righe_di(tavolo),
           len(nodo["pagati"]) - pagati_prima,
           sum("NON mandateli a mano" in str(a) for a in banco.AVVISI)))

    async def cade(_rid):
        raise RuntimeError("uscita ferma")
    SRV._paga_rimborso = cade
    mensola, pm, _c = finita("Mensola", "annullata")
    asyncio.run(SRV.giro_minimi_estrazioni())
    SRV._paga_rimborso = finto_rimborso
    prova("...e se il pagamento non parte la riga resta «da riscuotere»",
          ("pagata", (333, 300, reso)), (stato_pag(pm[1]), righe_di(mensola)[-1]))
    specchio, ps, _c = finita("Specchio", "estratta")
    asyncio.run(SRV.giro_minimi_estrazioni())
    asyncio.run(SRV.giro_minimi_estrazioni())
    prova("a sorteggio fatto invece il numero era in gioco: vanno a chi "
          "regala, una volta sola", [(222, 300, SRV.MOTIVO_ESTRAZIONE_INCASSO)],
          righe_di(specchio)[1:])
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
    prova("il filtro mostra l'oggetto col tocco e, dal 3 dic 2026, anche "
          "quello su invito (riservato), non quello sull'annuncio tolto; la "
          "busta accende il riquadro", (True, True, False, 1),
          (tazza in ids, gufo in ids, sparito in ids, flag))
    righe = {x["id"]: x for x in asyncio.run(SRV.lista_annunci(
        limit=200, solo_palio=1, x_tg_init_data="x",
        barattolo_sessione=""))["annunci"]}
    prova("...la card su invito porta il segno «riservata», quella col "
          "tocco no", (1, None),
          (righe[gufo].get("palio_riservata"),
           righe[tazza].get("palio_riservata")))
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

    a_n_partecipanti(SRV)
    premio_da_vendi(SRV)
    primo_dei_due_a_pagamento(SRV)
    escludi_vincitore(SRV)
    entra_dalla_scheda(SRV)
    premio_in_sats(SRV)

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


def a_n_partecipanti(SRV):
    """A N PARTECIPANTI (3 dic 2026, Jj via Andrea: «arrivati a 100 parte
    l'estrazione»): la lista si ferma al posto N, e il notaio e' lo stesso
    blocco; «solo a N» senza data, col tetto di un anno che se arriva
    vuole dire niente sorteggio; «il primo dei due»."""
    print("\n[a N partecipanti: le scelte e i loro no]")
    banco.come(222)
    for corpo, frase in (
            ({"modo": "link", "quando": "domani"}, "Scegli quando"),
            ({"modo": "link", "quando": "numero", "partecipanti": 1},
             "I partecipanti vanno da 2"),
            ({"modo": "link", "quando": "numero", "partecipanti": 10_001},
             "I partecipanti vanno da 2"),
            ({"modo": "link", "quando": "primo", "partecipanti": 5,
              "giorni": 0}, "La durata va da 1"),
            ({"modo": "link", "quando": "numero", "partecipanti": 5,
              "prezzo_sats": 100}, "solo col biglietto gratis")):
        e = errore(SRV.apri_estrazione, annuncio("No a N"), None, "x", "",
                   corpo=corpo)
        prova(f"no: {frase}", (400, True),
              (e and e[0], bool(e and frase in e[1])))
    prova("«solo a N» non chiede i giorni: il tetto e' un anno",
          (365, 7, True), (lambda o: (o["giorni"], o["chiude_a"],
                                      o["senza_data"]))(
              SRV.opzioni_estrazione({"modo": "inviti", "quando": "numero",
                                      "partecipanti": 7, "giorni": "x"})))
    prova("di serie resta la data, com'era", ("data", 0, False),
          (lambda o: (o["quando"], o["chiude_a"], o["senza_data"]))(
              SRV.opzioni_estrazione({"modo": "link", "giorni": 3})))

    print("\n[a N partecipanti: «solo a 3», col link]")
    a3 = annuncio("Cento euro in sats")
    banco.come(222)
    v = apri(a3, {"modo": "link", "quando": "numero", "partecipanti": 3})[
        "estrazione"]
    r = riga(v["id"])
    prova("scritta col suo tetto, senza data in scheda, chiusura a un anno",
          (3, 1, True, True),
          (r["chiude_a"], r["senza_data"], v["senza_data"],
           364 * 86400 < r["chiude_il"] - r["aperta_il"] <= 365 * 86400))
    for chi in (111, 333):
        persona(chi, f"P{chi}") if chi == 333 else None
        partecipa(r["codice"], chi)
    prova("a due su tre resta aperta", "aperta", riga(v["id"])["stato"])
    persona(4001, "Terzo", "terzo_tg")
    persona(4002, "Quarto", "quarto_tg")
    banco.DETTO.clear()

    async def ultimo_posto():
        # il terzo posto e la chiusura subito dopo (il task della rotta)
        banco.come(4001)
        rr = await SRV.partecipa_estrazione(None, "x", "")
        await asyncio.sleep(0.2)
        return rr
    banco.SRV.leggi_json = (lambda c: (lambda _r: _as_coro(lambda: c)))(
        {"codice": r["codice"]})
    rr = asyncio.run(ultimo_posto())
    prova("il terzo entra col numero 3", 3, rr["estrazione"]["mio"]["numero"])
    rr3 = riga(v["id"])
    prova("...e la lista si ferma SUBITO, col blocco dopo la cima",
          ("attesa_blocco", 3, True),
          (rr3["stato"], rr3["n_partecipanti"],
           rr3["blocco_altezza"] == int(time.time()) // 60 + 1))
    prova("l'impronta arriva in chat ai tre", 3,
          sum(1 for chi, t in banco.DETTO if "impronta" in t
              and chi in (111, 333, 4001)))
    e4 = errore(SRV.partecipa_estrazione, None, "x", "",
                corpo={"codice": r["codice"]}) if banco.come(4002) is None \
        else None
    prova("il quarto non entra: e' chiusa", (400, "Questa estrazione è chiusa"),
          e4)
    con = _db()
    con.execute("UPDATE estrazioni SET blocco_altezza=? WHERE id=?",
                (int(time.time()) // 60 - 1, v["id"]))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("il blocco estrae fra i tre", ("estratta", True),
          (riga(v["id"])["stato"], 1 <= riga(v["id"])["vincitore_numero"] <= 3))

    print("\n[a N partecipanti: il posto N e' l'ultimo anche se la "
          "chiusura tarda]")
    a2 = annuncio("Due posti")
    banco.come(222)
    v2 = apri(a2, {"modo": "link", "quando": "numero", "partecipanti": 2})[
        "estrazione"]
    c2 = riga(v2["id"])["codice"]
    # il mempool tace: la rotta non chiude, la lista resta aperta ma piena
    vero_mempool = SRV._estrazione_mempool

    async def muto(_p):
        return None
    SRV._estrazione_mempool = muto
    partecipa(c2, 111)

    async def secondo():
        banco.come(333)
        rr = await SRV.partecipa_estrazione(None, "x", "")
        await asyncio.sleep(0.1)
        return rr
    banco.SRV.leggi_json = (lambda c: (lambda _r: _as_coro(lambda: c)))(
        {"codice": c2})
    asyncio.run(secondo())
    prova("mempool muto: la lista piena resta aperta", "aperta",
          riga(v2["id"])["stato"])
    banco.come(4002)
    e = errore(SRV.partecipa_estrazione, None, "x", "", corpo={"codice": c2})
    prova("...ma il terzo non entra: «al completo»", (400, True),
          (e and e[0], bool(e and "al completo" in e[1])))
    prova("...e chi c'e' gia' non viene respinto", 1,
          partecipa(c2, 111)["estrazione"]["mio"]["numero"])
    SRV._estrazione_mempool = vero_mempool
    asyncio.run(SRV.giro_estrazioni())
    prova("il giro dei dieci minuti la chiude lui", "attesa_blocco",
          riga(v2["id"])["stato"])

    print("\n[a N partecipanti: gli invitati, i primi N]")
    # chi regala qui e' uno nuovo: gli invitati di 222 dei giri di sopra
    # non devono mischiarsi
    persona(6000, "Jj bis", "jj_bis")
    ai = annuncio("Premio ai miei iscritti", venditore=6000)
    vi = apri(ai, {"modo": "inviti", "quando": "numero", "partecipanti": 2},
              chi=6000)["estrazione"]
    con = _db()
    adesso = int(time.time())
    for i, chi in enumerate((5101, 5102, 5103)):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, negozio, "
                    "registrato) VALUES(?,?,?,?)",
                    (chi, f"I{chi}", f"ni{chi}", adesso))
        con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                    "VALUES(?, 6000, ?, 'link')", (chi, adesso + 1 + i))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    dentro = [x[0] for x in _db().execute(
        "SELECT tg_id FROM estrazioni_partecipanti WHERE estrazione_id=? "
        "ORDER BY numero", (vi["id"],))]
    prova("entrano i primi due collegati, il terzo resta fuori",
          [5101, 5102], dentro)
    prova("...e la lista si chiude nello stesso giro", "attesa_blocco",
          riga(vi["id"])["stato"])

    print("\n[«solo a N»: un anno senza arrivarci, niente sorteggio]")
    an = annuncio("Mai abbastanza")
    banco.come(222)
    vn = apri(an, {"modo": "link", "quando": "numero", "partecipanti": 50})[
        "estrazione"]
    partecipa(riga(vn["id"])["codice"], 111)
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, vn["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("si chiude 'incompleta', col conto, e l'annuncio resta com'era",
          ("incompleta", 1, "attivo"),
          (riga(vn["id"])["stato"], riga(vn["id"])["n_partecipanti"],
           stato_annuncio(an)))
    prova("lo sanno chi regala e chi partecipava", (1, 1),
          (sum(1 for t in detti_a(222) if "senza sorteggio" in t),
           sum(1 for t in detti_a(111) if "senza sorteggio" in t)))

    print("\n[«solo a N»: l'annuncio tolto chiude subito]")
    at = annuncio("Tolto a metà")
    banco.come(222)
    vt = apri(at, {"modo": "link", "quando": "numero", "partecipanti": 9})[
        "estrazione"]
    con = _db()
    con.execute("UPDATE annunci SET stato='rimosso' WHERE id=?", (at,))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("annullata al primo giro, non fra un anno", "annullata",
          riga(vt["id"])["stato"])

    print("\n[«il primo dei due»: alla data si estrae fra chi c'e']")
    ap = annuncio("Il primo dei due")
    banco.come(222)
    vp = apri(ap, {"modo": "link", "quando": "primo", "partecipanti": 10,
                   "giorni": 5})["estrazione"]
    r = riga(vp["id"])
    prova("scritta con tetto E data", (10, 0, 5 * 86400),
          (r["chiude_a"], r["senza_data"], r["chiude_il"] - r["aperta_il"]))
    partecipa(r["codice"], 111)
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, vp["id"]))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("...si chiude con uno solo, e va al blocco", ("attesa_blocco", 1),
          (riga(vp["id"])["stato"], riga(vp["id"])["n_partecipanti"]))

    print("\n[le frasi del bot e le mie estrazioni]")
    prova("la frase dei tre modi",
          ["Si chiude quando arriva a 100 partecipanti",
           "Si chiude a 100 partecipanti, o al più tardi il",
           "Si chiude il"],
          [SRV.estrazione_quando_testo({"chiude_a": 100, "senza_data": 1,
                                        "chiude_il": 0}),
           SRV.estrazione_quando_testo({"chiude_a": 100, "senza_data": 0,
                                        "chiude_il": 0})[:47],
           SRV.estrazione_quando_testo({"chiude_a": 0, "senza_data": 0,
                                        "chiude_il": 0})[:12]])
    banco.come(111)
    m = next(x for x in SRV.estrazioni_mie("x", "")["estrazioni"]
             if x["id"] == vn["id"])
    prova("in «Ordini» la riga sa il tetto", (50, True, "incompleta"),
          (m["chiude_a"], m["senza_data"], m["stato"]))


def premio_da_vendi(SRV):
    """IL PREMIO DA «VENDI» (3 dic 2026): l'annuncio nasce gia' in palio,
    in un viaggio solo; un no delle scelte non lascia un annuncio in
    vendita; in revisione le scelte aspettano il ✅ del moderatore."""
    import io
    import tempfile
    from PIL import Image
    print("\n[il premio da «Vendi»]")
    SRV.FOTO_DIR = tempfile.mkdtemp(prefix="barattolo-palio-foto-")

    async def zitto(*a, **k):
        return None
    for nome in ("annuncio_su_nostr", "avvisa_contatto_mancante",
                 "premia_distintivi"):
        setattr(SRV, nome, zitto)
    SRV.accoda_promo = SRV.accoda_match = lambda *a, **k: None

    def foto(seme):
        img = Image.new("RGB", (200, 150))
        px = img.load()
        for y in range(150):
            for x in range(200):
                px[x, y] = ((x * 7 + seme) % 256, (y * 5) % 256,
                            (x + y + seme) % 256)
        out = io.BytesIO()
        img.save(out, "JPEG", quality=90)
        return ("data:image/jpeg;base64,"
                + base64.b64encode(out.getvalue()).decode())

    base = {"titolo": "100 euro in sats", "prezzo_sats": 100_000,
            "categoria": "Bitcoin", "descrizione": "Regalo ai miei iscritti",
            "consegna": "spedizione", "spedizione_sats": 0,
            "condizione": "nuovo", "zona": ""}
    palio = {"modo": "inviti", "chi": "telegram", "quando": "numero",
             "partecipanti": 100, "regolamento": "un solo vincitore",
             "escludi_vincitore": True}

    def pubblica(corpo, chi=222):
        SRV.verifica_utente = lambda *a, **k: {
            "id": chi, "first_name": "Jj", "username": "jj_regala"}

        async def leggi(_r):
            return corpo
        SRV.leggi_json = leggi

        async def giro():
            rr = await SRV.pubblica(None)
            await asyncio.sleep(0.05)
            return rr
        return asyncio.run(giro())

    def nato(chi=222):
        con = _db()
        n = con.execute("SELECT COUNT(*) FROM annunci WHERE venditore_id=?",
                        (chi,)).fetchone()[0]
        con.close()
        return n

    prima = nato()
    for extra, frase in (({"palio": {**palio, "quando": "mai"}},
                          "Scegli quando"),
                         ({"palio": palio, "quantita": 3}, "un pezzo solo")):
        try:
            pubblica({**base, "foto": [foto(1)], **extra})
            e = None
        except SRV.HTTPException as ex:
            e = (ex.status_code, ex.detail)
        prova(f"il no delle scelte arriva PRIMA dell'annuncio: {frase}",
              (400, True, prima), (e and e[0], bool(e and frase in e[1]),
                                   nato()))
    r = pubblica({**base, "foto": [foto(2)], "palio": palio})
    prova("un viaggio solo: annuncio nato e gia' in palio", ("aperta", True),
          (r.get("palio"), r.get("id", 0) > 0))
    e = _db().execute("SELECT * FROM estrazioni WHERE annuncio_id=?",
                      (r["id"],)).fetchone()
    prova("...con le scelte di chi regala (anche la spunta «escludi chi ha "
          "vinto»)", ("inviti", 100, 1, "un solo vincitore", "aperta", 1),
          (e["modo"], e["chiude_a"], e["senza_data"], e["regolamento"],
           e["stato"], e["escludi_vincitore"]))
    banco.come(111)
    prova("...e non si compra: si vince", True,
          r["id"] in SRV._annunci_in_palio([r["id"]]))
    r0 = pubblica({**base, "titolo": "Un annuncio normale",
                   "foto": [foto(3)]})
    prova("senza `palio` l'annuncio e' quello di sempre", (None, 0),
          (r0.get("palio"), _db().execute(
              "SELECT COUNT(*) FROM estrazioni WHERE annuncio_id=?",
              (r0["id"],)).fetchone()[0]))

    print("\n[il premio da «Vendi» in revisione: aspetta il ✅]")
    vero_verdetto = SRV.modera_annuncio if hasattr(SRV, "modera_annuncio") \
        else None
    con = _db()
    adesso = int(time.time())
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(222,'In revisione','x',5000,'Altro','','revisione',?,"
        "'spedizione',1,'sats','nuovo')", (adesso,))
    rid = cur.lastrowid
    con.execute("INSERT INTO estrazioni_attese(annuncio_id, venditore_id, "
                "opzioni, creato) VALUES(?,?,?,?)",
                (rid, 222, json.dumps({**palio, "partecipanti": 30}),
                 adesso))
    con.commit()
    con.close()
    del vero_verdetto
    banco.DETTO.clear()
    ok, _t = asyncio.run(SRV.decidi_revisione(rid, "pubblica", 999))
    e = _db().execute("SELECT * FROM estrazioni WHERE annuncio_id=?",
                      (rid,)).fetchone()
    prova("approvato: l'estrazione si apre con le scelte di allora",
          (True, "aperta", 30, 1), (ok, e and e["stato"], e and e["chiude_a"],
                                    e and e["escludi_vincitore"]))
    prova("...la riga in attesa se ne va, e chi regala lo sa", (0, True),
          (_db().execute("SELECT COUNT(*) FROM estrazioni_attese WHERE "
                         "annuncio_id=?", (rid,)).fetchone()[0],
           any("estrazione è aperta" in t for t in detti_a(222))))
    con = _db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(222,'Rifiutato','x',5000,'Altro','','revisione',?,"
        "'spedizione',1,'sats','nuovo')", (adesso,))
    rid2 = cur.lastrowid
    con.execute("INSERT INTO estrazioni_attese(annuncio_id, venditore_id, "
                "opzioni, creato) VALUES(?,?,?,?)",
                (rid2, 222, json.dumps(palio), adesso))
    con.commit()
    con.close()
    asyncio.run(SRV.decidi_revisione(rid2, "rifiuta", 999))
    prova("rifiutato: niente estrazione, e le scelte cadono", (0, 0),
          (_db().execute("SELECT COUNT(*) FROM estrazioni WHERE "
                         "annuncio_id=?", (rid2,)).fetchone()[0],
           _db().execute("SELECT COUNT(*) FROM estrazioni_attese WHERE "
                         "annuncio_id=?", (rid2,)).fetchone()[0]))

    print("\n[il premio da «Vendi» a pagamento]")
    # (3 dic 2026, Andrea: «la domanda sul biglietto a pagamento va anche
    # nel percorso da Vendi») stessi no di «Apri un'estrazione», PRIMA
    # che nasca l'annuncio, e il biglietto che arriva fino alla riga
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = True
    SRV._p2p_onchain_cauzione_macaroon = lambda: True
    wallet = {"lud21": True, "chieste": 0}

    async def fattura(ln, sats, extra=None):
        wallet["chieste"] += 1
        if extra is not None and wallet["lud21"]:
            extra["verify"] = "https://wallet.example/verify/palio"
        return f"lnbcpalio{sats}"
    SRV.invoice_da_ln_address = fattura
    a_data = {"modo": "link", "chi": "telegram", "quando": "data",
              "giorni": 5, "regolamento": ""}

    def no_da_vendi(palio_x, frase, titolo):
        prima_x = nato()
        try:
            pubblica({**base, "titolo": titolo, "foto": [foto(7)],
                      "palio": palio_x})
            e_x = None
        except SRV.HTTPException as ex:
            e_x = (ex.status_code, ex.detail)
        prova(f"da «Vendi» il no del biglietto arriva PRIMA dell'annuncio: "
              f"{frase}", (400, True, prima_x),
              (e_x and e_x[0], bool(e_x and frase in e_x[1]), nato()))
    no_da_vendi({**palio, "prezzo_sats": 500}, "solo col biglietto gratis",
                "A N col prezzo")
    no_da_vendi({**a_data, "modo": "inviti", "prezzo_sats": 500},
                "solo col link nuovo", "Inviti col prezzo")
    wallet["lud21"] = False
    no_da_vendi({**a_data, "prezzo_sats": 500}, "LUD-21", "Senza LUD-21")
    wallet["lud21"] = True
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = False
    no_da_vendi({**a_data, "prezzo_sats": 500}, "solo gratis", "Leva spenta")
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = True
    no_da_vendi({**a_data, "prezzo_sats": 500, "minimo": 1},
                "Il minimo va da 2", "Minimo storto")
    no_da_vendi({**a_data, "giorni": 2, "prezzo_sats": 500, "minimo": 5},
                "almeno 3 giorni", "Minimo corto")
    banco.come(222)
    r = pubblica({**base, "titolo": "Premio col biglietto", "foto": [foto(8)],
                  "palio": {**a_data, "prezzo_sats": 500}})
    e = _db().execute("SELECT * FROM estrazioni WHERE annuncio_id=?",
                      (r["id"],)).fetchone()
    prova("col biglietto: nato in palio, 500 sats, senza minimo",
          ("aperta", 500, 0), (r.get("palio"), e and e["prezzo_sats"],
                               e and e["minimo_biglietti"]))
    wallet["lud21"], prima_chieste = False, wallet["chieste"]
    r = pubblica({**base, "titolo": "Premio col minimo", "foto": [foto(9)],
                  "palio": {**a_data, "prezzo_sats": 500, "minimo": 5}})
    e = _db().execute("SELECT * FROM estrazioni WHERE annuncio_id=?",
                      (r["id"],)).fetchone()
    prova("col minimo: la hold e' nostra, niente prova al wallet di chi "
          "regala, e la riga ha il minimo e le sue 48 ore",
          ("aperta", 500, 5, True, prima_chieste),
          (r.get("palio"), e and e["prezzo_sats"], e and e["minimo_biglietti"],
           bool(e and e["minimo_entro"] > e["aperta_il"]), wallet["chieste"]))
    wallet["lud21"] = True

    print("\n[il premio a pagamento in revisione, dalla rotta vera]")
    vero_ai = SRV.moderazione_ai

    async def dubbio(*a, **k):
        return ("dubbio", "da guardare")
    SRV.moderazione_ai = dubbio
    try:
        rv = pubblica({**base, "titolo": "Premio da guardare",
                       "foto": [foto(10)],
                       "palio": {**a_data, "prezzo_sats": 700}})
        rp = pubblica({**base, "titolo": "Premio al primo dei due",
                       "foto": [foto(12)],
                       "palio": {**a_data, "quando": "primo",
                                 "partecipanti": 40}})
        rn = pubblica({**base, "titolo": "Premio a N da guardare",
                       "foto": [foto(11)], "palio": palio})
    finally:
        SRV.moderazione_ai = vero_ai
    prova("in revisione il premio aspetta", ["in_attesa"] * 3,
          [x.get("palio") for x in (rv, rn, rp)])
    for x in (rv, rn, rp):
        asyncio.run(SRV.decidi_revisione(x["id"], "pubblica", 999))
    ev, en, ep = (_db().execute("SELECT * FROM estrazioni WHERE "
                                "annuncio_id=?", (x["id"],)).fetchone()
                  for x in (rv, rn, rp))
    prova("al ✅ si apre col biglietto scelto alla pubblicazione",
          ("aperta", 700), (ev and ev["stato"], ev and ev["prezzo_sats"]))
    prova("...e col numero di partecipanti scelto («solo a N» e «il primo "
          "dei due»)", ("aperta", 100, 1, "aperta", 40, 0),
          (en and en["stato"], en and en["chiude_a"], en and en["senza_data"],
           ep and ep["stato"], ep and ep["chiude_a"], ep and ep["senza_data"]))


def primo_dei_due_a_pagamento(SRV):
    """«IL PRIMO DEI DUE» COL BIGLIETTO A PAGAMENTO (3 dic 2026, Andrea:
    «sì, fallo»). I sats vanno dritti a chi regala e non tornano: a una
    lista a N non si danno piu' fatture che posti (il posto tenuto per i
    minuti della fattura), e chi paga a lista piena e' «fuori tempo»."""
    print("\n[«il primo dei due» col biglietto a pagamento]")
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = True
    pagate = set()
    n = {"f": 0}

    async def fattura(ln, sats, extra=None):
        n["f"] += 1
        if extra is not None:
            extra["verify"] = "https://wallet.example/verify/primo"
        return f"lnbcprimo{n['f']}x{sats}"

    async def lud21(verify, ph):
        return ph in pagate
    SRV.invoice_da_ln_address = fattura
    SRV.mancia_verifica_lud21 = lud21
    SRV.zap_leggi_bolt11 = lambda b: {"payment_hash": "h-" + b}
    for tg in range(7001, 7008):
        persona(tg, f"Gioca{tg}")
    con = _db()
    con.execute("UPDATE utenti SET ln_address='dono@wallet.example' "
                "WHERE tg_id=222")
    con.commit()
    con.close()
    primo = {"modo": "link", "quando": "primo", "partecipanti": 2,
             "giorni": 5}
    cosa = annuncio("Cuffie da vincere")
    banco.come(222)
    prova("«solo a N» col prezzo resta un no", True,
          "solo col biglietto gratis" in str(errore(
              SRV.apri_estrazione, cosa, None, "x", "",
              corpo={**primo, "quando": "numero", "prezzo_sats": 300})))
    prova("«il primo dei due» col minimo e' un no (il minimo vuole la data)",
          True, "solo con l'estrazione a una data" in str(errore(
              SRV.apri_estrazione, cosa, None, "x", "",
              corpo={**primo, "prezzo_sats": 300, "minimo": 2})))
    e = apri(cosa, {**primo, "prezzo_sats": 300})["estrazione"]
    prova("«il primo dei due» col biglietto si apre", (300, 2),
          (e["prezzo_sats"], riga(e["id"])["chiude_a"]))

    def compra(tg):
        banco.come(tg)
        return banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                            corpo={"annuncio": cosa})

    def esito(tg, pid):
        banco.come(tg)
        return banco.chiama(SRV.esito_biglietto, pid, None, "x", "", corpo={})
    fa = compra(7001)["da_pagare"]
    fb = compra(7002)["da_pagare"]
    prova("due posti, due fatture", True, fa["id"] != fb["id"])
    prova("al terzo nessuna fattura: gli ultimi posti li stanno pagando",
          (400, True), (lambda x: (x and x[0], bool(x and "stanno pagando"
                                                     in x[1])))(
              (banco.come(7003), errore(SRV.partecipa_estrazione, None, "x",
                                        "", corpo={"annuncio": cosa}))[1]))
    prova("chi ha gia' la fattura la riceve di nuovo (il suo posto e' suo)",
          fa["id"], compra(7001)["da_pagare"]["id"])
    pagate.add("h-" + fa["invoice"])
    va = esito(7001, fa["id"])
    prova("pagata: il numero 1", ("pagata", 1),
          (va["stato"], (va["estrazione"].get("mio") or {}).get("numero")))
    pagate.add("h-" + fb["invoice"])
    vb = esito(7002, fb["id"])
    prova("pagata l'ultima: il numero 2, e la lista e' piena",
          ("pagata", 2, 0),
          (vb["stato"], (vb["estrazione"].get("mio") or {}).get("numero"),
           SRV._posti_liberi(_db(), riga(e["id"]))))
    no_pieno = (banco.come(7003), errore(SRV.partecipa_estrazione, None,
                                         "x", "", corpo={"annuncio": cosa}))[1]
    prova("a lista piena nessuno entra piu', e la lista si e' fermata "
          "subito (non al giro)", (400, "attesa_blocco"),
          (no_pieno and no_pieno[0], riga(e["id"])["stato"]))

    print("\n[il posto tenuto scade con la fattura]")
    cosa2 = annuncio("Libro da vincere")
    e2 = apri(cosa2, {**primo, "partecipanti": 2, "prezzo_sats": 300}
              )["estrazione"]
    cosa = cosa2
    con = _db()
    con.execute("INSERT INTO estrazioni_partecipanti(estrazione_id, tg_id, "
                "numero, biglietto, entrato) VALUES(?,?,1,'GIA1',?)",
                (e2["id"], 7007, int(time.time())))
    con.commit()
    con.close()
    fv = compra(7004)["da_pagare"]
    # la fattura di 7004 invecchia oltre il posto tenuto: il posto torna
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET creato=creato-?, scade=? "
                "WHERE id=?", (SRV.ESTRAZIONE_POSTO_TENUTO_S + 60,
                               int(time.time()) - 120, fv["id"]))
    con.commit()
    con.close()
    fn = compra(7005)["da_pagare"]
    prova("passati i minuti della fattura il posto torna a chi arriva",
          True, fn["id"] != fv["id"])
    pagate.add("h-" + fn["invoice"])
    # il mempool tace: la lista piena resta 'aperta' fino al giro, ed e'
    # proprio li' che un pagamento in ritardo non deve trovare un posto
    vero_mempool = SRV._estrazione_mempool

    async def muto(*a, **k):
        return None
    SRV._estrazione_mempool = muto
    prova("chi arriva dopo paga e prende l'ultimo posto", "pagata",
          esito(7005, fn["id"])["stato"])
    banco.DETTO.clear()
    pagate.add("h-" + fv["invoice"])
    prova("chi paga la fattura scaduta a lista piena e' «fuori tempo», e "
          "lo sa", ("fuori_tempo", True),
          (esito(7004, fv["id"])["stato"],
           any("posti erano finiti" in tt for tt in detti_a(7004))))
    prova("...anche con la lista ancora aperta (mempool muto): mai un "
          "terzo numero su due posti", ("aperta", 2),
          (riga(e2["id"])["stato"], _db().execute(
              "SELECT COUNT(*) FROM estrazioni_partecipanti WHERE "
              "estrazione_id=?", (e2["id"],)).fetchone()[0]))
    SRV._estrazione_mempool = vero_mempool
    revisione_posti(SRV, fattura, lud21, pagate, persona_ok=persona)


def revisione_posti(SRV, fattura, lud21, pagate, persona_ok):
    """LA REVISIONE DELLA PROMOZIONE (3 dic 2026) sul posto tenuto: chi
    PAGA passa davanti a chi ha solo chiesto; due tocchi insieme non fanno
    due fatture per l'ultimo posto; un posto tenuto scaduto si guarda
    (LUD-21) prima di darlo a un altro; l'ultima occhiata della chiusura
    racconta il «fuori tempo»."""
    print("\n[il posto tenuto: la revisione della promozione]")
    vero_mempool = SRV._estrazione_mempool

    async def muto(*a, **k):
        return None
    SRV._estrazione_mempool = muto
    for tg in range(7101, 7112):
        persona_ok(tg, f"Rev{tg}")
    primo = {"modo": "link", "quando": "primo", "partecipanti": 2,
             "giorni": 5, "prezzo_sats": 300}

    def nuova(titolo):
        aid = annuncio(titolo)
        eid = apri(aid, primo)["estrazione"]["id"]
        con = _db()
        con.execute("INSERT INTO estrazioni_partecipanti(estrazione_id, "
                    "tg_id, numero, biglietto, entrato) VALUES(?,?,1,?,?)",
                    (eid, 7111, f"R{eid}", int(time.time())))
        con.commit()
        con.close()
        return aid, eid

    def compra(aid, tg):
        banco.come(tg)
        return banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                            corpo={"annuncio": aid})

    def esito(tg, pid):
        banco.come(tg)
        return banco.chiama(SRV.esito_biglietto, pid, None, "x", "", corpo={})

    def invecchia(pid):
        con = _db()
        # la fattura e' SCADUTA davvero (dal 3 dic 2026 il posto dura
        # quanto la fattura, non dieci minuti)
        con.execute("UPDATE estrazioni_pagamenti SET creato=creato-?, "
                    "scade=? WHERE id=?", (SRV.ESTRAZIONE_POSTO_TENUTO_S + 60,
                                           int(time.time()) - 120, pid))
        con.commit()
        con.close()

    def numeri(eid):
        return {r[0]: r[1] for r in _db().execute(
            "SELECT tg_id, numero FROM estrazioni_partecipanti WHERE "
            "estrazione_id=?", (eid,))}

    # 1) chi paga passa davanti a chi ha solo chiesto la fattura
    aid, eid = nuova("Tazza della revisione")
    fa = compra(aid, 7101)["da_pagare"]
    invecchia(fa["id"])
    fb = compra(aid, 7102)["da_pagare"]
    pagate.add("h-" + fa["invoice"])
    prova("chi paga la fattura scaduta prende il posto ancora libero, anche "
          "se un altro ha appena chiesto la sua", ("pagata", 2),
          (lambda v: (v["stato"], (v["estrazione"].get("mio") or {})
                      .get("numero")))(esito(7101, fa["id"])))
    banco.DETTO.clear()
    pagate.add("h-" + fb["invoice"])
    prova("...e chi paga dopo, a posti finiti, e' «fuori tempo» e lo sa "
          "con le parole giuste", ("fuori_tempo", True),
          (esito(7102, fb["id"])["stato"],
           any("posti erano finiti" in t for t in detti_a(7102))))

    # 3) il posto tenuto scaduto ma pagato (app chiusa) non va a un altro
    aid, eid = nuova("Lampada della revisione")
    fc = compra(aid, 7103)["da_pagare"]
    invecchia(fc["id"])
    pagate.add("h-" + fc["invoice"])
    no = (banco.come(7104), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    prova("prima di dare un posto tenuto scaduto si chiede a LUD-21: chi "
          "aveva pagato entra, e l'altro non riceve una fattura", (400, 2),
          (no and no[0], numeri(eid).get(7103)))
    prova("...e nessuna fattura e' nata per 7104", 0, _db().execute(
        "SELECT COUNT(*) FROM estrazioni_pagamenti WHERE estrazione_id=? "
        "AND tg_id=7104", (eid,)).fetchone()[0])

    # 2) due tocchi insieme per l'ultimo posto: una fattura sola
    aid, eid = nuova("Sedia della revisione")
    vero_verifica = SRV.verifica_utente

    async def fattura_lenta(ln, sats, extra=None):
        await asyncio.sleep(0.01)
        return await fattura(ln, sats, extra)
    SRV.invoice_da_ln_address = fattura_lenta
    SRV.verifica_utente = lambda init, *a, **k: {
        "id": int(init), "nome": f"U{init}", "username": f"u{init}",
        "admin": False}

    async def insieme():
        return await asyncio.gather(
            SRV.partecipa_estrazione(None, "7105", ""),
            SRV.partecipa_estrazione(None, "7106", ""),
            return_exceptions=True)
    async def leggi(_r):
        return {"annuncio": aid}
    SRV.leggi_json = leggi
    usciti = asyncio.run(insieme())
    SRV.invoice_da_ln_address = fattura
    SRV.verifica_utente = vero_verifica
    prova("due tocchi insieme: una fattura e un no, mai due fatture per "
          "l'ultimo posto", (1, 1),
          (sum(1 for u in usciti if isinstance(u, dict) and
               u.get("da_pagare")),
           sum(1 for u in usciti if getattr(u, "status_code", 0) == 400)))
    prova("...e il no dice perche'", True, any(
        "stanno pagando" in str(getattr(u, "detail", "")) for u in usciti))

    # 4) l'ultima occhiata della chiusura racconta il «fuori tempo»
    aid, eid = nuova("Quadro della revisione")
    fd = compra(aid, 7107)["da_pagare"]
    invecchia(fd["id"])
    fe = compra(aid, 7108)["da_pagare"]
    pagate.add("h-" + fe["invoice"])
    esito(7108, fe["id"])
    pagate.add("h-" + fd["invoice"])
    banco.DETTO.clear()
    asyncio.run(SRV._guarda_biglietti_in_volo(eid))
    prova("all'ultima occhiata un pagamento a posti finiti diventa «fuori "
          "tempo» e chi ha pagato lo sa", ("fuori_tempo", True),
          (_db().execute("SELECT stato FROM estrazioni_pagamenti WHERE id=?",
                         (fd["id"],)).fetchone()[0],
           any("posti erano finiti" in t for t in detti_a(7107))))
    posto_fino_alla_scadenza(SRV, fattura, lud21, pagate, persona_ok, nuova,
                             compra, esito, numeri)
    SRV._estrazione_mempool = vero_mempool


def bolt11_finta(quando, x=None):
    """Una bolt11 da leggere (non da pagare): l'ora, il payment hash e,
    se c'e', il campo `x`; firma e checksum a zero."""
    cs = banco.SRV.CHARSET_BECH32

    def gruppi(n, quanti):
        return [(n >> (5 * (quanti - 1 - i))) & 31 for i in range(quanti)]
    dati = gruppi(quando, 7) + [1, 1, 20] + [3] * 52
    if x is not None:
        lx = max(1, (x.bit_length() + 4) // 5)
        dati += [6, lx // 32, lx % 32] + gruppi(x, lx)
    dati += [0] * 110
    return "lnbc3u1" + "".join(cs[g] for g in dati)


def posto_fino_alla_scadenza(SRV, fattura, lud21, pagate, persona_ok, nuova,
                             compra, esito, numeri):
    """IL POSTO DURA QUANTO LA FATTURA (3 dic 2026, seconda revisione della
    promozione): niente piu' dieci minuti fissi contro una fattura che
    vive un'ora; una fattura di piu' di un giorno non si da' a una lista
    a N; la chiusura a lista piena guarda i biglietti in volo."""
    print("\n[il posto dura quanto la fattura]")
    adesso = int(time.time())
    prova("la scadenza di una bolt11: l'ora piu' il campo x", adesso + 7200,
          SRV._bolt11_scadenza(bolt11_finta(adesso, 7200)))
    prova("...senza campo x vale un'ora (BOLT 11)", adesso + 3600,
          SRV._bolt11_scadenza(bolt11_finta(adesso)))
    prova("...e una che non si legge e' 0", 0,
          SRV._bolt11_scadenza("lnbcprimo1x300"))
    for tg in range(7201, 7206):
        persona_ok(tg, f"Scade{tg}")

    # IL CASO DELLA REVISIONE: A chiede (fattura di un'ora) e non paga;
    # all'undicesimo minuto B non riceve una fattura per lo stesso posto
    aid, eid = nuova("Orologio della scadenza")
    fa = compra(aid, 7201)["da_pagare"]
    prova("la fattura dice al foglio quanto vive (un'ora)", True,
          3500 < fa.get("scade_tra", 0) <= 3600)
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET creato=creato-660 WHERE "
                "id=?", (fa["id"],))
    con.commit()
    con.close()
    no = (banco.come(7202), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    prova("all'undicesimo minuto il posto e' ancora di chi ha la fattura "
          "viva: niente fattura a un altro", (400, True),
          (no and no[0], bool(no) and "stanno pagando" in no[1]))
    prova("...chi ripreme riceve la STESSA fattura anche dopo dieci minuti",
          fa["id"], compra(aid, 7201)["da_pagare"]["id"])
    pagate.add("h-" + fa["invoice"])
    prova("...e pagando al dodicesimo prende il posto", ("pagata", 2),
          (lambda v: (v["stato"], (v["estrazione"].get("mio") or {})
                      .get("numero")))(esito(7201, fa["id"])))

    # LA FATTURA LUNGA (5 dic 2026, la lista a 70 di un negozio il cui
    # wallet da' fatture di piu' giorni: prima NESSUNO entrava). Si da', e
    # il POSTO dura al piu' un giorno; chi ripreme riceve la stessa.
    aid, eid = nuova("Bussola della scadenza")

    async def fattura_lunga(ln, sats, extra=None):
        if extra is not None:
            extra["verify"] = "https://wallet.example/verify/lunga"
        return bolt11_finta(int(time.time()), 3 * 86400)
    SRV.invoice_da_ln_address = fattura_lunga
    banco.come(7203)
    fl = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                      corpo={"annuncio": aid}).get("da_pagare") or {}
    rl = _db().execute("SELECT scade, creato FROM estrazioni_pagamenti "
                         "WHERE id=?", (fl.get("id", 0),)).fetchone()
    prova("una fattura di tre giorni su una lista a N si da', col posto "
          "tenuto un giorno al piu' (foglio e riga)", (True, True),
          (86400 - 60 < fl.get("scade_tra", 0) <= 86400,
           bool(rl) and rl[0] - rl[1] <= 86400 + 5))
    # passato il giorno, un altro prende la sua fattura (il posto e' libero)
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET scade=? WHERE id=?",
                (int(time.time()) - 120, fl.get("id", 0)))
    con.commit()
    con.close()
    fl2 = (banco.come(7204), banco.chiama(
        SRV.partecipa_estrazione, None, "x", "",
        corpo={"annuncio": aid}))[1].get("da_pagare") or {}
    prova("...passato il giorno il posto torna libero: un altro riceve la "
          "sua fattura", True, bool(fl2.get("id")) and fl2["id"] != fl["id"])
    no = (banco.come(7203), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    prova("...e chi aveva la fattura lunga, ripremendo a posti tenuti da "
          "altri, si sente dire di riprovare, e nessuna fattura nuova",
          (400, True, 1),
          (no and no[0], bool(no) and "stanno pagando" in no[1],
           _db().execute("SELECT COUNT(*) FROM estrazioni_pagamenti WHERE "
                         "estrazione_id=? AND tg_id=7203",
                         (eid,)).fetchone()[0]))
    # il posto di 7204 scade a sua volta: 7203 ripreme e riceve LA STESSA
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET scade=? WHERE id=?",
                (int(time.time()) - 120, fl2.get("id", 0)))
    con.commit()
    con.close()
    banco.come(7203)
    fl3 = banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                       corpo={"annuncio": aid}).get("da_pagare") or {}
    prova("...a posto libero riceve LA STESSA fattura (mai due da pagare), "
          "col posto ripreso per un giorno al piu'", (True, True),
          (fl3.get("id") == fl.get("id") and fl3.get("invoice") == fl.get("invoice"),
           86400 - 60 < fl3.get("scade_tra", 0) <= 86400))
    # pagata dopo il giorno e dopo la chiusura a lista piena: l'ultima
    # occhiata la vede ancora (il wallet la tiene viva) e lo dice
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET creato=creato-?, scade=? "
                "WHERE id=?", (2 * 86400, int(time.time()) - 120,
                               fl.get("id", 0)))
    con.execute("INSERT INTO estrazioni_partecipanti(estrazione_id, tg_id, "
                "numero, biglietto, entrato) VALUES(?,7205,2,'LUN2',?)",
                (eid, int(time.time())))
    con.commit()
    con.close()
    pagate.add("h-" + fl.get("invoice", ""))
    banco.DETTO.clear()
    asyncio.run(SRV._guarda_biglietti_in_volo(eid))
    SRV.invoice_da_ln_address = fattura
    prova("...pagata due giorni dopo a lista piena: la chiusura la guarda "
          "ancora, «fuori tempo», e chi ha pagato lo sa", ("fuori_tempo", True),
          (_db().execute("SELECT stato FROM estrazioni_pagamenti WHERE id=?",
                         (fl.get("id", 0),)).fetchone()[0],
           any("posti erano finiti" in t for t in detti_a(7203))))

    # il freno viene PRIMA delle domande a LUD-21 del «Partecipo»
    aid, eid = nuova("Lente della scadenza")
    fz = compra(aid, 7203)["da_pagare"]
    con = _db()
    con.execute("UPDATE estrazioni_pagamenti SET scade=? WHERE id=?",
                (int(time.time()) - 120, fz["id"]))
    con.commit()
    con.close()
    domande = {"n": 0}

    async def lud21_contato(verify, ph):
        domande["n"] += 1
        return await lud21(verify, ph)
    SRV.mancia_verifica_lud21 = lud21_contato
    vero_freno = SRV.FRENI["estrazione_biglietto_rivedi"]
    SRV.FRENI["estrazione_biglietto_rivedi"] = (0, 3600)
    no = (banco.come(7202), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    SRV.FRENI["estrazione_biglietto_rivedi"] = vero_freno
    SRV.mancia_verifica_lud21 = lud21
    prova("a freno vuoto il «Partecipo» si ferma PRIMA di chiedere a LUD-21",
          (429, 0), (no and no[0], domande["n"]))
    # IL SECCHIO DEL BATTITO NON E' QUELLO DEL «PARTECIPO» (3 dic 2026,
    # revisione): un foglio aperto da venti minuti non ferma il tasto
    vero_battito = SRV.FRENI["estrazione_biglietto_guarda"]
    SRV.FRENI["estrazione_biglietto_guarda"] = (0, 3600)
    no = (banco.come(7202), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    SRV.FRENI["estrazione_biglietto_guarda"] = vero_battito
    prova("...e col secchio del battito vuoto il «Partecipo» non prende il "
          "429", False, bool(no) and no[0] == 429)
    prova("il battito del foglio (ogni 5 s) sta nel suo freno per un'ora "
          "intera", True, SRV.FRENI["estrazione_biglietto_guarda"][0] >= 720)

    # la chiusura a lista piena guarda i biglietti in volo
    aid, eid = nuova("Mappa della scadenza")
    fv = compra(aid, 7204)["da_pagare"]
    con = _db()
    # l'ultimo posto lo prende uno entrato col tocco (la fattura di 7204
    # e' ancora viva: e' il caso raro, ma la chiusura deve vederla)
    con.execute("INSERT INTO estrazioni_partecipanti(estrazione_id, tg_id, "
                "numero, biglietto, entrato) VALUES(?,7205,2,'ULT2',?)",
                (eid, int(time.time())))
    con.commit()
    con.close()
    pagate.add("h-" + fv["invoice"])

    async def cima(percorso, *a, **k):
        return "900000" if percorso == "/blocks/tip/height" else None
    SRV._estrazione_mempool = cima
    banco.DETTO.clear()
    asyncio.run(SRV.chiudi_estrazione_completa(eid))
    prova("la chiusura a lista piena guarda le fatture in volo: chi ha "
          "pagato ad app chiusa e' «fuori tempo» e lo sa",
          ("fuori_tempo", True, "attesa_blocco"),
          (_db().execute("SELECT stato FROM estrazioni_pagamenti WHERE id=?",
                         (fv["id"],)).fetchone()[0],
           any("posti erano finiti" in t for t in detti_a(7204)),
           riga(eid)["stato"]))

    # LA CIMA SI LEGGE DOPO I BIGLIETTI IN VOLO (3 dic 2026, revisione):
    # un blocco minato durante l'occhiata non deve finire prima
    # dell'impronta. Il finto «in volo» fa avanzare la catena di tre.
    altezza = {"h": 900000}

    async def catena(percorso, *a, **k):
        return str(altezza["h"]) if percorso == "/blocks/tip/height" else None

    async def in_volo_lento(eid_):
        altezza["h"] += 3
    vero_in_volo = SRV._guarda_biglietti_in_volo
    SRV._estrazione_mempool = catena
    SRV._guarda_biglietti_in_volo = in_volo_lento
    aid, eid = nuova("Clessidra della cima")
    con = _db()
    con.execute("INSERT INTO estrazioni_partecipanti(estrazione_id, tg_id, "
                "numero, biglietto, entrato) VALUES(?,7201,2,'CIMA2',?)",
                (eid, int(time.time())))
    con.commit()
    con.close()
    asyncio.run(SRV.chiudi_estrazione_completa(eid))
    prova("a lista piena il blocco e' quello dopo la cima letta DOPO "
          "l'occhiata", 900004, riga(eid)["blocco_altezza"])
    aid, eid = nuova("Meridiana della cima")
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, eid))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("...e al giro lo stesso, estrazione per estrazione", altezza["h"] + 1,
          riga(eid)["blocco_altezza"])
    SRV._guarda_biglietti_in_volo = vero_in_volo
    SRV._estrazione_mempool = cima

    # LA VENDITA SI FERMA UN'ORA PRIMA (3 dic 2026, Andrea: «va bene un'ora
    # prima»), e il foglio non sopravvive alla chiusura
    print("\n[i biglietti si chiudono un'ora prima]")
    persona_ok(7206, "Ultima7206")
    persona_ok(7207, "Ultima7207")
    aid = annuncio("Lanterna a una data")
    ed = apri(aid, {"modo": "link", "quando": "data", "giorni": 3,
                    "prezzo_sats": 300})["estrazione"]

    def chiude_fra(secondi):
        con = _db()
        con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                    (int(time.time()) + secondi, ed["id"]))
        con.commit()
        con.close()
    chiude_fra(50 * 60)
    no = (banco.come(7206), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": aid}))[1]
    prova("a 50 minuti dalla chiusura niente fattura, e la frase dice "
          "l'ora", (400, True), (no and no[0], bool(no) and
                                  "un'ora prima" in no[1]))

    async def fattura_due_ore(ln, sats, extra=None):
        if extra is not None:
            extra["verify"] = "https://wallet.example/verify/dueore"
        return bolt11_finta(int(time.time()), 7200)
    SRV.invoice_da_ln_address = fattura_due_ore
    chiude_fra(65 * 60)
    fu = compra(aid, 7207)["da_pagare"]
    SRV.invoice_da_ln_address = fattura
    prova("a 65 minuti si compra, e il foglio col QR si chiude alla chiusura "
          "anche se la fattura vivrebbe due ore", True,
          60 * 60 < fu.get("scade_tra", 0) <= 65 * 60)


def escludi_vincitore(SRV):
    """«ESCLUDI CHI HA VINTO LA MIA ESTRAZIONE PRECEDENTE» (3 dic 2026, Jj
    via Andrea): spenta di serie; accesa, chi ha vinto l'ultima estratta
    dello stesso organizzatore non riceve il biglietto e lo sa — al
    «Partecipo» un no con la frase, coi «miei invitati» un avviso del bot
    una volta. A leva spenta la spunta non vale."""
    print("\n[escludi chi ha vinto la precedente]")
    SRV.ESTRAZIONI_BIGLIETTO_A_PAGAMENTO = False
    jj = 8000
    persona(jj, "JjRegala", "jj_mese")
    adesso = int(time.time())
    con = _db()
    for tg in (8001, 8002, 8003, 8004):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                    "negozio, registrato) VALUES(?,?,?,?,?)",
                    (tg, f"Inv{tg}", "", f"neg{tg}", adesso))
        con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                    "VALUES(?, ?, ?, 'link')", (tg, jj, adesso - 86400 + tg))
    con.commit()
    con.close()
    prova("la spunta e' spenta di serie", False,
          SRV.opzioni_estrazione({"modo": "inviti", "giorni": 3}
                                 )["escludi_vincitore"])
    prova("...e accesa se chi regala la tocca", True,
          SRV.opzioni_estrazione({"modo": "inviti", "giorni": 3,
                                  "escludi_vincitore": True}
                                 )["escludi_vincitore"])
    # il mese scorso: un'estrazione di Jj vinta da 8001
    vecchia = apri(annuncio("Premio di novembre", venditore=jj),
                   {"modo": "inviti", "giorni": 3}, chi=jj)["estrazione"]
    con = _db()
    con.execute("UPDATE estrazioni SET stato='estratta', vincitore_id=8001, "
                "vincitore_numero=1 WHERE id=?", (vecchia["id"],))
    # un'altra, piu' recente ma di un ALTRO organizzatore: non conta
    con.commit()
    con.close()
    altra = apri(annuncio("Premio di un altro"), {"modo": "inviti",
                                                  "giorni": 3})["estrazione"]
    con = _db()
    con.execute("UPDATE estrazioni SET stato='estratta', vincitore_id=8002, "
                "vincitore_numero=1 WHERE id=?", (altra["id"],))
    con.commit()
    con.close()

    def iscritti(eid):
        return {r[0] for r in _db().execute(
            "SELECT tg_id FROM estrazioni_partecipanti WHERE "
            "estrazione_id=?", (eid,))}
    # dicembre, coi miei invitati e la spunta
    dic = apri(annuncio("Premio di dicembre", venditore=jj),
               {"modo": "inviti", "giorni": 3, "escludi_vincitore": True},
               chi=jj)["estrazione"]
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("coi miei invitati chi ha vinto a novembre resta fuori, gli altri "
          "entrano (anche chi ha vinto da un altro)", {8002, 8003, 8004},
          iscritti(dic["id"]))
    prova("...e il bot gli dice perche'", True, any(
        "stavolta non puoi partecipare" in t for t in detti_a(8001)))
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    prova("l'avviso all'escluso parte una volta sola", [], detti_a(8001))
    prova("la scheda lo dice a tutti", True,
          vista(riga(dic["id"])["annuncio_id"], 8003)["escludi_vincitore"])
    # senza la spunta (di serie) entra anche lui
    dic2 = apri(annuncio("Premio senza spunta", venditore=jj),
                {"modo": "inviti", "giorni": 3}, chi=jj)["estrazione"]
    asyncio.run(SRV.giro_estrazioni())
    prova("senza la spunta entra anche chi ha vinto", True,
          8001 in iscritti(dic2["id"]))
    # col link: al «Partecipo» un no con la frase
    pal = annuncio("Premio col link", venditore=jj)
    el = apri(pal, {"modo": "link", "giorni": 3, "escludi_vincitore": True},
              chi=jj)["estrazione"]
    no = (banco.come(8001), errore(SRV.partecipa_estrazione, None, "x", "",
                                   corpo={"annuncio": pal}))[1]
    prova("col link chi ha vinto preme «Partecipo» e legge che stavolta no",
          (400, True), (no and no[0], bool(no) and
                        "stavolta non puoi partecipare" in no[1]))
    prova("...la sua scheda glielo dice gia'", True,
          "stavolta" in (vista(pal, 8001).get("escluso") or ""))
    banco.come(8002)
    prova("...e un altro entra", True, bool(banco.chiama(
        SRV.partecipa_estrazione, None, "x", "",
        corpo={"annuncio": pal}).get("ok")))
    # LA LEVA SPENTA: la spunta non vale piu'
    SRV.ESTRAZIONI_ESCLUDI_VINCITORE = False
    banco.come(8001)
    prova("a leva spenta la spunta non vale: chi ha vinto entra", True,
          bool(banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                            corpo={"annuncio": pal}).get("ok")))
    prova("...e una nuova non la registra nemmeno", 0, riga(apri(
        annuncio("Premio a leva spenta", venditore=jj),
        {"modo": "link", "giorni": 3, "escludi_vincitore": True},
        chi=jj)["estrazione"]["id"])["escludi_vincitore"])
    SRV.ESTRAZIONI_ESCLUDI_VINCITORE = True



def entra_dalla_scheda(SRV):
    """UN LINK SOLO (3 dic 2026, Andrea): nella scheda di un'estrazione
    «I miei invitati» chi puo' ancora diventare invitato di chi regala
    (nuovo, o iscritto da meno di 7 giorni senza un altro invito) vede
    «🎟 Partecipa: entra con l'invito di …», e un tocco lo fa invitato col
    giudice di sempre e gli da' subito il biglietto. Gli altri no, con la
    frase. Il link d'invito di sempre resta valido."""
    print("\n[entra con l'invito dalla scheda]")
    dono = 9000
    persona(dono, "DonaJj", "dona_jj")
    adesso = int(time.time())
    con = _db()
    for tg, quando in ((9001, adesso), (9002, adesso - 8 * 86400),
                       (9003, adesso), (9004, adesso), (-9100, adesso)):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                    "negozio, registrato) VALUES(?,?,?,?,?)",
                    (tg, f"U{tg}", "", f"neg{abs(tg)}", quando))
    # 9003 e' gia' arrivato con l'invito di un altro; chi regala e'
    # arrivato con l'invito di 9004 (il giro in tondo)
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(9003, 222, ?, 'link')", (adesso - 60,))
    con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                "VALUES(?, 9004, ?, 'link')", (dono, adesso - 60))
    con.commit()
    con.close()
    pal = annuncio("Premio della community", venditore=dono)
    e = apri(pal, {"modo": "inviti", "giorni": 3}, chi=dono)["estrazione"]
    prova("il link della scheda e' l'annuncio col codice di chi regala",
          True, e["link"].startswith(f"{SRV.URL_PUBBLICO}/annuncio/{pal}?invito="))

    def tasto(chi):
        return bool(vista(pal, chi).get("entra_con_invito"))
    prova("il tasto lo vede solo chi puo' ancora entrare (nuovo, Telegram)",
          {9001: True, 9002: False, 9003: False, 9004: False, -9100: False,
           dono: False},
          {c: tasto(c) for c in (9001, 9002, 9003, 9004, -9100, dono)})
    prova("...e non chi guarda senza essere entrato (lo fa il sito)", False,
          bool(vista(pal, None).get("entra_con_invito")))

    def entra(chi):
        banco.come(chi)
        return errore(SRV.entra_con_invito, None, "x", "",
                      corpo={"annuncio": pal})
    prova("un tocco: il nuovo entra", None, entra(9001))
    inv = _db().execute("SELECT invitante, via FROM inviti WHERE "
                        "invitato=9001").fetchone()
    prova("...diventa invitato di chi regala, via «estrazione»",
          (dono, "estrazione"), inv and (inv["invitante"], inv["via"]))
    v1 = vista(pal, 9001)
    prova("...e ha subito il suo biglietto, il tasto sparisce",
          (1, False), ((v1.get("mio") or {}).get("numero"),
                       bool(v1.get("entra_con_invito"))))
    prova("il secondo tocco: gia' dentro", (400, True),
          (lambda r: (r and r[0], bool(r) and "già il tuo biglietto" in r[1]))(
              entra(9001)))
    no = entra(9002)
    prova("iscritto da 8 giorni: no, con la regola dei 7 giorni", (400, True),
          (no and no[0], bool(no) and "7 giorni" in no[1]))
    no = entra(9003)
    prova("arrivato con l'invito di un altro: no, resta quello", (400, True),
          (no and no[0], bool(no) and "resta quello" in no[1]))
    no = entra(9004)
    prova("chi ha invitato chi regala: no, niente giro in tondo", (400, True),
          (no and no[0], bool(no) and "col tuo invito" in no[1]))
    no = entra(-9100)
    prova("Nostr su un'estrazione solo Telegram: no", 400, no and no[0])
    no = entra(dono)
    prova("chi regala: no", (400, True),
          (no and no[0], bool(no) and "tua estrazione" in no[1]))
    altro = annuncio("Niente estrazione", venditore=dono)
    banco.come(9004)
    prova("un annuncio senza estrazione: 404", 404, (errore(
        SRV.entra_con_invito, None, "x", "", corpo={"annuncio": altro})
        or (0,))[0])
    prova("i rifiutati non hanno cambiato invito", {9002: None, 9003: 222},
          {t: (lambda r: r and r[0])(_db().execute(
              "SELECT invitante FROM inviti WHERE invitato=?", (t,)
          ).fetchone()) for t in (9002, 9003)})
    # LA FILA PRIMA DEL TOCCO (3 dic 2026, revisione): a N posti, gli
    # invitati che il giro non ha ancora contato prendono l'ultimo posto
    # prima di lui, e lui NON diventa invitato senza biglietto
    pieno = annuncio("Premio a due posti", venditore=dono)
    ep = apri(pieno, {"modo": "inviti", "quando": "numero",
                      "partecipanti": 2}, chi=dono)["estrazione"]
    con = _db()
    for tg in (9006, 9007, 9008):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                    "negozio, registrato) VALUES(?,?,'',?,?)",
                    (tg, f"U{tg}", f"neg{tg}", adesso))
    for tg in (9006, 9007):
        con.execute("INSERT INTO inviti(invitato, invitante, creato, via) "
                    "VALUES(?, ?, ?, 'link')", (tg, dono, adesso + tg - 9000))
    con.commit()
    con.close()
    banco.come(9008)
    no = errore(SRV.entra_con_invito, None, "x", "", corpo={"annuncio": pieno})
    prova("due invitati in fila e due posti: chi tocca legge «al completo»",
          (400, True), (no and no[0], bool(no) and "al completo" in no[1]))
    prova("...e non e' diventato invitato senza biglietto", None,
          _db().execute("SELECT invitante FROM inviti WHERE invitato=9008"
                        ).fetchone())
    # IL LINK DI SEMPRE resta valido: il codice nel campo del Profilo
    con = _db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, username, "
                "negozio, registrato) VALUES(9005,'U9005','','neg9005',?)",
                (adesso,))
    no = SRV.collega_invito(con, 9005, SRV.codice_invito(con, dono), "link")
    con.commit()
    con.close()
    asyncio.run(SRV.giro_estrazioni())
    prova("il link d'invito di sempre vale ancora: il biglietto arriva da "
          "solo", (None, True), (no, bool(vista(pal, 9005).get("mio"))))


PAGA_RIMBORSO_VERO = None


def premio_in_sats(SRV):
    """IL PREMIO IN SATS (4 dic 2026, cantiere premio-sats): chi regala
    versa i sats PRIMA che l'estrazione si apra; a estrazione fatta
    diventano una riga «da riscuotere» di chi vince e partono da soli;
    se non si estrae (vuota, annullata) tornano a chi regala, e cosi' un
    versamento mai legato. Un versamento esce una volta sola."""
    print("\n[il premio in sats]")
    pagate = set()
    partiti = []

    async def finta_pagata(h, cassaforte):
        return h in pagate

    async def finto_rimborso(rid):
        partiti.append(rid)
        return {"ok": True}
    conte = [0]

    async def finta_fattura(sats, memo, expiry=None, cassaforte=""):
        # l'impronta di LNbits e' di 64 cifre esadecimali, come qui
        conte[0] += 1
        return {"payment_hash": hashlib.sha256(
                    f"premio-{conte[0]}".encode()).hexdigest(),
                "payment_request": f"lnbc{sats}premio{conte[0]}",
                "cassaforte": "nodo"}
    SRV.invoice_pagata = finta_pagata
    SRV._paga_rimborso = finto_rimborso
    SRV.crea_invoice_escrow = finta_fattura
    persona(4444, "Vince", "vince_tg")
    persona(4445, "Perde", "perde_tg")

    def fattura(sats, chi=222):
        banco.come(chi)
        return banco.chiama(SRV.fattura_premio_estrazione, None, "x", "",
                            corpo={"sats": sats})

    def stato(h, chi=222):
        banco.come(chi)
        return banco.chiama(SRV.stato_premio_estrazione, h, "x", "")["stato"]

    def versamento(h):
        con = _db()
        r = dict(con.execute("SELECT * FROM estrazioni_premi WHERE "
                             "payment_hash=?", (h,)).fetchone())
        con.close()
        return r

    def righe_premio(motivo, chi=None):
        con = _db()
        q = ("SELECT * FROM rimborsi_asta WHERE motivo=?"
             + (" AND tg_id=?" if chi is not None else ""))
        r = [dict(x) for x in con.execute(
            q, (motivo,) + ((chi,) if chi is not None else ()))]
        con.close()
        return r

    banco.come(222)
    prova("sotto i 100 sats il premio e' un no", True,
          "va da 100" in str(errore(SRV.fattura_premio_estrazione, None,
                                    "x", "", corpo={"sats": 50})))
    SRV.ESTRAZIONI_PREMIO_SATS = False
    prova("a leva spenta la fattura e' un no", True,
          "non è disponibile" in str(errore(SRV.fattura_premio_estrazione,
                                            None, "x", "",
                                            corpo={"sats": 21000})))
    SRV.ESTRAZIONI_PREMIO_SATS = True
    f1 = fattura(21000)
    prova("la fattura del premio: invoice della cassaforte, 21.000 sats",
          (True, 21000, False), (f1["invoice"].startswith("lnbc"), f1["sats"],
                                 bool(f1.get("versato"))))
    prova("ripremere ridà la STESSA fattura", f1["hash"],
          fattura(21000)["hash"])
    prova("non pagata: lo stato dice «chiesta»", "chiesta", stato(f1["hash"]))
    banco.come(333)
    prova("lo stato di un versamento altrui e' un 404", 404,
          (errore(SRV.stato_premio_estrazione, f1["hash"], "x", "")
           or (0,))[0])
    pc = annuncio("21.000 sats")
    no = errore(SRV.apri_estrazione, pc, None, "x", "",
                corpo={"modo": "link", "giorni": 5,
                       "premio_hash": f1["hash"]}) if banco.come(222) is None \
        else None
    prova("non versato: l'estrazione non si apre", (400, True, None),
          (no and no[0], bool(no and "non risulta ancora versato" in no[1]),
           _db().execute("SELECT id FROM estrazioni WHERE annuncio_id=?",
                         (pc,)).fetchone()))
    pagate.add(f1["hash"])
    prova("pagata: lo stato dice «versata»", "versata", stato(f1["hash"]))
    prova("una fattura nuova della stessa cifra riusa il versamento",
          (f1["hash"], True), (lambda x: (x["hash"], x.get("versato")))(
              fattura(21000)))
    # IL VERSAMENTO DI UN ALTRO (4 dic 2026, dalla revisione): 333 apre un
    # annuncio SUO col versamento di 222. Sull'annuncio di 222 il no
    # arrivava gia' dal controllo del venditore, e la prova restava verde
    # anche senza il filtro sul versatore in `_premio_pronto`.
    banco.come(333)
    p3 = annuncio("21.000 sats di un altro", venditore=333)
    no = errore(SRV.apri_estrazione, p3, None, "x", "",
                corpo={"modo": "link", "giorni": 5,
                       "premio_hash": f1["hash"]})
    prova("il versamento di un altro non apre niente, nemmeno sul proprio "
          "annuncio", (400, True, None),
          (no and no[0], bool(no and "non risulta ancora versato" in no[1]),
           _db().execute("SELECT id FROM estrazioni WHERE annuncio_id=?",
                         (p3,)).fetchone()))
    banco.come(222)
    ep = apri(pc, {"modo": "link", "giorni": 5,
                   "premio_hash": f1["hash"]})["estrazione"]
    prova("si apre col premio versato, e la scheda lo dice",
          (21000, "legata", ep["id"]),
          (ep["premio_sats"], versamento(f1["hash"])["stato"],
           versamento(f1["hash"])["estrazione_id"]))
    pc2 = annuncio("Altri sats")
    no = errore(SRV.apri_estrazione, pc2, None, "x", "",
                corpo={"modo": "link", "giorni": 5,
                       "premio_hash": f1["hash"]}) if banco.come(222) is None \
        else None
    prova("lo stesso versamento non apre una seconda estrazione", 400,
          no and no[0])
    banco.come(4444)
    banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                 corpo={"annuncio": pc})
    banco.come(4445)
    banco.chiama(SRV.partecipa_estrazione, None, "x", "",
                 corpo={"annuncio": pc})
    con = _db()
    try:
        SRV.guardia_estrazione_pagata(con, pc)
        no = None
    except SRV.HTTPException as ex:
        no = ex.detail
    prova("coi sats versati e qualcuno dentro l'annuncio non si toglie",
          True, bool(no and "premio in sats" in no))
    # IL SORTEGGIO: il blocco sceglie fra i due; il premio va a chi vince
    altezza = int(time.time()) // 60 - 1
    con = _db()
    con.execute("UPDATE estrazioni SET stato='attesa_blocco', "
                "n_partecipanti=2, blocco_altezza=? WHERE id=?",
                (altezza, ep["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    asyncio.run(SRV.giro_estrazioni())
    vincitore = riga(ep["id"])["vincitore_id"]
    vinte = righe_premio("estrazione_premio")
    prova("estratta: UNA riga da 21.000 sats per chi ha vinto, dalla "
          "cassaforte del versamento, e partita",
          ("estratta", [(vincitore, 21000, versamento(f1["hash"])
                         ["cassaforte"])], "vinta", [r["id"] for r in vinte]),
          (riga(ep["id"])["stato"],
           [(r["tg_id"], r["importo_sats"], r["cassaforte"]) for r in vinte],
           versamento(f1["hash"])["stato"], partiti))
    prova("chi vince legge che i sats partono da soli (niente contatto)",
          (True, False),
          (any("partono da soli" in t for t in detti_a(vincitore)),
           any("scrivi a chi lo regala" in t for t in detti_a(vincitore))))
    prova("chi regala legge che non deve fare niente", True,
          any("non devi fare niente" in t for t in detti_a(222)))
    asyncio.run(SRV.giro_estrazioni())
    prova("un giro dopo non si paga una seconda volta", (1, 1),
          (len(righe_premio("estrazione_premio")), len(partiti)))
    # IL CANCELLO: chi arriva con la riga vecchia («legata») esce a mani
    # vuote, anche verso chi regala
    vecchia = {**versamento(f1["hash"]), "stato": "legata"}
    con = _db()
    doppia = SRV._premio_esce(con, vecchia, 222, "estrazione_premio_reso",
                              "resa", pc)
    con.commit()
    con.close()
    prova("il versamento esce una volta sola: la riga vecchia non paga "
          "ancora", (0, "vinta", []),
          (doppia, versamento(f1["hash"])["stato"],
           righe_premio("estrazione_premio_reso")))
    # chi vince non ha il Lightning address: la riga resta, e lo si dice
    banco.DETTO.clear()
    esito = asyncio.run(PAGA_RIMBORSO_VERO(vinte[0]["id"]))
    prova("senza Lightning address la riga resta «da riscuotere» e il bot "
          "dice come incassare", ("da_riscuotere", True),
          (esito.get("stato"),
           any("premio che hai vinto da incassare" in t
               for t in detti_a(vincitore))))
    # VUOTA: nessuno entra, il premio torna e il cartello si nasconde
    f2 = fattura(5000)
    pagate.add(f2["hash"])
    stato(f2["hash"])
    pv = annuncio("5.000 sats")
    ev = apri(pv, {"modo": "link", "giorni": 5,
                   "premio_hash": f2["hash"]})["estrazione"]
    con = _db()
    con.execute("UPDATE estrazioni SET chiude_il=? WHERE id=?",
                (int(time.time()) - 5, ev["id"]))
    con.commit()
    con.close()
    banco.DETTO.clear()
    partiti.clear()
    asyncio.run(SRV.giro_estrazioni())
    rese = righe_premio("estrazione_premio_reso", 222)
    prova("vuota: i 5.000 sats tornano a chi regala, partiti, e l'annuncio "
          "si nasconde", ("vuota", [5000], "resa", 1, "nascosto"),
          (riga(ev["id"])["stato"], [r["importo_sats"] for r in rese],
           versamento(f2["hash"])["stato"], len(partiti),
           stato_annuncio(pv)))
    prova("...e chi regala lo legge", True,
          any("tornano a te" in t for t in detti_a(222)))
    # ANNULLATA a lista vuota: il premio torna subito
    f3 = fattura(3000)
    pagate.add(f3["hash"])
    stato(f3["hash"])
    pa = annuncio("3.000 sats")
    ea = apri(pa, {"modo": "link", "giorni": 5,
                   "premio_hash": f3["hash"]})["estrazione"]
    partiti.clear()
    banco.come(222)
    banco.chiama(SRV.annulla_estrazione, ea["id"], "x", "")
    prova("annullata: il premio torna subito", ("resa", 1),
          (versamento(f3["hash"])["stato"], len(partiti)))
    # L'ORFANO: pagato e mai legato torna dopo due ore; chi aspetta il
    # moderatore no
    f4 = fattura(4000)
    pagate.add(f4["hash"])
    stato(f4["hash"])
    f5 = fattura(6000)
    pagate.add(f5["hash"])
    stato(f5["hash"])
    con = _db()
    con.execute("UPDATE estrazioni_premi SET versata_il=? WHERE "
                "payment_hash IN (?, ?)",
                (int(time.time()) - SRV.ESTRAZIONE_PREMIO_ORFANO_S - 5,
                 f4["hash"], f5["hash"]))
    con.execute("INSERT OR REPLACE INTO estrazioni_attese(annuncio_id, "
                "venditore_id, opzioni, creato) VALUES(?,?,?,?)",
                (987654, 222, json.dumps({"modo": "link", "giorni": 5,
                                          "premio_hash": f5["hash"]}),
                 int(time.time())))
    con.commit()
    con.close()
    asyncio.run(SRV.giro_premi_estrazioni())
    prova("orfano dopo due ore: torna; in revisione: aspetta",
          ("resa", "versata"),
          (versamento(f4["hash"])["stato"], versamento(f5["hash"])["stato"]))
    con = _db()
    con.execute("DELETE FROM estrazioni_attese WHERE annuncio_id=987654")
    con.commit()
    con.close()
    asyncio.run(SRV.giro_premi_estrazioni())
    prova("...rifiutato il premio, torna anche lui", "resa",
          versamento(f5["hash"])["stato"])
    # la fattura pagata a foglio chiuso la vede il giro
    f6 = fattura(7000)
    pagate.add(f6["hash"])
    asyncio.run(SRV.giro_premi_estrazioni())
    prova("pagata ad app chiusa: il giro la segna versata", "versata",
          versamento(f6["hash"])["stato"])
    # la busta dice il tetto, e a leva spenta zero
    banco.come(222)
    prova("le scelte del foglio portano l'impronta, e la leva spenta la "
          "rifiuta", (f6["hash"], True),
          (SRV.opzioni_estrazione({"modo": "link", "giorni": 3,
                                   "premio_hash": f6["hash"]})["premio_hash"],
           (lambda: (setattr(SRV, "ESTRAZIONI_PREMIO_SATS", False),
                     "non è disponibile" in str(errore(
                         _as_coro, SRV.opzioni_estrazione,
                         {"modo": "link", "giorni": 3,
                          "premio_hash": f6["hash"]})),
                     setattr(SRV, "ESTRAZIONI_PREMIO_SATS", True))[1])()))


if __name__ == "__main__":
    sys.exit(main())
