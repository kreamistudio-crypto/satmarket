# Il collaudo a mano delle gift card (Shoppy Code via Bitpost)

Issue #44, 22 dic 2026. Le prove automatiche (`collaudo_bitpost_gift_card`,
`collaudo_gift_card_casi_limite`, `prove_bitpost_gift_card`) girano con un
Bitpost FINTO: dicono che il nostro server fa la cosa giusta con le risposte
che ci aspettiamo. Questa lista prova quello che solo il giro vero può dire:
Bitpost beta, la rete, i telefoni, Telegram, Shoppy Code.

## Prima di cominciare

- **Dove**: la VM di collaudo, bot @barattolo_collaudo_bot,
  `collaudo.barattolo.store`. MAI la produzione, tranne il passo 20.
- **Bitpost**: il collaudo parla con **beta.bitpost.shop**, che è TESTNET
  (indirizzi `tb1q…`, commissioni spente). Va già fatto: DA-FARE voci 29 e 49
  (chiave e segreto dal pannello, la riga `BITPOST_API_BASE` beta, la leva
  «Gift card Shoppy Code via Bitpost» accesa con «Solo gli admin»).
- **Due account moderatori**: **A** compra, **B** vende (il «Bitworker»).
  Tutti e due con le 12 parole on-chain già al sicuro.
- **Monete**: monete testnet da un faucet, in un portafoglio Sparrow in modalità
  testnet. Chiedi a Gabriele quale testnet usa beta (testnet3 o testnet4): il
  faucet deve essere quello giusto.
- **Una domanda per Gabriele, prima del passo 11**: sulla beta, la carta di
  Shoppy Code si compra coi soldi veri o c'è una carta di prova? Se servono soldi
  veri, il passo 11 costa UNA carta del taglio più piccolo ammesso (il minimo lo
  mostra la pagina; il 27 nov era 14,02 €). Tutti gli altri passi costano
  solo monete testnet.
- **Il verbale**: per ogni passo scrivi ✅ o ❌ e, se è ❌, le parole esatte
  dell'errore e uno screenshot. Il risultato va sulla issue #44.

