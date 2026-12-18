# -*- coding: utf-8 -*-
"""
IL COLLAUDO DI ₿RUM ₿RUM IN CITTA': le consegne di oggi (17 dic 2026).

L'idea di mauro P («delivery per città»), dentro ₿rum ₿rum come chiesto
da Andrea: chi porta scrive la sua zona e dice «🟢 Sono in giro», alla
cassa c'e' «🚗 ₿rum ₿rum · oggi», chi vende preme «📦 È pronto», la
corsa la prende il primo che paga la cauzione, e se nessuno la porta
l'ordine passa alla consegna a mano coi sats della corsa che tornano.
Le domande:

  · I GIUDICI PURI: la zona copre il punto, la misura, il prezzo a corsa;
  · IL CANCELLO: leva spenta = 404; «solo moderatori» = 404 agli altri;
  · LA ZONA: comune vero, indirizzo Lightning, km e prezzo nei limiti;
    «in giro» solo con una zona;
  · LA CASSA: la via c'e' solo con qualcuno in giro nella citta' di chi
    vende; compra la chiude con l'indirizzo (fuori zona = no), col prezzo
    del piu' economico, e l'ordine e' «in citta'»;
  · LA CORSA: «È pronto» la manda a chi e' in giro; il primo che la
    prende ha la fattura, il secondo un 409; pagata, il pacco parte col
    codice di sempre, e l'indirizzo di ritiro lo legge solo lui;
  · IL RITIRO lo firma chi compra (regola 5) e la corsa esce a chi porta;
  · LA CONSEGNA A MANO (scelta A): nessuno in giro, nessuno la prende in
    20 minuti, «È pronto» mai premuto, chi vende che la porta lui — e
    allora i sats della corsa tornano a chi compra; un corriere no;
  · LA CORSA LASCIATA (cauzione non pagata) torna agli altri, e finiti
    i giri va a mano.
  · LE CURE DELLA REVISIONE (17 dic 2026 sera): la via di chi vende solo
    con «📍 Sto arrivando» (prima la zona); chi lascia la corsa dopo la
    via, o non passa in un'ora, lascia il 20% della cauzione a chi vende
    (decisione di Andrea), mezz'ora di grazia dal tasto; passata a mano,
    il corriere si' (i sats della corsa restano a chi vende); l'avviso a
    chi vende solo dalle 8 alle 20 di Roma.
  · LA SECONDA REVISIONE (17 dic sera): il 20% va a chi vende SOLO se,
    dopo «Sto arrivando», ha premuto «📤 Consegno» e il pacco non e'
    stato preso; senza (assente, finto, «Consegno» prima) la cauzione
    torna intera. Chi compra sa che arriva col corriere. ₿rum aperto a
    tutti di serie (BRUM_BRUM_SOLO_ADMIN False nel codice).

Riusa il banco di `collaudo_brum_brum` (config di cartone, fatture e
pagamenti finti, relay simulati): NON TOCCA NIENTE DI VERO.

USO:  python collaudo_brum_citta.py
"""

import asyncio
import json
import sys
import time

import collaudo_brum_brum as B

prova, come, esegui, rifiuto, riga, tutte = (
    B.prova, B.come, B.esegui, B.rifiuto, B.riga, B.tutte)

IND_VERONA = {"nome": "Mario Rossi", "via": "Via Mazzini 3", "cap": "37121",
              "citta": "Verona", "provincia": "VR", "telefono": "3330000000"}
IND_ROMA = {"nome": "Mario Rossi", "via": "Via del Corso 1", "cap": "00186",
            "citta": "Roma", "provincia": "RM", "telefono": "3330000000"}


def S():
    return B.SRV


def _annuncio(consegna="entrambe", zona="Verona (VR)", **k):
    con = S().db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione,"
        "spedizione_sats) VALUES(222,'Lampada','desc',100000,'Altro',?,"
        "'attivo',1,?,5,'sats','buono',5000)", (zona, consegna))
    aid = cur.lastrowid
    for c, v in k.items():
        con.execute(f"UPDATE annunci SET {c}=? WHERE id=?", (v, aid))
    con.commit()
    con.close()
    return aid


def _ordine_citta(sped=3000, ind=None):
    """Un ordine in citta' gia' pagato (locked): Verona → Verona."""
    aid = _annuncio()
    con = S().db()
    blob = S()._cifra_contenuto(json.dumps(ind or IND_VERONA))
    adesso = int(time.time())
    cur = con.execute(
        "INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
        "prezzo_sats, stato, payment_hash, consegna_scelta, spedizione_sats, "
        "protezione_sats, cassaforte, indirizzo, via_punto, creato, "
        "aggiornato, brum_citta) VALUES(?,111,222,?,'locked',?,'spedizione',"
        "?,0,'nodo',?,0,?,?,1)",
        (aid, 100000 + sped, f"hc{aid}", sped, blob, adesso, adesso))
    oid = cur.lastrowid
    con.commit()
    con.close()
    return oid


def _zona(tg, comune="Verona", raggio=5, fisso=300, misura="medio", **k):
    come(tg)
    return esegui(S().brum_citta_zona, None, corpo={
        "comune": comune, "raggio_km": raggio, "fisso_cent": fisso,
        "misura": misura, **k})


def _giro(tg, minuti=120):
    come(tg)
    return esegui(S().brum_citta_giro, None, corpo={"minuti": minuti})


def _pronto(oid, dove="Via Roma 10, citofono Rossi", misura="piccolo"):
    come(222)
    return esegui(S().brum_citta_pronto, oid, None,
                  corpo={"dove": dove, "misura": misura})


def _pacco(oid):
    return riga("SELECT * FROM brum_pacchi WHERE ordine_id=? AND "
                "stato<>'annullato' ORDER BY id DESC", oid)


def _a_mano(oid):
    return riga("SELECT brum_citta FROM ordini WHERE id=?", oid)["brum_citta"]


def _tutti_fuori_giro():
    con = S().db()
    con.execute("UPDATE brum_citta SET in_giro_fino=0")
    con.commit()
    con.close()


