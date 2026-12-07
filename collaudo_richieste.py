# -*- coding: utf-8 -*-
"""
«CERCO», LE RICHIESTE DI CHI CERCA (25 nov 2026, cantiere richieste).

Andrea: chi non trova una cosa la scrive, e la richiesta va dai venditori
adatti invece di restare in bacheca; poi «Accendila già dappertutto, a
tutti». `prove.py` fa girare i giudici puri (le parole, la porta, il
prefiltro su un database gemello, la scelta AI fail-open); qui rispondono
le ROTTE VERE su un database usa-e-getta:
  1) la porta: aperta a tutti di serie, a solo-moderatori 404 agli altri;
  2) la nascita: testo corto, categoria inventata, parola vietata (col
     messaggio che dice la categoria), il budget; l'avviso di ricerca
     gemello coi soli termini veri;
  3) l'avviso ai venditori: i 5 piu' adatti (senza chiave AI, i primi del
     prefiltro), il testo col deposito di garanzia e la cifra coi puntini,
     il tasto «Offri» che apre la richiesta; nessuno due volte;
  4) il tetto: al piu' 3 avvisi al giorno per venditore, 3 richieste
     aperte a testa;
  5) la bacheca: le mie in testa, le offerte solo a chi cerca;
  6) l'offerta: si lega, chi cerca e' avvisato col titolo scappato; mai
     a se stessi, mai su una richiesta chiusa;
  7) chiudere: solo chi l'ha scritta, e il gemello se ne va; la scaduta
     si chiude da sola alla lettura;
  8) «🔕»: chi ha spento non e' piu' fra i candidati;
  9) la moderazione AI degli annunci, spenta di serie, non chiama niente.

NON TOCCA NIENTE DI VERO: il `config` finto lo installa `avvio()` del
banco, PRIMA dell'import di server. Nessuna rete: le notifiche finiscono
in una lista.

USO:  python collaudo_richieste.py
"""

import asyncio
import sys
import time

import collaudo_lnbits_muto as banco

prova = banco.prova
CAT = "Buoni ed esperienze"
CERCA, ADMIN = 111, 999
VENDITORI = list(range(201, 208))    # sette che vendono buoni
ALTRO = 301                          # vende sedie: mai fra i candidati
DETTO = []                           # (chi, testo, bottone)


def _errore(fn):
    try:
        fn()
    except Exception as e:
        return (getattr(e, "status_code", type(e).__name__),
                str(getattr(e, "detail", "")))
    return (200, "")


