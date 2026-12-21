# REVIEW.md — la revisione autonoma prima di ogni promozione su `main`

Regola di Andrea (2 dic 2026): OGNI promozione verso `main` passa da
una revisione autonoma, di sicurezza e di correttezza, nel modo del
team di Claude Code (articolo «How the Claude Code team does code
review», 2 dic 2026). Questo file dice al revisore cosa vuol dire
«rotto» in Barattolo. Il perché sta in `docs/CANTIERI.md`, «La
revisione autonoma prima di main».

## Il passo, in ordine

1. Chi promuove prepara il lotto (rebase su main) e PRIMA di chiedere
   il «ok push <sha> su main» fa partire UN revisore a mente fresca:
   un agente nuovo (strumento Agent, modello **Opus**) che non ha
   visto il lavoro. Gli si dà SOLO: il diff `origin/main..<punta>`,
   questo file, `AGENTS.md` e `CLAUDE.md`. Mai la propria opinione sul codice.
   Un lotto sopra le ~3000 righe si spezza per zone (server, miniapp,
   resto), un revisore per zona, sempre Opus.
2. Il revisore cerca SOLO bachi veri e falle: niente stile, niente
   refactoring, niente «si potrebbe». Ogni segnalazione ha file e riga,
   lo scenario concreto che rompe e un'etichetta:
   - **Importante**: baco o falla introdotto dal lotto.
   - **Già c'era**: baco vero, ma precedente al lotto.
   - **Dettaglio**: minore. Al massimo 3, e mai di stile.
3. Ogni Importante si VERIFICA (rileggendo il codice) prima di
   riferirlo: quel che non regge si scarta.
4. Il rapporto ad Andrea apre col conteggio, così:
   «Revisione: 0 importanti, 1 già c'era, 2 dettagli», poi una riga
   per segnalazione.
5. **Un Importante di sicurezza (sotto, «Sicurezza») BLOCCA la
   promozione**: si sistema con un commit nuovo, oppure si chiude con
   un perché scritto che Andrea legge. Per una correzione di sicurezza
   vale la sua regola: prima il riassunto, poi conferma lui ogni passo.
   Gli altri Importanti si sistemano o si motivano; i Già c'era e i
   Dettagli vanno nell'elenco in fondo (regola «solo quello che chiede»).
6. Al massimo 2 giri: il secondo guarda SOLO il diff delle correzioni e
   non ripete segnalazioni già chiuse.
7. Un tipo di errore trovato due volte diventa una sentinella in
   `prove.py` o una riga qui sotto.

La revisione NON sostituisce la CI (suite e collaudi girano comunque
sul push a main) e NON sostituisce il «ok push» di Andrea.

## Sicurezza: cosa vuol dire rotto (blocca)

- Una nsec, un seed, un secret NWC o una chiave di un utente che arriva
  al server, ci viene salvata o finisce in un log (regola ferrea 2).
- `app.mount(`, StaticFiles, una rotta che serve file con un nome dal
  client senza whitelist (regola ferrea 3).
- `config.py`, `*.db`, `foto/`, chiavi, token, macaroon nel diff.
- Una rotta che scrive senza controllare CHI è l'utente (initData
  Telegram, firma Nostr, sessione): IDOR, admin raggiungibile da un
  non admin, `MODALITA_COLLAUDO` che apre porte in produzione.
- Soldi: un importo preso dal client invece che ricalcolato sul server;
  un rilascio, rimborso o payout che può partire due volte, verso
  l'indirizzo sbagliato o senza lo stato giusto; un pagamento
  considerato arrivato senza la verifica (LNbits, LND, on-chain).
- On-chain: la chiave di Barattolo fuori dal VPS o firmabile da un
  admin da solo; un 2-di-3 che uno solo può spendere; i soldi che
  passano da un indirizzo di Barattolo invece che da quello di chi
  vende; un seed usabile senza backup.
- Iniezioni: SQL con stringhe composte, HTML utente in `innerHTML`
  senza escape, comandi di shell con dati esterni, CSP indebolita.
- Deploy: `deploy.sh`, `giudice_deploy.py`, `.github/workflows/`,
  backup prima del deploy (`deploy/backup-fuori.sh`) indeboliti o saltati;
  controllo della firma o della CI aggirato.
- Un socket o un file chiuso da un thread che non è il suo.
- Relay veri o eventi pubblicati da collaudo o giri dal vivo.

## Correttezza: cosa vuol dire rotto (Importante, non blocca da solo)

- Uno stato d'ordine nuovo fuori dall'elenco della regola ferrea 4, o
  una transizione che salta un passo.
- Il venditore che può segnare «consegnato» (regola ferrea 5).
- Una tariffa del mercatino a carico del venditore (regola 10).
- Gli header anti-cache di `/` e `/miniapp.html` tolti.
- Una leva nuova senza default sicuro nel codice o senza posto in
  `LEVE_NEL_LIBRO`.
- Testi utente con «escrow» fuori posto o «assicurato» (regola 9).
- Un percorso P2P che diverge fra Lightning e on-chain nella schermata
  dello scambio (chat, avatar, Annulla prima del deposito).

## Cosa NON si guarda

- `docs/`, `NOVITA.md`, `assistente/sapere.md`, `lingua/`, `vendor/`,
  immagini e file generati: si saltano.
- Stile, nomi, formattazione, commenti: mai segnalati.
