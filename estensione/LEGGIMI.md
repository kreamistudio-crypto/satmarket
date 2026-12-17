# Barattolo per Amazon — l'estensione del browser di Barattozon (dal 17 dic 2026 si chiama «Barattolo»: anche Porta su Barattolo)

Cantiere «estensione-bz», 16 nov 2026. Il perché di ogni scelta sta in
`docs/CANTIERI.md`, «L'estensione del browser per Barattozon»; la porta
dentro Barattolo in `docs/ARCHITETTURA.md`, «BARATTOZON DA UN LINK».

## Cosa fa

1. Fai un ordine su **www.amazon.it** e scegli «paga in contanti».
2. Sulla pagina dove Amazon ti dà il PayCode compare, in basso a
   destra, il bottone **«🫙 Pubblica su Barattozon»**.
3. Il bottone apre barattolo.store in una scheda nuova, su «Vendi BTC»,
   col percorso Barattozon già compilato: PayCode, importo, scadenza e
   codice a barre, quando la pagina li ha.
4. Rileggi e premi «Pubblica» dentro Barattolo. L'ordine lo firma
   Barattolo sul tuo dispositivo: l'estensione non sa chi sei.

Se non sei entrato su barattolo.store, prima ti chiede di entrare con
Telegram; i campi aspettano mezz'ora nella memoria di quella scheda.

## Compra con Barattozon (dal 17 nov 2026)

Il percorso si vede fin dall'inizio, col marchio Barattozon:

- **Pagina del prodotto**: sotto «Aggiungi al carrello» c'è
  **«Compra con Barattozon»**. Al tocco preme «Aggiungi al carrello» di
  Amazon, e basta.
- **Carrello**: sotto «Procedi all'ordine» lo stesso bottone. Al tocco
  preme «Procedi all'ordine».
- **Cassa**: un cartello in basso a destra coi tre passi, e la riga
  «Paga in Contanti nel Punto Vendita più vicino» contornata d'arancio
  e **già scelta**. La conferma del metodo e l'ordine li premi tu.
- **Pagina del PayCode**: il riquadro ti chiede la **commissione a chi
  paga** (da 0 a 20 %), poi «Pubblica su Barattozon» apre Barattolo col
  foglio già all'ultimo passo: manca solo il tuo «Pubblica».

Non preme MAI «Acquista ora» (con l'1-Click ordinerebbe da solo) né il
bottone che invia l'ordine.

## Dentro Barattolo (dal 20 nov 2026, versione 0.4.0)

1. Su un prodotto (o nel carrello) tocca **«Compra con Barattozon»**.
2. Alla cassa i contanti sono già scelti. Conferma il metodo e fai
   l'ordine come sempre. (Su un acquisto qualunque l'estensione non tocca
   la cassa.)
3. Sulla pagina del PayCode scrivi la **commissione** e tocca **«Crea
   l'ordine su Barattozon»**.
4. Si apre barattolo.store **nel tuo account** (la sessione di questo
   browser) e l'ordine si pubblica da solo. Se non sei entrato, entra con
   Telegram: l'ordine parte subito dopo.

I pezzi: `amazon.js` su Amazon, `ponte.js` (lo sfondo, che tiene i dati
in memoria finché il browser è aperto) e `barattolo.js` su
barattolo.store. Un link scritto da altri non pubblica mai niente da solo.

## Porta su Barattolo (dal 17 dic 2026, versione 0.5.0)

Per chi vende già su **Vinted** o **Subito**:

1. Apri la pagina del **tuo** annuncio su www.vinted.it o www.subito.it.
2. In basso a destra c'è **«🫙 Porta su Barattolo»**, con la riga «Solo
   i tuoi annunci: foto e testi devono essere tuoi.». Su Vinted compare
   SOLO se l'annuncio è tuo (link «Modifica» dell'annuncio, o il tuo
   profilo in testata uguale a chi vende).
3. Al tocco l'estensione legge la pagina che hai davanti (titolo,
   descrizione, prezzo in euro, fino a 5 foto), il ponte scarica le foto
   **nel tuo browser** e apre barattolo.store su «Vendi» già compilato.
4. Controlli, scegli come consegni e premi **«Pubblica»**: niente parte
   da solo.

I pezzi: `store.js` su Vinted e Subito, `ponte.js` (l'unico che scarica:
solo le foto, solo da `*.vinted.net` e `*.sbito.it`, senza cookie), e
`barattolo.js` che consegna alla scheda aperta dal ponte
(`#porta-estensione`). A leva `IMPORTA_STORE` spenta Barattolo butta
l'annuncio.

⚠️ Visto dal vivo (17 dic 2026) solo un annuncio Vinted da fuori. NON
visti: un annuncio Vinted dal suo proprietario (il tasto potrebbe non
comparire) e nessuna pagina Subito (risponde 403 ai server): si provano
da un PC con un annuncio vero.

## Cosa NON fa (e non deve mai fare)

- Non parla con nessun server di Barattolo né con Amazon: niente cookie.
  L'unica rete è il ponte che scarica le foto di «Porta su Barattolo»
  dagli host delle foto di Vinted e Subito, al tuo tocco. Solo la
  memoria di sessione del browser (permesso `storage`), e nessun sito
  oltre a www.amazon.it, www.vinted.it, www.subito.it e barattolo.store.
- Non mette link affiliati (Amazon li vieta nelle estensioni).
- Non manda il PayCode al server di Barattolo: viaggia dopo il «#»
  dell'indirizzo, che il browser non spedisce.
- Non inventa dati: quel che non trova lo chiede il foglio di Barattolo.

## Provarla sul computer (senza store)

Chrome, Brave, Edge, Opera:
1. `chrome://extensions` (o `brave://`, `edge://`, `opera://`).
2. Accendi «Modalità sviluppatore».
3. «Carica estensione non pacchettizzata» → la cartella `estensione/`.

Firefox (140 o più nuovo):
1. `about:debugging#/runtime/this-firefox`.
2. «Carica componente aggiuntivo temporaneo…» → il file
   `estensione/manifest.json`. Resta finché non chiudi Firefox.

## Lo zip dal sito (dal 17 dic 2026)

Per scelta di Andrea, per ora niente Chrome Web Store: chi la vuole la
scarica da https://barattolo.store/estensione/barattolo.zip, che il
server fa in memoria dalla lista chiusa `ESTENSIONE_FILE` (server.py).
UN FILE NUOVO dell'estensione va aggiunto anche lì, o lo zip esce senza
e Chrome la rifiuta (`prove_estensione_zip` lo dice). I passi per chi
la scarica stanno nel libro di Tappo (assistente/sapere.md, «Gli
annunci da un altro store»).

## Lo zip per gli store

Dalla cartella del repo:

    cd estensione && zip -r ../barattolo-0.5.0.zip manifest.json amazon.js ponte.js barattolo.js store.js icone

Lo stesso zip va bene per il Chrome Web Store e per Firefox Add-ons
(Chrome ignora `browser_specific_settings`). Prima di ogni invio si
alza `version` nel manifest.

## Da fare prima della pubblicazione

- Vedere una pagina Amazon vera con un PayCode (ordine di prova): oggi
  il codice cerca il link del PDF del PayCode e, in mancanza, il
  PayCode accanto alla parola «PayCode». Quella pagina non è ancora
  stata vista.
- La pagina privacy dell'estensione su barattolo.store.
- Account sviluppatore a nome di Barattolo, con la verifica in due passi.
