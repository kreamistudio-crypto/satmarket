# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEGLI ORDINI DI GRUPPO (13 dic 2026, cantiere ordini-gruppo;
la richiesta di Luca, negozio «Un tempo per te», piano e testi approvati
da Andrea).

IL CASO: un negozio abilitato con /gruppo apre un ordine di gruppo (soglia
facoltativa, durata, tetto in kg e/o euro, ritiro in piu' punti o
spedizione a peso), i clienti PRENOTANO senza pagare, la raccolta si
chiude (alla data, al tetto o a mano), chi vende preme «🚀 Si parte» e da
li' ognuno ha 48 ore per pagare la sua parte dalla cassa di sempre: ogni
prenotazione e' un annuncio PRIVATO (stato 'gruppo') che solo chi ha
prenotato puo' comprare. Chi non paga resta fuori; dalla seconda volta
non prenota piu' in quel negozio.

`prove.py` difende la forma; qui gira la STORIA sul SERVER VERO, con un
database usa-e-getta e il nodo di cartone del banco di casa
(`collaudo_lnbits_muto`): rotte, giudici, cassa e orologio veri.

Le domande a cui risponde:
  1. i giudici puri: il peso dal nome, gli euro, la spedizione a peso;
  2. il listino .xlsx letto senza librerie (intestazione, «Origine:»,
     righe senza prezzo), e i file che non sono un listino;
  3. chi puo' aprire: /gruppo dell'admin, e chi non e' abilitato;
  4. aprire: i no del giudice, il si', e l'avviso a chi aspettava;
  5. prenotare: la barra, la quota fuori, il tetto che rifiuta e chiude;
  6. «🚀 Si parte»: gli annunci privati, invisibili a tutti, che solo chi
     ha prenotato compra; il pagamento vero dalla cassa;
  7. le 48 ore: il promemoria, chi non paga resta fuori, il segno, i
     pagamenti chiusi;
  8. «📦 La merce è arrivata»: prima niente solleciti del ritiro;
  9. il blocco dalla seconda volta;
 10. «✕ Non parte» e «⏹ Chiudi adesso»;
 11. il rimborso non rimette in vetrina l'annuncio privato;
 12. la leva spenta, il riepilogo per il fornitore, le regole ferree.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco). Nessuna rete,
nessuna chiave.