def main():
    print("=" * 58)
    print("  «CERCO»: LE RICHIESTE DI CHI CERCA")
    print("=" * 58)
    banco.avvio()
    S = banco.SRV

    async def notifica(chi, testo, bottone=None):
        DETTO.append((chi, testo, bottone))
    S.notifica = notifica
    MODERATI = []

    async def notifica_admin(testo, bottone=None, argomento=""):
        MODERATI.append((testo, bottone, argomento))
    S.notifica_admin = notifica_admin

    ora = int(time.time())
    con = S.db()
    for tg in [CERCA, ADMIN, ALTRO, 112, 113, 114] + VENDITORI:
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, negozio, registrato) "
                    "VALUES(?,?,?,?)", (tg, f"U{tg}", f"neg{tg}", ora))
    for n, v in enumerate(VENDITORI):
        # i primi tre hanno «amazon» nel titolo: salgono in testa
        tit = f"Buono Amazon {10 * (n + 1)} euro" if n < 3 else f"Gift card {n}"
        con.execute(
            "INSERT INTO annunci(venditore_id, titolo, descrizione, prezzo_sats, "
            "categoria, zona, stato, creato, consegna, quantita, valuta, condizione) "
            "VALUES(?,?,'',10000,?,'Pavia (PV)','attivo',?,'digitale',1,'sats','nuovo')",
            (v, tit, CAT, ora))
    con.execute(
        "INSERT INTO annunci(venditore_id, titolo, descrizione, prezzo_sats, "
        "categoria, zona, stato, creato, consegna, quantita, valuta, condizione) "
        "VALUES(?,'Sedia di legno','',10000,'Casa e giardino','Pavia (PV)','attivo',?,"
        "'ritiro',1,'sats','usato')", (ALTRO, ora))
    con.commit()
    con.close()

    def lista(chi):
        banco.come(chi)
        return banco.chiama(S.lista_richieste, "", "")

    def crea(chi, corpo):
        """La rotta vera, e l'avviso che lancia in sottofondo lo si lascia
        finire come farebbe il server vivo (un asyncio.run che chiude
        subito lo cancellerebbe a meta')."""
        banco.come(chi)

        async def leggi(_req):
            return corpo
        S.leggi_json = leggi

        async def giro():
            r = await S.crea_richiesta(None, "", "")
            altri = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
            await asyncio.gather(*altri)
            return r
        return asyncio.run(giro())

    def righe(sql, *a):
        con = S.db()
        try:
            return [tuple(r) for r in con.execute(sql, a).fetchall()]
        finally:
            con.close()

    print("\n[1) la porta]")
    prova("di serie aperta a tutti: chi non e' moderatore vede la bacheca", 200,
          _errore(lambda: lista(CERCA))[0])
    S.RICHIESTE_SOLO_MODERATORI = True
    prova("a solo-moderatori: 404 agli altri...", 404, _errore(lambda: lista(CERCA))[0])
    prova("...e il moderatore entra", 200, _errore(lambda: lista(ADMIN))[0])
    prova("...anche per scrivere", 404,
          _errore(lambda: crea(CERCA, {"testo": "un buono", "categoria": CAT}))[0])
    S.RICHIESTE_SOLO_MODERATORI = False

    print("\n[1a) senza login, in sola lettura]")
    # (4 dic 2026, Andrea: «deve essere visibile anche a chi non ha fatto
    # ancora il login») la vetrina anonima legge la bacheca; un initData
    # presente ma storto resta 401, e a solo-moderatori l'anonimo e' fuori
    def anonimo(init=""):
        def nessuno(*a, **k):
            raise S.HTTPException(401, "Autenticazione Telegram non valida")
        S.verifica_utente = nessuno
        return banco.chiama(S.lista_richieste, init, "")
    prova("senza login la bacheca si legge", 200, _errore(lambda: anonimo())[0])
    prova("...ma un initData storto resta 401", 401,
          _errore(lambda: anonimo("query_id=finto"))[0])
    S.RICHIESTE_SOLO_MODERATORI = True
    prova("...e a solo-moderatori l'anonimo trova il 404", 404,
          _errore(lambda: anonimo())[0])
    S.RICHIESTE_SOLO_MODERATORI = False

    print("\n[1b) la categoria proposta, senza AI]")
    # (26 nov 2026) dagli annunci con le stesse parole nel titolo
    def proponi(testo, chi=CERCA):
        banco.come(chi)
        return banco.chiama(S.proponi_categoria_richiesta, testo, "", "")["categoria"]
    prova("«buono amazon» → la categoria dei buoni", CAT, proponi("Cerco un buono Amazon da 50 €"))
    prova("«una sedia» → Casa e giardino", "Casa e giardino", proponi("vorrei una sedia"))
    prova("parole che nessuno usa, o niente: nessuna proposta", ["", "", ""],
          [proponi("xyzzy introvabile"), proponi(""), proponi("da 50")])

    print("\n[2) la nascita]")
    prova("testo troppo corto", (400, "Scrivi cosa cerchi"),
          _errore(lambda: crea(CERCA, {"testo": " ab ", "categoria": CAT})))
    prova("categoria inventata", (400, "Scegli la categoria"),
          _errore(lambda: crea(CERCA, {"testo": "un buono", "categoria": "Pozioni"})))
    e = _errore(lambda: crea(CERCA, {"testo": "Cerco cocaina buona", "categoria": CAT}))
    prova("la parola vietata si ferma, e il messaggio dice la categoria",
          (400, True), (e[0], "drogh" in e[1].lower()))
    prova("...ed entra nel registro della moderazione", 1,
          len(righe("SELECT id FROM moderazione_log WHERE strato='parole'")))
    prova("budget storto", 400,
          _errore(lambda: crea(CERCA, {"testo": "un buono", "categoria": CAT,
                                       "budget_sats": "tanti"}))[0])
    DETTO.clear()
    r = crea(CERCA, {"testo": "Cerco un buono Amazon da 50 €", "categoria": CAT,
                     "budget_sats": 55000})
    rid = r.get("id")
    prova("la richiesta nasce", True, bool(r.get("ok")) and rid > 0)
    riga = righe("SELECT stato, budget_sats, scade - creato, avviso_id FROM richieste "
                 "WHERE id=?", rid)[0]
    prova("...aperta, col budget, per 30 giorni (la durata di serie)",
          ("aperta", 55000, 30 * 86400), riga[:3])
    # (26 nov 2026) e i moderatori lo sanno, col megafono
    m = MODERATI[0] if MODERATI else ("", None, "")
    prova("l'avviso ai moderatori: uno, nella stanza «Moderazione»", (1, "moderazione"),
          (len(MODERATI), m[2]))
    prova("...col megafono, il numero, il testo, la categoria, il budget, chi e quanto dura",
          [True, True, True, True, True],
          [m[0].startswith(f"📣 <b>Nuova richiesta in Cerco #{rid}</b>"),
           f"«Cerco un buono Amazon da 50 €» · {CAT}" in m[0],
           "Budget: fino a 55.000 sats" in m[0],
           f"Chi chiede: U{CERCA} (id {CERCA})" in m[0],
           m[0].endswith("Dura 30 giorni")])
    prova("...e il tasto che apre la richiesta", ("Apri la richiesta", f"cerco_{rid}"),
          (m[1][0], m[1][1].rsplit("startapp=", 1)[-1]) if m[1] else None)
    prova("...e col suo avviso di ricerca gemello: le parole vere, la categoria, "
          "il budget", [("buono amazon", f"|{CAT}|", 55000)],
          righe("SELECT parole, categorie, prezzo_max_sats FROM avvisi_ricerca "
                "WHERE id=?", riga[3]))

    print("\n[3) l'avviso ai venditori, partito da solo con la nascita]")
    chi = [d[0] for d in DETTO]
    prova("cinque avvisi, prima i tre che vendono buoni Amazon", 5, len(chi))
    prova("...i tre col titolo che combacia sono tutti dentro", True,
          set(VENDITORI[:3]) <= set(chi))
    prova("...mai chi chiede, mai chi vende sedie", True,
          CERCA not in chi and ALTRO not in chi)
    t = DETTO[0][1] if DETTO else ""
    prova("il testo: chi cerca cosa, il budget coi puntini, il deposito di garanzia",
          [True, True, True],
          ["Qualcuno cerca: <b>Cerco un buono Amazon da 50 €</b>" in t,
           "fino a 55.000 sats" in t, "deposito di garanzia" in t])
    prova("il tasto «Offri» apre la richiesta", ("Offri", f"cerco_{rid}"),
          (DETTO[0][2][0], DETTO[0][2][1].rsplit("startapp=", 1)[-1])
          if DETTO and DETTO[0][2] else None)
    prova("...e li conta", ([(5,)], 5),
          (righe("SELECT avvisati FROM richieste WHERE id=?", rid),
           len(righe("SELECT tg_id FROM richieste_avvisati WHERE richiesta_id=?", rid))))
    DETTO.clear()
    banco.chiama(S._avvisa_venditori_richiesta, rid)
    prova("un secondo giro non riavvisa nessuno dei cinque", set(),
          set(chi) & {d[0] for d in DETTO})

    print("\n[3b) chi le ha chieste dal cassetto Avvisi]")
    # (26 nov 2026) «🙋 Avvisami delle nuove richieste di Cerco»: 401 tutte
    # le categorie, 402 solo Libri, 403 tutte ma «🔕», 404 spento
    con = S.db()
    for tg, on, cat in ((401, 1, ""), (402, 1, "|Libri|"), (403, 1, ""), (404, 0, "")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id, nome, negozio, registrato, "
                    "avvisi_richieste, avvisi_mercatino_categorie) VALUES(?,?,?,?,?,?)",
                    (tg, f"U{tg}", f"neg{tg}", ora, on, cat))
    con.execute("INSERT OR IGNORE INTO richieste_muti(tg_id, creato) VALUES(403, ?)", (ora,))
    con.commit()
    con.close()
    def interruttore(chi, attivo):
        banco.come(chi)

        async def leggi(_req):
            return {"attivo": attivo}
        S.leggi_json = leggi
        return banco.chiama(S.scegli_avvisi_richieste, None, "", "")
    prova("l'interruttore si accende dalla sua rotta", {"ok": True, "avvisi_richieste": True},
          interruttore(404, True))
    interruttore(404, False)
    prova("...e si spegne", [(0,)], righe("SELECT avvisi_richieste FROM utenti WHERE tg_id=404"))
    DETTO.clear()
    rb = crea(112, {"testo": "Cerco un buono Amazon da 20 €", "categoria": CAT})
    a_chi = {d[0] for d in DETTO}
    prova("l'avviso arriva a chi l'ha acceso con tutte le categorie, col tasto «Offri»",
          (True, "Offri", f"cerco_{rb.get('id')}"),
          next(((True, d[2][0], d[2][1].rsplit("startapp=", 1)[-1])
                for d in DETTO if d[0] == 401), None))
    prova("...mai a chi vuole un'altra categoria, a chi ha «🔕», a chi l'ha spento",
          set(), a_chi & {402, 403, 404})
    prova("...e conta fra gli avvisati, col tetto dei tre al giorno", True,
          (401,) in righe("SELECT tg_id FROM richieste_avvisati WHERE richiesta_id=?",
                          rb.get("id")))

    print("\n[4) i tetti]")
    for altro in (112, 113, 114):
        crea(altro, {"testo": f"buono Amazon numero {altro}", "categoria": CAT})
    conti = righe("SELECT tg_id, COUNT(*) FROM richieste_avvisati WHERE creato>? "
                  "GROUP BY tg_id", ora - 86400)
    prova("nessun venditore riceve piu' di 3 avvisi in 24 ore", True,
          all(n <= 3 for _, n in conti))
    prova("budget in euro storto", 400,
          _errore(lambda: crea(CERCA, {"testo": "un buono", "categoria": CAT,
                                       "budget_valuta": "eur", "budget_eur": -5}))[0])
    # (26 nov 2026) il budget in euro e la durata a scelta
    r2 = crea(CERCA, {"testo": "un buono carburante", "categoria": CAT,
                      "budget_valuta": "eur", "budget_eur": "50.499", "giorni": 60})
    prima = len(MODERATI)
    S.RICHIESTE_AVVISO_MODERATORI = False
    r3 = crea(CERCA, {"testo": "un voucher Ryanair", "categoria": CAT, "giorni": 7})
    S.RICHIESTE_AVVISO_MODERATORI = True
    prova("a leva spenta i moderatori non sono avvisati", prima, len(MODERATI))
    prova("...e il testo dell'utente arriva scappato, coi suoi giorni",
          [True, True], [any("Dura 60 giorni" in t for t, _, _ in MODERATI),
                         all("<b>Nuova" in t and t.count("<b>") == 1 for t, _, _ in MODERATI)])
    prova("in euro: i sats a zero, gli euro coi centesimi, 60 giorni come scelto",
          [(0, 50.5, 60 * 86400)],
          righe("SELECT budget_sats, budget_eur, scade - creato FROM richieste WHERE id=?",
                r2.get("id")))
    prova("...e il gemello cerca col tetto in euro", [(0, 50.5)],
          righe("SELECT prezzo_max_sats, prezzo_max_eur FROM avvisi_ricerca WHERE id="
                "(SELECT avviso_id FROM richieste WHERE id=?)", r2.get("id")))
    prova("una durata fuori elenco torna a 30 giorni", [(30 * 86400,)],
          righe("SELECT scade - creato FROM richieste WHERE id=?", r3.get("id")))
    prova("la bacheca dice le durate e il budget in euro", ([30, 60, 90], 50.5),
          (lista(CERCA).get("durate"),
           next((v["budget_eur"] for v in lista(CERCA)["richieste"]
                 if v["id"] == r2.get("id")), None)))
    prova("l'avviso in euro: la virgola e il simbolo", "Budget: fino a 50,50 €",
          S._fmt_eur(50.5) and f"Budget: fino a {S._fmt_eur(50.5)} €")
    prova("la quarta richiesta aperta no", 400,
          _errore(lambda: crea(CERCA, {"testo": "un buono Zalando", "categoria": CAT}))[0])

    print("\n[5) la bacheca]")
    b = lista(CERCA)
    prova("le mie in testa, segnate come mie", [True, True, True],
          [v["mia"] for v in b["richieste"][:3]])
    prova("...e le altre dopo", True, all(not v["mia"] for v in b["richieste"][3:]))
    b2 = lista(VENDITORI[0])
    prova("chi vende vede la richiesta, senza la lista delle offerte", (False, False),
          next(((v["mia"], "annunci" in v) for v in b2["richieste"] if v["id"] == rid), None))
    # (3 dic 2026, Andrea: «possibilità di contattare… la foto») il volto
    # di chi cerca: sulle richieste degli altri si', sulle proprie no; i
    # canali sono quelli che mostra sui suoi annunci (username se c'e')
    con = S.db()
    con.execute("UPDATE utenti SET username='cerca_tg' WHERE tg_id=?", (CERCA,))
    con.commit()
    con.close()
    b2 = lista(VENDITORI[0])
    v2 = next((v for v in b2["richieste"] if v["id"] == rid), {})
    chi = v2.get("chi") or {}
    prova("chi vende vede il volto di chi cerca: nome, negozio, Telegram",
          (f"U{CERCA}", f"neg{CERCA}", "cerca_tg", ""),
          (chi.get("nome"), chi.get("negozio"), chi.get("telegram"), chi.get("npub")))
    prova("...e chi cerca, sulle sue, non vede se stesso", [False, False, False],
          ["chi" in v for v in lista(CERCA)["richieste"] if v["mia"]])

    print("\n[6) l'offerta]")
    aid = righe("SELECT id FROM annunci WHERE venditore_id=?", VENDITORI[0])[0][0]
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid, VENDITORI[0], True)
    prova("si lega", [(rid, aid, VENDITORI[0])],
          righe("SELECT richiesta_id, annuncio_id, tg_id FROM richieste_offerte"))
    prova("chi cerca e' avvisato, col tasto che apre l'annuncio",
          (CERCA, True, "Apri l'annuncio"),
          (DETTO[0][0], "C'è un'offerta per la tua richiesta" in DETTO[0][1],
           DETTO[0][2][0]) if DETTO else None)
    mia = next(v for v in lista(CERCA)["richieste"] if v["id"] == rid)
    prova("nella sua bacheca: l'offerta e il conto", ([aid], 1),
          ([a["id"] for a in mia.get("annunci", [])], mia["offerte"]))
    # (4 dic 2026, cantiere prova-tor) la scheda Ordini chiede se le
    # proprie richieste hanno offerte: i due numeri, solo a chi cerca
    def offerte_mie(chi):
        banco.come(chi)
        return banco.chiama(S.offerte_alle_mie_richieste, "", "")
    prova("/api/richieste/offerte-mie: a chi cerca una offerta e la sua "
          "richiesta; a chi ha offerto niente",
          ({"n": 1, "richiesta": rid}, {"n": 0, "richiesta": 0}),
          (offerte_mie(CERCA), offerte_mie(VENDITORI[0])))
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid, CERCA, True)
    prova("mai un'offerta a se stessi", (1, 0),
          (len(righe("SELECT 1 FROM richieste_offerte")), len(DETTO)))
    banco.chiama(S.collega_offerta_richiesta, "x", aid, VENDITORI[1], True)
    prova("un id storto non fa niente (e non alza)", 1,
          len(righe("SELECT 1 FROM richieste_offerte")))
    con = S.db()
    con.execute("UPDATE annunci SET titolo='<b>Buono</b>' WHERE id=?", (aid,))
    con.commit()
    con.close()
    DETTO.clear()
    aid2 = righe("SELECT id FROM annunci WHERE venditore_id=?", VENDITORI[1])[0][0]
    con = S.db()
    con.execute("UPDATE annunci SET titolo='<b>Buono</b>' WHERE id=?", (aid2,))
    con.commit()
    con.close()
    banco.chiama(S.collega_offerta_richiesta, rid, aid2, VENDITORI[1], True)
    prova("il titolo del venditore arriva scappato", True,
          bool(DETTO) and "&lt;b&gt;Buono&lt;/b&gt;" in DETTO[0][1])
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid2, VENDITORI[1], False)
    prova("in revisione si lega senza avviso", 0, len(DETTO))
    # (7 dic 2026 sera, il velo 18+ copre solo la foto) un'offerta per
    # adulti porta il titolo vero nell'avviso, come tutte, e anche dopo il
    # «Togli il 18+» del moderatore
    con = S.db()
    con.execute("UPDATE annunci SET titolo='Dildo nuovo' WHERE id=?", (aid2,))
    con.commit()
    con.close()
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid2, VENDITORI[1], True)
    prova("offerta 18+: l'avviso dice il titolo vero, mai un titolo finto",
          (False, True), (bool(DETTO) and "Articolo per adulti" in DETTO[0][1],
                          bool(DETTO) and "<b>Dildo nuovo</b>" in DETTO[0][1]))
    con = S.db()
    con.execute("UPDATE annunci SET adulti_moderatore=0 WHERE id=?", (aid2,))
    con.commit()
    con.close()
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid2, VENDITORI[1], True)
    prova("...e col «Togli il 18+» del moderatore resta il titolo", True,
          bool(DETTO) and "<b>Dildo nuovo</b>" in DETTO[0][1])
    con = S.db()
    con.execute("UPDATE annunci SET titolo='<b>Buono</b>', adulti_moderatore=-1 "
                "WHERE id=?", (aid2,))
    con.commit()
    con.close()

    # (4 dic 2026) con le richieste vere: l'anonimo le vede tutte, nessuna
    # «sua», col volto di chi cerca come chiunque altro, e niente «🔕»
    _vista = anonimo()
    _qui = [v for v in _vista["richieste"] if v["id"] == rid]
    prova("senza login: la richiesta c'e', non e' «mia», niente «🔕»",
          (1, False, False), (len(_qui), _qui[0]["mia"] if _qui else None,
                              _vista["muto"]))
    banco.come(CERCA)

    print("\n[7) chiudere e scadere]")
    avviso = righe("SELECT avviso_id FROM richieste WHERE id=?", rid)[0][0]
    banco.come(VENDITORI[0])
    prova("chiude solo chi l'ha scritta", 404,
          _errore(lambda: banco.chiama(S.chiudi_richiesta, rid, "", ""))[0])
    banco.come(CERCA)
    banco.chiama(S.chiudi_richiesta, rid, "", "")
    prova("chiusa, e il suo avviso di ricerca se ne va", ([("chiusa",)], []),
          (righe("SELECT stato FROM richieste WHERE id=?", rid),
           righe("SELECT id FROM avvisi_ricerca WHERE id=?", avviso)))
    prova("...e sparisce dalla bacheca", False,
          any(v["id"] == rid for v in lista(CERCA)["richieste"]))
    DETTO.clear()
    banco.chiama(S.collega_offerta_richiesta, rid, aid, VENDITORI[2], True)
    prova("a richiesta chiusa niente offerte nuove", 0, len(DETTO))
    vecchia = righe("SELECT id, avviso_id FROM richieste WHERE tg_id=? AND "
                    "stato='aperta' ORDER BY id LIMIT 1", CERCA)[0]
    con = S.db()
    con.execute("UPDATE richieste SET scade=? WHERE id=?", (ora - 1, vecchia[0]))
    con.commit()
    con.close()
    lista(CERCA)
    prova("la scaduta si chiude da sola alla lettura, col suo gemello",
          ([("chiusa",)], []),
          (righe("SELECT stato FROM richieste WHERE id=?", vecchia[0]),
           righe("SELECT id FROM avvisi_ricerca WHERE id=?", vecchia[1] or -1)))

    print("\n[8) «🔕»]")
    banco.come(VENDITORI[0])
    banco.chiama(S.muto_richieste, None, "", "", corpo={"muto": True})
    prova("la bacheca lo ricorda", True, lista(VENDITORI[0])["muto"])
    con = S.db()
    cand = S._candidati_richiesta(con, {"id": 0, "tg_id": CERCA,
                                        "testo": "buono Amazon",
                                        "categoria": CAT})
    con.close()
    prova("...e non e' piu' fra i candidati", False,
          VENDITORI[0] in [c["tg_id"] for c in cand])
    banco.come(VENDITORI[0])
    banco.chiama(S.muto_richieste, None, "", "", corpo={"muto": False})
    prova("riacceso torna", False, lista(VENDITORI[0])["muto"])

    print("\n[9) la moderazione AI spenta]")
    chiamate = []

    class _Ai:
        class messages:
            @staticmethod
            def create(**kw):
                chiamate.append(kw)
                raise RuntimeError("non doveva chiamare")
    S.ai, S.ANTHROPIC_API_KEY = _Ai, "sk-finta"
    prova("di serie e' spenta", False, S.MODERAZIONE_AI)
    prova("...e moderazione_ai non chiama niente", (None, 0),
          (asyncio.run(S.moderazione_ai("un armadio", "")), len(chiamate)))
    prova("...ne' il lotto", ({}, 0),
          (asyncio.run(S.moderazione_ai_lotto([{"id": 1, "titolo": "x",
                                                "descrizione": ""}])), len(chiamate)))

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
