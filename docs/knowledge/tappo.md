# Il sapere di Tappo si aggiorna in ogni cantiere

REGOLA DI ANDREA (22 dic 2026, #48; prima: 30 nov 2026, «perché Tappo non
sa le cose? dovrebbe sapere tutto», «la regola fissa mettila»): ogni
aggiornamento aggiorna anche il sapere di Tappo, così Tappo sa sempre
tutto quello che c'è di nuovo. Non è un passo di fine settimana: si fa
NELLO STESSO cantiere (stesso ramo, stessa PR) del cambiamento.

## Dove sta e come arriva a Tappo

- `assistente/sapere.md`, il LIBRO: l'unico file che si scrive a mano.
  Sezioni `# Titolo` (una per area: mercatino, P2P, on-chain, Swap,
  Caccia…), dentro paragrafi o elenchi.
- `assistente/conoscenza.md`: GENERATO, non si tocca a mano.
  `python3 assistente/conoscenza.py` lo riscrive dal libro, dalle
  schermate di `miniapp.html` e da `NOVITA.md`, in pezzi
  `<!-- pezzo id | fonte | sempre -->` + `## titolo` + testo.
- Tappo (n8n) legge `conoscenza.md` DA MAIN e manda a Claude solo i
  pezzi che c'entrano con la domanda (Architettura, «TAPPO, IL BOT CHE
  RISPONDE NEL CANALE»). Quindi Tappo impara alla promozione: un
  cantiere senza libro arriva su main muto.

## Cosa conta come «visibile a un utente»

Funzioni nuove, testi e bottoni, flussi e passi, prezzi e commissioni,
limiti (minimi, massimi, durate, tetti), sezioni e linguette, avvisi del
bot, cose che cambiano nome o posto. Anche un fix, se cambia quel che
il libro racconta (il libro diceva X, adesso succede Y).

Non serve (e nella PR si scrive il perché, una riga): solo stile o
colori, refactoring, prove, collaudi, documenti, pagine dello staff
(pannello, firma della riserva), funzioni ancora dei soli moderatori
che il libro di proposito non racconta (le loro leve stanno in
`LEVE_DAL_PANNELLO` o `LEVE_INTERNE` di prove.py: il giorno che si
aprono a tutti, entrano nel libro e in `LEVE_NEL_LIBRO`).

## Come si scrive

- Si cerca prima la sezione e il paragrafo che ne parlano già
  (`grep -n` sul nome del bottone), e si ritocca lì: un paragrafo vecchio
  che dice il contrario è peggio di uno mancante.
- La forma dei paragrafi: nome della cosa, poi fra parentesi da quando e
  a che condizione («(dal 22 dicembre 2026, se nelle REGOLAZIONI del
  pannello «…» è accesa)»), poi cosa vede e cosa tocca l'utente, coi
  testi dei bottoni ALLA LETTERA fra «», e dove si trova (Profilo → …).
- Il lessico delle regole ferree: «deposito di garanzia», mai
  «assicurato»; la scheda si chiama «Ordini».
- Poi `python3 assistente/conoscenza.py` e `sapere.md` + `conoscenza.md`
  nello stesso commit.

## Cosa lo controlla

- Template di issue e PR: la casella «Conoscenza di Tappo aggiornata
  (o: non serve, perché…)».
- `prove_conoscenza_tappo` (prove.py): `conoscenza.md` è quello che
  uscirebbe adesso dalle fonti; ogni `#` del libro è un pezzo; ogni
  sezione della Mini App (`SEZ_NOMI` in miniapp.html) ha il suo nome nel
  libro.
- `prove_leve_nel_libro`: ogni leva che accende qualcosa per gli utenti
  ha la sua frase nel libro.
- NON c'è una prova «hai toccato miniapp.html senza toccare il libro»
  (#48): le prove girano alla promozione, dove il diff main..develop
  contiene sempre il libro, e in un cantiere la maggior parte dei ritocchi
  a miniapp.html è stile o fix senza niente da raccontare: una prova
  così sarebbe sempre verde o sempre da zittire. Il controllo vero è la
  casella, letto dalla revisione della promozione.
