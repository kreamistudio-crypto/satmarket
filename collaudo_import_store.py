# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEGLI ANNUNCI DA UN ALTRO STORE (17 dic 2026, cantiere
import-store).

Andrea voleva i «connettori» per Vinted, Subito e gli altri store. Lo
studio ha detto di no a leggere le loro pagine (termini che lo vietano,
e Vinted che blocca il VPS), e si' a due porte pulite, che qui si
provano col server VERO su un database usa-e-getta:
  · IL FILE DI ETSY nell'«Importa in blocco»: il CSV degli annunci che
    Etsy da' al negozio entra cosi' com'e' da `/api/import/prepara`,
    tradotto da `importa_store.py` — l'anteprima conta le righe giuste,
    il prezzo in dollari e' uno scarto col suo numero di riga, le foto
    sono al piu' cinque, la categoria la sceglie il nome;
  · IL LINK di un annuncio (`/api/import/dal-link`): titolo, zona e
    categoria dall'INDIRIZZO, senza che il server bussi a nessuno;
  · la leva IMPORTA_STORE spenta chiude tutte e due, e il CSV nostro di
    sempre non se ne accorge.

NIENTE RETE: le foto «ammesse» sono un registro (il guardiano vero
risolve il nome, e la gabbia di `collaudi_ci.py` lo segnerebbe), e
durante la chiamata del link si contano le risoluzioni DNS: devono
essere zero.

