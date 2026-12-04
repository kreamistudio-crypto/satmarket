# -*- coding: utf-8 -*-
"""
LE PAGINE DEI NEGOZI CONSIGLIATI CHE NASCONO IN BOZZA (set 2026).

Il racconto in cima a un negozio — pastiglia, titolo, storia, schede,
foto — con la STESSA FORMA del catalogo `RACCONTI` di miniapp.html,
quello di To The Mooon, e disegnato dallo STESSO renderer
(`raccontoNegozio`). Cambia una cosa sola, ed e' quella che decide
dove vive: queste pagine nascono in BOZZA, e una bozza la vedono i
moderatori e il venditore della pagina — nessun altro.

PERCHE' QUI E NON ACCANTO A TO THE MOOON. Il catalogo del client
viaggia DENTRO la pagina, a chiunque la apra: una bozza scritta li'
sarebbe leggibile nel sorgente da tutti — invisibile solo a chi non
guarda, che non e' «invisibile». Questo file invece non lo serve
nessuna rotta, e il testo ne esce da tre porte sole:
  - `/api/negozio/{chi}`, e SOLO a pagina pubblicata;
  - `/api/admin/racconti`, che risponde 403 a chi non e' moderatore;
  - `/api/me/racconti`, che al venditore da' le pagine del SUO negozio
    e a chiunque altro una lista vuota.
To The Mooon resta dov'e': la sua card in «Da scoprire» la accende lo
spazio sponsorizzato, e traslocarlo vorrebbe dire rifarla con le sue
prove — un altro cantiere (vedi Cantieri, «Una Garlanda in bozza»).

SONO DATI E NON MARKUP, il patto del catalogo gemello: testi nudi,
che il client passa da esc() come quelli di chiunque altro. Qui NON
ci va la parola della pastiglia: la scrive il renderer, perche' la
dichiarazione non deve poter dipendere dal catalogo (c'e' la prova).
Il catalogo porta solo l'EMOJI che le sta davanti.

LE CHIAVI SONO QUELLE DEL CLIENT, apposta: `t` il tipo del blocco,
`h` il titoletto, `p` la prosa, `voci` gli elementi, `e` l'emoji di
una scheda, `n` il numero della foto. In piu', per queste pagine:
  - `etichetta`: che foto va li' — la dice il SEGNAPOSTO che
    l'anteprima (dei moderatori e del venditore) mostra finche' le foto
    non arrivano;
  - `piccola`: logo e QR non vanno a colonna piena;
  - il blocco `firma`: la chiusura, `h` in grassetto e `p` sotto;
  - `logo` (set 2026): il marchio che gira nella card «Consigliati»
    della home, in `assets/consigliati/<slug>.webp` — lo prepara
    `prepara_logo_consigliato.py`. E' la SECONDA condizione per entrare
    fra i Consigliati, accanto alla pubblicazione: finche' e' False la
    pagina, anche pubblicata, si apre dal suo negozio e basta. Non esce
    verso il client (non e' fra i CAMPI_RACCONTO): lo legge il solo
    `consigliati_pubblici`.
  - `logo_giu` (set 2026): quanto scende quel logo nel quadrato della
    card, in pixel della card del telefono (84px; sul computer scala
    con lei), negativo per salire, da -12 a 12. Serve ai marchi col
    peso tutto in alto o in basso, che centrati a riquadro sembrano
    fuori centro. Esce nella busta dei Consigliati accanto al logo.
  - `logo_pieno` (20 nov 2026, AndreAI): il logo e' una FOTO quadrata
    che riempie tutto il quadrato della card, senza il margine dei
    marchi (e senza `logo_giu`, che sposterebbe una foto fuori posto).
    Vuole il vero booleano. Esce nella busta dei Consigliati.
  - `banner` (set 2026): l'immagine della card del negozio nella
    pagina «Consigliati», in `assets/scoprire/<slug>.webp` — le misure
    del banner di To The Mooon (1040x498), col nome dentro il disegno.
    Senza, la card della pagina e' la riserva col logo e il nome sul
    bruno. Come il logo conta SOLO a pagina pubblicata: la busta lo
    porta come vero/falso, e la rotta di «Da scoprire» serve il file di
    una pagina del server solo quando e' pubblicata col suo `banner`
    vero. E' ANCHE LA CARD DELLO SPAZIO SPONSORIZZATO di «Da scoprire»
    (24 set 2026): una pagina col suo `banner` si accende dal bot come
    quelle del catalogo di casa (`/sponsor <slug> 30`), e la sua card
    compare solo a pagina PUBBLICATA — in bozza lo spazio puo' essere
    acceso, e la scadenza corre, ma non si vede. Uno slug non puo' stare
    in tutt'e due i cataloghi: ogni spazio ha una leva sola.

  - `quadro` (23 nov 2026, Piano B): il numero di una foto della storia
    (`{slug}-N.webp`, da 1 a 9) che fa da foto al QUADRATO del negozio
    in home, al posto della prima foto dell'ultimo annuncio. Esce nella
    busta dello spazio sponsorizzato. Dal 24 nov 2026 puo' essere anche
    "logo": il ritratto della card «Consigliati» (solo con `logo` vero).
  - `collega_dal_pannello` (23 nov 2026, Piano B): la pagina nasce col
    `negozio` vuoto e il moderatore la lega a un negozio dal pannello,
    finche' e' in bozza; il codice vive in `impostazioni`
    (`racconto_negozio:<slug>`) e il server lo rimette nella voce
    all'avvio. Serve a una pagina pronta prima che il venditore apra il
    negozio. Vuole il vero booleano, e niente `venditore_tg`.

LO STATO (bozza o pubblicata) NON STA QUI: vive in `impostazioni`, e
lo cambia il gesto del moderatore dal pannello. Questo file dice COSA
c'e' scritto, mai SE si vede. Quindi anche TOGLIERE UNA PAGINA DAI
CONSIGLIATI non si fa da qui: si fa col «📝 Rimetti in bozza» del
pannello, che la toglie dalla card, dalla pagina e dal negozio
insieme — mentre per le voci del catalogo di casa la leva e'
`consigliato: false` nel client, che dal server non si puo' spegnere.
"""