USO:  python collaudo_ordini_gruppo.py
"""

import asyncio
import base64
import io
import json
import time
import zipfile

import collaudo_lnbits_muto as banco

prova = banco.prova
SRV = None
VENDE, COMPRA, ALTRO, TERZO, ESTRANEO = 222, 111, 333, 444, 555
ORA = 3600


def alza(nome, fn, codice, dentro=""):
    try:
        fn()
    except Exception as e:
        cod = getattr(e, "status_code", None)
        testo = str(getattr(e, "detail", e))
        ok = cod == codice and ((not dentro) or dentro.lower() in testo.lower())
        prova(nome, (codice, True), (cod, ok))
        if not ok:
            print(f"      testo: {testo!r}")
        return
    prova(nome, codice, "nessun rifiuto")


def avvio():
    global SRV
    banco.avvio()
    SRV = banco.SRV

    async def zitto(*a, **k):
        return None

    SRV.annuncio_su_nostr = zitto
    SRV.promo_venduto = zitto
    SRV.bot_api = _bot_finto
    # le GET leggono chi sei senza obbligarti: la stessa identita' finta
    SRV.utente_se_autenticato = lambda *a, **k: SRV.verifica_utente()


BOT = []


async def _bot_finto(metodo, dati=None, *a, **k):
    BOT.append((metodo, dati or {}))
    return {"ok": True}


def db_esegui(sql, *args):
    con = SRV.db()
    con.execute(sql, args)
    con.commit()
    con.close()


def db_uno(sql, *args):
    con = SRV.db()
    r = con.execute(sql, args).fetchone()
    con.close()
    return r


def semina():
    con = SRV.db()
    for t in ("ordine_righe", "ordini", "annunci", "gruppi",
              "gruppo_prodotti", "gruppo_quote", "gruppo_attese"):
        try:
            con.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    for tg, nome in ((VENDE, "Un tempo per te"), (COMPRA, "Marco"),
                     (ALTRO, "Giulia"), (TERZO, "Piero"),
                     (ESTRANEO, "Sara")):
        con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,username,"
                    "negozio,registrato,ln_address,spedizionieri,"
                    "spedizioniere) VALUES(?,?,?,?,1,?,'|Poste|','Poste')",
                    (tg, nome, f"u{tg}", f"neg{tg}00", f"u{tg}@wallet.tld"))
    con.execute("UPDATE utenti SET gruppo_sbloccato_il=1 WHERE tg_id=?",
                (VENDE,))
    con.commit()
    con.close()
    banco.DETTO.clear()
    banco.AVVISI.clear()
    BOT.clear()


def annuncio_vero(titolo="Noci del negozio 1kg", stato="attivo"):
    con = SRV.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,quantita_max,valuta,"
        "prezzo_eur,condizione,foto) VALUES(?,?,'desc',0,'Alimenti e "
        "bevande','Dro (TN)',?,?,'ritiro',5,5,'eur',12.5,'nuovo',?)",
        (VENDE, titolo, stato, int(time.time()), json.dumps(["a1_0.jpg"])))
    aid = cur.lastrowid
    con.execute("UPDATE annunci SET foto=? WHERE id=?",
                (json.dumps([f"a{aid}_0.jpg"]), aid))
    con.commit()
    con.close()
    return aid


PRODOTTI = [
    {"nome": "Mandorle pelate", "formato": "3kg", "prezzo_eur": 60,
     "peso_g": 3000, "origine": "Spagna"},
    {"nome": "Mandorle pelate", "formato": "500g", "prezzo_eur": 11,
     "peso_g": 500, "origine": "Spagna"},
    {"nome": "Noci", "formato": "2kg", "prezzo_eur": 30, "peso_g": 2000},
]

PUNTI = ["Dro", "Nave San Rocco", "Trento Zuffo", "Rovereto", "Loppio"]
SPED = {"peso": [[5, 8], [10, 12], [30, 20]], "gratis_sopra": 150}


def apri(corpo=None, chi=VENDE):
    banco.come(chi)
    d = {"titolo": "Nuts World primavera", "descrizione": "Frutta secca",
         "giorni": 30, "soglia_eur": 3000, "punti": list(PUNTI),
         "sped": dict(SPED), "prodotti": [dict(p) for p in PRODOTTI]}
    d.update(corpo or {})
    return banco.chiama(SRV.apri_gruppo, None, corpo=d)["id"]


def prodotti_di(gid):
    con = SRV.db()
    r = [x["id"] for x in con.execute(
        "SELECT id FROM gruppo_prodotti WHERE gruppo_id=? ORDER BY posto",
        (gid,))]
    con.close()
    return r


def prenota(gid, chi, righe, consegna="ritiro", punto="Dro"):
    banco.come(chi)
    return banco.chiama(SRV.prenota_gruppo, gid, None, corpo={
        "righe": righe, "consegna": consegna, "punto": punto})


def vista(gid, chi):
    banco.come(chi)
    return SRV.un_gruppo(gid, "", "")


def giro():
    banco.DETTO.clear()
    asyncio.run(SRV.giro_gruppi())


def detti_a(chi):
    return " || ".join(t for c, t in banco.DETTO if c == chi)


def xlsx(righe, condivise=True):
    """Un .xlsx minimo come lo scrivono Excel e Numbers: il foglio e le
    stringhe condivise. Le celle numeriche restano numeri."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    stringhe, xml_righe = [], []
    for i, r in enumerate(righe, 1):
        celle = []
        for j, v in enumerate(r):
            rif = f"{chr(65 + j)}{i}"
            if v is None:
                continue
            if isinstance(v, (int, float)):
                celle.append(f'<c r="{rif}"><v>{v}</v></c>')
            elif condivise:
                stringhe.append(v)
                celle.append(f'<c r="{rif}" t="s"><v>{len(stringhe) - 1}'
                             f'</v></c>')
            else:
                celle.append(f'<c r="{rif}" t="inlineStr"><is><t>{v}</t>'
                             f'</is></c>')
        xml_righe.append(f'<row r="{i}">{"".join(celle)}</row>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml",
                   f'<?xml version="1.0"?><worksheet {ns}><sheetData>'
                   f'{"".join(xml_righe)}</sheetData></worksheet>')
        if stringhe:
            z.writestr("xl/sharedStrings.xml",
                       f'<?xml version="1.0"?><sst {ns}>' + "".join(
                           f"<si><t>{s}</t></si>" for s in stringhe)
                       + "</sst>")
    return buf.getvalue()


# ---------------------------------------------------------------
def scena_giudici():
    print("\n── 1. I GIUDICI PURI ──")
    prova("il peso dal nome: 3kg", ("Mandorle pelate", "3kg", 3000),
          SRV.peso_dal_nome("Mandorle pelate 3kg"))
    prova("...500 g con lo spazio", ("Noci", "500g", 500),
          SRV.peso_dal_nome("Noci 500 g"))
    prova("...1,5 kg con la virgola", ("Uvetta", "1,5kg", 1500),
          SRV.peso_dal_nome("Uvetta 1,5 kg"))
    prova("...senza peso resta il nome intero", ("Mix energetico", "", 0),
          SRV.peso_dal_nome("Mix energetico"))
    prova("gli euro scritti all'italiana", (60.0, 1234.5, 11.0, 0.0),
          (SRV.euro_da_testo("60,00 €"), SRV.euro_da_testo("1.234,50"),
           SRV.euro_da_testo(11), SRV.euro_da_testo("")))
    sped = {"peso": [[5, 8], [10, 12]], "gratis_sopra": 150}
    prova("la spedizione a peso: la fascia giusta", (8.0, 12.0),
          (SRV.costo_spedizione_gruppo(sped, 4000, 50),
           SRV.costo_spedizione_gruppo(sped, 7000, 50)))
    prova("...oltre l'ultima fascia non si spedisce", None,
          SRV.costo_spedizione_gruppo(sped, 12000, 50))
    prova("...gratis sopra la cifra", 0.0,
          SRV.costo_spedizione_gruppo(sped, 4000, 150))
    prova("il prezzo fisso", 9.5,
          SRV.costo_spedizione_gruppo({"fisso": 9.5}, 99000, 10))
    prova("senza spedizione: None", None,
          SRV.costo_spedizione_gruppo({}, 1000, 10))


