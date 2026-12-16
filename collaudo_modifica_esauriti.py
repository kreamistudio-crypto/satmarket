# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELLA MODIFICA SUGLI ESAURITI (16 dic 2026, cantiere
modifica-esauriti, Andrea: «sui prodotti esauriti non ci sono tutti i
pulsanti come quello di modifica, che potrebbe essere utile prima di
rifornire il prodotto»).

Gira il SERVER VERO su un database usa-e-getta e risponde alle domande
su cui il cantiere si regge:

  · un esaurito si modifica, e coi pezzi a zero (o senza la chiave, o
    con un numero rotto) RESTA esaurito: niente vetrina, Nostr «sold»,
    il canale non si tocca;
  · coi pezzi scritti torna in vendita come dopo «🔄 Rifornisci»: Nostr
    «active», il canale perde la spunta;
  · una modifica finita in revisione con zero pezzi, approvata, torna
    esaurita (mai attiva a zero) e il bot lo dice;
  · le guardie di ieri restano: asta, importato, ordine in corso, altri
    stati.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server. Le due piazze sono registri: si misura se il
gancio PARTE e con quale parola.

USO:  python collaudo_modifica_esauriti.py
"""

import asyncio
import os
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
NOSTR, CANALE, DETTO = [], [], []
VERDETTO = [None]   # cosa risponde la moderazione AI finta
FOTO = "data:image/jpeg;base64,"


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  [ok] {nome}")
    else:
        FALLITE += 1
        print(f"  [NO] {nome}\n       atteso: {atteso!r}\n       avuto:  {avuto!r}")


def jpeg_vero(seme=0):
    """Una foto che non e' una tinta unita (il server scarta le vuote)."""
    import base64
    import io
    from PIL import Image
    img = Image.new("RGB", (240, 180))
    px = img.load()
    for y in range(180):
        for x in range(240):
            px[x, y] = ((x * 7 + seme) % 256, (y * 5) % 256,
                        (x + y + seme) % 256)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(
        out.getvalue()).decode()


def avvio():
    global SRV, FOTO
    if "server" in sys.modules:
        raise SystemExit("[!] server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    tmp = tempfile.mkdtemp(prefix="barattolo-modifica-esauriti-")
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999]
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = os.path.join(tmp, "usa-e-getta.db")
    sys.modules["config"] = cfg
    if "anthropic" not in sys.modules:
        finto = types.ModuleType("anthropic")
        finto.Anthropic = lambda **k: types.SimpleNamespace(messages=None)
        sys.modules["anthropic"] = finto
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server
    server.init_db()
    server.FOTO_DIR = os.path.join(tmp, "foto")
    os.makedirs(server.FOTO_DIR, exist_ok=True)
    FOTO = jpeg_vero(7)

    async def nostr_finto(aid, status, **k):
        NOSTR.append((aid, status))
        return False

    async def canale_finto(aid, venduto=True):
        CANALE.append((aid, venduto))

    async def notifica_finta(chi, testo, *a, **k):
        DETTO.append((chi, testo))

    async def moderazione_finta(*a, **k):
        return VERDETTO[0]

    async def zitto(*a, **k):
        return None

    async def lotto_finto(voci):
        return {}

    server.annuncio_su_nostr = nostr_finto
    server.promo_venduto = canale_finto
    server.notifica = notifica_finta
    server.moderazione_ai = moderazione_finta
    server.moderazione_ai_lotto = lotto_finto
    for nome in ("notifica_admin", "premia_distintivi", "premia_xp",
                 "avvisa_revisione", "ritira_da_nostr", "promo_rimuovi"):
        setattr(server, nome, zitto)
    server.accoda_promo = lambda *a, **k: None
    server.accoda_match = lambda *a, **k: None
    con = server.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato)"
                " VALUES(222,'Vende','neg22222',1)")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato)"
                " VALUES(111,'Compra','neg11111',1)")
    con.commit()
    con.close()


def come(tg_id):
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "first_name": f"U{tg_id}",
        "username": f"u{tg_id}", "admin": False}


def chiama(rotta, corpo, *argomenti):
    """La rotta VERA: torna (200, risposta) o (codice, detail)."""
    async def leggi(_req):
        return corpo
    SRV.leggi_json = leggi

    async def giro():
        try:
            r = rotta(*argomenti)
            if asyncio.iscoroutine(r):
                r = await r
            await asyncio.sleep(0.05)
            return 200, r
        except SRV.HTTPException as e:
            return e.status_code, e.detail
    return asyncio.run(giro())


_n = [0]