RACCONTI_NEGOZI = {
    "una-garlanda": {
        # IL LEGAME PAGINA → VENDITORE ha due forme, e la PRIMA VINCE:
        #  - `negozio`: il CODICE del suo negozio (otto caratteri, es.
        #    "1b9a53e6") — pubblico e stabile per costruzione, la forma
        #    di casa (il patto di SLUG_SPONSOR e dei punti di ritiro:
        #    «nessun tg_id entra nel repo»);
        #  - `venditore_tg`: il tg_id del suo account, che il server
        #    risolve nel codice da solo.
        # ⚠️ QUI C'E' LA SECONDA, ED E' UN'ECCEZIONE DICHIARATA (23 set
        # 2026, decisione di Andrea): il codice di Manuele (@Manumussa,
        # «Manuele M.») si legge solo dal database del VPS, che da qui
        # non si tocca, e Andrea ha scelto il tg_id per chiudere il
        # cantiere invece di fermarlo. Il tg_id NON ESCE DAL SERVER: non
        # e' fra i CAMPI_RACCONTO e nessuna risposta lo porta (c'e' la
        # prova). LA STRADA DEL RITORNO e' una riga: letto il codice
        # (il cassetto del pannello lo mostra accanto al nome), lo si
        # scrive in `negozio` e si toglie `venditore_tg`.
        # Senza nessuna delle due la pagina esiste solo nell'anteprima
        # dei moderatori e NON si puo' pubblicare (fail-closed).
        "negozio": "",
        "venditore_tg": 525073888,
        "emoji": "🌾",
        "titolo": "Una Garlanda",
        # la riga «cosa vende» sotto il quadrato in home (23 nov 2026)
        "in_breve": "Il riso più buono",
        "sottotitolo": "Riso biodiverso. Custodito, non prodotto.",
        "intro": ("Non è semplice riso biologico. Una Garlanda è l'azienda "
                  "agricola della Famiglia Stocchi a Rovasenda, nel cuore "
                  "della Baraggia vercellese, una delle terre storiche del "
                  "riso italiano. Qui si custodiscono e si coltivano "
                  "varietà antiche e tradizionali, alcune molto rare, "
                  "riproducendo i semi anno dopo anno."),
        # LE FOTO DI MANUELE (30 set 2026), con la ricetta di «Un tempo
        # per te»: WebP q82 senza metadati, sotto i 250 KB, mai
        # ingrandite. IL QR DI ECOOASI E' STATO TOLTO (decisione di
        # Andrea): non e' ancora attivo e non si sa quando lo sara'. Il
        # giorno che c'e', torna come foto 4, piccola, subito sotto
        # l'elenco che nomina EcoOasi.
        #   una-garlanda-cop.webp  il labirinto nella risaia, 21:9
        #   una-garlanda-1.webp    le varietà: i sacchetti e i chicchi
        #   una-garlanda-2.webp    l'ecosistema: risaie, alberi e stagni
        #   una-garlanda-3.webp    la pileria: le macine
        #   una-garlanda-5.webp    le persone: la famiglia
        #   una-garlanda-6.webp    il logo, il fiore del riso (piccola)
        "foto": True,
        # il logo della card «Consigliati», da logo.png: lo stesso
        # disegno della foto 6, ma un altro file (sul bruno delle
        # categorie, con la trasparenza). Entra nella card solo a pagina
        # pubblicata. ALL'86% DEL RIQUADRO (30 set 2026, dal telefono di
        # Andrea):
        #   python prepara_logo_consigliato.py logo.png una-garlanda 0.86
        "logo": True,
        # E CENTRATO NEL QUADRATO (1 ott 2026, dal telefono di Andrea:
        # a +2 stava troppo in basso). Era -6, il centro del PESO (al 59%
        # dell'altezza, la spiga in basso): ma il disegno riempiva tutto
        # il riquadro, e 6px in su lo portavano 1,7px oltre il bordo del
        # quadrato — la cima tagliata. Poi +2, scelto sulla simulazione,
        # e sul telefono pareva sceso. All'86% e 0 ha ~9,5px d'aria sopra
        # e sotto nel quadrato da 84: non tocca mai i bordi.
        "logo_giu": 0,
        # il banner della card nella pagina «Consigliati», 1040x498
        "banner": True,
        "blocchi": [
            {"t": "testo", "h": "COS'È",
             "p": ("Riso di varietà storiche, coltivato senza nessun "
                   "trattamento, nemmeno quelli ammessi nel biologico, "
                   "dentro il primo ecosistema europeo di agroforestazione "
                   "in risicoltura. Ogni confezione contiene una varietà, "
                   "una storia, un territorio e un pezzo di biodiversità "
                   "agricola che continua a esistere perché qualcuno la "
                   "custodisce.")},
            {"t": "foto", "n": 1, "etichetta": "varietà",
             "alt": "Le varietà storiche di riso di Una Garlanda"},
            {"t": "punti", "h": "IL VALORE DELLE ORIGINI", "voci": [
                {"e": "🌱", "h": "Semi antichi custoditi nel tempo",
                 "p": ("Dellarole, Rosa Marchetti, Chinese Originario, "
                       "Bertone 1819, Rosso Angelo Aromatico: varietà "
                       "storiche di cui si preservano i semi e la "
                       "biodiversità.")},
                {"e": "🌳", "h": "Cresce in un ecosistema, non in una coltivazione",
                 "p": ("Le risaie convivono con alberi, siepi, fasce "
                       "naturali e altri habitat: agricoltura e "
                       "biodiversità crescono insieme. È il primo "
                       "ecosistema europeo di agroforestazione in "
                       "risicoltura.")},
                {"e": "🚫", "h": "Nessun trattamento, neppure quelli del biologico",
                 "p": ("Oltre il disciplinare: nessun prodotto chimico, "
                       "nemmeno quelli consentiti in agricoltura "
                       "biologica.")},
            ]},
            {"t": "foto", "n": 2, "etichetta": "ecosistema",
             "alt": ("Le risaie fra alberi e siepi: l'agroforestazione "
                     "in risicoltura")},
            # Le tappe vanno a capo sotto il loro titolo, quindi la
            # prosa comincia con la maiuscola (nel testo consegnato
            # stava dopo una lineetta, sulla stessa riga).
            {"t": "tappe", "h": "COME SI COLTIVA", "voci": [
                {"h": "Il suolo vivo",
                 "p": ("Rotazioni, colture di copertura, minima lavorazione "
                       "del terreno e agroforestazione, per creare habitat "
                       "a insetti, uccelli, anfibi e a tutte le specie "
                       "dell'ecosistema della risaia.")},
                {"h": "Dal seme al piatto",
                 "p": ("La famiglia segue direttamente tutto il percorso, "
                       "dalla conservazione e riproduzione del seme alla "
                       "coltivazione, dalla raccolta alla lavorazione e al "
                       "confezionamento.")},
                {"h": "Lavorato a pietra",
                 "p": ("Dopo la raccolta il riso passa nella pileria "
                       "aziendale dedicata, con lavorazioni delicate "
                       "pensate per rispettare le caratteristiche di ogni "
                       "varietà.")},
                {"h": "Oggi",
                 "p": ("Il riso della Famiglia Stocchi è la conseguenza di "
                       "un ecosistema, non di una produzione.")},
            ]},
            {"t": "foto", "n": 3, "etichetta": "pileria",
             "alt": "La pileria aziendale, dove il riso si lavora a pietra"},
            {"t": "elenco", "h": "COM'È FATTO", "voci": [
                ("Varietà storiche: Dellarole, Rosa Marchetti, Chinese "
                 "Originario, Bertone 1819, Rosso Angelo Aromatico"),
                "Semi riprodotti in azienda, anno dopo anno",
                "Zero trattamenti, oltre il disciplinare biologico",
                "Filiera certificata dal seme al piatto",
                "Lavorazione a pietra nella pileria aziendale",
                "EcoOasi: custodi di natura e biodiversità",
            ]},
            {"t": "foto", "n": 5, "etichetta": "persone",
             "alt": "La Famiglia Stocchi"},
            {"t": "firma", "h": "Custodi di Natura e Biodiversità",
             "p": "Famiglia Stocchi, Rovasenda (VC)"},
            {"t": "foto", "n": 6, "etichetta": "logo", "piccola": True,
             "alt": "Il logo di Una Garlanda"},
        ],
    },
    "un-tempo-per-te": {
        # IL LEGAME COL VENDITORE E' IL TG_ID, la stessa eccezione
        # dichiarata di Una Garlanda (24 set 2026, decisione di Andrea):
        # Luca, @lucabortolameotti, negozio «Un tempo per te». La strada
        # del ritorno e' la stessa: letto il codice nel cassetto del
        # pannello, lo si scrive in `negozio` e si toglie `venditore_tg`.
        "negozio": "",
        "venditore_tg": 613784705,
        "emoji": "🌱",
        "titolo": "Un tempo per te",
        "in_breve": "Il cibo che cura",
        # il titolo della pagina e' l'h3 della testa, che il renderer
        # prende da qui: la riga intera come l'hanno scritta loro
        "sottotitolo": "Un tempo per te. Il cibo, per noi, è cura.",
        "intro": ("Siamo Luca e Katia. Amiamo la natura, gli animali, lo "
                  "sport e il vivere in modo semplice e sano. Per anni "
                  "abbiamo cercato un luogo dove tutto questo potesse "
                  "incontrarsi, e lo abbiamo trovato nel centro storico di "
                  "Dro, in Trentino, a pochi chilometri dal Lago di Garda. "
                  "Lì il nostro sogno è diventato casa: prima un B&B, poi "
                  "una cucina aperta a chi vuole imparare, e oggi anche i "
                  "nostri prodotti."),
        # LE FOTO CI SONO (WebP senza metadati, al massimo 1360 di lato
        # come quelle di To The Mooon, mai ingrandite). LE VERTICALI SONO
        # QUADRATE (24 set 2026, ritocco di Andrea: in piedi si prendevano
        # troppo spazio): ritaglio 1:1 centrato dagli originali, che sul
        # soggetto non tagliava niente — le orizzontali restano com'erano.
        #   un-tempo-per-te-cop.webp  la copertina (1-copertina), 21:9
        #   un-tempo-per-te-1.webp    i prodotti, 1:1
        #   un-tempo-per-te-2.webp    la cucina
        #   un-tempo-per-te-3.webp    la colazione, 1:1
        #   un-tempo-per-te-4.webp    Katia e Luca
        #   un-tempo-per-te-5.webp    il dettaglio, 1:1
        "foto": True,
        # il logo della card «Consigliati», da logo.pdf: entra nella card
        # solo a pagina pubblicata. ALL'86% DEL RIQUADRO (30 set 2026,
        # come Una Garlanda): pieno, col suo -4 arrivava a 0,3px dal
        # bordo alto del quadrato.
        #   python prepara_logo_consigliato.py logo.png un-tempo-per-te 0.86
        "logo": True,
        # il peso del disegno sta al 56% dell'altezza (il riquadro scuro
        # col nome in basso, il camino sottile in cima): era -4 a logo
        # pieno; all'86% la stessa correzione e' ~-3, e -2 tiene il
        # camino a ~7,5px dal bordo del quadrato da 84
        "logo_giu": -2,
        # il banner della card nella pagina «Consigliati», 1040x498
        "banner": True,
        "blocchi": [
            {"t": "testo", "h": "COS'È",
             "p": ("Una realtà di autoproduzione alimentare 100% vegetale. "
                   "Creme spalmabili, prodotti da forno, fermentati, "
                   "conserve e alternative vegetali ai formaggi, preparati "
                   "a mano e in piccole quantità, con attenzione alle "
                   "materie prime, alla qualità nutrizionale e alla "
                   "sostenibilità. Sono le stesse ricette che nascono ogni "
                   "mattina nella nostra cucina, per i nostri ospiti.")},
            {"t": "foto", "n": 1, "etichetta": "prodotti",
             "alt": "I prodotti di Un tempo per te"},
            {"t": "punti", "h": "UN TEMPO PER TE, PER INTERO", "voci": [
                {"e": "🏡", "h": "Il B&B ecologico",
                 "p": ("Da qui è partito tutto. Tre camere e un "
                       "appartamento, luminosi ed essenziali, con i nomi "
                       "delle posizioni dello yoga; una cucina comune dove "
                       "ci si incontra al mattino, un angolo lettura con la "
                       "nostra Biblioteca del Benessere, e un giardino dove "
                       "fare colazione quando il sole lo permette. Qui non "
                       "troverete lusso, ma accoglienza vera.")},
                {"e": "🥣", "h": "Il Vegan Home Lab",
                 "p": ("Non un ristorante, ma uno spazio dove condividiamo "
                       "quello che abbiamo imparato: corsi di cucina "
                       "vegetale, laboratori sulle fermentazioni naturali e "
                       "sulle autoproduzioni casalinghe, anche in versione "
                       "crudista e senza glutine, e percorsi di formazione "
                       "per cuochi. Si impara facendo, e si finisce sempre "
                       "a tavola, insieme, ad assaggiare quello che abbiamo "
                       "preparato.")},
                {"e": "🧘", "h": "La sala olistica",
                 "p": ("Yoga e ritiri dedicati all'Ayurveda, per un "
                       "benessere che parte dal corpo e arriva a tutto il "
                       "resto.")},
            ]},
            {"t": "foto", "n": 2, "etichetta": "cucina",
             "alt": "Luca e Katia al lavoro nella loro cucina"},
            {"t": "testo", "h": "IL CIBO È CURA",
             "p": ("Ogni colazione e ogni brunch è preparato in casa, 100% "
                   "vegetale, biologico e naturale, con la stessa "
                   "attenzione che mettiamo nell'accogliere chi arriva. È "
                   "da questa cura quotidiana che sono nati i prodotti che "
                   "trovate qui: non una linea pensata a tavolino, ma "
                   "quello che serviamo davvero, in barattolo.")},
            {"t": "foto", "n": 3, "etichetta": "colazione",
             "alt": "Una colazione preparata in casa"},
            # le tappe vanno a capo sotto il loro titolo, come in Una
            # Garlanda: la prosa comincia con la maiuscola
            {"t": "tappe", "h": "COM'È NATO", "voci": [
                {"h": "Il sogno",
                 "p": ("Un luogo dove natura, sport, cibo sano e "
                       "accoglienza potessero stare insieme, cercato per "
                       "anni.")},
                {"h": "La casa",
                 "p": ("Un piccolo B&B ecologico nel centro di Dro, per chi "
                       "ha voglia di fermarsi, respirare e ricominciare con "
                       "più energia.")},
                # «il Home Lab» nel testo consegnato: il nome intero, come
                # nella scheda qui sopra, rimette a posto l'articolo
                {"h": "La cucina",
                 "p": ("Dalle colazioni per gli ospiti sono nati il Vegan "
                       "Home Lab, i corsi e i laboratori.")},
                {"h": "Oggi",
                 "p": ("Le stesse preparazioni, ora anche per chi non passa "
                       "da Dro.")},
            ]},
            {"t": "foto", "n": 4, "etichetta": "Katia e Luca",
             "alt": "Katia e Luca fra gli scaffali dei loro barattoli"},
            {"t": "elenco", "h": "COM'È FATTO", "voci": [
                "100% vegetale, biologico e naturale",
                "Piccole quantità, preparate a mano",
                ("Creme spalmabili, prodotti da forno, fermentati, conserve, "
                 "formaggi vegetali"),
                "Filiera corta, etica e relazione diretta",
                "Opzioni crudiste e senza glutine nei laboratori",
                ("B&B ecologico, Vegan Home Lab e sala olistica a Dro (TN)"),
            ]},
            {"t": "foto", "n": 5, "etichetta": "dettaglio",
             "alt": "Un piatto preparato da Un tempo per te"},
            {"t": "firma",
             "h": ("Un tempo per rallentare, per nutrirsi bene, per tornare "
                   "a casa un po' più leggeri."),
             "p": "Katia e Luca, Dro (TN)"},
        ],
    },
    "andreai-bitcoin-on": {
        # IL LEGAME COL VENDITORE E' IL TG_ID, la stessa eccezione
        # dichiarata delle due pagine qui sopra (20 nov 2026, decisione di
        # Andrea): il negozio AndreAI sta sul suo account principale, e
        # vende l'abbonamento al canale Telegram «Bitcoin On» (Cantieri,
        # «L'abbonamento al canale»). La strada del ritorno e' la stessa:
        # letto il codice nel cassetto del pannello, lo si scrive in
        # `negozio` e si toglie `venditore_tg`. I TESTI SONO QUELLI
        # APPROVATI DA ANDREA il 20 nov 2026, riga per riga.
        "negozio": "",
        "venditore_tg": 1879103467,
        "emoji": "⚡",
        "titolo": "AndreAI · Bitcoin ON",
        "in_breve": "Bitcoin e grafici",
        "sottotitolo": ("Il mio canale Telegram privato su Bitcoin, a metà "
                        "prezzo in sats."),
        "intro": ("Sono Andrea, AndreAI su YouTube. Ogni settimana incrocio "
                  "dati macro, liquidità e on-chain per capire dove sta "
                  "andando Bitcoin. Bitcoin ON è il canale privato dove "
                  "racconto, giorno per giorno, cosa guardo e cosa faccio "
                  "io: i livelli, il piano, anche gli errori."),
        # LE FOTO SONO SCHERMATE VERE DEL CANALE, composte a scena (sfondo
        # scuro e bagliore arancio, il telefono, le card dei post): WebP
        # senza metadati, mai oltre 1360 di lato. Il ritratto e' quello
        # mandato da Andrea, e sta solo nella copertina: da solo sotto
        # «CHI SONO» faceva il doppione (20 nov 2026, Andrea: «sono troppo
        # simili»).
        #   andreai-bitcoin-on-cop.webp  il ritratto col telefono, 21:9
        #   andreai-bitcoin-on-1.webp    tesi, settimana in arrivo e Fed
        #   andreai-bitcoin-on-2.webp    quattro video riservati
        #   andreai-bitcoin-on-3.webp    la copertina di un video col play,
        #                                1200x780 (apre YouTube)
        #   andreai-bitcoin-on-4.webp    il telefono coi grafici
        #   andreai-bitcoin-on-5.webp    i tre post di «cosa avevo scritto»
        #   andreai-bitcoin-on-6.webp    un sondaggio e le domande agli
        #                                abbonati (il telefono con la tesi
        #                                rifaceva la copertina: Andrea)
        #   andreai-bitcoin-on-7.webp    grafici, tabella del rischio e tesi
        "foto": True,
        # il logo della card «Consigliati»: il ritratto QUADRATO che
        # riempie tutta la card (20 nov 2026, Andrea: «dato che è una card
        # quadrata la lascerei quadrata»), 432x432 dal ritratto del canale
        # tagliato sul volto — una foto, non un marchio scontornato,
        # quindi niente prepara_logo_consigliato.py (che lo stringerebbe
        # nel riquadro col margine)
        "logo": True,
        "logo_pieno": True,
        # la foto del suo quadrato in home: il ritratto del logo (24 nov
        # 2026, scelta di Andrea)
        "quadro": "logo",
        # il banner della card nella pagina «Consigliati» e dello spazio
        # sponsorizzato di «Da scoprire», 1040x498, col nome nel disegno
        "banner": True,
        "blocchi": [
            {"t": "testo", "h": "CHI SONO",
             "p": ("Sono nato come «Agente Crypto». Poi i mercati sono "
                   "cambiati e ho fatto un passo avanti: oggi uso "
                   "l'intelligenza artificiale per incrociare centinaia di "
                   "variabili, tassi, liquidità, debito e dati on-chain, e "
                   "costruire un quadro chiaro. Dietro l'AI c'è una persona "
                   "vera, che ogni giorno sceglie solo l'essenziale.")},
            {"t": "testo", "h": "COS'È",
             "p": ("Un canale Telegram riservato agli abbonati, per chi "
                   "segue Bitcoin anche a livello speculativo. Su YouTube "
                   "trovi le analisi lunghe; qui trovi il dietro le quinte "
                   "in tempo reale: quando il prezzo si muove, scrivo "
                   "subito cosa vedo e come mi muovo.")},
            {"t": "foto", "n": 1, "etichetta": "tesi e settimana",
             "alt": ("La tesi della settimana, la settimana in arrivo e la "
                     "Fed nel canale Bitcoin ON")},
            {"t": "punti", "h": "COSA TROVI DENTRO", "voci": [
                {"e": "🎬", "h": "Video riservati",
                 "p": ("Video pensati solo per gli abbonati, con il link "
                       "diretto nel canale.")},
                {"e": "📌", "h": "La tesi della settimana",
                 "p": ("Ogni venerdì il quadro della settimana. Cosa è "
                       "successo, cosa mi aspetto e cosa mi farebbe "
                       "cambiare idea.")},
                {"e": "📉", "h": "I livelli che guardo",
                 "p": ("I prezzi che seguo, i minimi del range, il rischio "
                       "on-chain e le date che contano.")},
                {"e": "🧭", "h": "La mia strategia",
                 "p": ("Il piano scritto prima, non dopo. Compro a rate, "
                       "niente leva, niente vendite nel panico. Quando il "
                       "prezzo arriva a un livello, lo scrivo.")},
                {"e": "📅", "h": "La settimana in arrivo",
                 "p": ("Il calendario macro con Fed, inflazione e i dati "
                       "che possono muovere il prezzo.")},
                {"e": "💬", "h": "Commenti e sondaggi",
                 "p": ("Sotto ogni post si discute, e ogni tanto vi chiedo "
                       "cosa ne pensate.")},
            ]},
            {"t": "foto", "n": 2, "etichetta": "video riservati",
             "alt": "Quattro video riservati del canale Bitcoin ON"},
            {"t": "tappe", "h": "UNA SETTIMANA DENTRO BITCOIN ON", "voci": [
                {"h": "Inizio settimana",
                 "p": ("La settimana in arrivo, con le date macro da "
                       "segnare e cosa possono fare al prezzo.")},
                {"h": "Ogni giorno",
                 "p": ("I grafici che contano, Bitcoin, altcoin, oro e "
                       "borsa, con due righe su cosa sto guardando.")},
                {"h": "Quando il prezzo si muove",
                 "p": ("Un post subito, col livello toccato e cosa faccio "
                       "io, che si tratti di comprare, aspettare o non fare "
                       "niente.")},
                {"h": "Quando serve",
                 "p": ("Il video riservato, con l'analisi completa e il "
                       "link diretto.")},
                {"h": "Venerdì",
                 "p": ("La tesi della settimana, il riassunto di tutto con "
                       "lo scenario che mi aspetto.")},
            ]},
            # LA FOTO CHE APRE UN VIDEO (20 nov 2026, Andrea: «chi ci
            # clicca lo porta su youtube»): la copertina di un video vero
            # col tasto play, e il link al video non in elenco — il
            # renderer accetta solo link di YouTube (linkVideoRacconto)
            {"t": "foto", "n": 3, "etichetta": "copertina di un video",
             "alt": ("La copertina del video «Peggio del 2018? La mappa "
                     "dei mercati fino a dicembre»"),
             "link": "https://youtu.be/5Y2g7uexfXA",
             "link_testo": "▶️ Guarda un video gratis",
             "link_sotto": "Puntata del 10 novembre"},
            {"t": "testo", "h": "PERCHÉ SERVE A CHI SPECULA",
             "p": ("Chi fa trading su Bitcoin vive di tempismo e di "
                   "livelli. Qui hai un punto di vista basato sui dati, "
                   "aggiornato quando il mercato si muove, con il piano "
                   "scritto prima. Non ti dico cosa comprare: ti mostro "
                   "cosa guardo io e perché, così decidi tu con più "
                   "elementi.")},
            {"t": "foto", "n": 4, "etichetta": "telefono coi grafici",
             "alt": "Il canale Bitcoin ON sul telefono, coi grafici"},
            # I FATTI SONO DEI POST VERI DEL CANALE (24 giugno, 23 settembre,
            # 12 e 20 novembre 2026), e la foto qui sotto li mostra: la
            # sezione l'ha chiesta Andrea il 20 nov e ne ha approvato i testi.
            # Il post del 6 luglio (il minimo a ottobre) resta fuori: non e'
            # andata cosi'.
            {"t": "tappe", "h": "COSA AVEVO SCRITTO, E COM'È ANDATA", "voci": [
                {"h": "24 giugno, Bitcoin a 60.300 $",
                 "p": ("Avevo scritto che mi aspettavo un rally a fine "
                       "estate e poi un calo nel quarto trimestre, per "
                       "segnare il fondo del ciclo. È andata così: a "
                       "settembre Bitcoin ha superato i massimi di maggio, "
                       "poi è arrivato il calo, e il 20 novembre è sotto i "
                       "60.000 $.")},
                {"h": "23 settembre, il livello degli 83.000 $",
                 "p": ("L'ho scritto chiaro, mi aspettavo più debolezza e il "
                       "mercato mi stava smentendo. Il livello da guardare "
                       "era 83.000 $: tornando sotto, c'era il rischio di "
                       "una trappola per chi comprava sulla rottura e di una "
                       "correzione nel quarto trimestre. Bitcoin è tornato "
                       "sotto: il 12 novembre era a 71.400 $, il 20 novembre "
                       "sotto i 60.000 $.")},
            ]},
            {"t": "testo", "h": "",
             "p": ("Non ci prendo sempre, e quando sbaglio lo scrivo. I "
                   "risultati passati non garantiscono quelli futuri.")},
            {"t": "foto", "n": 5, "etichetta": "cosa avevo scritto",
             "alt": ("I post del canale del 24 giugno, del 23 settembre e "
                     "del 12 novembre")},
            {"t": "elenco", "h": "PER CHI È", "voci": [
                ("Per chi segue Bitcoin ogni giorno e vuole un secondo "
                 "parere basato sui dati."),
                ("Per chi specula e vuole sapere quali livelli contano, "
                 "prima che il prezzo ci arrivi."),
                ("Per chi accumula a rate e vuole capire quando il mercato "
                 "è più caro o più conveniente."),
                ("Per chi è già iscritto al canale YouTube e vuole il "
                 "dietro le quinte, ogni giorno."),
            ]},
            {"t": "elenco", "h": "PER CHI NON È", "voci": [
                ("Per chi cerca segnali da copiare a occhi chiusi: qui si "
                 "ragiona, non si promette niente."),
                ("Per chi cerca guadagni facili con la leva: io la leva non "
                 "la uso."),
            ]},
            {"t": "foto", "n": 6, "etichetta": "sondaggi e commenti",
             "alt": ("Un sondaggio e le domande agli abbonati nel canale "
                     "Bitcoin ON")},
            {"t": "tappe", "h": "COME FUNZIONA", "voci": [
                {"h": "Paghi in sats",
                 "p": ("25 € al mese in sats, il 50% in meno dei 50 € del "
                       "livello Bitcoin On su YouTube.")},
                {"h": "Entri col tuo link",
                 "p": ("Dopo il pagamento ricevi un link personale, che "
                       "vale solo per il tuo account Telegram.")},
                {"h": "Un mese pieno",
                 "p": ("L'abbonamento dura 30 giorni. Tre giorni prima "
                       "della scadenza ti arriva il promemoria per "
                       "rinnovare.")},
                {"h": "Se non rinnovi",
                 "p": ("Esci dal canale in automatico. Quando vuoi, ti "
                       "riabboni e rientri.")},
            ]},
            {"t": "foto", "n": 7, "etichetta": "grafici e rischio",
             "alt": "Grafici, tabella del rischio e tesi del canale"},
            {"t": "elenco", "h": "IN BREVE", "voci": [
                "Canale Telegram privato, solo per abbonati",
                "Video riservati, post e tesi della settimana",
                "Livelli, strategia e calendario macro",
                "Commenti e sondaggi con chi è dentro",
                "25 € al mese in sats: −50% rispetto a YouTube",
                "Ingresso automatico col link personale",
            ]},
            {"t": "testo", "h": "AVVERTENZA",
             "p": ("⚠️ Niente di quello che trovi nel canale è un consiglio "
                   "finanziario: sono le mie analisi, a scopo didattico.")},
            {"t": "firma", "h": "Smetti di indovinare, inizia a capire.",
             "p": "Andrea, AndreAI · Intelligence Finanziaria"},
        ],
    },
    # PIANO B PANAMA (23 nov 2026): la residenza a Panama di Piano B
    # Group, coi pacchetti pagati in sats col deposito di garanzia. Il
    # negozio NON esiste ancora: lo aprira' Piano B col suo account, e il
    # moderatore lo collega dal pannello («🔗 Collega il negozio»), senza
    # un deploy — vedi `collega_dal_pannello` e `racconto_negozio:<slug>`.
    #   piano-b-panama-cop.webp  Casco Viejo al tramonto (Flow), 1360x583
    #   piano-b-panama-1.webp    la firma dei documenti
    #   piano-b-panama-3.webp    l'ingresso di una banca
    #   piano-b-panama-4.webp    il Canale, il quadrato in home (`quadro`)
    "piano-b-panama": {
        "negozio": "",
        "collega_dal_pannello": True,
        "emoji": "🇵🇦",
        "titolo": "Piano B Panama",
        "in_breve": "La residenza a Panama",
        "sottotitolo": "La residenza permanente a Panama, pagata in sats.",
        "intro": ("Grazie al Trattato di Amicizia tra Italia e Panama del 1965, "
                  "i cittadini italiani possono ottenere la residenza permanente "
                  "a Panama. Piano B Group ti segue passo per passo, dai "
                  "documenti agli appuntamenti con gli avvocati."),
        "foto": True, "logo": False, "banner": True,
        # la foto del quadrato in home (assets/racconti/<slug>-4.webp)
        "quadro": 4,
        "blocchi": [
            {"t": "punti", "h": "PERCHÉ COMPRARLO SU BARATTOLO", "voci": [
                {"e": "🔒", "h": "I tuoi soldi restano al sicuro",
                 "p": "Paghi nel deposito di garanzia. I sats arrivano a Piano B solo quando confermi ogni tappa: prima l'area riservata aperta, poi la residenza temporanea."},
                {"e": "💶", "h": "Lo stesso prezzo",
                 "p": "Paghi quanto pagheresti comprando direttamente da Piano B."},
                {"e": "⚡", "h": "Paghi in bitcoin",
                 "p": "Dal tuo wallet, in sats, senza bonifici."},
                {"e": "⚖️", "h": "Se qualcosa va storto, non sei solo",
                 "p": "Apri una disputa e un moderatore guarda le prove."},
                {"e": "💬", "h": "Prima ne parli, gratis",
                 "p": "Prenoti la call con un consulente di Piano B prima di pagare."},
            ]},
            {"t": "testo", "h": "COS'È",
             "p": ("Piano B Group accompagna gli italiani che vogliono la "
                   "residenza permanente a Panama, nel pieno rispetto della "
                   "legge. Non serve vivere a Panama, fare investimenti, "
                   "comprare casa o aprire una società.")},
            {"t": "elenco", "h": "COSA FANNO PER TE", "voci": [
                "I documenti li preparano loro: traduzioni giurate, affidavit, autenticazione del passaporto, ci pensa il partner legale.",
                "Il conto in banca: ti presentano alla banca partner, e il conto apre in 24 ore.",
                "Gli avvocati con te: all'Ufficio Immigrazione ti accompagnano gli avvocati del team.",
                "Un referente sempre: ti segue su WhatsApp, Telegram o Signal, 7 giorni su 7.",
            ]},
            {"t": "foto", "n": 1, "etichetta": "documenti", "alt": "La firma dei documenti"},
            {"t": "tappe", "h": "COME FUNZIONA", "voci": [
                {"h": "La call gratuita", "p": "Parli con un consulente di Piano B e capisci se fa per te."},
                {"h": "Scegli il pacchetto", "p": "Basic, Business o VIP. Paghi in sats col deposito di garanzia: metà all'apertura della tua area riservata."},
                {"h": "I documenti", "p": "In 1-2 mesi li procuri, col tuo referente che ti dice cosa serve. Due settimane prima di partire paghi l'altra metà."},
                {"h": "Il viaggio a Panama", "p": "Sette giorni lavorativi, con gli avvocati agli appuntamenti."},
                {"h": "La residenza", "p": "Quella temporanea arriva di solito nei primi 3-4 giorni: lo confermi, e il saldo arriva a Piano B. La permanente è pronta dopo circa tre mesi."},
            ]},
            {"t": "foto", "n": 3, "etichetta": "banca", "alt": "L'ingresso di una banca"},
            {"t": "elenco", "h": "I PACCHETTI", "voci": [
                "Basic, 4.000 €: tutto quello che serve per la residenza",
                "Business, 5.500 €: in più il conto in una banca boutique, anche crypto-friendly, e la Cédula E",
                "VIP, 9.000 €: in più autista, traduttore a ogni appuntamento, voli e hotel",
            ]},
        ],
    },
    # BITCOINLABS (24 nov 2026): il progetto di Carmrain per imparare
    # Bitcoin, sicurezza e privacy, coi suoi corsi in sats. I testi sono
    # quelli che ha mandato Carmrain, approvati da Andrea. Il negozio lo
    # apre Carmrain col suo account, e il moderatore lo collega dal
    # pannello come Piano B. L'ultima foto porta al gruppo di
    # BitcoinLabs col link referral di Barattolo (26 nov 2026: l'invito
    # che il bot @ilragiondomobot ha dato ad Andrea con /link).
    #   bitcoinlabs-cop.webp  lo scudo col bitcoin, 1360x583
    #   bitcoinlabs-1.webp    Carmrain con la maschera, il quadrato in home
    #   bitcoinlabs-2.webp    Bitcoin, Linux e sicurezza
    #   bitcoinlabs-3.webp    la comunita' intorno allo scudo, apre il bot
    "bitcoinlabs": {
        "negozio": "",
        "collega_dal_pannello": True,
        "emoji": "🧡",
        "titolo": "BitcoinLabs",
        "in_breve": "Bitcoin, sicurezza e privacy",
        "sottotitolo": ("Bitcoin è accessibile a tutti, serve solo avere a "
                        "cuore la propria Libertà e un minimo impegno."),
        "intro": ("BitcoinLabs è un progetto che promuove l'alfabetizzazione "
                  "tecnologica e la conoscenza di Bitcoin utilizzato come "
                  "strumento di Libertà in Sicurezza e Privacy."),
        "foto": True, "logo": True, "banner": True,
        # la foto del quadrato in home (assets/racconti/<slug>-1.webp)
        "quadro": 1,
        # gli effetti della card in home (27 nov 2026, AndreAI): il
        # riflesso passa sulla maschera di Carmrain; la maschera del
        # codice e' assets/scoprire/bitcoinlabs-codice.webp. Senza la
        # linea del bordo dal 3 dic 2026 (AndreAI: «troppe animazioni»)
        "effetti": {"riflesso": [66, 12, 28, 70], "linea": False},
        "blocchi": [
            {"t": "punti", "h": "PERCHÉ COMPRARE I CORSI SU BARATTOLO", "voci": [
                {"e": "🔒", "h": "I tuoi sats sono al sicuro",
                 "p": "Paghi nel deposito di garanzia, e i sats arrivano a BitcoinLabs solo quando hai ricevuto il corso."},
                {"e": "⚡", "h": "Paghi in bitcoin",
                 "p": "Dal tuo wallet, in sats."},
                {"e": "⚖️", "h": "Se qualcosa va storto, non sei solo",
                 "p": "Apri una disputa e un moderatore guarda le prove."},
            ]},
            {"t": "testo", "h": "COS'È",
             "p": ("Su BitcoinLabs è possibile sia trovare articoli, un "
                   "Podcast e contenuti Liberi per tutti che interi Percorsi "
                   "e Videocorsi per padroneggiare Bitcoin, Sicurezza, "
                   "Privacy e Sovranità digitale.")},
            {"t": "foto", "n": 1, "etichetta": "Carmrain",
             "alt": "Carmrain, il fondatore di BitcoinLabs"},
            {"t": "testo", "h": "DA CHI È NATO IL PROGETTO",
             "p": ("Il fondatore è Carmrain, persona che da tempo è "
                   "appassionata ai sistemi distribuiti. Il suo sogno è "
                   "quello di semplificare la comprensione di Bitcoin e "
                   "renderlo accessibile a chiunque abbia a cuore la Libertà "
                   "senza mai rinunciare alla sua Decentralizzazione, "
                   "Sicurezza e Privacy. Vivendo ormai da quasi 10 anni "
                   "fuori dall'Europa, Carmrain si dedica a creare contenuti "
                   "online che servono a far comprendere l'importanza e la "
                   "potenza di una tecnologia come Bitcoin.")},
            {"t": "foto", "n": 2, "etichetta": "Bitcoin, Linux e sicurezza",
             "alt": "Bitcoin, Linux e uno scudo: i temi di BitcoinLabs"},
            {"t": "testo", "h": "DI COSA NON SI OCCUPA",
             "p": ("BitcoinLabs NON si occupa e NON propone in alcun modo "
                   "trading, investimenti, concorsi a premi, modi facili per "
                   "guadagnare.")},
            {"t": "testo", "h": "ATTENZIONE AI TRUFFATORI",
             "p": ("Carmrain NON scrive mai a nessuno in privato se prima "
                   "non chiede esplicitamente il permesso su un gruppo "
                   "pubblico. Se entri in BitcoinLabs e qualcuno ti contatta "
                   "in privato, è un truffatore con un profilo simile a "
                   "Carmrain o a uno degli admin: segnala e blocca senza "
                   "pensarci due volte.")},
            # la foto che apre il gruppo di BitcoinLabs col link referral
            # di Barattolo: conta solo chi entra da QUI (regole del bot)
            {"t": "foto", "n": 3, "etichetta": "la comunità",
             "alt": "La comunità di BitcoinLabs intorno allo scudo col bitcoin",
             "link": "https://t.me/+SL62AOghIotkNjE8",
             "link_testo": "Entra in BitcoinLabs",
             # il bottone vero, anche in alto accanto ad Acquista (26 nov)
             "bottone": True},
            {"t": "firma", "h": "Bitcoin è accessibile a tutti.",
             "p": "Carmrain, BitcoinLabs"},
        ],
    },
    # JJ (26 nov 2026, cantiere jj-p2p): JJ gestisce un gruppo Telegram
    # privato dove si scambiano bitcoin in contanti, di persona, e porta
    # gli stessi scambi sul P2P di Barattolo. Nel negozio non vende
    # oggetti: sotto la pagina ci sono i suoi ordini P2P aperti (vedi
    # `negozioOrdiniP2P` in miniapp.html). Testi approvati da Andrea; il
    # moderatore collega il negozio dal pannello, come Piano B.
    # Lo slug e' «jj-bitcoin» e non «jj»: «jj» sta gia' dentro miniapp.html
    # (la prova «il testo non viaggia nel client» guarda anche lo slug).
    #   jj-bitcoin-cop.webp  la stretta di mano al tavolino in piazza, di
    #                        giorno (3 dic 2026: la notte di prima aveva un
    #                        20 € che sembrava bruciato), 1360x583
    #   jj-bitcoin-1.webp    l'Italia di notte, le citta' collegate
    #   jj-bitcoin-2.webp    il lucchetto col bitcoin fra due telefoni
    #   jj-bitcoin-3.webp    il quadro del mercato dei fiori, apre il gruppo
    "jj-bitcoin": {
        "negozio": "",
        "collega_dal_pannello": True,
        "emoji": "🤝",
        "titolo": "Jj · Bitcoin, vicino a te",
        "in_breve": "Bitcoin in contanti, vicino a te",
        "sottotitolo": ("Scambia bitcoin in contanti con Jj, di persona, col "
                        "P2P di Barattolo."),
        "intro": ("Jj gestisce un gruppo Telegram privato con più di 1.400 "
                  "iscritti, dove si scambiano bitcoin in contanti, di "
                  "persona. Ora i suoi scambi passano dal P2P di Barattolo: "
                  "qui sotto trovi i suoi ordini aperti."),
        "foto": True, "banner": True,
        # IL LOGO DEI CONSIGLIATI (3 dic 2026, AndreAI: «perché la card di
        # Jj non c'è nei consigliati?»): la scritta «Jj» della card,
        # arancio col contorno nero sottile, su fondo trasparente (la
        # tazza scontornata, provata prima, l'ha scartata Andrea), grande
        # la meta' della prima prova («è troppo grosso, riducilo della
        # metà»): il disegno occupa il 40% del riquadro, sotto il minimo
        # di prepara_logo_consigliato.py, quindi tela fatta a mano con le
        # sue stesse regole (alfa premoltiplicato, margine uguale)
        "logo": True,
        # la foto del quadrato in home (assets/racconti/<slug>-3.webp)
        "quadro": 3,
        # LA CARD IN HOME, RIFATTA (3 dic 2026, AndreAI: «cinematografico,
        # impattante»): la piazza al tramonto, l'uomo controluce col
        # telefono, il ventaglio di banconote che spunta dal basso. Il
        # tasto «Entra» sulla card NON c'e' piu' («non ci deve essere
        # nella copertina»: tolto `entra_sulla_card`, il tasto resta nella
        # pagina) e non cadono piu' i contanti (`cade: "niente"`: col
        # ventaglio farebbero confusione). Nel telefono il ₿ si rompe in
        # un glitch e torna €, e via cosi' (`telefono`: lo schermo, in
        # percentuali della card, con un decimale: e' piccolo). E SOLO
        # QUELLO (AndreAI: «l'animazione del bordo lasciala stare, va bene
        # solo il glitch nel telefono, non dovevi farlo uguale a quella di
        # Bitcoin Labs»): niente linea del bordo, e il riflesso a zona
        # vuota, che non passa.
        # LE BANCONOTE IN PRIMO PIANO (4 dic 2026, AndreAI: «troppo
        # lontane... molto piu' in primo piano, si devono vedere solo le
        # punte»): foto Flow nuova da zero, la stessa piazza, il ventaglio
        # attaccato all'obiettivo in basso a sinistra, grande e NITIDO
        # («non mi piace perche' le banconote sono sfocate»), tagliato dal
        # bordo. Poi il telefono (AndreAI: «troppo in basso… deve stare un
        # po' piu' su, e' un po' piu' grosso anche»): una foto nuova col
        # telefono grande, all'altezza del mento, e l'inquadratura alzata
        # di 28 px. Lo schermo del glitch e' misurato sulla foto nuova.
        "effetti": {"riflesso": [0, 0, 0, 0], "linea": False, "cade": "niente",
                    "telefono": [63.7, 34.5, 7.3, 34.1]},
        "blocchi": [
            {"t": "punti", "h": "PERCHÉ SCAMBIARE CON Jj SU BARATTOLO", "voci": [
                {"e": "🔒", "h": "I sats restano bloccati fino alla fine",
                 "p": "Finché chi vende non ha ricevuto i contanti, i sats restano bloccati sul Lightning."},
                {"e": "💶", "h": "Contanti, di persona",
                 "p": "Vi vedete nella tua città, nel posto che scegliete insieme."},
                {"e": "⭐", "h": "La reputazione si vede",
                 "p": "Stelline, scambi completati e recensioni stanno sul suo profilo, come per chiunque su Barattolo."},
                {"e": "⚖️", "h": "Se qualcosa va storto, non sei solo",
                 "p": "Apri una disputa e un moderatore guarda le prove."},
            ]},
            {"t": "foto", "n": 1, "etichetta": "tutta Italia",
             "alt": "L'Italia di notte, con le città collegate"},
            {"t": "testo", "h": "CHI È Jj",
             "p": ("Jj gestisce il gruppo Telegram «Compra / vendita ₿itcoin "
                   "& CRYPTO», dove più di 1.400 persone si scambiano "
                   "bitcoin, coi feedback di ognuno in un canale pubblico. "
                   "Su Barattolo porta gli stessi scambi, con i sats bloccati "
                   "finché lo scambio non è fatto.")},
            # LA RETE C'E' GIA' (3 dic 2026, AndreAI: «la rete è già
            # pienamente operativa»): le regioni sono quelle degli ordini
            # in contanti aperti nel libro del P2P quel giorno
            {"t": "testo", "h": "LA RETE È GIÀ OPERATIVA",
             "p": ("Gli ordini in contanti del P2P di Barattolo sono la rete "
                   "di Jj, e si scambia già di persona in dieci regioni: "
                   "Lombardia, Piemonte, Liguria, Veneto, Emilia-Romagna, "
                   "Toscana, Umbria, Marche, Lazio e Abruzzo, da Como a "
                   "Roma. Gli ordini aperti li trovi qui sotto e nel P2P.")},
            {"t": "foto", "n": 2, "etichetta": "i sats bloccati",
             "alt": "Un lucchetto col bitcoin fra due telefoni"},
            {"t": "tappe", "h": "COME FUNZIONA", "voci": [
                {"h": "Scegli un suo ordine",
                 "p": "Qui sotto o nel P2P. «Compra BTC» se vuoi i sats, «Vendi BTC» se vuoi i contanti."},
                {"h": "Blocchi una piccola cauzione",
                 "p": "Chi prende un ordine in contanti la blocca, e gli torna a fine scambio."},
                {"h": "Vi accordate sul posto",
                 "p": "Chi vende scrive nello scambio dove e quando vedervi."},
                {"h": "Contanti in mano",
                 "p": "Chi compra consegna i contanti e tocca «Ho consegnato i contanti»."},
                {"h": "I sats partono",
                 "p": "Chi vende conta i contanti e tocca «Ricevuti: libera i sats», lì davanti."},
            ]},
            # la foto che apre il gruppo di JJ, col suo link d'invito
            {"t": "foto", "n": 3, "etichetta": "il gruppo",
             "alt": "Un mercato dei fiori davanti a una chiesa, in un quadro dell'Ottocento",
             "link": "https://t.me/+DJW8nm1B0xRlMTNk",
             "link_testo": "Entra nel gruppo di Jj",
             # il bottone vero, anche in alto (30 nov 2026, AndreAI: «il
             # tasto deve essere presente assolutamente nella
             # descrizione»); dalla card in home tolto il 3 dic
             "bottone": True,
             # BLU (3 dic 2026, AndreAI: «qualche variante blu che
             # assomiglia a quella dell'euro»), non il mattone di BitcoinLabs
             "colore": "blu"},
            {"t": "firma", "h": "La libertà di Bitcoin, più vicina a te.",
             "p": "Jj"},
        ],
    },
    # BITVERO (4 dic 2026, AndreAI): formazione su Bitcoin, self-custody
    # con SeedSigner e una community su Telegram. Erano gia' partner (il
    # post del canale del 28 ott) e i loro SeedSigner sono gia' annunci
    # su Barattolo: il moderatore collega il negozio dal pannello, come
    # Piano B. I testi delle storie sono i loro; la card in home l'ha
    # disegnata Andrea con noi.
    #   bitvero-cop.webp   la loro copertina (AndreAI: «sotto mettimi tutte
    #                      le immagini che mi hanno dato loro»)
    #   bitvero-1..4.webp  le loro quattro foto: la storia, la formazione,
    #                      la self-custody, la community (apre il gruppo)
    #   bitvero-5.webp     lo scudo, per lo schermo del SeedSigner in home
    "bitvero": {
        "negozio": "",
        "collega_dal_pannello": True,
        "emoji": "🛡️",
        "titolo": "Bitvero",
        "in_breve": "Formazione Bitcoin e SeedSigner",
        "sottotitolo": "Conoscenza, autonomia e adozione di Bitcoin.",
        "intro": ("Bitvero nasce dalla voglia di studiare, sperimentare e "
                  "condividere conoscenze, rendendo Bitcoin comprensibile e "
                  "accessibile a tutti."),
        "foto": True, "logo": True, "banner": True,
        # la foto del quadrato in home (assets/racconti/<slug>-3.webp)
        "quadro": 3,
        # LA CARD IN HOME (4 dic 2026, AndreAI, seconda versione: «la card
        # tutta intera col SeedSigner non gli piace»): come le nostre, il
        # testo a sinistra e a destra la scena di Flow, il loro SeedSigner
        # su una roccia al tramonto. Lo schermo si accende a glitch e
        # passa le sue pagine: lo scudo, i quattro tasti, la frase, la
        # lista con le spunte e l'invito. Lo schermo e' piccolo, quindi
        # `grande` (caratteri grossi) e pagine corte. Niente riflesso,
        # niente linea, niente che cade. `dove` e' lo schermo nella foto,
        # in percentuali della card.
        "effetti": {"riflesso": [0, 0, 0, 0], "linea": False, "cade": "niente",
                    "schermo": {
                        "dove": [61.6, 34.4, 18.8, 37.3],
                        "grande": True,
                        "pagine": [
                            {"t": "logo", "n": 5, "h": "Bitvero"},
                            {"t": "tasti", "voci": [
                                {"i": "corsi", "h": "Corsi e Guide"},
                                {"i": "wallet", "h": "Wallet e Pagamenti"},
                                {"i": "lucchetto", "h": "Self-custody", "s": "SeedSigner"},
                                {"i": "persone", "h": "Community"},
                            ]},
                            {"t": "frase", "p": "Comprendi", "b": "Bitcoin."},
                            {"t": "lista", "voci": ["Studia", "Impara", "Condividi"]},
                            {"t": "invito", "p": "Parti", "b": "da qui",
                             "tasto": "Entra ›"},
                        ]}},
        "blocchi": [
            {"t": "punti", "h": "PERCHÉ COMPRARE DA BITVERO SU BARATTOLO", "voci": [
                {"e": "🔒", "h": "I tuoi sats sono al sicuro",
                 "p": "Paghi nel deposito di garanzia, e i sats arrivano a Bitvero solo quando hai ricevuto quello che hai comprato."},
                {"e": "⚡", "h": "Paghi in bitcoin",
                 "p": "Dal tuo wallet, in sats."},
                {"e": "⚖️", "h": "Se qualcosa va storto, non sei solo",
                 "p": "Apri una disputa e un moderatore guarda le prove."},
            ]},
            {"t": "testo", "h": "COS'È BITVERO",
             "p": ("Bitcoin è molto più di un prezzo da osservare o un "
                   "investimento da acquistare. È una tecnologia, una rete "
                   "monetaria aperta e una possibilità di ripensare il nostro "
                   "rapporto con il denaro.")},
            # la prima foto porta al loro sito: un bottone, anche in alto
            {"t": "foto", "n": 1, "etichetta": "la nostra storia",
             "alt": "La storia di Bitvero",
             "sito": "https://www.bitvero.it/",
             "link_testo": "Visita bitvero.it", "bottone": True},
            {"t": "testo", "h": "IMPARARE, DALLA TEORIA ALLA PRATICA",
             "p": ("Guide, contenuti gratuiti e corsi per approfondire "
                   "Bitcoin: wallet, transazioni, Lightning Network, "
                   "privacy, self-custody e strumenti decentralizzati.")},
            {"t": "foto", "n": 2, "etichetta": "la formazione",
             "alt": "Un corso di Bitvero"},
            {"t": "testo", "h": "SELF-CUSTODY E AUTONOMIA",
             "p": ("Promuoviamo la conoscenza e la gestione personale delle "
                   "proprie chiavi private. Per questo dedichiamo particolare "
                   "attenzione a SeedSigner, uno strumento open source e "
                   "air-gapped per firmare transazioni Bitcoin.")},
            {"t": "foto", "n": 3, "etichetta": "la self-custody",
             "alt": "Un SeedSigner di Bitvero"},
            {"t": "testo", "h": "UNA COMMUNITY, UN PERCORSO CONDIVISO",
             "p": ("Crediamo nel confronto, nella collaborazione e nella "
                   "voglia di imparare insieme. Nessuna domanda è banale e "
                   "nessuno deve sentirsi escluso perché parte da zero.")},
            # l'ultima foto apre il loro gruppo Telegram: e' il bottone
            # «Entra» della pagina (contato, e /vai/bitvero)
            {"t": "foto", "n": 4, "etichetta": "la community",
             "alt": "La community di Bitvero",
             "link": "https://t.me/bitvero",
             "link_testo": "Entra nella community", "bottone": True,
             # blu come Telegram: l'arancio e' gia' di «Acquista»
             "colore": "blu"},
            {"t": "firma", "h": ("Non vogliamo dirti cosa pensare di Bitcoin. "
                                 "Vogliamo aiutarti a comprenderlo, verificarlo "
                                 "e decidere consapevolmente come utilizzarlo."),
             "p": "Bitvero"},
        ],
    },
}
