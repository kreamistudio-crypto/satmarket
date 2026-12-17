"""Gli annunci che un venditore ha GIA' su un altro store, portati qui.

IL CANTIERE «import-store» (17 dic 2026, Andrea: «creare connettori per
vinted, subito.it e i principali store per importare i vari articoli»).
Prima lo studio, e lo studio ha cambiato la domanda: un «connettore»
che va a leggere Vinted o Subito NON si fa.
  · Vinted non ha API, i suoi termini (§6) vietano bot e scraping, e
    il suo antibot ferma gli indirizzi dei datacenter (il VPS e' su
    Hetzner): sarebbe vietato E non funzionerebbe.
  · Subito non ha API per i privati, e l'art. 10 delle sue condizioni
    vieta l'uso dei contenuti a «software/applicazioni/siti terzi».
  · eBay ha le API, ma la licenza vieta di usarle «per competere con
    eBay» (§9.3): le chiavi si perdono.
  · Etsy vuole l'approvazione dell'app e vieta di «spostare i venditori
    fuori da Etsy»; MA dà a ogni negozio il CSV dei suoi annunci.
Quindi due strade pulite, decise con Andrea (17 dic 2026, «facciamo la
3», la strada dei file ufficiali e del link):
  1. IL FILE CHE LO STORE DA' AL VENDITORE: lo carica nell'«Importa in
     blocco» di sempre, e qui diventa il NOSTRO CSV. L'anteprima onesta,
     gli scarti col numero di riga, la moderazione e la conferma
     restano quelli dell'import CSV: questo modulo e' solo un
     traduttore che sta DAVANTI a `/api/import/prepara`.
  2. IL LINK DEL SUO ANNUNCIO: dall'indirizzo stesso (Subito ci scrive
     titolo, citta' e categoria, Vinted il titolo) si compila il form
     Vendi. SENZA CHIAMARE NESSUNO: si legge la stringa che il
     venditore ha incollato, e basta. Foto e prezzo li mette lui.

IL PATTO DI `importa_negozio.py` vale anche qui: niente rete, niente
file, niente database. Il giudice dei comuni (`e_comune`) e quello della
categoria dal nome arrivano dal server; cosi' tutto si prova in
`prove.py` con un file di cartone.
"""
import csv
import io
import re
import unicodedata
from urllib.parse import unquote, urlparse

# Gli store di cui sappiamo leggere il file. Il nome e' quello che il
# venditore vede nell'anteprima («Ho letto il file di Etsy»).
STORE_FILE = {"etsy": "Etsy"}

# Le valute che il nostro CSV sa dire. Un prezzo in dollari scritto nella
# colonna dei sats sarebbe un regalo (12.50 $ → 12 sats): la riga si
# scarta e lo si dice, mai una conversione a occhio.
VALUTE_NOSTRE = {"EUR": "eur", "CHF": "chf"}

# Le foto di una riga: la nostra vetrina ne tiene 5, e prepara avvisa
# per ogni riga che ne porta di piu'. Etsy ne esporta fino a 10: si
# tengono le prime 5 QUI, in silenzio, invece di cento avvisi uguali.
MAX_FOTO = 5

# L'intestazione del NOSTRO modello, nell'ordine di `MODELLO_IMPORT`:
# le colonne si leggono per nome, ma l'ordine giusto aiuta chi apre il
# file tradotto per capire.
COLONNE = ("titolo", "descrizione", "prezzo", "valuta", "categoria",
           "zona", "foto", "consegna", "spedizione", "taglia",
           "condizione", "quantita")


def _righe_csv(testo: str):
    """Il CSV di un altro store, coi SUOI separatori. Etsy esporta con
    la virgola; lo stesso file riaperto e salvato da Excel in italiano
    torna col punto e virgola. Si prova il separatore che rende la
    prima riga piu' larga."""
    testo = (testo or "").lstrip("\ufeff")
    prima = testo.split("\n", 1)[0]
    sep = max((",", ";", "\t"), key=prima.count)
    return list(csv.reader(io.StringIO(testo), delimiter=sep))


def _chiavi(intestazione) -> list:
    return [str(c or "").strip().lstrip("\ufeff").upper()
            for c in intestazione]


def riconosci_file(testo: str) -> str:
    """Di quale store e' questo file, o '' se non lo riconosciamo (e
    allora e' un CSV nostro, o niente). Si guarda SOLO l'intestazione:
    TITLE, PRICE e IMAGE1 insieme sono la firma del CSV degli annunci
    di Etsy («Shop Manager → Impostazioni → Opzioni → Scarica dati»)."""
    try:
        righe = _righe_csv(testo[:20000])
    except Exception:
        return ""
    if not righe:
        return ""
    chiavi = set(_chiavi(righe[0]))
    if {"TITLE", "PRICE", "IMAGE1"} <= chiavi:
        return "etsy"
    return ""


def _testo(v) -> str:
    return str(v or "").replace("\r\n", "\n").strip()