def pubblica(pezzi=2, **extra):
    come(222)
    _n[0] += 1
    corpo = {"titolo": f"Granola cocco e mandorle {_n[0]}",
             "prezzo_sats": 15100, "categoria": "Altro", "zona": "Pavia (PV)",
             "descrizione": "Fatta a mano", "consegna": "spedizione",
             "spedizione_sats": 2000, "quantita": pezzi,
             "condizione": "nuovo", "foto": [FOTO]}
    codice, r = chiama(SRV.pubblica, corpo, None)
    if codice != 200:
        raise SystemExit(f"[!] pubblica ha risposto {codice}: {r}")
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='attivo' WHERE id=?", (r["id"],))
    if extra:
        con.execute("UPDATE annunci SET " + ", ".join(f"{k}=?" for k in extra)
                    + " WHERE id=?", (*extra.values(), r["id"]))
    con.commit()
    con.close()
    return r["id"]


def esaurisci(aid):
    """Il gesto vero di chi ha finito le scorte: «⏸ Segna esaurito»."""
    come(222)
    codice, r = chiama(SRV.ricarica_quantita, {"quantita": 0}, aid, None)
    if codice != 200 or not r.get("esaurito"):
        raise SystemExit(f"[!] la pausa ha risposto {codice}: {r}")


def modifica(aid, **extra):
    """Il corpo che manda il form di Modifica: la foto che resta per nome."""
    come(222)
    corpo = {"titolo": extra.pop("titolo", colonna(aid, "titolo")),
             "prezzo_sats": 15100, "categoria": "Altro", "zona": "Pavia (PV)",
             "descrizione": extra.pop("descrizione", "Fatta a mano"),
             "consegna": "spedizione", "spedizione_sats": 2000,
             "condizione": "nuovo", **extra}
    return chiama(SRV.modifica_annuncio, corpo, aid, None)


def colonna(aid, nome):
    con = SRV.db()
    r = con.execute(f"SELECT {nome} FROM annunci WHERE id=?", (aid,)).fetchone()
    con.close()
    return r[0] if r else None


def svuota():
    del NOSTR[:], CANALE[:], DETTO[:]
    VERDETTO[0] = None


# ---------------------------------------------------------------
def prove_resta_esaurito():
    print("\n── ✏️ MODIFICA CON ZERO PEZZI: RESTA ESAURITO ──")
    aid = pubblica()
    esaurisci(aid)
    prova("partenza: esaurito a zero", ["venduto", 0],
          [colonna(aid, "stato"), colonna(aid, "quantita")])
    svuota()
    codice, r = modifica(aid, titolo="Granola Cocco & Mandorle 200 g",
                         quantita=0)
    prova("la modifica passa (200)", 200, codice)
    prova("...e risponde che resta esaurito", [True, False],
          [r.get("esaurito"), r.get("riattivato")] if codice == 200 else r)
    prova("il titolo nuovo e' scritto", "Granola Cocco & Mandorle 200 g",
          colonna(aid, "titolo"))
    prova("resta 'venduto' a zero pezzi", ["venduto", 0],
          [colonna(aid, "stato"), colonna(aid, "quantita")])
    prova("la memoria dei pezzi avuti non si perde", 2,
          colonna(aid, "quantita_max"))
    prova("Nostr riceve il testo nuovo come «sold»", [(aid, "sold")], NOSTR)
    prova("il canale non si tocca", [], CANALE)

    print("\n── SENZA LA CHIAVE, O CON UN NUMERO ROTTO ──")
    for nome, extra in (("senza la chiave", {}),
                        ("col campo vuoto", {"quantita": ""}),
                        ("con «-3»", {"quantita": -3}),
                        ("con «abc»", {"quantita": "abc"}),
                        ("con un booleano", {"quantita": True})):
        svuota()
        codice, _ = modifica(aid, **extra)
        prova(f"{nome}: 200 e resta esaurito a zero",
              [200, "venduto", 0, [(aid, "sold")], []],
              [codice, colonna(aid, "stato"), colonna(aid, "quantita"),
               NOSTR, CANALE])


def prove_torna_in_vendita():
    print("\n── ✏️ MODIFICA CON I PEZZI: TORNA IN VENDITA ──")
    aid = pubblica()
    esaurisci(aid)
    svuota()
    codice, r = modifica(aid, quantita=3)
    prova("la modifica passa e dice il passaggio", [200, False, True],
          [codice, r.get("esaurito"), r.get("riattivato")]
          if codice == 200 else [codice, r])
    prova("torna 'attivo' coi suoi tre pezzi", ["attivo", 3, 3],
          [colonna(aid, "stato"), colonna(aid, "quantita"),
           colonna(aid, "quantita_max")])
    prova("Nostr «active», il canale toglie la spunta",
          ([(aid, "active")], [(aid, False)]), (NOSTR, CANALE))
    svuota()
    codice, r = modifica(aid, quantita=3)
    prova("ritoccare un attivo non dice passaggi ne' tocca il canale",
          [200, False, False, []],
          [codice, r.get("esaurito"), r.get("riattivato"), CANALE])
    prova("su un attivo lo zero resta il pavimento di ieri (1 pezzo)",
          [200, "attivo", 1],
          [modifica(aid, quantita=0)[0], colonna(aid, "stato"),
           colonna(aid, "quantita")])