def scena_listino():
    print("\n── 2. IL LISTINO .xlsx, SENZA LIBRERIE ──")
    semina()
    righe = [["Listino Nuts World 2026-09"], [],
             ["Descrizione", "Prezzo", "Note"],
             ["Mandorle pelate 3kg", 60, "Origine: Spagna"],
             ["Mandorle pelate 500g", "11,00 €", "Origine: Spagna"],
             ["Mix del bosco 250g", 7.5, "noci, nocciole, uvetta"],
             ["Quinoa soffiata 2kg", None, None]]
    for condivise in (True, False):
        banco.come(VENDE)
        raw = xlsx(righe, condivise)
        r = banco.chiama(SRV.leggi_listino, None, corpo={
            "file": "data:application/vnd.openxmlformats;base64,"
                    + base64.b64encode(raw).decode()})
        modo = "stringhe condivise" if condivise else "testo in linea"
        prova(f"[{modo}] tre prodotti, una riga saltata per nome",
              (3, ["Quinoa soffiata 2kg"]), (len(r["prodotti"]), r["saltate"]))
        p = r["prodotti"][0]
        prova(f"[{modo}] nome, formato, peso, prezzo e origine",
              ("Mandorle pelate", "3kg", 3000, 60.0, "Spagna", ""),
              (p["nome"], p["formato"], p["peso_g"], p["prezzo_eur"],
               p["origine"], p["note"]))
        prova(f"[{modo}] le note dei mix restano note",
              "noci, nocciole, uvetta", r["prodotti"][2]["note"])
        prova(f"[{modo}] due schede (i formati stanno insieme)", 2,
              r["schede"])
    alza("un file che non e' un .xlsx", lambda: banco.chiama(
        SRV.leggi_listino, None, corpo={
            "file": base64.b64encode(b"%PDF-1.4 ...").decode()}),
         400, "xlsx")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml",
                   '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]>'
                   '<worksheet/>')
    alza("le entita' XML non entrano", lambda: banco.chiama(
        SRV.leggi_listino, None, corpo={
            "file": base64.b64encode(buf.getvalue()).decode()}),
         400, "normale")
    alza("un listino senza prezzi non e' un listino", lambda: banco.chiama(
        SRV.leggi_listino, None, corpo={"file": base64.b64encode(xlsx(
            [["Descrizione", "Prezzo"], ["Noci", None]])).decode()}),
         400, "prezzo")
    banco.come(ESTRANEO)
    alza("chi non e' abilitato non legge listini", lambda: banco.chiama(
        SRV.leggi_listino, None, corpo={"file": base64.b64encode(
            xlsx(righe)).decode()}), 403, "abilitati")


def scena_abilitare():
    print("\n── 3. CHI PUO' APRIRE: /gruppo ──")
    semina()
    alza("chi non e' abilitato non apre", lambda: apri(chi=ESTRANEO), 403,
         "abilitati")
    BOT.clear()
    asyncio.run(SRV.comando_gruppo({"id": 1234}, "/gruppo @u555"))
    prova("/gruppo di chi non e' admin: non cambia niente", 0,
          db_uno("SELECT gruppo_sbloccato_il FROM utenti WHERE tg_id=?",
                 ESTRANEO)[0])
    asyncio.run(SRV.comando_gruppo({"id": 999}, "/gruppo @u555"))
    prova("/gruppo @utente dell'admin abilita", True,
          db_uno("SELECT gruppo_sbloccato_il FROM utenti WHERE tg_id=?",
                 ESTRANEO)[0] > 0)
    prova("...e lo dice nei riepiloghi", True,
          any("abilitato" in a for a in banco.AVVISI))
    BOT.clear()
    asyncio.run(SRV.comando_gruppo({"id": 999}, "/gruppo"))
    prova("/gruppo da solo elenca i negozi abilitati", True,
          any("@u555" in str(d.get("text")) for m, d in BOT))
    gid = apri(chi=ESTRANEO)
    prova("abilitato, apre", True, gid > 0)
    asyncio.run(SRV.comando_gruppo({"id": 999}, "/gruppo @u555 spento"))
    prova("/gruppo @utente spento richiude", 0,
          db_uno("SELECT gruppo_sbloccato_il FROM utenti WHERE tg_id=?",
                 ESTRANEO)[0])
    prova("...e l'ordine gia' aperto resta", "aperto",
          db_uno("SELECT stato FROM gruppi WHERE id=?", gid)[0])
    banco.come(VENDE)
    r = SRV.gruppi_del_negozio(f"neg{VENDE}00", "", "")
    prova("la pagina del negozio dice a chi vende che puo' aprire", True,
          r.get("puo_aprire"))