def etsy_in_csv(testo: str) -> tuple[str, list]:
    """Il CSV degli annunci di Etsy → il NOSTRO CSV, e gli scarti che
    solo qui si possono dire.

    UNA RIGA PER RIGA: la riga N di Etsy e' la riga N del file tradotto,
    cosi' i numeri dell'anteprima sono quelli che il venditore trova
    aprendo il suo file. Una riga che qui si scarta resta una riga VUOTA
    (prepara non la conta), e il suo motivo esce con il suo numero.

    Cosa si porta: titolo, descrizione, prezzo e valuta, quantita' e le
    prime cinque foto (gli URL pubblici di Etsy: le scarica il server
    con la filiera di sempre, e da li' vivono da noi). Cosa NO: la
    categoria (Etsy non la esporta — la sceglie il server dal nome), la
    zona e la consegna (Etsy non le dice; l'annuncio nasce senza modo
    di consegna, come un CSV di ieri, e si ritocca dopo), tag, materiali
    e varianti."""
    righe = _righe_csv(testo)
    if not righe:
        return "", []
    chiavi = _chiavi(righe[0])
    col = {k: i for i, k in enumerate(chiavi)}

    def cella(r, nome):
        i = col.get(nome)
        return _testo(r[i]) if i is not None and i < len(r) else ""

    colonne_foto = sorted(
        (k for k in col if re.fullmatch(r"IMAGE\d+", k)),
        key=lambda k: int(k[5:]))
    uscita = io.StringIO()
    w = csv.writer(uscita, delimiter=";", lineterminator="\n")
    w.writerow(COLONNE)
    scarti = []
    for numero, r in enumerate(righe[1:], start=2):
        if not any(_testo(c) for c in r):
            w.writerow([""] * len(COLONNE))
            continue
        valuta = cella(r, "CURRENCY_CODE").upper() or "EUR"
        if valuta not in VALUTE_NOSTRE:
            scarti.append({"riga": numero,
                           "motivo": f"prezzo in {valuta[:5]}: su Barattolo "
                                     f"i prezzi sono in euro, franchi o "
                                     f"sats"})
            w.writerow([""] * len(COLONNE))
            continue
        foto = [u for u in (cella(r, k) for k in colonne_foto) if u]
        w.writerow([cella(r, "TITLE"), cella(r, "DESCRIPTION"),
                    cella(r, "PRICE"), VALUTE_NOSTRE[valuta], "", "",
                    "|".join(foto[:MAX_FOTO]), "", "", "", "",
                    cella(r, "QUANTITY")])
    return uscita.getvalue(), scarti


def traduci_file(testo: str) -> tuple[str, str, list]:
    """La porta unica del server: (store, csv_nostro, scarti). Store ''
    = il file non e' di uno store che conosciamo, e il testo torna
    com'era (sara' prepara a dire cosa non va)."""
    store = riconosci_file(testo)
    if store == "etsy":
        csv_nostro, scarti = etsy_in_csv(testo)
        return store, csv_nostro, scarti
    return "", testo, []


# --- IL LINK DELL'ANNUNCIO -------------------------------------------------
#
# Si LEGGE LA STRINGA, non la pagina: nessuna richiesta parte verso lo
# store. Quello che l'indirizzo dice, si usa; il resto lo scrive il
# venditore. Gli store, coi loro domini (ogni paese il suo):
STORE_LINK = {"subito": "Subito", "vinted": "Vinted", "ebay": "eBay",
              "etsy": "Etsy", "wallapop": "Wallapop"}

# Le categorie di Subito (il primo pezzo del percorso) → le nostre. Solo
# quelle che combaciano davvero; le altre (auto, case, lavoro...) non
# passano: la categoria la sceglie il nome, o il venditore.
CATEGORIE_SUBITO = {
    "abbigliamento": "Abbigliamento",
    "accessori-abbigliamento": "Scarpe e accessori",
    "informatica": "Informatica",
    "telefonia": "Telefonia",
    "audio-video": "Audio e video",
    "console-videogiochi": "Console e videogiochi",
    "videogiochi": "Console e videogiochi",
    "fotografia": "Foto e ottica",
    "elettrodomestici": "Elettrodomestici",
    "arredamento-casalinghi": "Casa e giardino",
    "giardino-fai-da-te": "Fai da te e utensili",
    "libri-riviste": "Libri e media",
    "musica-film": "Musica e film",
    "strumenti-musicali": "Strumenti musicali",
    "sports": "Sport e hobby",
    "sport": "Sport e hobby",
    "biciclette": "Biciclette",
    "collezionismo": "Collezionismo",
    "tutto-per-i-bambini": "Bambini",
    "animali": "Animali",
    "accessori-auto": "Motori",
    "accessori-moto": "Motori",
    "moto-e-scooter": "Motori",
}

# Il titolo dal pezzo dell'indirizzo: «gruppo-shimano-grx-2x12» →
# «Gruppo shimano grx 2x12». Gli accenti nello slug non ci sono piu':
# si ritoccano a mano, ed e' detto nella frase del campo.
MAX_TITOLO_LINK = 120