def prove_revisione():
    print("\n── LA REVISIONE: APPROVATA, TORNA ESAURITA ──")
    aid = pubblica()
    esaurisci(aid)
    svuota()
    VERDETTO[0] = ("dubbio", "da guardare")
    codice, r = modifica(aid, quantita=0)
    prova("la modifica in dubbio va in revisione",
          [200, True, "revisione", 0],
          [codice, r.get("revisione") if codice == 200 else r,
           colonna(aid, "stato"), colonna(aid, "quantita")])
    svuota()
    ok, testo = asyncio.run(SRV.decidi_revisione(aid, "pubblica", 999))
    prova("l'approvazione la rimette esaurita, mai attiva a zero",
          [True, "venduto", 0],
          [ok, colonna(aid, "stato"), colonna(aid, "quantita")])
    prova("il moderatore legge che e' esaurito", True, "esaurito" in testo)
    prova("Nostr «sold», niente canale", ([(aid, "sold")], []),
          (NOSTR, CANALE))
    prova("chi vende sa che e' approvato ma ancora esaurito", [True, False],
          [any(c == 222 and "È ancora esaurito" in t for c, t in DETTO),
           any("è in vetrina" in t for c, t in DETTO)])

    print("\n── LA REVISIONE CON I PEZZI: APPROVATA, TORNA IN VETRINA ──")
    svuota()
    VERDETTO[0] = ("dubbio", "da guardare")
    modifica(aid, quantita=2)
    prova("in revisione coi due pezzi", ["revisione", 2],
          [colonna(aid, "stato"), colonna(aid, "quantita")])
    svuota()
    asyncio.run(SRV.decidi_revisione(aid, "pubblica", 999))
    prova("approvata torna attiva, col messaggio di sempre",
          ["attivo", True],
          [colonna(aid, "stato"),
           any("è in vetrina" in t for c, t in DETTO)])


def prove_tetti_esauriti():
    """Revisione della promozione (16 dic 2026): servizio, abbonamento ed
    ebook tornano al tetto in modifica, e sull'esaurito quel tetto lo
    rimetteva in vendita al primo refuso corretto."""
    print("\n── EBOOK E ABBONAMENTO ESAURITI: IL REFUSO NON LI RIACCENDE ──")
    casi = (
        ("ebook", {"categoria": "Libri e media", "sottocategoria": "ebook",
                   "consegna": "digitale", "spedizione_sats": 0},
         {"categoria": "Libri e media", "consegna": "digitale",
          "spedizione_sats": 0}),
        ("abbonamento", {"consegna": "digitale", "abbonamento": 1,
                         "spedizione_sats": 0},
         {"consegna": "digitale", "spedizione_sats": 0}),
    )
    for nome, colonne, corpo in casi:
        aid = pubblica(**colonne)
        if nome == "ebook":
            con = SRV.db()
            con.execute("INSERT INTO ebook_file(annuncio_id, file, tipo, "
                        "nome, byte, diritti_il, caricato) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (aid, "ebook/e_prova.pdf", "application/pdf", "",
                         10, 1, 1))
            con.commit()
            con.close()
        con = SRV.db()
        con.execute("UPDATE annunci SET stato='venduto', quantita=0 "
                    "WHERE id=?", (aid,))
        con.commit()
        con.close()
        for come_detto, extra in (("senza numero", {}),
                                  ("con lo zero", {"quantita": 0}),
                                  ("con «abc»", {"quantita": "abc"})):
            svuota()
            codice, r = modifica(aid, titolo=f"Refuso corretto {nome}",
                                 **corpo, **extra)
            prova(f"{nome} {come_detto}: resta esaurito a zero",
                  [200, "venduto", 0, []],
                  [codice, colonna(aid, "stato"), colonna(aid, "quantita"),
                   CANALE] if codice == 200 else [codice, r])
        svuota()
        codice, r = modifica(aid, **corpo, quantita=1)
        prova(f"{nome} con un numero vero: torna in vendita al tetto",
              [200, "attivo", SRV.MAX_QUANTITA_ANNUNCIO],
              [codice, colonna(aid, "stato"), colonna(aid, "quantita")]
              if codice == 200 else [codice, r])