# ------------------------------ LE SEZIONI ------------------------------

def puri():
    """I giudici puri: zona, misura, prezzo"""
    v = S().coordinate_da_zona("Verona")
    z = {"lat": v[0], "lon": v[1], "raggio_km": 5}
    prova("la zona copre la sua citta'", True, S().brum_citta_copre(z, *v))
    prova("...non Roma", False,
          S().brum_citta_copre(z, *S().coordinate_da_zona("Roma")))
    prova("una zona senza coordinate non copre niente", False,
          S().brum_citta_copre({"lat": 0, "lon": 0, "raggio_km": 5}, *v))
    prova("chi porta «grande» porta il piccolo, non il contrario",
          (True, False), (S().brum_citta_misura_ok("grande", "piccolo"),
                          S().brum_citta_misura_ok("piccolo", "grande")))
    prova("3 € a corsa, 1 € = 1.000 sats: 3.000 sats", 3000,
          S().brum_citta_prezzo({"fisso_cent": 300}, 100_000.0))
    prova("senza cambio il prezzo non si legge", 0,
          S().brum_citta_prezzo({"fisso_cent": 300}, 0))
    rif = []
    for f in (50, 2050, 325, "x"):
        try:
            S().brum_citta_fisso_letto({"fisso_cent": f})
            rif.append(None)
        except Exception as e:
            rif.append(getattr(e, "status_code", None))
    prova("prezzo a corsa fuori da 1-20 € o non a passi di 50: no",
          [400, 400, 400, 400], rif)
    prova("...dentro si'", 350, S().brum_citta_fisso_letto({"fisso_cent": 350}))


def cancello():
    """Il cancello: le leve e «solo moderatori»"""
    S().BRUM_CITTA_SOLO_ADMIN = True
    come(301)
    prova("solo moderatori: chi non lo e' non salva la zona", 404,
          rifiuto(S().brum_citta_zona, None, corpo={"comune": "Verona"})[0])
    prova("...e nello stato non vede «In città»", (False, []),
          (lambda r: (r["citta_ammessa"], r["corse"]))(
              esegui(S().brum_stato)))
    come(999)
    prova("il moderatore la vede", True,
          esegui(S().brum_stato)["citta_ammessa"])
    S().BRUM_CITTA_SOLO_ADMIN = False
    S().BRUM_CITTA_ATTIVO = False
    come(301)
    prova("leva spenta: 404 a tutti", 404,
          rifiuto(S().brum_citta_giro, None, corpo={"minuti": 60})[0])
    S().BRUM_CITTA_ATTIVO = True
    S().BRUM_BRUM_SOLO_ADMIN = True
    prova("₿rum solo moderatori: anche la citta'", False,
          S().brum_citta_ammesso(301))
    S().BRUM_BRUM_SOLO_ADMIN = False
    prova("tutto acceso: chiunque", True, S().brum_citta_ammesso(301))


def zona():
    """La zona di chi porta e «Sono in giro»"""
    come(301)
    prova("in giro senza una zona: no", 400,
          rifiuto(S().brum_citta_giro, None, corpo={"minuti": 60})[0])
    prova("una citta' che non esiste: no", 400,
          rifiuto(S().brum_citta_zona, None, corpo={
              "comune": "Paperopoli", "raggio_km": 5,
              "fisso_cent": 300})[0])
    prova("i km oltre il tetto: no", 400,
          rifiuto(S().brum_citta_zona, None, corpo={
              "comune": "Verona", "raggio_km": 40, "fisso_cent": 300})[0])
    come(303)
    prova("senza indirizzo Lightning: no, e lo dice", (400, True),
          (lambda r: (r[0], "indirizzo Lightning" in r[1]))(rifiuto(
              S().brum_citta_zona, None, corpo={
                  "comune": "Verona", "raggio_km": 5, "fisso_cent": 300})))
    r = _zona(301)
    prova("Ada salva Verona, 5 km, 3 €", ("Verona", 5, 300, 0),
          (r["citta"]["citta"], r["citta"]["raggio_km"],
           r["citta"]["fisso_cent"], r["citta"]["in_giro_fino"]))
    r = _zona(301, fisso=250)
    prova("salvarla di nuovo la cambia, una riga sola", (250, 1),
          (r["citta"]["fisso_cent"],
           riga("SELECT COUNT(*) AS n FROM brum_citta WHERE tg_id=301")["n"]))
    prova("piu' di 12 ore in giro: no", 400,
          rifiuto(S().brum_citta_giro, None, corpo={"minuti": 13 * 60})[0])
    r = _giro(301, 120)
    prova("«🟢 Sono in giro per 2 ore»", True,
          r["citta"]["in_giro_fino"] > time.time() + 100 * 60)
    r = _giro(301, 0)
    prova("«⚪ Non sono più in giro»", 0, r["citta"]["in_giro_fino"])
    # Bea a 4 €, Ada a 2,50: alla cassa vince Ada
    _zona(302, fisso=400)