def scena_aprire():
    print("\n── 4. APRIRE: I NO E IL SI' ──")
    semina()
    alza("la raccolta dura almeno 3 giorni", lambda: apri({"giorni": 2}),
         400, "giorni")
    alza("...e al massimo 90", lambda: apri({"giorni": 91}), 400, "giorni")
    alza("serve un modo di consegna", lambda: apri(
        {"punti": [], "sped": {}}), 400, "consegna")
    alza("servono i prodotti", lambda: apri({"prodotti": []}), 400,
         "prodotto")
    alza("un prodotto senza prezzo no", lambda: apri(
        {"prodotti": [{"nome": "Noci"}]}), 400, "prezzo")
    alza("il tetto in kg vuole i pesi", lambda: apri(
        {"tetto_kg": 300, "sped": {}, "prodotti": [
            {"nome": "Noci", "prezzo_eur": 10}]}), 400, "peso")
    alza("il tetto in euro sotto la soglia no", lambda: apri(
        {"tetto_eur": 100}), 400, "soglia")
    # chi aspettava: la prima volta il negozio aveva gia' un ordine
    vecchio = apri()
    banco.come(COMPRA)
    banco.chiama(SRV.attesa_gruppo, f"neg{VENDE}00", None, corpo={"si": 1})
    banco.come(ALTRO)
    banco.chiama(SRV.attesa_gruppo, f"neg{VENDE}00", None, corpo={"si": 1})
    banco.come(VENDE)
    prova("chi vende vede quanti aspettano il prossimo ordine", 2,
          SRV.gruppi_del_negozio(f"neg{VENDE}00", "", "")["attese"])
    db_esegui("UPDATE gruppi SET stato='non_parte' WHERE id=?", vecchio)
    aid = annuncio_vero()
    banco.DETTO.clear()
    # l'avviso parte in un task: lo si lascia finire nello stesso giro
    # dell'apertura (come fa il processo vero, che non chiude il loop)
    banco.come(VENDE)
    d = {"titolo": "Nuts World primavera", "giorni": 30, "punti": ["Dro"],
         "prodotti": [dict(PRODOTTI[0], annuncio_id=aid)]}

    async def leggi(_req):
        return d
    SRV.leggi_json = leggi

    async def apri_e_aspetta():
        r = await SRV.apri_gruppo(None)
        await asyncio.sleep(1)
        return r["id"]
    gid = asyncio.run(apri_e_aspetta())
    prova("l'avviso «nuovo ordine di gruppo» a chi aspettava",
          (True, True), ("ha aperto un nuovo ordine di gruppo"
                         in detti_a(COMPRA),
                         "ha aperto un nuovo ordine di gruppo"
                         in detti_a(ALTRO)))
    banco.come(VENDE)
    prova("...e la lista d'attesa si svuota", 0,
          SRV.gruppi_del_negozio(f"neg{VENDE}00", "", "")["attese"])
    v = vista(gid, COMPRA)
    prova("la copertina e' la foto dell'annuncio scelto",
          [f"a{aid}_0.jpg"], v["foto"])
    prova("la vista: stato, barra a zero, niente soglia", ("aperto", 0, 0),
          (v["stato"], v["barra"]["prenotato_eur"], v["barra"]["soglia_eur"]))


def scena_prenotare():
    print("\n── 5. PRENOTARE: LA BARRA, LA QUOTA FUORI E IL TETTO ──")
    semina()
    gid = apri({"tetto_kg": 19})
    m3, m500, noci = prodotti_di(gid)
    alza("chi vende non prenota nel suo ordine", lambda: prenota(
        gid, VENDE, [{"p": m3, "q": 1}]), 400, "quota prenotata fuori")
    alza("un punto di ritiro che non c'e'", lambda: prenota(
        gid, COMPRA, [{"p": m3, "q": 1}], punto="Milano"), 400, "punti")
    alza("un prodotto di un altro gruppo", lambda: prenota(
        gid, COMPRA, [{"p": 999999, "q": 1}]), 400, "ricarica")
    v = prenota(gid, COMPRA, [{"p": m3, "q": 2}, {"p": noci, "q": 1}])
    prova("la prenotazione: 150 €, 8 kg, ritiro a Dro",
          (150.0, 8000, "ritiro", "Dro", "prenotata"),
          (v["mia"]["totale_eur"], v["mia"]["peso_g"], v["mia"]["consegna"],
           v["mia"]["punto"], v["mia"]["stato"]))
    v = prenota(gid, COMPRA, [{"p": m3, "q": 1}, {"p": m500, "q": 2}])
    prova("si ritocca finche' e' aperta (una prenotazione a testa)",
          (82.0, 1), (v["mia"]["totale_eur"], v["barra"]["persone"]))
    v = prenota(gid, ALTRO, [{"p": noci, "q": 3}], consegna="spedizione")
    prova("la spedizione a peso: 6 kg → 12 €", 12.0, v["mia"]["sped_eur"])
    banco.come(VENDE)
    banco.chiama(SRV.gruppo_quota_fuori, gid, None, corpo={"fuori_eur": 1000})
    v = vista(gid, COMPRA)
    prova("la quota fuori (B&B, GAS) entra nella barra",
          (1172.0, 172.0, 1000.0, 1828.0),
          (v["barra"]["prenotato_eur"], v["barra"]["barattolo_eur"],
           v["barra"]["fuori_eur"], v["barra"]["mancano_eur"]))
    banco.come(COMPRA)
    alza("solo chi vende ritocca la quota fuori", lambda: banco.chiama(
        SRV.gruppo_quota_fuori, gid, None, corpo={"fuori_eur": 1}), 400, "")
    prova("restano 9 kg sotto il tetto", 9.0, v["barra"]["restano_kg"])
    alza("il tetto rifiuta quel che sfora, e dice quanto resta",
         lambda: prenota(gid, TERZO, [{"p": m3, "q": 4}]), 409,
         "Restano solo 9 kg: togli qualcosa dal carrello.")
    prova("...e il rifiutato non e' entrato", None,
          db_uno("SELECT 1 FROM gruppo_quote WHERE compratore_id=?", TERZO))
    banco.DETTO.clear()
    v = prenota(gid, TERZO, [{"p": m3, "q": 3}])
    prova("al tetto giusto la raccolta si chiude da sola", ("chiuso", "tetto"),
          (v["stato"], v["chiuso_perche"]))
    prova("...e chi vende riceve l'avviso", True,
          "ha raggiunto il tetto (19 kg" in detti_a(VENDE))
    alza("chi arriva tardi resta fuori", lambda: prenota(
        gid, ESTRANEO, [{"p": m500, "q": 1}]), 400, "chiusa")
    banco.come(VENDE)
    banco.chiama(SRV.gruppo_quota_fuori, gid, None, corpo={"fuori_eur": 1500})
    prova("la quota fuori si ritocca anche a raccolta chiusa", 1500.0,
          vista(gid, VENDE)["barra"]["fuori_eur"])
    banco.come(COMPRA)
    alza("a raccolta chiusa la prenotazione non si toglie", lambda: banco.chiama(
        SRV.togli_prenotazione_gruppo, gid, "", ""), 400, "chiusa")
    return gid