def _store_del_link(host: str) -> str:
    # www.subito.it, m.subito.it, vinted.it, www.vinted.fr, ebay.it,
    # www.ebay.com, ebay.co.uk, it.wallapop.com, www.etsy.com: il nome
    # dello store e' la parola prima del dominio di primo livello (o
    # prima di «co.uk»/«com.au»). «subito.it.altro.com» NON e' Subito.
    pezzi = (host or "").lower().rstrip(".").split(".")
    if len(pezzi) < 2:
        return ""
    nome = pezzi[-2]
    if len(pezzi) >= 3 and nome in ("co", "com"):
        nome = pezzi[-3]
    return nome if nome in STORE_LINK else ""


def _titolo_da_slug(parole: list) -> str:
    testo = " ".join(p for p in parole if p).strip()
    testo = re.sub(r"\s+", " ", testo)[:MAX_TITOLO_LINK].strip()
    return testo[:1].upper() + testo[1:]


def _parole_slug(slug: str) -> list:
    slug = unquote(slug or "")
    slug = unicodedata.normalize("NFC", slug)
    return [p for p in re.split(r"[-_+]+", slug) if p]


def dal_link(url: str, e_comune=None) -> dict | None:
    """Quel che l'indirizzo di un annuncio dice, o None se non e' il
    link di uno store che conosciamo.

    Ritorna {"store", "nome", "titolo", "zona", "categoria"} con le
    voci che l'indirizzo non dice VUOTE (mai inventate). `e_comune`
    (iniettato dal server) riceve un nome di citta' e risponde il
    comune com'e' scritto da noi («Piacenza (PC)»), o '' se non lo e'.

    LE FORME, lette il 17 dic 2026:
      · Subito  /<categoria>/<titolo>-<citta>-<id>.htm
      · Vinted  /items/<id>-<titolo>
      · eBay    /itm/<titolo>/<id>   (i link nuovi, /itm/<id>, non
                                      hanno il titolo: si dice cosi')
      · Etsy    /listing/<id>/<titolo>   (anche /it/listing/...)
      · Wallapop /item/<titolo>-<id>
    """
    testo = str(url or "").strip()
    if not testo:
        return None
    if not re.match(r"^https?://", testo, re.I):
        testo = "https://" + testo
    try:
        p = urlparse(testo)
    except Exception:
        return None
    store = _store_del_link(p.hostname or "")
    if not store:
        return None
    pezzi = [x for x in (p.path or "").split("/") if x]
    esito = {"store": store, "nome": STORE_LINK[store], "titolo": "",
             "zona": "", "categoria": ""}

    if store == "subito" and len(pezzi) >= 2:
        ultimo = re.sub(r"\.html?$", "", pezzi[-1], flags=re.I)
        parole = _parole_slug(ultimo)
        if parole and parole[-1].isdigit():
            parole = parole[:-1]           # l'id dell'annuncio
        # LA CITTA' E' IN CODA al titolo, ma di quante parole? «roma» e'
        # una, «reggio-emilia» due, «san-giovanni-in-persiceto» quattro.
        # Si prova la coda piu' lunga che e' un comune vero, da quattro
        # parole a una, e il titolo e' quel che resta davanti. Senza il
        # giudice dei comuni la citta' resta nel titolo: meglio un
        # titolo lungo che una zona inventata.
        if e_comune and len(parole) >= 2:
            for n in range(min(4, len(parole) - 1), 0, -1):
                comune = e_comune(" ".join(parole[-n:]))
                if comune:
                    esito["zona"] = comune
                    parole = parole[:-n]
                    break
        esito["titolo"] = _titolo_da_slug(parole)
        esito["categoria"] = CATEGORIE_SUBITO.get(pezzi[0].lower(), "")
    elif store == "vinted":
        if "items" in pezzi:
            i = pezzi.index("items")
            if i + 1 < len(pezzi):
                parole = _parole_slug(pezzi[i + 1])
                if parole and parole[0].isdigit():
                    parole = parole[1:]
                esito["titolo"] = _titolo_da_slug(parole)
    elif store == "ebay":
        if "itm" in pezzi:
            i = pezzi.index("itm")
            resto = pezzi[i + 1:]
            if len(resto) >= 2 and not resto[0].isdigit():
                esito["titolo"] = _titolo_da_slug(_parole_slug(resto[0]))
    elif store == "etsy":
        if "listing" in pezzi:
            i = pezzi.index("listing")
            if i + 2 < len(pezzi):
                esito["titolo"] = _titolo_da_slug(_parole_slug(pezzi[i + 2]))
    elif store == "wallapop":
        if "item" in pezzi:
            i = pezzi.index("item")
            if i + 1 < len(pezzi):
                parole = _parole_slug(pezzi[i + 1])
                if parole and parole[-1].isdigit():
                    parole = parole[:-1]
                esito["titolo"] = _titolo_da_slug(parole)
    return esito