def cassa():
    """La cassa: la via di oggi, il prezzo, l'indirizzo"""
    aid = _annuncio()
    _tutti_fuori_giro()
    come(111)
    vie = esegui(S().preventivo_ordine, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione"})
    prova("nessuno in giro: la via di oggi non c'e'", [],
          [v for v in vie.get("strade") or [] if v.get("via") == "brum"])
    _giro(301)
    _giro(302)
    S()._cambio_cache["valori"]["eur"] = 100_000.0
    S()._cambio_cache["quando"] = time.time()
    come(111)
    vie = esegui(S().preventivo_ordine, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione"})
    b = [v for v in vie.get("strade") or [] if v.get("via") == "brum"]
    prova("in giro in due: la via c'e', col prezzo del piu' economico",
          (1, 2500, 2.5, 2), (len(b), (b or [{}])[0].get("spedizione_sats"),
                              (b or [{}])[0].get("spedizione_eur"),
                              (b or [{}])[0].get("quanti")))
    S().BRUM_CITTA_SOLO_ADMIN = True
    vie = esegui(S().preventivo_ordine, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione"})
    prova("solo moderatori: chi compra non la vede alla cassa", [],
          [v for v in vie.get("strade") or [] if v.get("via") == "brum"])
    S().BRUM_CITTA_SOLO_ADMIN = False
    come(111)
    r = rifiuto(S().compra, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione",
        "spedizione_via": "brum", "indirizzo": IND_ROMA})
    prova("compra con un indirizzo a Roma: nessuno ci arriva, e lo dice",
          (400, True), (r[0], "nessuno di ₿rum ₿rum" in r[1]))
    r = rifiuto(S().compra, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione",
        "spedizione_via": "brum"})
    prova("senza indirizzo: no", 400, r[0])
    r = rifiuto(S().compra, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione",
        "spedizione_via": "brum", "metodo": "onchain",
        "indirizzo": IND_VERONA})
    prova("on-chain: no (la corsa e' di oggi, si paga in Lightning)", 400,
          r[0])
    asta = _annuncio(asta_base_sats=1000)
    r = rifiuto(S().compra, None, "", "", corpo={
        "annuncio_id": asta, "consegna": "spedizione",
        "spedizione_via": "brum", "indirizzo": IND_VERONA})
    prova("un'asta non va in citta'", 400, r[0])
    r = esegui(S().compra, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione",
        "spedizione_via": "brum", "indirizzo": IND_VERONA})
    o = riga("SELECT * FROM ordini WHERE id=?", r["ordine_id"])
    prova("compra a Verona: l'ordine e' in citta', la corsa costa 2.500",
          (1, 2500, 102500, "spedizione"),
          (o["brum_citta"], o["spedizione_sats"], o["prezzo_sats"],
           o["consegna_scelta"]))
    mano = _annuncio(consegna="ritiro")
    prova("un annuncio solo a mano no (la sua cassa non spedisce)", True,
          bool(S()._brum_citta_annuncio_no(
              riga("SELECT * FROM annunci WHERE id=?", mano))))
    S().BRUM_CITTA_SOLO_ADMIN = True
    r = rifiuto(S().compra, None, "", "", corpo={
        "annuncio_id": aid, "consegna": "spedizione",
        "spedizione_via": "brum", "indirizzo": IND_VERONA})
    prova("solo moderatori: chi compra non passa", 400, r[0])
    S().BRUM_CITTA_SOLO_ADMIN = False


def corsa():
    """La corsa: È pronto, la prende il primo, il ritiro firmato"""
    global OID
    OID = oid = _ordine_citta(sped=3000)
    _giro(301)
    _giro(302)
    B.DETTI.clear()
    con = S().db()
    avvisi = S()._brum_citta_ronda(con, int(time.time()))
    con.commit()
    con.close()
    prova("pagato: chi vende sa che deve preparare il pacco", True,
          any(a[0] == 222 and "È pronto" in a[1] for a in avvisi))
    con = S().db()
    prova("...una volta sola", [],
          [a for a in S()._brum_citta_ronda(con, int(time.time()))
           if a[0] == 222])
    con.close()
    come(111)
    prova("«È pronto» lo preme solo chi vende", 400,
          rifiuto(S().brum_citta_pronto, oid, None,
                  corpo={"dove": "Via Roma 10"})[0])
    come(222)
    prova("senza dire dove passare: no", 400,
          rifiuto(S().brum_citta_pronto, oid, None, corpo={"dove": "x"})[0])
    B.DETTI.clear()
    r = _pronto(oid)
    p = _pacco(oid)
    prova("è pronto: la corsa va solo ad Ada (Bea chiede 4 €, piu' "
          "di quel che chi compra ha pagato)", (False, 1, "cerca", 1, {301}),
          (r["a_mano"], r["rider"], p["stato"], p["citta"],
           {c for c, t in B.DETTI if "corsa in città" in t}))
    prova("...la corsa e' quella pagata, la cauzione il valore",
          (3000, 100000), (p["premio_sats"], p["valore_sats"]))
    prova("chiamarlo due volte: no", 400,
          rifiuto(S().brum_citta_pronto, oid, None,
                  corpo={"dove": "Via Roma 10"})[0])
    come(301)
    corse = esegui(S().brum_stato)["corse"]
    prova("Ada la vede fra le corse, senza indirizzi", (1, "Verona", False),
          (len(corse), corse[0]["a"] if corse else "",
           "ritiro" in (corse[0] if corse else {})))
    r = esegui(S().brum_citta_prendo, p["id"], None)
    prova("Ada la prende: la fattura della cauzione", (True, 100000),
          (bool(r.get("fattura")), r.get("cauzione_sats")))
    _zona(302, fisso=250)
    come(302)
    prova("Bea abbassa il prezzo ma arriva seconda: 409", 409,
          rifiuto(S().brum_citta_prendo, p["id"], None)[0])
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=?", p["id"])
    B.FATTURE_PAGATE.add(s["cauz_hash"])
    B.DETTI.clear()
    avvisi = asyncio.run(S()._brum_guarda_cauzione(s["id"]))
    prova("cauzione pagata: il salto e' garantito", "garantito",
          riga("SELECT stato FROM brum_salti WHERE id=?", s["id"])["stato"])
    prova("...e chi vende sa che arriva qualcuno", True,
          any(a[0] == 222 for a in avvisi if isinstance(a[0], int)))
    come(301)
    inc = esegui(S().brum_stato)["incarichi"][0]
    prova("Ada, con la cauzione pagata, vede la zona ma non ancora la via "
          "(revisione)", (True, False, None, 20000),
          (inc.get("citta"), inc.get("svelato"), inc.get("ritiro"),
           inc.get("trattenuta_sats")))
    B.DETTI.clear()
    r = esegui(S().brum_citta_arrivo, s["id"])
    prova("«📍 Sto arrivando»: Ada legge dove passare",
          "Via Roma 10, citofono Rossi", r.get("ritiro"))
    prova("...e chi vende sa che sta arrivando", True,
          any(c == 222 and "sta arrivando" in t for c, t in B.DETTI))
    B.DETTI.clear()
    esegui(S().brum_citta_arrivo, s["id"])
    prova("...premuto due volte, chi vende lo sa una volta", [],
          [t for c, t in B.DETTI if c == 222])
    inc = esegui(S().brum_stato)["incarichi"][0]
    prova("...la via resta nel suo incarico, l'indirizzo di chi compra no",
          (True, "Via Roma 10, citofono Rossi", None),
          (inc.get("svelato"), inc.get("ritiro"), inc.get("indirizzo")))
    come(222)
    v = esegui(S().brum_ordine, oid)
    prova("chi vende vede la corsa presa nel suo ordine", True,
          bool((v.get("pacco") or {}).get("citta")))
    codice = p["codice"]
    r = B._consegno(222, s["n"], codice)
    B.DETTI.clear()
    B._ricevo(301, s["n"], r["codice_passaggio"], codice)
    o = riga("SELECT * FROM ordini WHERE id=?", oid)
    prova("passato di mano: l'ordine e' spedito con ₿rum ₿rum",
          ("shipped", "₿rum ₿rum"), (o["stato"], o["corriere"]))
    prova("chi compra sa che arriva oggi", True,
          any(c == 111 and "oggi" in t for c, t in B.DETTI))
    come(301)
    inc = esegui(S().brum_stato)["incarichi"][0]
    prova("col pacco in mano Ada legge l'indirizzo di chi compra (e il "
          "posto del ritiro non serve piu')", ("Via Mazzini 3", None),
          ((inc.get("indirizzo") or {}).get("via"), inc.get("ritiro")))
    sfida = esegui(S().brum_sfida, codice)["sfida"]
    come(111)
    ev = B.firma(111, S().KIND_BRUM_RITIRO,
                 [["brum", S().brum_hash(codice)], ["sfida", sfida]])
    B.PAGATI.clear()
    esegui(S().brum_ritiro, None, corpo={"sfida": sfida, "evento": ev})
    o = riga("SELECT * FROM ordini WHERE id=?", oid)
    prova("ritirato con la firma di chi compra: consegnato (regola 5)",
          "delivered", o["stato"])
    prova("ad Ada escono la corsa e la cauzione", (3000, 100000),
          (B._soldi("brum_quota", 301, oid),
           B._soldi("brum_cauzione", 301)))
    prova("chi vende incassera' gli articoli e basta", 100000,
          S().netto_ordine(o))