def scena_parte(gid):
    print("\n── 6. «🚀 SI PARTE»: GLI ANNUNCI PRIVATI E IL PAGAMENTO ──")
    banco.come(COMPRA)
    alza("solo chi vende fa partire", lambda: banco.chiama(
        SRV.gruppo_parte, gid, "", ""), 400, "")
    banco.DETTO.clear()
    banco.come(VENDE)
    r = banco.chiama(SRV.gruppo_parte, gid, "", "")
    prova("si parte anche sotto la soglia (i GAS fuori contano)", 3,
          r["quote"])
    prova("chi ha prenotato riceve «parte! Hai 48 ore»", True,
          "parte! Hai 48 ore per pagare la tua parte (82,00 €)"
          in detti_a(COMPRA))
    prova("...con la spedizione nella cifra", True, "(102,00 €)" in detti_a(ALTRO))
    alza("non si parte due volte", lambda: banco.chiama(
        SRV.gruppo_parte, gid, "", ""), 400, "")
    q = db_uno("SELECT annuncio_id FROM gruppo_quote WHERE compratore_id=? "
               "AND gruppo_id=?", COMPRA, gid)[0]
    a = db_uno("SELECT stato, prezzo_eur, valuta, consegna, zona, quantita "
               "FROM annunci WHERE id=?", q)
    prova("l'annuncio privato: 'gruppo', 82 €, ritiro a Dro, un pezzo",
          ("gruppo", 82.0, "eur", "ritiro", "Dro", 1), tuple(a))
    b = db_uno("SELECT consegna, spedizione_eur, giorni_spedizione FROM "
               "annunci WHERE id=(SELECT annuncio_id FROM gruppo_quote WHERE "
               "compratore_id=? AND gruppo_id=?)", ALTRO, gid)
    prova("...quello spedito: 12 € e «spedisce entro 30 giorni»",
          ("spedizione", 12.0, 30), tuple(b))
    banco.come(ESTRANEO)
    r = asyncio.run(SRV.lista_annunci(limit=100, x_tg_init_data="",
                                      barattolo_sessione=""))
    prova("gli annunci privati non sono in vetrina", [],
          [x["id"] for x in (r.get("annunci") or [])
           if x["id"] == q])
    alza("un estraneo non lo compra", lambda: banco.chiama(
        SRV.compra, None, corpo={"annuncio_id": q, "consegna": "ritiro"}),
         404, "")
    banco.come(ALTRO)
    alza("...nemmeno un altro che ha prenotato", lambda: banco.chiama(
        SRV.compra, None, corpo={"annuncio_id": q, "consegna": "ritiro"}),
         404, "")
    alza("...ne' ne chiede il preventivo", lambda: banco.chiama(
        SRV.preventivo_ordine, None, corpo={"annuncio_id": q,
                                            "consegna": "ritiro"}), 404, "")
    banco.come(COMPRA)
    pag = SRV.gruppo_da_pagare(gid, "", "")
    prova("«Paga la tua parte»: l'annuncio nella forma della vetrina",
          (q, gid), (pag["id"], pag["gruppo_id"]))
    banco.come(COMPRA)
    pr = banco.chiama(SRV.preventivo_ordine, None, corpo={
        "annuncio_id": q, "consegna": "ritiro"})
    prova("il preventivo della cassa: 82 € al cambio del banco",
          (82.0, 82_000), (pr["articolo_eur"], pr["articolo_sats"]))
    c = banco.chiama(SRV.compra, None, corpo={"annuncio_id": q,
                                              "consegna": "ritiro"})
    oid = c["ordine_id"]
    banco.chiama(SRV._incassa_ordine, oid)
    prova("pagato dalla cassa di sempre: l'ordine e' 'locked'", "locked",
          banco.riga(oid)["stato"])
    prova("la pagina lo dice subito, prima del giro", "pagata",
          vista(gid, COMPRA)["mia"]["stato"])
    a = db_uno("SELECT stato, quantita FROM annunci WHERE id=?", q)
    prova("l'annuncio privato resta 'gruppo' (mai fra gli esauriti)",
          ("gruppo", 0), tuple(a))
    alza("e non si ricompra", lambda: banco.chiama(
        SRV.compra, None, corpo={"annuncio_id": q, "consegna": "ritiro"}),
         409, "")
    return oid