USO:  python collaudo_import_store.py
"""

import socket
import sys

import collaudo_lnbits_muto as banco

prova = banco.prova
VENDE = 222

ETSY = (
    'TITLE,DESCRIPTION,PRICE,CURRENCY_CODE,QUANTITY,TAGS,MATERIALS,'
    'IMAGE1,IMAGE2,IMAGE3,IMAGE4,IMAGE5,IMAGE6,IMAGE7,VARIATION 1 TYPE,SKU\n'
    # riga 2: buona, sette foto (se ne tengono cinque), due righe di
    # descrizione, tre pezzi; il nome dice la categoria
    '"Orecchini in argento","Fatti a mano\nNichel free",25.00,EUR,3,'
    'gioielli,argento,https://i.etsystatic.com/1.jpg,'
    'https://i.etsystatic.com/2.jpg,https://i.etsystatic.com/3.jpg,'
    'https://i.etsystatic.com/4.jpg,https://i.etsystatic.com/5.jpg,'
    'https://i.etsystatic.com/6.jpg,https://i.etsystatic.com/7.jpg,,A1\n'
    # riga 3: in dollari, si scarta qui e lo si dice
    'Tazza dipinta,Bella,12.50,USD,1,,,https://i.etsystatic.com/8.jpg,'
    ',,,,,,,\n'
    # riga 4: senza foto, la scarta prepara come ogni CSV
    'Sciarpa,Lana,30.00,EUR,1,,,,,,,,,,,\n')


def main():
    print("=" * 58)
    print("  GLI ANNUNCI DA UN ALTRO STORE — il server vero")
    print("=" * 58)
    banco.avvio()
    SRV = banco.SRV
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)

    viste = []

    def foto_ammessa(url):
        viste.append(url)
        return url.startswith("https://")
    SRV.url_foto_ammesso = foto_ammessa

    con = SRV.db()
    con.execute("INSERT OR REPLACE INTO utenti(tg_id,nome,negozio,"
                "registrato) VALUES(?,?,?,1)", (VENDE, "Vende", "neg222"))
    con.commit()
    con.close()
    # l'identita' del venditore, con il `first_name` che l'import scrive
    # nel suo lavoro (il `come` del banco non lo porta)
    SRV.verifica_utente = lambda *a, **k: {
        "id": VENDE, "first_name": "Vende", "nome": "Vende",
        "username": "u222", "admin": False}

    # ---------------------------------------------------------------
    print("\n[la porta c'e', a leva accesa]")
    SRV.IMPORTA_STORE = True
    me = c.get("/api/me").json()
    prova("/api/me dice al cassetto che la porta «Da un altro store» c'e'",
          True, (me.get("connettori_leve") or {}).get("store"))

    # ---------------------------------------------------------------
    print("\n[il file di Etsy, cosi' com'e']")
    r = c.post("/api/import/prepara", json={"csv": ETSY, "nostr": False})
    d = r.json()
    prova("il file di Etsy passa l'anteprima: 1 valida su 3 righe, "
          "lo store detto per nome", (200, 1, 3, "Etsy"),
          (r.status_code, d.get("valide"), d.get("totale"), d.get("store")))
    scarti = {s["riga"]: s["motivo"] for s in d.get("scarti", [])}
    prova("la riga in dollari e' uno scarto col SUO numero di riga",
          True, "USD" in scarti.get(3, ""))
    prova("la riga senza foto e' lo scarto di sempre, riga 4",
          SRV.MOTIVO_RIGA_SENZA_FOTO, scarti.get(4))
    prova("nessun avviso «piu' di 5 foto»: le cinque le tiene il traduttore",
          [], [a for a in d.get("avvisi", []) if "5 foto" in a["motivo"]])
    lavoro = SRV.IMPORT_LAVORI.get(d.get("biglietto"), {})
    riga = (lavoro.get("righe") or [{}])[0]
    prova("la riga buona: titolo, descrizione su due righe, euro, 3 pezzi",
          ("Orecchini in argento", "Fatti a mano\nNichel free", "eur", 3),
          (riga.get("titolo"), riga.get("descrizione"), riga.get("valuta"),
           riga.get("quantita")))
    prova("...cinque foto, nell'ordine di Etsy",
          [("url", f"https://i.etsystatic.com/{i}.jpg") for i in range(1, 6)],
          riga.get("foto"))
    prova("...e la categoria la sceglie il nome (Etsy non la esporta)",
          SRV.categoria_dal_nome("Orecchini in argento"), riga.get("categoria"))
    prova("...che non e' «Altro» (il giudice dei negozi la riconosce)",
          True, riga.get("categoria") not in ("", "Altro"))
    prova("il prezzo in euro e' quello del file (25,00 €)", 25.0,
          riga.get("prezzo_eur"))

    # ---------------------------------------------------------------
    print("\n[il CSV nostro non se ne accorge]")
    nostro = SRV.MODELLO_IMPORT
    r = c.post("/api/import/prepara", json={"csv": nostro, "nostr": False})
    d = r.json()
    prova("il modello di sempre: niente store, righe valide come prima",
          (200, "", True), (r.status_code, d.get("store"),
                            d.get("valide", 0) >= 1))

    # ---------------------------------------------------------------
    print("\n[il link: dall'indirizzo, senza chiamare nessuno]")
    risolti = []
    vero = socket.getaddrinfo

    def conta(*a, **k):
        risolti.append(a[0] if a else "")
        return vero(*a, **k)
    socket.getaddrinfo = conta
    try:
        subito = c.post("/api/import/dal-link", json={
            "url": "https://www.subito.it/biciclette/"
                   "gruppo-shimano-grx-2x12-meccanico-piacenza-665341149.htm"})
        vinted = c.post("/api/import/dal-link", json={
            "url": "https://www.vinted.it/items/5432109876-giacca-di-pelle"
                   "?referrer=catalog"})
        altro = c.post("/api/import/dal-link",
                       json={"url": "https://www.esempio.it/annuncio/1"})
        corto = c.post("/api/import/dal-link",
                       json={"url": "https://www.ebay.it/itm/1234567"})
    finally:
        socket.getaddrinfo = vero
    ds = subito.json()
    prova("Subito: titolo e categoria dall'indirizzo",
          (200, "subito", "Gruppo shimano grx 2x12 meccanico", "Biciclette"),
          (subito.status_code, ds.get("store"), ds.get("titolo"),
           ds.get("categoria")))
    # la zona dipende dal dataset dei comuni (in CI c'e'): senza, resta
    # vuota e la citta' resta nel titolo — fail-open, mai inventata
    if SRV.COMUNI:
        prova("Subito: la citta' in coda diventa la zona, col suo nome",
              True, ds.get("zona", "").startswith("Piacenza"))
    prova("Vinted: il titolo dall'indirizzo, niente zona inventata",
          (200, "Giacca di pelle", ""),
          (vinted.status_code, vinted.json().get("titolo"),
           vinted.json().get("zona")))
    prova("un link che non e' di uno store: 400 con la frase",
          (400, True), (altro.status_code,
                        "Vinted, Subito" in altro.json().get("detail", "")))
    prova("un link che non dice il titolo: 400 «scrivilo tu»",
          (400, True), (corto.status_code,
                        "scrivilo tu" in corto.json().get("detail", "")))
    prova("NESSUNA risoluzione DNS durante le chiamate del link: lo store "
          "non si chiama mai", [], [h for h in risolti if h not in ("testserver",)])

    # ---------------------------------------------------------------
    print("\n[la leva spenta chiude le due porte]")
    SRV.IMPORTA_STORE = False
    me = c.get("/api/me").json()
    prova("/api/me: la porta non c'e' piu'", False,
          (me.get("connettori_leve") or {}).get("store"))
    r = c.post("/api/import/prepara", json={"csv": ETSY, "nostr": False})
    prova("il file di Etsy torna a essere un CSV senza la nostra "
          "intestazione", (400, True),
          (r.status_code, "intestazione" in r.json().get("detail", "")))
    r = c.post("/api/import/dal-link", json={
        "url": "https://www.vinted.it/items/1-giacca"})
    prova("il link risponde 404", 404, r.status_code)
    SRV.IMPORTA_STORE = True

    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