def a_mano():
    """La consegna a mano: quando nessuno la porta"""
    # 1) nessuno in giro quando chi vende preme «È pronto»
    oid = _ordine_citta()
    _tutti_fuori_giro()
    B.DETTI.clear()
    r = _pronto(oid)
    prova("nessuno in giro: subito a mano", (True, 2),
          (r["a_mano"], _a_mano(oid)))
    prova("...e lo sanno tutti e due", {111, 222},
          {c for c, _t in B.DETTI})
    o = dict(riga("SELECT * FROM ordini WHERE id=?", oid))
    o["corriere"] = S().CORRIERE_A_MANO
    o["stato"] = "confirmed"
    prova("chiuso a mano, i 3.000 della corsa tornano a chi compra", 3000,
          S().spedizione_a_mano(o))
    # 2) nessuno la prende in 20 minuti
    _giro(301)
    oid = _ordine_citta()
    _pronto(oid)
    p = _pacco(oid)
    con = S().db()
    con.execute("UPDATE brum_pacchi SET citta_aperta_il=? WHERE id=?",
                (int(time.time()) - 21 * 60, p["id"]))
    con.commit()
    con.close()
    come(301)
    prova("dopo 20 minuti non la vede piu' nessuno", 409,
          rifiuto(S().brum_citta_prendo, p["id"], None)[0])
    asyncio.run(S()._brum_ronda())
    prova("la ronda la passa a mano, il pacco e' annullato",
          (2, "annullato"), (_a_mano(oid), riga(
              "SELECT stato FROM brum_pacchi WHERE id=?", p["id"])["stato"]))
    # 3) «È pronto» mai premuto in 2 ore
    oid = _ordine_citta()
    con = S().db()
    con.execute("UPDATE ordini SET brum_citta_avvisato=? WHERE id=?",
                (int(time.time()) - 3 * 3600, oid))
    con.commit()
    con.close()
    asyncio.run(S()._brum_ronda())
    prova("«È pronto» mai premuto in 2 ore: a mano", 2, _a_mano(oid))
    # 4) chi vende sceglie di portarlo lui
    oid = _ordine_citta()
    _pronto(oid)
    come(111)
    prova("«Lo consegno io» lo preme solo chi vende", 400,
          rifiuto(S().brum_citta_lo_porto_io, oid, None)[0])
    come(222)
    esegui(S().brum_citta_lo_porto_io, oid, None)
    prova("chi vende lo porta lui: a mano, la corsa annullata",
          (2, None), (_a_mano(oid), _pacco(oid)))
    prova("...una volta sola", 400,
          rifiuto(S().brum_citta_lo_porto_io, oid, None)[0])
    # il CAS 1 → 2: due strade che arrivano insieme (la ronda e il tasto)
    # mandano gli avvisi una volta sola
    oid = _ordine_citta()
    con = S().db()
    o = con.execute("SELECT * FROM ordini WHERE id=?", (oid,)).fetchone()
    primo = S()._brum_citta_a_mano(con, o, int(time.time()))
    secondo = S()._brum_citta_a_mano(con, o, int(time.time()))
    con.commit()
    con.close()
    prova("il passaggio a mano scrive e avvisa una volta sola", (2, 0),
          (len(primo), len(secondo)))