def scena_48_ore(gid):
    print("\n── 7. LE 48 ORE: PROMEMORIA, CHI NON PAGA, I CONTI CHIUSI ──")
    giro()
    prova("il giro segna la parte pagata", "pagata",
          db_uno("SELECT stato FROM gruppo_quote WHERE compratore_id=? AND "
                 "gruppo_id=?", COMPRA, gid)[0])
    prova("...e prima delle ultime 12 ore nessun promemoria", "",
          detti_a(ALTRO))
    db_esegui("UPDATE gruppi SET paga_entro=? WHERE id=?",
              int(time.time()) + 6 * ORA, gid)
    giro()
    prova("il promemoria delle ultime 12 ore a chi non ha pagato",
          (True, ""), ("Ultime 12 ore per pagare" in detti_a(ALTRO),
                       detti_a(COMPRA)))
    giro()
    prova("...una volta sola", "", detti_a(ALTRO))
    # TERZO apre la fattura un attimo prima della fine e non paga subito
    q3 = db_uno("SELECT annuncio_id FROM gruppo_quote WHERE compratore_id=? "
                "AND gruppo_id=?", TERZO, gid)[0]
    banco.come(TERZO)
    c3 = banco.chiama(SRV.compra, None, corpo={"annuncio_id": q3,
                                               "consegna": "ritiro"})
    db_esegui("UPDATE gruppi SET paga_entro=? WHERE id=?",
              int(time.time()) - 60, gid)
    db_esegui("UPDATE ordini SET creato=creato-120 WHERE id=?",
              c3["ordine_id"])
    banco.come(TERZO)
    alza("finite le ore, la cassa non apre piu'", lambda: banco.chiama(
        SRV.compra, None, corpo={"annuncio_id": q3, "consegna": "ritiro"}),
         404, "")
    giro()
    prova("chi non ha pagato resta fuori", "non_pagata",
          db_uno("SELECT stato FROM gruppo_quote WHERE compratore_id=? AND "
                 "gruppo_id=?", ALTRO, gid)[0])
    prova("...con l'avviso", True,
          "è stata annullata perché non è stata pagata in tempo"
          in detti_a(ALTRO))
    prova("...e il suo annuncio privato resta privato (la cassa e' chiusa)",
          "gruppo",
          db_uno("SELECT a.stato FROM annunci a JOIN gruppo_quote q ON "
                 "q.annuncio_id=a.id WHERE q.compratore_id=? AND "
                 "q.gruppo_id=?", ALTRO, gid)[0])
    prova("la fattura nata prima della fine si aspetta (la coda)",
          ("da_pagare", "parte"),
          (db_uno("SELECT stato FROM gruppo_quote WHERE compratore_id=? AND "
                  "gruppo_id=?", TERZO, gid)[0],
           db_uno("SELECT stato FROM gruppi WHERE id=?", gid)[0]))
    banco.chiama(SRV._incassa_ordine, c3["ordine_id"])
    giro()
    prova("pagata nella coda: e' pagata, e i pagamenti si chiudono",
          ("pagata", "pagamenti_chiusi"),
          (db_uno("SELECT stato FROM gruppo_quote WHERE compratore_id=? AND "
                  "gruppo_id=?", TERZO, gid)[0],
           db_uno("SELECT stato FROM gruppi WHERE id=?", gid)[0]))
    prova("chi vende riceve «✅ Pagamenti chiusi»", True,
          "Pagamenti chiusi: 262,00 € pagati da 2 persone. 1 non hanno "
          "pagato." in detti_a(VENDE))
    giro()
    prova("...una volta sola", "", detti_a(VENDE))
    quote = {x["compratore_id"]: x for x in vista(gid, VENDE)["quote"]}
    prova("chi vende vede il segno «non ha pagato»", (1, 0),
          (quote[ALTRO]["mancati"], quote[COMPRA]["mancati"]))
    banco.come(VENDE)
    r = SRV.gruppo_riepilogo(gid, "", "")
    prova("il riepilogo per il fornitore conta solo le parti pagate",
          True, "Mandorle pelate 3kg" in r["testo"] and "Noci" not in r[
              "testo"])


def scena_arrivato(gid, oid):
    print("\n── 8. «📦 LA MERCE È ARRIVATA» E I SOLLECITI ──")
    vecchio = int(time.time()) - 60 * 86400
    db_esegui("UPDATE ordini SET aggiornato=?, sollecito_ritiro_il=0, "
              "consegna_scelta='ritiro' WHERE id=?", vecchio, oid)
    banco.DETTO.clear()
    asyncio.run(SRV.sollecita_ritiri_fermi())
    prova("col bancale in viaggio, niente «ritiro da concludere»", "",
          detti_a(COMPRA))
    banco.come(COMPRA)
    alza("solo chi vende dice che e' arrivata", lambda: banco.chiama(
        SRV.gruppo_arrivato, gid, "", ""), 400, "")
    banco.DETTO.clear()
    banco.come(VENDE)
    banco.chiama(SRV.gruppo_arrivato, gid, "", "")
    prova("«arrivata»: l'avviso a chi ha pagato, mai a chi e' fuori",
          (True, ""), ("è arrivata da Un tempo per te: mettiti d'accordo "
                       "per il ritiro" in detti_a(COMPRA), detti_a(ALTRO)))
    banco.DETTO.clear()
    asyncio.run(SRV.sollecita_ritiri_fermi())
    prova("...e il passo dei solleciti riparte da oggi, non da settimane fa",
          "", detti_a(COMPRA))
    db_esegui("UPDATE ordini SET sollecito_ritiro_il=? WHERE id=?",
              vecchio, oid)
    asyncio.run(SRV.sollecita_ritiri_fermi())
    prova("passato il passo, il sollecito di sempre", True,
          "risulta ancora da concludere" in detti_a(COMPRA))