Controllo iniziale (lo fai tu sulla VM, solo lettura; deve dire `401`: vuol dire che la porta c'è e chiede la firma):
```
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://collaudo.barattolo.store/api/bitpost/webhook
```

## La lista

| # | Chi | Passo | Cosa deve succedere | Cosa guardare | Soldi |
|---|-----|-------|---------------------|---------------|-------|
| 1 | A | Vetrina → «Gift₿ox» → THE GIFT CARD | La carta d'oro col logo Bitpost, i tagli, il minimo e il tetto di 250 € | Nessun «⚠️ Il catalogo di Bitpost non risponde» | — |
| 2 | un account NON moderatore | Apre la stessa pagina | La pagina delle gift card non c'è (leva «Solo gli admin») | Niente bottone, niente errore strano | — |
| 3 | A | Prova un taglio sotto il minimo, poi più carte oltre i 250 € | L'ordine non nasce: un messaggio che dice il minimo o «il massimo per ordine è 250 €» | Il messaggio è chiaro, non un errore tecnico | — |
| 4 | A | Taglio più piccolo, 1 carta, durata **1 ora**, «🎁 Pubblica la richiesta» | Compare in «I miei»: «In attesa di chi vende» | Il numero dell'ordine (#…) | — |
| 5 | A | Sullo stesso ordine: «Annulla l'ordine» | Diventa «Annullato» | Sparisce dalla bacheca di B | — |
| 6 | A | Rifà il passo 4 e lo LASCIA lì per più di un'ora | Dopo la scadenza (un giro della ronda, qualche minuto) diventa «Annullato» e il bot scrive ad A «…è scaduta senza che nessuno la prendesse…» | Il messaggio arriva una volta sola | — |
| 7 | A poi B | A rifà il passo 4 (durata 24 ore). B: «Prendi» | B vede «🎁 Presa: aspettiamo il pagamento…»; il bot scrive ad A «Qualcuno ha preso la tua richiesta…» | Lo stato diventa «Preso: chi compra deve pagare» | — |
| 8 | B | «Rinuncia (torna in bacheca)» | L'ordine torna «In attesa di chi vende», di nuovo in bacheca | A non perde l'ordine | — |
| 9 | B | «Prendi» di nuovo | Come al passo 7 | — | — |
| 10 | A | Apre l'ordine: vede indirizzo `tb1q…` e importo; «Copia l'indirizzo», «Copia l'importo»; paga da Sparrow ESATTAMENTE quei sats, in UNA transazione | Subito: B riceve «Chi compra ha pagato il deposito…». Dopo le conferme: B riceve «Deposito confermato: hai 5 giorni…» | L'indirizzo copiato è identico a quello mostrato; il bottone «Annulla l'ordine» di A non c'è più | testnet |
| 11 | B | Apre l'ordine: vede l'email `…@gift.bitpost.shop` e «Apri Shoppy Code». Compra la carta e la regala a QUELL'email | Il bot scrive ad A «È arrivata una gift card…», poi «Sono arrivate tutte… 36 ore» | B NON vede il link della carta | **forse veri** (vedi sopra): 1 carta, il taglio più piccolo |
| 12 | A | Apre l'ordine → le carte: «Carta 1», valore, scadenza, «Apri» | Il link apre la carta su Shoppy Code e il valore è giusto | Il link NON si manda a nessuno (è la carta) | — |
| 13 | A | «✅ Funzionano» | B riceve «Ordine confermato: puoi incassare i tuoi sats» | Lo stato diventa «Confermato: chi vende può incassare» | — |
| 14 | B | Scrive un SUO indirizzo testnet `tb1…`, «Chiedi l'incasso», poi «✍️ Firma l'incasso» | **Oggi ci si aspetta un ❌**: il server accetta solo indirizzi di mainnet (`bc1…`, `1…`, `3…`) e risponde «non è un indirizzo bitcoin», mentre la beta è testnet (issue #46). Scrivi l'errore esatto e fermati qui: NON mettere un indirizzo `bc1` di mainnet sulla beta | Quando il difetto sarà curato: esce la transazione («vedi la transazione»), stato «Concluso», e i sats arrivano all'indirizzo di B | testnet |
| 15 | A e B | **Disputa** (un ordine nuovo, passi 4, 7, 10, 11): A sceglie «Non funziona…», «⚠️ Apri una disputa», scrive una prova | B riceve «Chi compra ha aperto una disputa…»; tutti e due mandano una prova; ognuno vede SOLO le sue | Chiedi a Gabriele di decidere la disputa sulla beta: tutti e due ricevono «Bitpost ha deciso la disputa…» | testnet (+ forse una carta, come l'11) |
| 16 | A e B | **Chi vende non compra**: un ordine nuovo, passi 4, 7, 10, e B NON compra la carta | Dopo 5 giorni (o prima, se Gabriele lo forza sulla beta) ad A arriva «Il tuo ordine di gift card è da rimborsare…»; A fa «Chiedi l'incasso» e firma | A riprende i sats del deposito (l'incasso si ferma come al passo 14 finché il difetto non è curato: basta vedere l'avviso e il «Chiedi l'incasso») | testnet |
| 17 | A | **Silenzio**: dopo il passo 12 di un ordine, A NON tocca niente per 36 ore | L'ordine diventa «Confermato» da solo e B può incassare | — | testnet (+ forse una carta) |
| 18 | B poi A | **«Vendi gift card»**: B pubblica un annuncio (quota e massimo); A lo trova e tocca «🔒 Compra in sicurezza» | L'ordine nasce già preso da B; B riceve l'avviso; l'annuncio sparisce | Un secondo tocco sullo stesso annuncio dice che non c'è più | — (poi come il passo 10 se si va avanti) |
| 19 | A | **Pagamento storto** (ordine nuovo, solo testnet): (a) paga MENO dei sats chiesti; (b) su un altro ordine, paga DUE volte | Scrivi cosa succede, parola per parola: che stato mostra l'app, che avvisi arrivano, che cosa dice Bitpost | Questo comportamento lo decide Bitpost, non noi: serve sapere cosa fa per scriverlo nell'app | testnet |
| 20 | Andrea e Alan | **La prima prova vera in produzione**: solo dopo la promozione, con le chiavi di produzione di Gabriele messe dal pannello e la leva con «Solo gli admin». Un giro intero (passi 4, 7, 10, 11, 12, 13, 14) | Come sul collaudo | Il webhook arriva su barattolo.store | **Veri**: il taglio più piccolo sopra il minimo Bitcoin (il 20 nov era 42 €), più il 5% di commissione di Bitpost e le fee della rete |

## Quanto costa

- Passi 1–10, 12–14, 16, 18, 19: solo monete testnet (gratis, da un faucet).
- Passo 11 (e i passi 15 e 17, se vuoi farli fino in fondo): UNA carta Shoppy Code
  del taglio più piccolo, SOLO se Gabriele dice che sulla beta non c'è una
  carta di prova. Si può fare il passo 11 una volta sola e saltare la carta
  nei passi 15 e 17.
- Passo 20: l'unico con sats veri sicuri, una carta piccola, in produzione.

## Cosa NON serve rifare a mano

Le prove automatiche coprono già: i tagli, il minimo, il tetto e la rete in
pausa; la firma del webhook (sbagliata, vecchia, ripetuta, fuori ordine); il
link della carta che non finisce mai nel database; chi vede cosa; Bitpost
muto o che rifiuta; l'annullo dopo il pagamento; la ronda delle scadute
quando Bitpost sbaglia; gli avvisi che non partono. A mano serve il giro vero,
non questi casi.