def lasciata():
    """La corsa lasciata torna agli altri, poi a mano"""
    _giro(301)
    _giro(302)
    oid = _ordine_citta(sped=4000)
    _pronto(oid)
    p = _pacco(oid)
    come(301)
    esegui(S().brum_citta_prendo, p["id"], None)
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=?", p["id"])
    con = S().db()
    con.execute("UPDATE brum_salti SET accettato_il=? WHERE id=?",
                (int(time.time()) - 15 * 60, s["id"]))
    con.commit()
    con.close()
    B.DETTI.clear()
    asyncio.run(S()._brum_ronda())
    p = riga("SELECT * FROM brum_pacchi WHERE id=?", p["id"])
    prova("cauzione mai pagata: la corsa torna libera, al giro 1",
          ("cerca", 0, 1), (p["stato"], p["citta_driver"], p["citta_giri"]))
    prova("...Ada lo sa, e la corsa arriva solo a Bea",
          (True, {302}), (any(c == 301 and "passata a un altro" in t
                              for c, t in B.DETTI),
                          {c for c, t in B.DETTI if "corsa in città" in t}))
    come(301)
    prova("chi l'ha lasciata non la riprende", 400,
          rifiuto(S().brum_citta_prendo, p["id"], None)[0])
    come(302)
    esegui(S().brum_citta_prendo, p["id"], None)
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=? AND driver_id=302",
             p["id"])
    con = S().db()
    con.execute("UPDATE brum_salti SET accettato_il=? WHERE id=?",
                (int(time.time()) - 15 * 60, s["id"]))
    con.commit()
    con.close()
    asyncio.run(S()._brum_ronda())
    prova("lasciata anche da Bea, nessun altro: a mano", 2, _a_mano(oid))


def presa_doppia():
    """Audit 18 dic: «La prendo io» e «Accetto» insieme non riaprono la corsa"""
    _giro(301)
    _giro(302)
    oid = _ordine_citta(sped=4000)
    _pronto(oid)
    p = _pacco(oid)
    vero = S().brum_accetta

    async def accetto_diretto_vince(salto_id, *a, **k):
        # l'«Accetto» diretto dello stesso driver e' arrivato prima: il
        # salto e' gia' accettato con la sua fattura, il «si'» interno
        # di «La prendo io» trova il CAS perso
        con = S().db()
        con.execute("UPDATE brum_salti SET stato='accettato', "
                    "cauz_hash='cauzdiretta', cauz_bolt11='lnbcdiretta' "
                    "WHERE id=?", (salto_id,))
        con.commit()
        con.close()
        raise S().HTTPException(400, "Operazione non permessa")
    S().brum_accetta = accetto_diretto_vince
    try:
        come(301)
        prova("il «si'» interno perde: «La prendo io» risponde 400", 400,
              rifiuto(S().brum_citta_prendo, p["id"], None)[0])
    finally:
        S().brum_accetta = vero
    p = riga("SELECT * FROM brum_pacchi WHERE id=?", p["id"])
    prova("...ma la corsa resta di chi ha il salto accettato",
          (301, "accettato"), (p["citta_driver"], riga(
              "SELECT stato FROM brum_salti WHERE pacco_id=?",
              p["id"])["stato"]))
    con = S().db()
    corse = S()._brum_citta_corse_per(con, 302)
    con.close()
    prova("...non e' offerta a un secondo corriere", False,
          any(c["id"] == p["id"] for c in corse))
    # anche se qualcuno la liberasse a mano, un salto vivo la tiene
    con = S().db()
    con.execute("UPDATE brum_pacchi SET citta_driver=0 WHERE id=?",
                (p["id"],))
    con.commit()
    con.close()
    come(302)
    prova("...e nessun secondo salto ci si attacca", True,
          rifiuto(S().brum_citta_prendo, p["id"], None)[0] in (400, 409))
    prova("un salto solo sulla corsa", 1, riga(
        "SELECT COUNT(*) AS n FROM brum_salti WHERE pacco_id=?",
        p["id"])["n"])


def _prende_e_paga(tg, oid):
    """`tg` prende la corsa dell'ordine e paga la cauzione: il salto."""
    p = _pacco(oid)
    come(tg)
    esegui(S().brum_citta_prendo, p["id"], None)
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=? AND driver_id=?",
             p["id"], tg)
    B.FATTURE_PAGATE.add(s["cauz_hash"])
    asyncio.run(S()._brum_guarda_cauzione(s["id"]))
    return riga("SELECT * FROM brum_salti WHERE id=?", s["id"])


def _tocca_salto(sid, **campi):
    con = S().db()
    for c, v in campi.items():
        con.execute(f"UPDATE brum_salti SET {c}=? WHERE id=?", (v, sid))
    con.commit()
    con.close()