def scena_blocco():
    print("\n── 9. DALLA SECONDA VOLTA, NIENTE PRENOTAZIONI ──")
    gid = apri({"titolo": "Secondo giro"})
    m3 = prodotti_di(gid)[0]
    v = prenota(gid, ALTRO, [{"p": m3, "q": 1}])
    prova("con un segno si prenota ancora", "prenotata", v["mia"]["stato"])
    banco.come(VENDE)
    banco.chiama(SRV.chiudi_gruppo, gid, "", "")
    banco.chiama(SRV.gruppo_parte, gid, "", "")
    db_esegui("UPDATE gruppi SET paga_entro=? WHERE id=?",
              int(time.time()) - 1, gid)
    giro()
    prova("seconda volta non pagata", 2,
          db_uno("SELECT COUNT(*) FROM gruppo_quote WHERE compratore_id=? "
                 "AND stato='non_pagata'", ALTRO)[0])
    gid3 = apri({"titolo": "Terzo giro"})
    alza("dalla seconda, il blocco in quel negozio", lambda: prenota(
        gid3, ALTRO, [{"p": prodotti_di(gid3)[0], "q": 1}]), 403,
         "due prenotazioni non pagate")
    prova("...e la pagina lo sa", True, vista(gid3, ALTRO)["bloccato"])
    return gid3


def scena_non_parte(gid):
    print("\n── 10. «✕ NON PARTE» E «⏹ CHIUDI ADESSO» ──")
    prenota(gid, COMPRA, [{"p": prodotti_di(gid)[1], "q": 1}])
    banco.come(VENDE)
    alza("non si decide finche' si raccoglie", lambda: banco.chiama(
        SRV.gruppo_non_parte, gid, "", ""), 400, "")
    banco.chiama(SRV.chiudi_gruppo, gid, "", "")
    prova("«⏹ Chiudi adesso»", ("chiuso", "a_mano"),
          tuple(db_uno("SELECT stato, chiuso_perche FROM gruppi WHERE id=?",
                       gid)))
    banco.DETTO.clear()
    banco.chiama(SRV.gruppo_non_parte, gid, "", "")
    prova("non parte: nessun annuncio privato, l'avviso a chi aveva "
          "prenotato", (0, True),
          (db_uno("SELECT COUNT(*) FROM gruppo_quote WHERE gruppo_id=? AND "
                  "annuncio_id>0", gid)[0],
           "non è partito. Non hai pagato niente" in detti_a(COMPRA)))


def scena_rimborso(oid):
    print("\n── 11. IL RIMBORSO NON RIMETTE IN VETRINA ──")
    aid = banco.riga(oid)["annuncio_id"]
    # la riga del rimborso di una disputa, cosi' com'e' nel server: la
    # stessa UPDATE, letta dal sorgente (non ricopiata)
    import re
    src = open(SRV.__file__, encoding="utf-8").read()
    # (18 dic 2026, revisione) il rimborso riaccende SOLO chi era in
    # vetrina ('attivo' o 'venduto'): il gruppo, come la revisione o il
    # rimosso, resta com'era
    m = re.search(r'"UPDATE annunci SET quantita=quantita\+\?, "\s*'
                  r'"quantita_max=MAX\(quantita_max,quantita\+\?\), "\s*'
                  r'"stato=CASE WHEN stato IN \(\'attivo\',\'venduto\'\) "\s*'
                  r'"THEN \? ELSE stato END WHERE id=\?"', src)
    prova("il rimborso della disputa conosce lo stato 'gruppo'", True,
          bool(m))
    # lo stato di chi era in vetrina e' un parametro: 'attivo', o
    # 'nascosto' se chi vende e' bannato. Nessuno dei due tocca il gruppo
    sql = ("UPDATE annunci SET quantita=quantita+?, quantita_max=MAX("
           "quantita_max,quantita+?), stato=CASE WHEN stato IN ('attivo',"
           "'venduto') THEN ? ELSE stato END WHERE id=?")
    db_esegui(sql, 1, 1, "attivo", aid)
    prova("...e l'annuncio privato resta privato", "gruppo",
          db_uno("SELECT stato FROM annunci WHERE id=?", aid)[0])