def prove_servizio_esaurito():
    """Il servizio non ha scorte: «Rifornisci» gli dice di no, quindi la
    modifica resta la sua sola strada e lo rimette al tetto come ieri."""
    print("\n── IL SERVIZIO ESAURITO: LA MODIFICA LO RIMETTE AL TETTO ──")
    SRV.SERVIZI_ATTIVI = True
    try:
        aid = pubblica(consegna="servizio", spedizione_sats=0)
        con = SRV.db()
        con.execute("UPDATE annunci SET stato='venduto', quantita=0 "
                    "WHERE id=?", (aid,))
        con.commit()
        con.close()
        svuota()
        codice, r = modifica(aid, consegna="servizio", spedizione_sats=0)
        prova("servizio senza numero: torna al tetto (nessun Rifornisci)",
              [200, "attivo", SRV.MAX_QUANTITA_ANNUNCIO],
              [codice, colonna(aid, "stato"), colonna(aid, "quantita")]
              if codice == 200 else [codice, r])
    finally:
        SRV.SERVIZI_ATTIVI = False


def prove_riacceso_in_revisione():
    """Revisione della promozione (16 dic 2026): l'esaurito riacceso da
    una modifica finita in revisione non si compra finche' un moderatore
    non decide: il post tiene la spunta e in piazza resta «sold»; li
    aggiorna l'approvazione."""
    print("\n── RIACCESO MA IN REVISIONE: CANALE E PIAZZA ASPETTANO ──")
    aid = pubblica(post_canale_id=77)
    esaurisci(aid)
    svuota()
    VERDETTO[0] = ("dubbio", "da guardare")
    codice, r = modifica(aid, quantita=2)
    prova("in revisione coi pezzi: canale e piazza fermi",
          [200, "revisione", [], []],
          [codice, colonna(aid, "stato"), CANALE, NOSTR])
    svuota()
    asyncio.run(SRV.decidi_revisione(aid, "pubblica", 999))
    prova("approvata: il post perde la spunta, piazza «active»",
          ["attivo", [(aid, False)], [(aid, "active")]],
          [colonna(aid, "stato"), CANALE, NOSTR])


def prove_guardie():
    print("\n── LE GUARDIE DI IERI ──")
    # un ordine ancora vivo sull'esaurito (spedito, non concluso)
    aid = pubblica()
    esaurisci(aid)
    adesso = int(time.time())
    con = SRV.db()
    con.execute("INSERT INTO ordini(annuncio_id,compratore_id,venditore_id,"
                "prezzo_sats,stato,creato,aggiornato,quantita) "
                "VALUES(?,111,222,15100,'shipped',?,?,1)", (aid, adesso, adesso))
    con.commit()
    con.close()
    codice, testo = modifica(aid, quantita=0)
    prova("un ordine in corso ferma la modifica anche sull'esaurito",
          [400, True, "venduto"],
          [codice, "affare in corso" in str(testo), colonna(aid, "stato")])
    # l'asta venduta e l'importato da Nostr esauriti
    asta = pubblica(asta_base_sats=5000, quantita=1)
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='venduto', quantita=0 WHERE id=?",
                (asta,))
    con.commit()
    con.close()
    prova("l'asta conclusa non si modifica (400)", 400,
          modifica(asta, quantita=0)[0])
    # (la sua pausa vive sui relay: si scrive com'e' arrivata dall'import)
    imp = pubblica(contatto_nostr="npub1qualcuno")
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='venduto', quantita=0 WHERE id=?",
                (imp,))
    con.commit()
    con.close()
    prova("l'importato da Nostr esaurito non si modifica qui (400)",
          [400, "venduto"], [modifica(imp, quantita=0)[0],
                             colonna(imp, "stato")])
    # gli altri stati restano fuori
    via = pubblica()
    con = SRV.db()
    con.execute("UPDATE annunci SET stato='rimosso' WHERE id=?", (via,))
    con.commit()
    con.close()
    prova("un annuncio rimosso non si modifica (400)", 400,
          modifica(via, quantita=0)[0])
    # e l'esaurito d'altri nemmeno
    altrui = pubblica()
    esaurisci(altrui)
    con = SRV.db()
    con.execute("UPDATE annunci SET venditore_id=111 WHERE id=?", (altrui,))
    con.commit()
    con.close()
    prova("l'esaurito di un altro venditore non si modifica (400)", 400,
          modifica(altrui, quantita=0)[0])


def main():
    avvio()
    prove_resta_esaurito()
    prove_torna_in_vendita()
    prove_revisione()
    prove_tetti_esauriti()
    prove_servizio_esaurito()
    prove_riacceso_in_revisione()
    prove_guardie()
    print(f"\n{PASSATE} passate, {FALLITE} fallite")
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
