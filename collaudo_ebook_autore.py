# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELL'EBOOK DELL'AUTORE (16 dic 2026, cantiere ebook-autore;
Andrea: «Sì, fai un cantiere ebook dell'autore»).

IL CASO: chi ha SCRITTO un ebook (o ne ha i diritti) lo carica una volta,
EPUB o PDF, in «Libri e media» › «Ebook e PDF», con la spunta dei diritti
obbligatoria; a ogni pagamento Barattolo lo consegna da solo. Gira la
STORIA sul SERVER VERO con un database usa-e-getta e il nodo di cartone
del banco di casa (`collaudo_lnbits_muto`): pubblica, compra, incasso,
rivelazione, download e modifica sono quelli veri.

Le domande a cui risponde:
  1. le guardie di pubblica: la spunta, il file mancante, un file che non
     e' EPUB ne' PDF (anche rinominato), il peso, la consegna che non e'
     il solo codice online, la leva spenta, la regola delle vendite
     minime dei digitali, il prestito;
  2. un PDF e un EPUB veri entrano: il file e' CIFRATO sul disco, la riga
     dice la spunta, l'annuncio non si esaurisce;
  3. il pagamento: l'ordine parte gia' consegnato, col file dell'annuncio,
     e i due avvisi approvati; due copie in un ordine no;
  4. la rivelazione: prima il file non si legge, poi e' il PDF giusto, col
     nome dal titolo senza simboli; chi vende non corregge;
  5. la nuova edizione: chi compra dopo riceve il file nuovo, chi aveva
     comprato tiene il suo, e il vecchio resta sul disco finche' un
     ordine lo cita;
  6. a leva spenta l'incasso non consegna niente (si torna a mano);
  7. l'annuncio che smette d'essere un ebook non consegna piu' il file.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco), e i file vanno in una
cartella usa-e-getta. Nessuna rete, nessuna chiave.