def _ora_roma(ora):
    """Il timestamp di oggi a quell'ora di Roma."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    oggi = datetime.now(ZoneInfo("Europe/Rome"))
    return int(oggi.replace(hour=ora, minute=0, second=0,
                            microsecond=0).timestamp())


def cure():
    """Le cure della revisione: il disturbo, la via, il corriere, la notte"""
    prova("il disturbo e' il 20% della cauzione", (20000, 0, 99),
          (S().brum_citta_trattenuta(100000), S().brum_citta_trattenuta(0),
           S().brum_citta_trattenuta(499)))
    prova("di giorno, a Roma, dalle 8 alle 20", (False, True, True, False),
          tuple(DI_GIORNO(_ora_roma(h)) for h in (3, 8, 19, 20)))
    S().brum_citta_di_giorno = DI_GIORNO
    # LA NOTTE: chi vende non si avvisa (e le sue 2 ore non partono)
    oid = _ordine_citta()
    B.DETTI.clear()
    con = S().db()
    notte = [a for a in S()._brum_citta_ronda(con, _ora_roma(3))
             if a[0] == 222]
    con.commit()
    con.close()
    prova("di notte chi vende non si avvisa", ([], 0), (notte, riga(
        "SELECT brum_citta_avvisato AS a FROM ordini WHERE id=?", oid)["a"]))
    con = S().db()
    giorno = [a for a in S()._brum_citta_ronda(con, _ora_roma(9))
              if a[0] == 222 and a[2] == oid]
    con.commit()
    con.close()
    prova("...alle 9 si'", 1, len(giorno))
    S().brum_citta_di_giorno = lambda _adesso: True
    # IL CORRIERE: finche' la corsa e' in piedi no, passata a mano si'
    come(222)
    prova("corsa in piedi: un corriere no", 400,
          rifiuto(S().segna_spedito, oid, None, corpo={
              "corriere": "BRT", "tracking": "123456789012"})[0])
    esegui(S().brum_citta_lo_porto_io, oid, None)
    come(222)
    B.DETTI.clear()
    prova("passata a mano: il corriere si'", (None, ""),
          rifiuto(S().segna_spedito, oid, None, corpo={
              "corriere": "BRT", "tracking": "123456789012"}))
    o = riga("SELECT * FROM ordini WHERE id=?", oid)
    prova("...l'ordine e' spedito e i sats della corsa restano a chi vende",
          ("shipped", 0), (o["stato"], S().spedizione_a_mano(o)))
    prova("...e chi compra sa che arriva col corriere, non oggi", True,
          any(c == 111 and "non arriva oggi" in t for c, t in B.DETTI))
    # LASCIATA PRIMA DELLA VIA: la cauzione torna intera
    _giro(301)
    _giro(302)
    oid = _ordine_citta()
    _pronto(oid)
    caz = (B._soldi("brum_cauzione", 301), B._soldi("brum_disturbo", 222))
    s = _prende_e_paga(301, oid)
    come(302)
    prova("«Sto arrivando» lo preme solo chi l'ha presa", 400,
          rifiuto(S().brum_citta_arrivo, s["id"])[0])
    come(301)
    esegui(S().brum_rifiuta, s["id"])
    prova("lasciata prima della via: la cauzione torna intera, niente "
          "disturbo", (100000, 0),
          (B._soldi("brum_cauzione", 301) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1]))
    # LASCIATA DOPO LA VIA, MA CHI VENDE NON L'ASPETTAVA COL CODICE: la
    # cauzione torna intera (seconda revisione: chi vende puo' essere
    # assente, o un secondo account con una via finta)
    caz = (B._soldi("brum_cauzione", 302), B._soldi("brum_disturbo", 222))
    s = _prende_e_paga(302, oid)
    prova("Bea la riprende e paga", "garantito", s["stato"])
    esegui(S().brum_citta_arrivo, s["id"])
    esegui(S().brum_rifiuta, s["id"])
    prova("lasciata dopo la via senza «Consegno» di chi vende: la "
          "cauzione torna intera", (100000, 0),
          (B._soldi("brum_cauzione", 302) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1]))
    # CHI VENDE L'ASPETTAVA COL CODICE: il 20% a lui
    oid = _ordine_citta()
    _pronto(oid)
    caz = (B._soldi("brum_cauzione", 301), B._soldi("brum_disturbo", 222))
    s = _prende_e_paga(301, oid)
    come(301)
    esegui(S().brum_citta_arrivo, s["id"])
    B._consegno(222, s["n"], _pacco(oid)["codice"])
    come(301)
    inc = [x for x in esegui(S().brum_stato)["incarichi"]
           if x["id"] == s["id"]][0]
    prova("Ada sa che chi vende l'aspetta col codice", True,
          inc.get("disturbo"))
    prova("il foglio aveva promesso la cauzione intera, ma chi vende ha "
          "premuto «Consegno»: 409, niente lasciato", (409, "garantito"),
          (rifiuto(S().brum_rifiuta, s["id"], None,
                   corpo={"disturbo": False})[0],
           riga("SELECT stato FROM brum_salti WHERE id=?", s["id"])["stato"]))
    B.ADMIN.clear()
    B.DETTI.clear()
    esegui(S().brum_rifiuta, s["id"], None, corpo={"disturbo": True})
    prova("chi vende l'aspettava col codice e Ada se ne va: 80.000 ad Ada "
          "subito, 20.000 FERMI (scelta A)", (80000, 0, 20000, 0),
          (B._soldi("brum_cauzione", 301) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1],
           riga("SELECT citta_fermo_sats AS f FROM brum_salti WHERE id=?",
                s["id"])["f"],
           riga("SELECT citta_fermo_rid AS f FROM brum_salti WHERE id=?",
                s["id"])["f"]))
    # (quarta revisione) i moderatori lo sanno SUBITO, ma senza tasti ne'
    # comandi: prima si aspetta il driver
    prova("...i moderatori lo sanno, senza tasti ne' comandi: prima si "
          "aspetta il driver", (True, False, []),
          (any("Prima aspettiamo il driver" in t for t in B.ADMIN),
           any(f"/brum {s['id']}" in t for t in B.ADMIN),
           _tasti_di(s["id"])))
    prova("...chi vende sa che arriva dopo il controllo", True,
          any(c == 222 and "moderatore ha controllato" in t
              for c, t in B.DETTI))
    prova("...e la corsa non va a un altro driver: consegna a mano", 2,
          _a_mano(oid))
    come(301)
    fermi = esegui(S().brum_stato)["fermi"]
    prova("Ada vede la sua parte ferma", [(s["id"], 20000, False)],
          [(f["id"], f["sats"], f["detto"]) for f in fermi])
    # (quarta revisione) durante l'attesa i tasti non decidono, e la
    # ronda non li manda
    asyncio.run(S().callback_brum_fermo({"from": {"id": 999}},
                                        f"venditore:{s['id']}"))
    asyncio.run(S()._brum_ronda())
    prova("durante l'attesa del driver un moderatore non decide, e la "
          "ronda non manda i tasti", (0, 0, []),
          (B._soldi("brum_disturbo", 222) - caz[1],
           riga("SELECT citta_fermo_rid AS f FROM brum_salti WHERE id=?",
                s["id"])["f"], _tasti_di(s["id"])))
    B.ADMIN.clear()
    esegui(S().brum_citta_nessuno, s["id"])
    prova("«🙋 Non c'era nessuno»: i moderatori lo sanno, coi due tasti",
          (True, 1),
          (any("non c'era nessuno" in t for t in B.ADMIN),
           len(_tasti_di(s["id"]))))
    prova("...una volta sola", 400,
          rifiuto(S().brum_citta_nessuno, s["id"])[0])
    come(302)
    prova("...e solo Ada lo puo' dire", 400,
          rifiuto(S().brum_citta_nessuno, s["id"])[0])
    # (quarta revisione) un moderatore che e' parte dell'ordine non
    # decide: ne' chi vende, ne' il driver
    vero_admin = S().e_admin
    S().e_admin = lambda _chi: True
    try:
        asyncio.run(S().callback_brum_fermo({"from": {"id": 222}},
                                            f"venditore:{s['id']}"))
        asyncio.run(S().callback_brum_fermo({"from": {"id": 301}},
                                            f"driver:{s['id']}"))
    finally:
        S().e_admin = vero_admin
    prova("chi vende o il driver, anche se moderatori, non decidono la "
          "propria causa", (0, 0, 0),
          (B._soldi("brum_disturbo", 222) - caz[1],
           B._soldi("brum_cauzione", 301) - caz[0] - 80000,
           riga("SELECT citta_fermo_rid AS f FROM brum_salti WHERE id=?",
                s["id"])["f"]))
    # i due tasti dei moderatori: chi non e' moderatore non conta
    asyncio.run(S().callback_brum_fermo({"from": {"id": 303}},
                                        f"venditore:{s['id']}"))
    prova("un tocco di chi non e' moderatore non muove niente", (0, 0),
          (B._soldi("brum_disturbo", 222) - caz[1],
           riga("SELECT citta_fermo_rid AS f FROM brum_salti WHERE id=?",
                s["id"])["f"]))
    asyncio.run(S().callback_brum_fermo({"from": {"id": 999}},
                                        f"venditore:{s['id']}"))
    asyncio.run(S().callback_brum_fermo({"from": {"id": 999}},
                                        f"driver:{s['id']}"))
    prova("«Al venditore»: 20.000 a chi vende, una volta sola (il secondo "
          "tasto non muove niente)", (20000, 80000),
          (B._soldi("brum_disturbo", 222) - caz[1],
           B._soldi("brum_cauzione", 301) - caz[0]))
    con = S().db()
    prova("...una volta sola (il CAS della cauzione)", [],
          S()._brum_citta_trattieni(con, riga(
              "SELECT * FROM brum_salti WHERE id=?", s["id"]),
              int(time.time())))
    con.rollback()
    con.close()
    # «Consegno» PRIMA di «Sto arrivando» non conta
    oid = _ordine_citta()
    _pronto(oid)
    caz = (B._soldi("brum_cauzione", 302), B._soldi("brum_disturbo", 222))
    s = _prende_e_paga(302, oid)
    B._consegno(222, s["n"], _pacco(oid)["codice"])
    _tocca_salto(s["id"], consegna_chiesta_il=int(time.time()) - 60)
    come(302)
    esegui(S().brum_citta_arrivo, s["id"])
    esegui(S().brum_rifiuta, s["id"])
    prova("«Consegno» prima di «Sto arrivando» non vale: cauzione intera",
          (100000, 0), (B._soldi("brum_cauzione", 302) - caz[0],
                        B._soldi("brum_disturbo", 222) - caz[1]))
    # la via non si svela a chi non ha ancora pagato la cauzione
    oid = _ordine_citta()
    _pronto(oid)
    come(301)
    esegui(S().brum_citta_prendo, _pacco(oid)["id"], None)
    s = riga("SELECT * FROM brum_salti WHERE pacco_id=? AND driver_id=301",
             _pacco(oid)["id"])
    prova("cauzione non pagata: «Sto arrivando» no", ("accettato", 400),
          (s["stato"], rifiuto(S().brum_citta_arrivo, s["id"])[0]))
    # NON PASSATA IN UN'ORA, CHI VENDE MAI COL CODICE: cauzione intera
    oid = _ordine_citta()
    _pronto(oid)
    caz = (B._soldi("brum_cauzione", 302), B._soldi("brum_disturbo", 222))
    s = _prende_e_paga(302, oid)
    _tocca_salto(s["id"], cauz_pagata_il=int(time.time()) - 2 * 3600)
    B.DETTI.clear()
    asyncio.run(S()._brum_ronda())
    prova("non passata in un'ora, senza «Consegno»: la corsa passa ad "
          "altri e la cauzione torna intera", (100000, 0, "scaduto"),
          (B._soldi("brum_cauzione", 302) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1],
           riga("SELECT stato FROM brum_salti WHERE id=?", s["id"])["stato"]))
    prova("...e Bea lo sa", True,
          any(c == 302 and "La cauzione torna nel tuo wallet" in t
              for c, t in B.DETTI))
    # LA GRAZIA DI CHI STA ARRIVANDO: mezz'ora dal tasto
    oid = _ordine_citta()
    _pronto(oid)
    s = _prende_e_paga(301, oid)
    come(301)
    esegui(S().brum_citta_arrivo, s["id"])
    _tocca_salto(s["id"], cauz_pagata_il=int(time.time()) - 2 * 3600,
                 citta_svelato_il=int(time.time()) - 10 * 60)
    asyncio.run(S()._brum_ronda())
    prova("sta arrivando da 10 minuti: la corsa resta sua", "garantito",
          riga("SELECT stato FROM brum_salti WHERE id=?", s["id"])["stato"])
    # ...chi vende l'aspetta col codice, che scade senza che Ada passi
    B._consegno(222, s["n"], _pacco(oid)["codice"])
    caz = (B._soldi("brum_cauzione", 301), B._soldi("brum_disturbo", 222))
    _tocca_salto(s["id"], citta_svelato_il=int(time.time()) - 40 * 60,
                 consegna_chiesta_il=int(time.time()) - 35 * 60)
    B.DETTI.clear()
    asyncio.run(S()._brum_ronda())
    prova("...chi vende l'ha aspettata col codice e Ada non e' passata: "
          "scaduta, 80.000 ad Ada, 20.000 fermi", ("scaduto", 80000, 0, 20000),
          (riga("SELECT stato FROM brum_salti WHERE id=?", s["id"])["stato"],
           B._soldi("brum_cauzione", 301) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1],
           riga("SELECT citta_fermo_sats AS f FROM brum_salti WHERE id=?",
                s["id"])["f"]))
    prova("...e Ada sa perche', e che puo' dire la sua", True,
          any(c == 301 and "restano fermi" in t for c, t in B.DETTI))
    # (quarta revisione) IL DISTURBO FERMO NON SI DIMENTICA: Ada tace;
    # dopo 2 ore i tasti ai moderatori, una volta; poi un richiamo al
    # giorno finche' qualcuno decide
    TASTI.clear()
    asyncio.run(S()._brum_ronda())
    prova("Ada tace da poco: niente tasti", [], _tasti_di(s["id"]))
    _tocca_salto(s["id"], citta_fermo_il=int(time.time()) - 2 * 3600 - 60)
    asyncio.run(S()._brum_ronda())
    asyncio.run(S()._brum_ronda())
    prova("Ada tace da 2 ore: i tasti ai moderatori, una volta sola",
          (1, True), (len(_tasti_di(s["id"])),
                      any("non ha risposto" in t for t, _k in TASTI)))
    _tocca_salto(s["id"], citta_fermo_tasti_il=int(time.time()) - 25 * 3600)
    asyncio.run(S()._brum_ronda())
    asyncio.run(S()._brum_ronda())
    prova("nessuno decide da 24 ore: un richiamo, coi tasti, uno solo",
          (2, True), (len(_tasti_di(s["id"])),
                      any("è ancora fermo" in t for t, _k in TASTI)))
    # /brum: l'elenco e «driver» (cauzione intera)
    detti = []

    async def bot_finto(metodo, dati=None, *a, **k):
        detti.append((dati or {}).get("text", ""))
        return {"ok": True}
    vero_bot = S().bot_api
    S().bot_api = bot_finto
    try:
        asyncio.run(S().comando_brum({"id": 999}, "/brum"))
        prova("/brum elenca il disturbo fermo", True,
              f"#{s['id']}" in detti[-1] and "disturbo" in detti[-1])
        # (quarta revisione) chi e' parte non decide nemmeno da /brum
        vero_ab = S().e_admin_bot
        S().e_admin_bot = lambda _m: True
        try:
            asyncio.run(S().comando_brum({"id": 222},
                                         f"/brum {s['id']} venditore"))
        finally:
            S().e_admin_bot = vero_ab
        prova("/brum di chi vende sul proprio disturbo: rifiutato", (True, 0),
              ("parti" in detti[-1], B._soldi("brum_disturbo", 222) - caz[1]))
        asyncio.run(S().comando_brum({"id": 999}, f"/brum {s['id']} driver"))
        asyncio.run(S().comando_brum({"id": 999},
                                     f"/brum {s['id']} venditore"))
    finally:
        S().bot_api = vero_bot
    prova("/brum <salto> driver: la cauzione torna intera ad Ada, chi vende "
          "niente, una volta sola", (100000, 0),
          (B._soldi("brum_cauzione", 301) - caz[0],
           B._soldi("brum_disturbo", 222) - caz[1]))
    # (quarta revisione) LA CAUZIONE DI UN PACCO PERSO: anche li' chi e'
    # parte non decide
    oid = _ordine_citta()
    _pronto(oid)
    caz = B._soldi("brum_cauzione", 302)
    s = _prende_e_paga(302, oid)
    _tocca_salto(s["id"], stato="perso")
    S().bot_api = bot_finto
    S().e_admin_bot = lambda _m: True
    try:
        asyncio.run(S().comando_brum({"id": 302}, f"/brum {s['id']} driver"))
        prova("/brum del driver sulla propria cauzione persa: rifiutato",
              (True, 0, 0), ("parti" in detti[-1],
                             B._soldi("brum_cauzione", 302) - caz,
                             riga("SELECT cauz_rid FROM brum_salti WHERE "
                                  "id=?", s["id"])["cauz_rid"]))
        asyncio.run(S().comando_brum({"id": 999}, f"/brum {s['id']} driver"))
    finally:
        S().bot_api = vero_bot
        S().e_admin_bot = vero_ab
    prova("...un altro moderatore la rende al driver", 100000,
          B._soldi("brum_cauzione", 302) - caz)
    # ₿RUM APERTO A TUTTI NON DIPENDE DA UNA RIGA DEL VPS
    import inspect
    sorg = inspect.getsource(S())
    prova("BRUM_BRUM_SOLO_ADMIN di serie False (nel codice)", True,
          "except ImportError:\n    BRUM_BRUM_SOLO_ADMIN = False" in sorg)

DI_GIORNO = None
# (quarta revisione) gli avvisi ai moderatori coi loro tasti
TASTI = []


def _tasti_di(sid):
    """I tasti `bcf` di questo salto arrivati ai moderatori."""
    return [k for _t, k in TASTI if k and f":{sid}\"" in json.dumps(k)]


def main():
    global DI_GIORNO
    B.avvio()
    # il collaudo gira a ogni ora: la ronda avvisa chi vende come di
    # giorno, e la sezione «cure» prova l'orologio vero di Roma
    DI_GIORNO = S().brum_citta_di_giorno
    S().brum_citta_di_giorno = lambda _adesso: True
    admin_banco = S().notifica_admin

    async def admin_coi_tasti(testo, *a, **k):
        TASTI.append((testo, k.get("tastiera")))
        return await admin_banco(testo, *a, **k)
    S().notifica_admin = admin_coi_tasti
    print("🏙 IL COLLAUDO DI ₿RUM ₿RUM IN CITTA'")
    for f in (puri, cancello, zona, cassa, corsa, a_mano, lasciata, cure,
              presa_doppia):
        B.sezione(f)
    print(f"\n{B.PASSATE} passate, {B.FALLITE} fallite")
    sys.exit(1 if B.FALLITE else 0)


if __name__ == "__main__":
    main()