def scena_pagamenti_lenti():
    print("\n── 11b. ON-CHAIN E $₿ARATTO VICINO ALLA FINE DELLE ORE ──")
    gid = apri({"titolo": "Giro dei lenti"})
    p = prodotti_di(gid)[0]
    prenota(gid, COMPRA, [{"p": p, "q": 1}])
    prenota(gid, TERZO, [{"p": p, "q": 1}])
    banco.come(VENDE)
    banco.chiama(SRV.chiudi_gruppo, gid, "", "")
    banco.chiama(SRV.gruppo_parte, gid, "", "")
    def quota(chi):
        return db_uno("SELECT annuncio_id, stato FROM gruppo_quote WHERE "
                      "compratore_id=? AND gruppo_id=?", chi, gid)
    q_oc, q_eu = quota(COMPRA)[0], quota(TERZO)[0]
    adesso = int(time.time())
    # COMPRA paga on-chain: l'indirizzo e' nato prima della fine, i sats
    # aspettano le conferme (la riga di `onchain_ordini` in 'attesa')
    con = SRV._onchain_db_ordini()
    con.execute(
        "INSERT INTO onchain_ordini(indirizzo_id, annuncio_id, compratore_id,"
        " venditore_id, prezzo_sats, margine_sats, importo_sats, incasso,"
        " rimborso, stato, scade, creato, aggiornato) VALUES(?,?,?,?,?,?,?,"
        "?,?,'attesa',?,?,?)", (987654, q_oc, COMPRA, VENDE, 82_000, 0,
                                82_000, "x", "y", adesso + 86400,
                                adesso - 3 * ORA, adesso))
    con.commit()
    con.close()
    # TERZO paga con $₿aratto: la fattura nasce prima della fine e la
    # salda uno scambio P2P che e' ancora in corsa
    banco.come(TERZO)
    c = banco.chiama(SRV.compra, None, corpo={"annuncio_id": q_eu,
                                              "consegna": "ritiro"})
    db_esegui("UPDATE ordini SET creato=? WHERE id=?", adesso - 3 * ORA,
              c["ordine_id"])
    vero = SRV.via_euro_ferma_annullo
    SRV.via_euro_ferma_annullo = lambda con, oid, tg: (
        oid == c["ordine_id"] and tg == TERZO)
    try:
        db_esegui("UPDATE gruppi SET paga_entro=? WHERE id=?",
                  adesso - 2 * ORA, gid)
        giro()
        prova("passata l'ora di coda, l'on-chain in attesa si aspetta",
              "da_pagare", quota(COMPRA)[1])
        prova("...e la fattura dello scambio $₿aratto in corsa pure",
              "da_pagare", quota(TERZO)[1])
        prova("...i pagamenti restano aperti, nessun «non pagata» detto",
              ("parte", ""), (db_uno("SELECT stato FROM gruppi WHERE id=?",
                                     gid)[0], detti_a(COMPRA) + detti_a(TERZO)))
        # oltre il tetto dei lenti la parte si chiude comunque
        db_esegui("UPDATE gruppi SET paga_entro=? WHERE id=?",
                  adesso - SRV.GRUPPO_CODA_LENTI_S - ORA, gid)
        giro()
        prova("oltre il tetto dei lenti: «non pagata»",
              ("non_pagata", "non_pagata"), (quota(COMPRA)[1],
                                             quota(TERZO)[1]))
    finally:
        SRV.via_euro_ferma_annullo = vero
    # ...e lo scambio arriva lo stesso: i soldi sono entrati
    banco.chiama(SRV._incassa_ordine, c["ordine_id"])
    prova("pagata in ritardo: l'annuncio privato resta 'gruppo' (mai "
          "fra gli esauriti)", "gruppo",
          db_uno("SELECT stato FROM annunci WHERE id=?", q_eu)[0])
    giro()
    prova("il giro la ripesca: la parte torna «pagata»", "pagata",
          quota(TERZO)[1])
    con = SRV.db()
    prova("...e il segno della penalita' sparisce",
          0, SRV.gruppo_mancati(con, VENDE, TERZO))
    con.close()
    prova("...mentre chi non ha pagato davvero resta fuori", "non_pagata",
          quota(COMPRA)[1])


def scena_leva_e_regole(gid):
    print("\n── 12. LA LEVA SPENTA E LE REGOLE FERREE ──")
    leva = SRV.ORDINI_GRUPPO_ATTIVO
    SRV.ORDINI_GRUPPO_ATTIVO = False
    alza("a leva spenta non si apre", lambda: apri(), 400, "pausa")
    alza("...ne' si prenota", lambda: prenota(
        gid, COMPRA, [{"p": prodotti_di(gid)[0], "q": 1}]), 400, "pausa")
    SRV.ORDINI_GRUPPO_ATTIVO = leva
    validi = {"creato", "locked", "shipped", "delivered", "confirmed",
              "released", "dispute", "return_pending", "return_shipped",
              "refund", "refunded", "annullato"}
    con = SRV.db()
    visti = {r[0] for r in con.execute("SELECT DISTINCT stato FROM ordini")}
    con.close()
    prova("nessuno stato d'ordine nuovo (regola 4)", set(), visti - validi)
    banco.come(ESTRANEO)
    alza("un estraneo non vede il riepilogo", lambda: SRV.gruppo_riepilogo(
        gid, "", ""), 403, "")
    v = vista(gid, ESTRANEO)
    prova("...ne' le prenotazioni degli altri", (False, None),
          (v["mio"], v.get("quote")))
    prova("...ne' il numero Telegram di chi vende (solo il codice del "
          "negozio, come la vetrina)", (False, f"neg{VENDE}00"),
          ("venditore_id" in v, v["negozio_codice"]))


def main():
    print("=" * 66)
    print("  GLI ORDINI DI GRUPPO — il giro vero")
    print("=" * 66)
    avvio()
    scena_giudici()
    scena_listino()
    scena_abilitare()
    scena_aprire()
    gid = scena_prenotare()
    oid = scena_parte(gid)
    scena_48_ore(gid)
    scena_arrivato(gid, oid)
    gid3 = scena_blocco()
    scena_non_parte(gid3)
    scena_rimborso(oid)
    scena_pagamenti_lenti()
    scena_leva_e_regole(gid3)
    print("\n" + "=" * 66)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 66)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