USO:  python collaudo_ebook_autore.py
"""

import asyncio
import base64
import io
import os
import tempfile
import zipfile

import collaudo_lnbits_muto as banco

prova = banco.prova
SRV = None
CARTELLA = ""
PREZZO = 15_000


def pdf_finto(n=0, lunghezza=2000) -> bytes:
    corpo = (b"%PDF-1.4\n% ebook di prova " + str(n).encode() + b"\n")
    return corpo + b"x" * max(0, lunghezza - len(corpo)) + b"\n%%EOF\n"


def epub_finto() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml", "<container/>")
        z.writestr("OEBPS/capitolo1.xhtml", "<p>C'era una volta</p>")
    return out.getvalue()


def zip_non_epub() -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("mimetype", "application/zip")
    return out.getvalue()


def data_url(raw: bytes, tipo="application/pdf") -> str:
    return f"data:{tipo};base64," + base64.b64encode(raw).decode()


def jpeg_vero(seme=0):
    from PIL import Image
    img = Image.new("RGB", (240, 180))
    px = img.load()
    for y in range(180):
        for x in range(240):
            px[x, y] = ((x * 7 + seme) % 256, (y * 5) % 256,
                        (x + y + seme) % 256)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def avvio():
    global SRV, CARTELLA
    banco.avvio()
    SRV = banco.SRV
    CARTELLA = tempfile.mkdtemp(prefix="barattolo-ebook-")
    # i file in una cartella usa-e-getta, mai dentro contenuti/ o foto/
    SRV.CONTENUTI_DIR = os.path.join(CARTELLA, "contenuti")
    SRV.EBOOK_DIR = os.path.join(SRV.CONTENUTI_DIR, "ebook")
    os.makedirs(SRV.EBOOK_DIR, exist_ok=True)
    SRV.FOTO_DIR = os.path.join(CARTELLA, "foto")
    os.makedirs(SRV.FOTO_DIR, exist_ok=True)

    async def zitto(*a, **k):
        return None

    async def lotto_finto(voci):
        return {}

    SRV.moderazione_ai = zitto
    SRV.moderazione_ai_lotto = lotto_finto
    for nome in ("annuncio_su_nostr", "promo_venduto",
                 "avvisa_contatto_mancante"):
        setattr(SRV, nome, zitto)
    SRV.accoda_promo = lambda *a, **k: None
    SRV.accoda_match = lambda *a, **k: None
    # il tetto del primo acquisto e le vendite minime hanno le loro
    # prove: qui si spengono, e la scena 1 riaccende le vendite minime
    SRV.TETTO_DIGITALE_NUOVI = 0
    SRV.DIGITALE_MIN_VENDITE = 0


def come(tg_id, admin=False):
    """Come quella del banco, piu' il first_name che pubblica scrive
    nella nota ai moderatori."""
    SRV.verifica_utente = lambda *a, **k: {
        "id": tg_id, "nome": f"U{tg_id}", "first_name": f"U{tg_id}",
        "username": f"u{tg_id}", "admin": admin}


def chiama(fn, *args, corpo=None):
    """La rotta VERA: torna (200, risposta) o (codice, detail)."""
    async def leggi(_req):
        return corpo
    if corpo is not None:
        SRV.leggi_json = leggi

    async def giro():
        try:
            return 200, await fn(*args)
        except SRV.HTTPException as e:
            return e.status_code, e.detail
    return asyncio.run(giro())


_n = [0]
FOTO = None


def corpo_ebook(extra=None, raw=None, tipo="application/pdf"):
    global FOTO
    if FOTO is None:
        FOTO = data_url(jpeg_vero(5), "image/jpeg")
    _n[0] += 1
    c = {"titolo": f"Il mio libro su Bitcoin ₿ n. {_n[0]}",
         "prezzo_sats": PREZZO, "categoria": "Libri e media",
         "sottocategoria": "ebook", "zona": "", "consegna": "digitale",
         "descrizione": "Il mio primo ebook, scritto da me",
         "foto": [FOTO], "ebook_diritti": True,
         "ebook_file": data_url(raw if raw is not None else pdf_finto(_n[0]),
                                tipo)}
    c.update(extra or {})
    return c


def pubblica(corpo):
    come(222)
    codice, r = chiama(SRV.pubblica, None, "", "", corpo=corpo)
    if codice == 200:
        con = SRV.db()
        con.execute("UPDATE annunci SET stato='attivo' WHERE id=?",
                    (r["id"],))
        con.commit()
        con.close()
    return codice, r


def rifiuta(nome, corpo, dentro, codice_atteso=400):
    codice, r = pubblica(corpo)
    dice = dentro.lower() in str(r).lower()
    prova(nome, (codice_atteso, True), (codice, dice))
    if not dice:
        print(f"      testo: {r!r}")


def db_uno(sql, *args):
    con = SRV.db()
    r = con.execute(sql, args).fetchone()
    con.close()
    return r


def compra(aid, pezzi=1):
    come(111)
    codice, c = chiama(SRV.compra, None,
                       corpo={"annuncio_id": aid, "quantita": pezzi,
                              "consegna": "digitale"})
    if codice != 200:
        return codice, c
    oid = c["ordine_id"]
    banco.DETTO.clear()
    banco.AVVISI.clear()
    banco.chiama(SRV._incassa_ordine, oid)
    return 200, oid


def detti_a(chi):
    return " || ".join(t for c, t in banco.DETTO if c == chi)


def leggi_file(oid, chi=111):
    come(chi)
    codice, r = chiama(SRV.leggi_foto_contenuto, oid, "", "", "")
    return codice, r


# ---------------------------------------------------------------
def scena_guardie():
    print("\n── 1. LE GUARDIE DI PUBBLICA ──")
    rifiuta("senza la spunta dei diritti no",
            corpo_ebook({"ebook_diritti": False}), "ne ha i diritti")
    rifiuta("senza il file no", corpo_ebook({"ebook_file": ""}),
            "EPUB o PDF")
    rifiuta("una foto non e' un ebook",
            corpo_ebook(raw=jpeg_vero(1), tipo="image/jpeg"), "EPUB o PDF")
    rifiuta("una foto travestita da PDF nemmeno (decidono i byte)",
            corpo_ebook(raw=jpeg_vero(2), tipo="application/pdf"),
            "EPUB o PDF")
    rifiuta("uno ZIP che non e' un EPUB no",
            corpo_ebook(raw=zip_non_epub(), tipo="application/epub+zip"),
            "EPUB o PDF")
    vecchio = SRV.EBOOK_MAX_MB
    SRV.EBOOK_MAX_MB = 1
    rifiuta("oltre il peso massimo no, e dice quanto",
            corpo_ebook(raw=pdf_finto(9, 1024 * 1024 + 10)), "al massimo 1 MB")
    SRV.EBOOK_MAX_MB = vecchio
    rifiuta("un ebook spedito no",
            corpo_ebook({"consegna": "spedizione", "spedizione_sats": 1000,
                         "condizione": "nuovo", "zona": "Pavia (PV)"}),
            "così com'è")
    rifiuta("un ebook in prestito no", corpo_ebook({"prestito": True}),
            "")
    SRV.EBOOK_ATTIVO = False
    try:
        rifiuta("a leva spenta no", corpo_ebook(), "spenti")
    finally:
        SRV.EBOOK_ATTIVO = True
    SRV.DIGITALE_MIN_VENDITE = 1
    try:
        rifiuta("a leva accesa la regola dei digitali vale anche qui",
                corpo_ebook(), "consegna digitale non è disponibile")
    finally:
        SRV.DIGITALE_MIN_VENDITE = 0
    prova("nessun annuncio nato dai no", 0,
          db_uno("SELECT COUNT(*) FROM annunci")[0])
    prova("...e nessun file rimasto sul disco", [],
          os.listdir(SRV.EBOOK_DIR))


def scena_pubblica():
    print("\n── 2. UN PDF E UN EPUB VERI ENTRANO ──")
    raw = pdf_finto(100)
    codice, r = pubblica(corpo_ebook(raw=raw))
    prova("il PDF si pubblica", 200, codice)
    aid = r["id"]
    a = db_uno("SELECT sottocategoria, consegna, quantita FROM annunci "
               "WHERE id=?", aid)
    prova("e' un ebook, codice online, che non si esaurisce",
          ("ebook", "digitale", SRV.MAX_QUANTITA_ANNUNCIO), tuple(a))
    e = db_uno("SELECT file, tipo, byte, diritti_il FROM ebook_file "
               "WHERE annuncio_id=?", aid)
    prova("la riga dice file, tipo, peso e la spunta",
          (True, "application/pdf", len(raw), True),
          (e[0].startswith("ebook/") and e[0].endswith(".pdf"), e[1], e[2],
           e[3] > 0))
    sul_disco = open(os.path.join(SRV.CONTENUTI_DIR, e[0]), "rb").read()
    prova("sul disco il file e' cifrato (non e' il PDF in chiaro)", False,
          sul_disco.startswith(b"%PDF"))
    prova("...e si decifra uguale", raw, SRV._decifra_blob(sul_disco))
    codice, r2 = pubblica(corpo_ebook(raw=epub_finto(),
                                      tipo="application/epub+zip"))
    prova("anche l'EPUB si pubblica", 200, codice)
    prova("...riconosciuto dai byte", "application/epub+zip",
          db_uno("SELECT tipo FROM ebook_file WHERE annuncio_id=?",
                 r2["id"])[0])
    return aid, raw


def scena_pagamento(aid, raw):
    print("\n── 3. IL PAGAMENTO CONSEGNA DA SOLO ──")
    codice, r = compra(aid, 2)
    prova("due copie in un ordine no", (400, True),
          (codice, "una copia" in str(r)))
    codice, oid = compra(aid)
    prova("l'ordine nasce", 200, codice)
    o = banco.riga(oid)
    f = db_uno("SELECT file FROM ebook_file WHERE annuncio_id=?", aid)[0]
    prova("pagato = gia' consegnato, col file dell'annuncio",
          ("shipped", "Consegna digitale", f),
          (o["stato"], o["corriere"], o["contenuto_file"]))
    prova("chi compra legge l'avviso approvato", True,
          "è pronto:</b> apri l'ordine e tocca «📥 Scarica l'ebook»"
          in detti_a(111))
    prova("chi vende sa che l'ha consegnata Barattolo", True,
          "hai venduto una copia, l'ha consegnata Barattolo" in detti_a(222))
    prova("l'annuncio resta in vendita", ("attivo", True),
          (db_uno("SELECT stato FROM annunci WHERE id=?", aid)[0],
           db_uno("SELECT quantita FROM annunci WHERE id=?", aid)[0] > 1000))
    return oid


def scena_rivelazione(oid, raw):
    print("\n── 4. LA RIVELAZIONE E IL FILE ──")
    codice, r = leggi_file(oid)
    prova("prima della rivelazione il file non si legge", (400, True),
          (codice, "Rivela prima" in str(r)))
    come(111)
    d = banco.chiama(SRV.leggi_contenuto_digitale, oid, "", "", None)
    o = banco.riga(oid)
    prova("la prima lettura e' la ricevuta", ("delivered", True),
          (o["stato"], o["consegnato"] > 0))
    prova("...e porta la scheda del documento", (True, "application/pdf"),
          (d["documento"], d["documento_tipo"]))
    codice, r = leggi_file(oid)
    prova("adesso il file e' il PDF caricato", (200, raw), (codice, r.body))
    disp = r.headers.get("content-disposition", "")
    prova("il nome viene dal titolo, senza simboli", True,
          'filename="Il mio libro su Bitcoin n. 3.pdf"' in disp
          or ('filename="Il mio libro su Bitcoin' in disp
              and disp.isascii() and disp.endswith('.pdf"')))
    codice, r = leggi_file(oid, chi=333)
    prova("un estraneo no", 400, codice)
    come(222)
    codice, r = chiama(SRV.consegna_digitale, oid, None, "", "",
                       corpo={"contenuto": "un altro"})
    prova("chi vende non lo corregge: la nuova edizione sta nell'annuncio",
          (400, True), (codice, "Modifica" in str(r)))
    prova("l'ordine e' un ebook per la lista degli ordini", True,
          SRV.e_ordine_ebook(banco.riga(oid)))


def scena_edizione(aid, raw, oid_vecchio):
    print("\n── 5. LA NUOVA EDIZIONE ──")
    vecchio_file = db_uno("SELECT file FROM ebook_file WHERE annuncio_id=?",
                          aid)[0]
    # la modifica si ferma con un affare aperto (la regola di sempre)
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='released' WHERE id=?",
                (oid_vecchio,))
    con.commit()
    con.close()
    nuovo = pdf_finto(777, 3000)
    come(222)
    corpo = corpo_ebook(raw=nuovo)
    corpo["titolo"] = db_uno("SELECT titolo FROM annunci WHERE id=?", aid)[0]
    codice, r = chiama(SRV.modifica_annuncio, aid, None, "", "", corpo=corpo)
    prova("la modifica col file nuovo passa", 200, codice)
    nuovo_file = db_uno("SELECT file FROM ebook_file WHERE annuncio_id=?",
                        aid)[0]
    prova("l'annuncio punta al file nuovo", True, nuovo_file != vecchio_file)
    prova("il vecchio resta sul disco: un ordine lo cita", True,
          os.path.isfile(os.path.join(SRV.CONTENUTI_DIR, vecchio_file)))
    codice, r = leggi_file(oid_vecchio)
    prova("chi aveva comprato scarica ancora la sua copia", (200, raw),
          (codice, r.body))
    codice, oid = compra(aid)
    come(111)
    banco.chiama(SRV.leggi_contenuto_digitale, oid, "", "", None)
    codice, r = leggi_file(oid)
    prova("chi compra adesso riceve la nuova edizione", (200, nuovo),
          (codice, r.body))
    # un ritocco al prezzo senza file conserva l'edizione
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='released' WHERE id=?", (oid,))
    con.commit()
    con.close()
    corpo = corpo_ebook()
    corpo.pop("ebook_file")
    corpo["titolo"] = db_uno("SELECT titolo FROM annunci WHERE id=?", aid)[0]
    corpo["prezzo_sats"] = PREZZO + 1000
    come(222)
    codice, r = chiama(SRV.modifica_annuncio, aid, None, "", "", corpo=corpo)
    prova("un ritocco senza file conserva l'edizione", (200, nuovo_file),
          (codice, db_uno("SELECT file FROM ebook_file WHERE annuncio_id=?",
                          aid)[0]))
    return aid


def scena_leva(aid):
    print("\n── 6. LA LEVA SPENTA ──")
    SRV.EBOOK_ATTIVO = False
    try:
        codice, oid = compra(aid)
        prova("a leva spenta l'incasso non consegna niente",
              ("locked", ""), (banco.riga(oid)["stato"],
                               banco.riga(oid)["contenuto_file"] or ""))
    finally:
        SRV.EBOOK_ATTIVO = True
    con = SRV.db()
    con.execute("UPDATE ordini SET stato='annullato' WHERE id=?", (oid,))
    con.commit()
    con.close()


def scena_non_piu_ebook(aid):
    print("\n── 7. NON PIU' UN EBOOK ──")
    con = SRV.db()
    # la modifica di piu' annunci puo' cambiargli la sottocategoria
    con.execute("UPDATE annunci SET sottocategoria='libri' WHERE id=?",
                (aid,))
    con.commit()
    con.close()
    codice, oid = compra(aid)
    prova("il file non parte da solo", ("locked", ""),
          (banco.riga(oid)["stato"], banco.riga(oid)["contenuto_file"] or ""))


def main():
    print("=" * 58)
    print("  L'EBOOK DELL'AUTORE — il giro vero")
    print("=" * 58)
    avvio()
    con = SRV.db()
    con.execute("DELETE FROM annunci")
    con.execute("DELETE FROM ordini")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(222,'Autrice','neg22222',1,"
                "'autrice@wallet.tld')")
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,registrato,"
                "ln_address) VALUES(111,'Lettore','neg11111',1,"
                "'lettore@wallet.tld')")
    con.commit()
    con.close()
    scena_guardie()
    aid, raw = scena_pubblica()
    oid = scena_pagamento(aid, raw)
    scena_rivelazione(oid, raw)
    scena_edizione(aid, raw, oid)
    scena_leva(aid)
    scena_non_piu_ebook(aid)
    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    raise SystemExit(main())
