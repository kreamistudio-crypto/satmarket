# Novità di Barattolo per gli utenti

Questo file è la fonte dei post automatici sul canale (cantiere «novita», 10 nov 2026).
A ogni PROMOZIONE su main con la CI verde, n8n (sul RELAY, bot «Barattolo News») legge
le voci NUOVE di questo file rispetto al main di prima, e per ognuna con
`pubblico: sì` fa scrivere a Claude una BOZZA di post, che arriva in privato ad
Andrea coi tasti Pubblica / Modifica / Scarta. Nel canale non esce niente senza il suo
tocco. Il disegno intero: docs/ARCHITETTURA.md, «LE NOVITÀ PER GLI UTENTI».

CHI LA SCRIVE: il thread del cantiere, a fine lavoro, nello stesso commit della voce
in docs/CANTIERI.md. Solo per quello che un utente può VEDERE o USARE: un ritocco
interno, una prova, un documento non portano voce.

COME SI SCRIVE: una voce per novità, in fondo al file, così (le righe vanno tutte,
in quest'ordine; niente altro fra una voce e l'altra):

    ## 2026-11-10 · nome-del-cantiere
    frase: Cosa cambia per chi usa Barattolo, in una o due frasi semplici.
    dove: La pagina e i bottoni dove si vede (per la registrazione dello schermo).
    leva: NOME_DELLA_LEVA spenta di serie   oppure   leva: nessuna
    pubblico: no

- `frase`: per gli utenti, non per noi. Fatti soli: è la base del post, Claude non
  aggiunge niente che qui non c'è. Lessico di Barattolo («deposito di garanzia»,
  «Ordini»). Al massimo 400 caratteri.
- `dove`: scheda, pagina, bottone, coi nomi che l'utente legge sullo schermo.
- `leva`: il nome della leva che la accende (deve esistere in config_esempio.py) e
  com'è DI SERIE, oppure `nessuna` se la novità c'è per tutti appena arriva su main.
- `pubblico`: `sì` solo se, arrivata su main, la vede CHIUNQUE. Leva spenta, o accesa
  solo per gli admin: `no` (un post la annuncerebbe a tutti). Il config del VPS
  vince sul codice: se non sai com'è là, scrivi `no`.
- Il giorno che Andrea accende una leva per tutti, la novità si annuncia con una
  voce NUOVA (`leva: NOME accesa per tutti dal <data>`, `pubblico: sì`). Le voci
  vecchie non si cambiano: n8n guarda solo le intestazioni nuove.
- L'intestazione (`## data · nome`) non si ripete mai: è la chiave con cui n8n
  riconosce una voce già vista.

La forma la controlla `prove_novita_md` in prove.py.

<!-- LE VOCI COMINCIANO QUI SOTTO -->

## 2026-11-10 · come-ricevi
frase: Nel Profilo c'è una voce nuova, «📥 Come ricevi»: lì scegli in che forma ti arrivano i sats quando ti pagano in Lightning e quando ti pagano on-chain, senza cercarlo dentro la voce «₿ On-chain».
dove: Profilo → «📥 Come ricevi», con le due righe «Quando ti pagano in Lightning, ricevi in» e «Quando ti pagano on-chain, ricevi in».
leva: SWAP_AUTO_ATTIVO spenta di serie
pubblico: no

## 2026-11-10 · onion-location
frase: Se apri barattolo.store con Tor Browser, nella barra degli indirizzi compare «.onion disponibile»: un tocco e sei sul sito .onion di Barattolo, dove il server non vede il tuo indirizzo IP.
dove: Tor Browser, barra degli indirizzi su barattolo.store: la pillola viola «.onion disponibile».
leva: nessuna
pubblico: sì

## 2026-11-11 · cifra-btc
frase: Quando paghi on-chain, accanto ai sats da mandare ora vedi anche la cifra in BTC (per esempio 0,00008128 BTC): la tocchi e la copi, pronta da incollare nel wallet. Nel pagamento di un ordine on-chain c'è anche «₿ Apri nel wallet», che apre il wallet con indirizzo e cifra già scritti.
dove: il foglio «Blocca … sats» del pagamento on-chain, «🔒 Blocca i sats» degli scambi P2P on-chain, la scheda «Cambio» e il riquadro «Caricali in Lightning» del P2P: la riga «In BTC» col bottoncino 📋.
leva: ONCHAIN_ATTIVO spenta di serie
pubblico: no

## 2026-11-11 · foglio-oc-visto
frase: Quando paghi un ordine on-chain, appena la rete vede i tuoi sats la pagina del pagamento si chiude da sola: in «Ordini» l'ordine dice «Visto in rete, aspetto la conferma» invece di «Da pagare», e dopo una conferma, circa dieci minuti, diventa pagato.
dove: il foglio «Blocca … sats» del pagamento on-chain e la riga dell'ordine in «Ordini» (etichetta «In arrivo»).
leva: ONCHAIN_ATTIVO spenta di serie
pubblico: no

## 2026-11-11 · seconda-firma-parla
frase: Nell'ordine on-chain il tasto «✍️ Metti la seconda firma» ora mostra l'anello mentre firma e alla fine dice com'è andata, o perché non ha firmato. Quando i sats sono partiti, l'ordine scrive «Il rimborso è partito» o «I sats sono partiti» col link alla transazione, e il tasto sparisce.
dove: la pagina di un ordine on-chain, nel riquadro ₿ «Pagato on-chain, in un 2-di-3».
leva: ONCHAIN_ATTIVO spenta di serie
pubblico: no

## 2026-11-11 · cambio-per-tutti
frase: La pagina «Cambio» è aperta a tutti: sposti i tuoi sats da Lightning a un tuo indirizzo bitcoin, o da bitcoin a Lightning, senza commissioni di Barattolo. Da 25.000 sats (50.000 da bitcoin verso Lightning) fino a 0,01 BTC a cambio, al massimo 5 cambi al giorno. E chi vende in Lightning sul mercatino può scegliere di ricevere on-chain.
dove: la scheda «Cambio» in basso, col tasto «🔁 Cambia»; per chi vende, il riquadro dell'incasso nella pagina dell'ordine.
leva: SWAP_ATTIVO e CAMBIO_LIBERO_ATTIVO accese per tutti dal 2026-11-11
pubblico: sì

## 2026-11-11 · cambio-address-e-cifra
frase: Nel Cambio da bitcoin a Lightning non serve più creare a mano la richiesta nel wallet: incolli il tuo Lightning address (nome@wallet) e la richiesta della cifra giusta la chiede Barattolo al tuo wallet. E se preferisci crearla tu, la cifra esatta si tocca e si copia, pronta da incollare.
dove: la scheda «Cambio», direzione da bitcoin a Lightning, il campo «La tua richiesta Lightning».
leva: CAMBIO_BTC_LN_ATTIVO (nessuna leva nuova)
pubblico: sì

## 2026-11-12 · card-p2p-coppia
frase: Le card del P2P si leggono al volo: in alto a destra due quadratini con la freccia dicono cosa invii e cosa ricevi (euro o USDT verso i sats, o il contrario), la faccia di chi ha pubblicato sta in fondo accanto alle sue stelline e ai suoi scambi, e il tempo che resta è la riga colorata sul bordo di sotto, che si accorcia e diventa arancio e poi rossa quando l'ordine sta per scadere.
dove: la scheda «P2P», le card del libro (Compra BTC e Vendi BTC, anche quelle on-chain).
leva: nessuna
pubblico: sì

## 2026-11-12 · nome-swap
frase: La scheda «Cambio» ora si chiama «Swap»: è la stessa pagina, sposta i tuoi sats fra Lightning e il tuo indirizzo bitcoin. E da bitcoin a Lightning, se scrivi una cifra troppo piccola, l'app ti dice il minimo dal lato dove l'hai scritta: il minimo di 50.000 sats vale per quello che ricevi, quindi in «Mandi» serve un po' di più.
dove: la scheda «Swap» in basso, i riquadri «Mandi» e «Ricevi».
leva: CAMBIO_LIBERO_ATTIVO (nessuna leva nuova)
pubblico: sì

## 2026-11-12 · p2p-onchain-500
frase: (Tetti superati: dal 16 novembre 999 € on-chain, dal 5 dicembre 500 € in Lightning.) Quel giorno il P2P on-chain passò da 250 a 500 € per ordine, come allora gli acquisti on-chain del mercatino, e il Lightning restò a 250 €. E nelle card del libro, anche in quelle on-chain, toccando la faccia di chi ha pubblicato si apre il suo negozio, mai l'ordine.
dove: la scheda «P2P», il foglio «Pubblica» a rete on-chain e le card del libro.
leva: ONCHAIN_MAX_EURO (nessuna leva nuova; il P2P on-chain resta dietro ONCHAIN_SOLO_ADMIN)
pubblico: no

## 2026-11-12 · usdt-novita-tutorial
frase: In cima al libro del P2P c'è un rettangolo verde «USDT · Novità»: toccalo e un breve tutorial ti mostra come riconoscere un ordine in USDT dalla T verde di Tether, come pubblicarne uno scegliendo USDT e la rete (Tron o Ethereum), e come si paga senza sbagliare rete. Si rivede quando vuoi, con lo stesso tocco.
dove: la scheda «P2P», in cima al libro degli ordini (Compra BTC e Vendi BTC).
leva: P2P_USDT_ATTIVO (nessuna leva nuova)
pubblico: no

## 2026-11-13 · usdt-foglio-presa
frase: Negli ordini P2P in USDT con un intervallo, quando scegli quanto scambiare il foglio ora parla USDT come la card: «Quanti USDT», la fascia in USDT, e i sats che ricevi contati al cambio del dollaro, gli stessi del conto che vedi subito dopo. Anche «come invii gli USDT», «Come funziona» e il cambio «1 BTC ≈ … USDT» nella pagina dell'ordine.
dove: la scheda «P2P», toccando un ordine in USDT con «scegli tu» nel libro.
leva: P2P_USDT_ATTIVO (nessuna leva nuova)
pubblico: no

## 2026-11-13 · rete-scelta
frase: Negli scambi P2P, quando prendi un ordine con più metodi o più reti, la tua scelta arriva davvero all'altra persona: nella pagina dello scambio e in cima alla chat legge «ha scelto USDT su Tron» (o «SEPA Instant»), e le arriva un avviso su Telegram. Il recapito si può dare solo sulla rete scelta, e se ne arriva uno di un'altra rete la pagina lo dice in rosso prima che paghi.
dove: la scheda «P2P», la pagina dello scambio in «I miei scambi» (sotto il conto) e la chat dello scambio.
leva: nessuna
pubblico: sì

## 2026-11-13 · fee-una-volta
frase: Il riquadro colorato delle commissioni in cima al libro P2P ora compare solo la prima volta, alla fine del tutorial, e poi non occupa più spazio sopra gli ordini. Si rivede rifacendo «Come funziona» fino in fondo, e la commissione resta sempre scritta nel conto di ogni ordine prima di prenderlo.
dove: la scheda «P2P», in cima al libro degli ordini; il bottone «Come funziona».
leva: nessuna
pubblico: no

## 2026-11-13 · prezzo-btc-libro
frase: In cima al libro del P2P, sotto i rettangoli «Novità», c'è il prezzo di bitcoin aggiornato ogni minuto: quanto vale 1 BTC in euro, quanto è salito o sceso e una piccola linea, verde se sale e rossa se scende. Toccandolo passi dalle ultime 24 ore agli ultimi 7 giorni e agli ultimi 30 giorni, e toccando il simbolo € lo vedi in dollari.
dove: la scheda «P2P», in cima al libro degli ordini (Compra BTC e Vendi BTC).
leva: nessuna
pubblico: sì

## 2026-11-13 · card-p2p-monete
frase: Nella home, nella fila «Scambi P2P», ogni ordine ora ha la sua moneta: un ordine in USDT si presenta con la sua card verde, il ₿ accanto alla T di Tether, e la cifra scritta in USDT, non più in euro. E in testa a «I miei scambi» c'è un disegno nuovo con tutte le monete insieme, il ₿ al centro.
dove: la home del mercatino (fila «Scambi P2P») e la pagina «I miei scambi».
leva: P2P_IN_VETRINA e P2P_USDT_ATTIVO (nessuna leva nuova)
pubblico: sì

## 2026-11-14 · p2p-chf
frase: Nel P2P arriva il franco svizzero: si possono pubblicare e prendere ordini in CHF, pagati con TWINT, bonifico svizzero, Revolut, Wise o contanti di persona. La card dice CHF con la croce svizzera, il tetto della beta è quello degli euro convertito in franchi, e l'app controlla il numero TWINT e l'IBAN svizzero prima che partano.
dove: la scheda «P2P», il foglio «Pubblica» (valuta CHF), le card del libro e della home.
leva: P2P_CHF_ATTIVO (nuova, spenta) e P2P_CHF_SOLO_ADMIN
pubblico: no

## 2026-11-14 · usdt-cifra-copia
frase: Negli scambi P2P in USDT, chi deve mandare gli USDT ora trova sotto l'indirizzo anche la cifra esatta da inviare, con il suo tasto «📋 Copia» accanto, come per l'indirizzo. Copia solo il numero, pronto da incollare nel wallet: niente più cifre riscritte a mano.
dove: la pagina dello scambio in «I miei scambi», nel riquadro «💵 Dove mandare gli USDT».
leva: nessuna
pubblico: sì

## 2026-11-14 · banner-mappa-contanti
frase: La mappa dei contanti di persona ora è un tondo accanto alla campanella, in alto nel libro P2P: resta lì anche mentre scorri, e toccandolo si apre l'Italia coi pallini. In fondo alla mappa c'è «Numerino», spento di serie: acceso, il tondo mostra quante offerte in contanti nuove sono arrivate dall'ultima volta, e aprendo la mappa il numero sparisce.
dove: la scheda «P2P», la riga in alto con «Filtro», la campanella e il tema.
leva: nessuna
pubblico: sì

## 2026-11-14 · mappa-mercatino
frase: Nel mercatino arriva la mappa del ritiro a mano: il tondo della mappa, accanto alla barra di ricerca, apre l'Italia coi pallini degli annunci da ritirare di persona. Ogni pallino sta al centro della città dell'annuncio, mai sull'indirizzo; tocchi una città e vedi solo i suoi annunci. Come nel P2P, il «Numerino» in fondo alla mappa conta i nuovi annunci.
dove: la home del mercatino (Esplora), il tondo della mappa accanto alla barra di ricerca.
leva: MERCATINO_MAPPA_RITIRO (nuova, accesa di serie)
pubblico: sì

## 2026-11-14 · notifiche-telefono
frase: Nell'app di Barattolo (quella di Zapstore), nel sito aggiunto alla schermata Home e nel browser del PC ora puoi ricevere le notifiche come quelle di WhatsApp, anche ad app chiusa: ordini pagati o spediti, scambi P2P presi, messaggi. Si accendono da Profilo → Avvisi → «📲 Notifiche sul telefono», e con «Mandami una notifica di prova» vedi subito se arrivano.
dove: il Profilo, cassetto «🔔 Avvisi», la prima riga.
leva: WEB_PUSH_ATTIVO (nuova, accesa)
pubblico: sì

## 2026-11-14 · avvisi-sconvenienti
frase: Gli avvisi dei nuovi ordini P2P ora si possono allargare anche agli ordini un po' meno convenienti del mercato: nella campanella, sotto «Convenienza», tocchi «Con un limite» e scegli fin dove ti va bene, da «Fino a 10% peggio» ad «Almeno 5% meglio». Così ti arrivano anche gli ordini quasi a mercato, ma non quelli troppo cari.
dove: la scheda «P2P», la campanella 🔔 in alto (e il cassetto «🔔 Avvisi» del Profilo).
leva: P2P_AVVISI_NUOVI_ORDINI (nessuna leva nuova)
pubblico: sì

## 2026-11-14 · ordine-libro-ricordato
frase: Nel libro P2P l'ordine che scegli ora resta: se metti «Convenienza» o «Importo: dal più grande», alla prossima visita il libro si apre già ordinato così, in «Compra» e in «Vendi». La scelta resta salvata sul telefono; per tornare come prima basta rimettere «Più recenti».
dove: la scheda «P2P», la pillola con le tre righe in cima al libro («Ordina il libro»).
leva: nessuna
pubblico: sì

## 2026-11-14 · feedback-modificabile
frase: Un feedback scritto di getto si può correggere: chi l'ha lasciato può modificarlo una volta (stelle e commento) o cancellarlo, entro 7 giorni da quando l'ha scritto; dopo resta definitivo. Vale nel mercatino e per le recensioni degli scambi P2P. Chi lo ha ricevuto viene avvisato, e sul profilo la riga dice «modificato». Cancellato è per sempre: su quell'affare non se ne lascia un altro.
dove: la pagina dell'ordine (scheda «Ordini») o dello scambio P2P, sotto il voto che hai lasciato: «✏️ Modifica» e «🗑 Cancella».
leva: FEEDBACK_MODIFICABILE (nuova, accesa di serie) e FEEDBACK_MODIFICA_GIORNI (7)
pubblico: sì

## 2026-11-14 · recensioni-ricevute
frase: Le recensioni che hai ricevuto adesso hanno un posto tutto loro: nel Profilo c'è «⭐ Recensioni ricevute», con il numero accanto, e ci arrivi anche toccando le tue stelle in cima alla pagina. Dentro trovi le ultime recensioni del mercatino e degli scambi P2P, con chi le ha scritte e quando, proprio come le vede chi apre il tuo negozio.
dove: il Profilo, sezione «Livello e inviti», la prima riga (o un tocco sulle stelle sotto il tuo nome).
leva: nessuna
pubblico: sì

## 2026-11-14 · invito-codice-sconto
frase: Chi vende può mandare il suo codice sconto a chi ha già comprato da lui: tocca «📣» sul codice, sceglie i clienti (già tutti spuntati) e preme «Invia invito sconto». Lo recapita Barattolo, sul bot, in DM Nostr o nell'app, e i contatti restano privati. Lo stesso codice arriva una volta sola, al massimo un invito a settimana per negozio; chi non vuole offerte le spegne negli Avvisi.
dove: Profilo → «🎟 Codici sconto» (il tasto «📣» sulla riga del codice) e Profilo → «🔔 Avvisi» (la riga «🎟️ Offerte dei negozi»).
leva: CODICI_SCONTO_INVITI (nuova, accesa di serie), CODICI_SCONTO_INVITI_GIORNI, CODICI_SCONTO_INVITI_MAX
pubblico: sì

## 2026-11-14 · paycode-dopo-garanzia
frase: Con Barattozon il PayCode arriva a chi compra solo quando i sats di chi vende sono in garanzia. Prima, nella pagina dello scambio c'è solo il tempo che resta, con la frase «Il PayCode compare qui quando i sats sono in garanzia»: così nessuno va al tabacchino a pagare prima che i sats siano al sicuro.
dove: la pagina dello scambio in «I miei scambi», nel riquadro «🧾 Il PayCode».
leva: nessuna
pubblico: sì

## 2026-11-14 · mancia-venditore
frase: Ti è piaciuto un affare e vuoi dare qualcosa in più al venditore? Ora puoi lasciargli una mancia: nell'ordine pagato c'è «🎁 Lascia una mancia», scegli quanti sats e li mandi dritti al suo wallet, senza commissioni. Nello stesso foglio puoi aggiungere, se vuoi, anche uno zap a Barattolo.
dove: la scheda «Ordini», dentro un ordine già pagato, accanto al voto.
leva: MANCIA_ATTIVA (nuova, accesa)
pubblico: sì

## 2026-11-14 · prezzo-btc-scura
frase: La card del prezzo di bitcoin in cima al libro P2P ha una veste nuova, scura, che si stacca dagli ordini sotto. E in dollari ora è uguale a quella in euro: linea, percentuale e periodo restano, e il tocco cambia sempre fra 24 ore, 7 giorni e 30 giorni.
dove: la scheda «P2P», in cima al libro degli ordini (Compra BTC e Vendi BTC).
leva: nessuna
pubblico: sì

## 2026-11-14 · mappa-ritocchi
frase: Il tondo delle mappe, nel P2P e nel mercatino, ora ha l'icona colorata 🗺️. E quando tocchi una città sulla mappa, la pagina scende da sola alle sue offerte o ai suoi annunci, senza doverli cercare sotto la mappa.
dove: la scheda «P2P» (il tondo 🗺️ accanto alla campanella) e l'Esplora del mercatino (il tondo 🗺️ in fondo alla barra di ricerca); un tocco su un pallino della mappa.
leva: nessuna
pubblico: sì

## 2026-11-14 · mancia-senza-indirizzo
frase: Se il venditore non ha ancora un indirizzo Lightning, il riquadro della mancia ora c'è lo stesso e te lo dice, invece di sparire: «non ha ancora un indirizzo Lightning nel profilo: per ora la mancia non si può mandare». E chi vende, nello stesso ordine, vede l'invito ad aggiungerlo dal Profilo: così può ricevere le mance e incassare da solo.
dove: la scheda «Ordini», dentro un ordine già pagato, accanto al voto.
leva: MANCIA_ATTIVA (la stessa della mancia)
pubblico: sì

## 2026-11-15 · cassa-negozio
frase: Hai un negozio, un banco al mercato o un bar? Nel Profilo c'è la «🏪 Cassa in negozio»: scrivi l'importo (in euro o in sats) o tocca i tuoi articoli, e Barattolo mostra un QR Lightning o on-chain. Il cliente lo inquadra con qualsiasi wallet, senza account. I sats vanno dritti al tuo wallet, senza commissioni, e i pezzi venduti escono da soli dalla vetrina.
dove: il Profilo, nel gruppo «Negozio e spedizioni», la voce «🏪 Cassa in negozio».
leva: CASSA_ATTIVA (nuova, accesa)
pubblico: sì

## 2026-11-15 · cassa-negli-ordini
frase: Le vendite della «🏪 Cassa in negozio» ora stanno in «Ordini», insieme a tutto il resto, con il loro segno. Il filtro «🏪 Cassa» in cima mostra solo quelle, e un tocco riapre la ricevuta.
dove: la scheda «Ordini», il filtro «🏪 Cassa» accanto a «Vendite».
leva: CASSA_ATTIVA (la stessa della cassa)
pubblico: sì

## 2026-11-16 · p2p-monete
frase: Nel P2P arrivano tre valute nuove: ETH, Monero e USDe. Funzionano come l'euro e l'USDT: scegli la valuta in cima a «Pubblica», sotto trovi solo le sue reti, l'importo lo scrivi nella moneta e i sats restano nel deposito di garanzia come sempre. Chi paga vede indirizzo controllato, QR, cifra esatta e il link all'explorer. USDe su Ethereum, Arbitrum, Base, BNB Chain e Solana.
dove: la scheda «P2P»: la valuta in cima al foglio «Pubblica», il filtro di ogni moneta nel libro e la card col suo logo.
leva: P2P_COIN_ATTIVO (nuova, accesa)
pubblico: sì

## 2026-11-16 · bottone-tappo
frase: Nel bot di Barattolo c'è il bottone «💬 Chiedi a Tappo»: un tocco e sei nella chat di Tappo, che risponde alle domande su come funziona Barattolo. Il bot di Barattolo resta quello degli avvisi su ordini e pagamenti.
dove: il bot @ilbarattolobot, nel messaggio di benvenuto (/start) e nella risposta a chi gli scrive una frase.
leva: TAPPO_LINK (accesa di serie)
pubblico: sì

## 2026-11-16 · nav-nostr
frase: La scheda «Swap» in basso adesso la vede anche chi apre Barattolo dal sito e non è ancora entrato: al suo posto prima c'era «Aste», che sono spente. Toccandola si entra con Telegram o con Nostr, e subito dopo si arriva alla pagina «Swap». E le aste hanno una casa nuova: la tessera «Aste» fra le categorie e una card quadrata in «Da scoprire», che portano alla pagina dove chiedere «🔔 Avvisami».
dove: la barra in basso del sito, prima del login; il foglio «Ti aspettiamo su Telegram» (su Tor «Entra nel Barattolo»); la home del mercatino, «Esplora per categorie» e «Da scoprire».
leva: SWAP_ATTIVO (nessuna leva nuova)
pubblico: sì

## 2026-11-16 · supporto-profilo
frase: Nel Profilo c'è la sezione «Supporto», con le due strade per chi ha una domanda: «🤖 Chiedi a Tappo», che ti risponde subito su come funziona Barattolo, e «💬 Assistenza», la chat con lo staff, che prima stava in «Privacy».
dove: scheda Profilo, sezione «Supporto», voci «🤖 Chiedi a Tappo» e «💬 Assistenza».
leva: TAPPO_LINK accesa di serie
pubblico: sì

## 2026-11-16 · p2p-onchain-commissione
frase: Negli scambi P2P on-chain la commissione ora è la stessa degli scambi Lightning, metà a testa e con gli stessi sconti per pionieri e livello 5: chi vende la deposita insieme ai sats, chi compra la trova tolta dai sats che riceve. La vedi nella riga «Fee P2P» del conto, già prima di prendere. Gli acquisti del mercatino restano senza commissioni.
dove: la scheda «P2P», un ordine on-chain del libro: il foglio «Stai comprando sats» / «Stai vendendo sats» col conto, e la pagina dello scambio.
leva: P2P_ONCHAIN_ATTIVO spenta di serie (accesa per tutti in produzione dal 16 nov)
pubblico: sì

## 2026-11-16 · p2p-tasti-rete
frase: Quando tocchi un ordine P2P, sotto «Stai comprando sats» o «Stai vendendo sats» ci sono già i due tasti «⚡ Lightning» e «₿ On-chain», accesi sulla rete dell'ordine. Se scegli l'altra rete vedi subito quanto costa lo swap e quanto ti arriva, prima ancora di prendere l'ordine, e il costo dello swap è una riga del dettaglio.
dove: la scheda «P2P», il foglio che si apre toccando un ordine del libro, Lightning o on-chain.
leva: P2P_ALTRA_RETE_ATTIVO spenta di serie (accesa per tutti in produzione dal 16 nov)
pubblico: sì

## 2026-11-16 · p2p-tasti-lato
frase: In cima al libro P2P «Compra BTC» e «Vendi BTC» sono due pillole grandi: quella accesa, verde o corallo, dice da che parte del libro sei. Anche nel tema scuro.
dove: la scheda «P2P», in cima al libro.
leva: nessuna
pubblico: sì

## 2026-11-16 · ripubblica
frase: Quando pubblichi un ordine P2P c'è la sezione nuova «🔁 Ripubblica»: scrivi due prezzi di bitcoin, da X a Y. Se l'ordine scade senza che nessuno l'abbia preso e BTC è fra quei due prezzi, lo ripubblichiamo uguale, da solo, a ogni scadenza. Il bot ti dice ogni volta com'è andata. Lightning riparte appena apri Barattolo, on-chain subito. Vuoto = non succede niente.
dove: la scheda «P2P», il «+» per pubblicare: la sezione «🔁 Ripubblica» sotto il paracadute; la card del tuo ordine («🔁 Ripubblica da… a…») e la sua pagina, col tasto «Non ripubblicarlo più».
leva: P2P_RIPUBBLICA (nuova, accesa di serie)
pubblico: sì

## 2026-11-16 · app-negozio
frase: La cassa in negozio diventa «Barattolo Negozio»: una pagina tutta per chi sta al banco, con lo stesso account di Barattolo e senza la barra del mercatino. Dentro trovi la Cassa e le Vendite della cassa. Dal browser, per esempio sul tablet del negozio, ci entri dritto con barattolo.store/?app=negozio.
dove: Profilo → «Negozio e spedizioni» → «🏪 Cassa in negozio»; si torna a Barattolo con «↩ Barattolo» in alto a destra.
leva: CASSA_ATTIVA (accesa di serie)
pubblico: sì

## 2026-11-16 · cassa-carrello
frase: La cassa di Barattolo Negozio adesso è fatta come il carrello: le card dei tuoi annunci con le foto, «Aggiungi» e poi − e +, e in fondo la barra col totale. Cambia solo il bottone: «Incassa», e i sats vanno dritti al tuo wallet, senza deposito di garanzia.
dove: Profilo → «Negozio e spedizioni» → «🏪 Cassa in negozio», scheda «🧾 Cassa».
leva: CASSA_ATTIVA (accesa di serie)
pubblico: sì

## 2026-11-16 · p2p-onchain-valute
frase: Negli scambi P2P on-chain ora puoi farti pagare anche in franchi svizzeri, ETH, Monero o USDe: i bitcoin restano nel deposito a tre chiavi, e chi compra paga nella sua moneta. E gli ordini on-chain restano nel libro 7 giorni, come quelli Lightning.
dove: la scheda «P2P», il «+» con «On-chain»: la valuta in cima al foglio «Pubblica»; nel libro, il filtro della valuta vale anche per le card on-chain.
leva: P2P_ONCHAIN_ATTIVO spenta di serie (accesa per tutti in produzione dal 16 nov)
pubblico: sì

## 2026-11-16 · p2p-monete-mercato
frase: Gli ordini P2P in ETH, Monero e USDe ora funzionano come quelli in euro: a prezzo di mercato i sats si fanno quando qualcuno prende l'ordine, al cambio di quel momento, e anche questi ordini si possono ripubblicare da soli con «🔁 Ripubblica».
dove: la scheda «P2P», il «+» con valuta ETH, XMR o USDe, a prezzo di mercato; la sezione «🔁 Ripubblica» del foglio.
leva: P2P_COIN_ATTIVO accesa di serie
pubblico: sì

## 2026-11-16 · p2p-banner-tempo
frase: In cima al libro P2P ora ci sono tre rettangoli «Novità», ognuno col suo tutorial: On-Chain arancio, le stablecoin USDT e USDe in verde, ETH e Monero in blu. La card del prezzo di bitcoin è blu notte, e il tempo rimasto di un ordine è una riga con la barra, anche quando prendi un ordine on-chain.
dove: la scheda «P2P», in cima al libro; il foglio che si apre toccando un ordine, alla riga «Tempo rimasto».
leva: nessuna
pubblico: sì

## 2026-11-16 · payjoin
frase: Negli acquisti on-chain del mercatino arriva il PayJoin: se il tuo wallet lo sa fare (Sparrow, BlueWallet, Wasabi, Bull Bitcoin, Cake Wallet), mentre paghi Barattolo aggiunge una sua moneta alla transazione. Più privacy per te, stessa cifra, e il deposito di garanzia riceve gli stessi sats. Se il wallet non lo sa fare, si paga come sempre.
dove: Il pagamento on-chain di un ordine: il QR e «₿ Apri nel wallet»; la riga «🔀 PayJoin» nel foglio dice quando c'è.
leva: PAYJOIN_ATTIVO (accesa di serie)
pubblico: sì

## 2026-11-16 · notifica-apre-annuncio
frase: Toccando l'avviso di un annuncio, che arrivi dal bot, dal canale o come notifica sul telefono, adesso si apre la pagina di quell'annuncio, non più la home.
dove: gli avvisi «🔎 Un annuncio fa per te!», i post del canale, gli avvisi delle offerte e dei nuovi annunci, nel bot e nelle notifiche del telefono.
leva: nessuna
pubblico: sì

## 2026-11-16 · p2p-mappa-recenti
frase: Nella home gli scambi P2P mostrano anche gli ordini on-chain (USDe, ETH, Monero compresi), col fulmine ⚡ o la ₿ in fondo alla card per dire subito la rete. Nel libro la mappa 🗺️ c'è sempre, «Più recenti» mescola on-chain e Lightning, scorrendo i rettangoli «Novità» diventano uno solo, e «🔁 Ripubblica» c'è anche in «Compra BTC» con Barattozon.
dove: la home, fila «Scambi P2P»; la scheda «P2P», in alto accanto alla campanella; la pillola «Ordina» con «Più recenti».
leva: nessuna
pubblico: sì

## 2026-11-16 · esauriti-elimina-zona
frase: Un annuncio esaurito che non tornerà, come un oggetto usato venduto una volta, adesso si può eliminare: sparisce dal tuo negozio, mentre ordini e recensioni restano. E quando pubblichi un annuncio nuovo la «Zona» è già scritta con quella dell'ultimo, e la cambi quando vuoi.
dove: «I tuoi annunci» nel Profilo, il tasto «🗑 Elimina» accanto a «🔄 Rifornisci»; la pagina dell'annuncio esaurito, «🗑 Elimina l'annuncio»; il form «Vendi», campo «Zona».
leva: nessuna
pubblico: sì

## 2026-11-16 · codice-ritiro
frase: Spedizioni a un locker o a un punto di ritiro: quando il codice per ritirare il pacco è pronto, chi ha comprato lo trova in cima all'ordine, subito sotto il prezzo. E chi vende sa fin dalla spedizione se il codice arriverà a lui, da incollare nell'ordine, o direttamente a chi compra.
dove: l'ordine, riquadro «📦 Istruzioni per il ritiro»; per chi vende il riquadro «📦 Spedisci» e il messaggio del bot alla spedizione.
leva: nessuna
pubblico: sì

## 2026-11-16 · categoria-connettori
frase: Se colleghi un negozio Shopify o WooCommerce adesso puoi scegliere la categoria dei suoi prodotti: se vendi tutto dello stesso tipo la dichiari una volta e vale per tutti, anche per quelli già entrati. Se non la scegli, Barattolo usa la categoria del tuo negozio quando è una delle sue, invece di mettere tutto in «Altro».
dove: Profilo → «Il tuo catalogo» → «📥 Importa in blocco / catalogo esterno», ✏️ sul negozio collegato, casella «Categoria dei prodotti».
leva: nessuna
pubblico: sì

## 2026-11-16 · posta-senza-tracciamento
frase: Chi vende può spedire con la posta senza tracciamento senza fingere una consegna a mano: la sceglie fra i corrieri quando segna la spedizione, e chi compra legge che il pacco non si può seguire. Se hai segnato «Consegna a mano» su un ordine che invece hai spedito, o hai scritto un codice sbagliato, nell'ordine c'è il bottone per correggerlo, e chi compra viene avvisato.
dove: l'ordine del venditore: «📦 Segna come spedito», la voce «✉️ Posta senza tracciamento»; sotto, il bottone «✏️ Correggi il tracciamento» (o «🚚 Era una spedizione?»).
leva: nessuna
pubblico: sì

## 2026-11-16 · codici-uno-alla-volta
frase: Se compri più codici digitali nello stesso ordine (per esempio 10 buoni), adesso si aprono uno alla volta: provi il primo, tocchi «✅ Funziona» e vedi il successivo. Se un codice non funziona la disputa riguarda solo quello, e i codici mai aperti ti tornano: chi prova a imbrogliare rischia un codice, non tutto l'ordine. Chi vende scrive ogni codice nel suo riquadro.
dove: l'ordine di un codice online da 2 pezzi in su: per chi vende il form «Consegna i codici», per chi compra il pannello «🔓 Apri il codice 1».
leva: CODICI_UNO_ALLA_VOLTA (accesa di serie)
pubblico: sì

## 2026-11-16 · backup-obbligato
frase: Prima del tuo primo scambio P2P on-chain, se le tue 12 parole non hanno ancora una copia (nel cloud di Telegram o sui relay Nostr), Barattolo te le mostra e te ne fa riscrivere tre: così i sats nel deposito di garanzia non restano mai chiusi da una chiave persa. Chi entra da Telegram o con Nostr di solito non vede niente di nuovo.
dove: Il P2P, quando pubblichi o prendi un ordine on-chain; Profilo → «₿ On-chain» → «Le ho scritte su carta».
leva: nessuna
pubblico: sì

## 2026-11-17 · onchain-come-lightning
frase: Negli scambi P2P on-chain, quando i bitcoin sono nel deposito di garanzia, chi compra ha 24 ore per pagare in USDT, ETH, Monero o USDe e 72 ore in euro o franchi, col conto alla rovescia su card e pagina. A scambio concluso si lascia la recensione come negli scambi Lightning, il bot dice i sats netti, e lo scambio conta nei «✅ scambi P2P».
dove: «I miei scambi», la card on-chain e la pagina dello scambio (riga «Tempo per pagare», riquadro «⭐ Lascia una recensione»); il messaggio del bot «Scambio on-chain concluso!».
leva: nessuna
pubblico: sì

## 2026-11-17 · primo-wallet
frase: Chi non ha ancora un wallet trova una guida in tre passi: scarica Wallet of Satoshi, salva le parole di recupero, poi il passo che ti serve: come mettere i primi sats e inquadrare il QR se stai pagando, dove trovare il tuo indirizzo Lightning se stai incassando. I sats restano nel tuo wallet, non su Barattolo. Al primo indirizzo salvato arriva il distintivo «📥 Pronto a incassare».
dove: Profilo, la casella verde «👛 Il tuo primo wallet» sotto i giorni di fila (finché non hai un Lightning address); e il bottone «👛 Non hai un wallet? Ti spieghiamo come fare» sotto la fattura da pagare, nel riquadro «💰 Come ricevi i tuoi sats» di un ordine e nel Profilo accanto al Lightning address.
leva: nessuna
pubblico: sì

## 2026-11-17 · totali-acquisti
frase: Nel Profilo ora vedi anche quanto hai comprato: negli ultimi 30 giorni e da sempre, quanti acquisti e quanti sats hai pagato in tutto, spedizione compresa. Se non hai annunci il cassetto si chiama «I tuoi acquisti».
dove: Profilo → «Negozio e spedizioni» → «📊 Il tuo negozio» (o «📊 I tuoi acquisti»), sezione «🛍️ Acquisti conclusi».
leva: ACQUISTI_NEL_PROFILO spenta di serie (17 nov sera, privacy: Andrea «gli acquisti non li aggiungere»)
pubblico: no

## 2026-11-17 · etichetta-alimenti
frase: Chi vende alimenti e bevande può aggiungere all'annuncio l'etichetta: peso netto, ingredienti, allergeni e tabella dei valori nutrizionali, come sulla confezione. Chi compra la legge nella pagina dell'annuncio prima di comprare, uguale per tutti, con gli allergeni in grassetto. È facoltativa, ma la legge europea la chiede per gli alimenti venduti online.
dove: Vendi → categoria «Alimenti e bevande» → riquadro «🏷️ Etichetta dell'alimento» sotto la descrizione; nella pagina dell'annuncio, la sezione «Etichetta» sotto la descrizione.
leva: ETICHETTA_ALIMENTI (accesa di serie)
pubblico: sì

## 2026-11-17 · avvisi-barattolo
frase: Quando metti un articolo nel tuo barattolo 🫙 puoi scegliere cosa farti dire dal bot su quell'articolo: se il prezzo scende, se arriva uno sconto lampo, se ne resta solo uno, se torna disponibile. Al massimo un avviso al giorno per articolo, con il tasto che apre l'annuncio.
dove: il barattolino 🫙 sulla foto di un annuncio, poi il foglietto «🔔 Avvisami se…»; per cambiare idea, Profilo → «Nel tuo barattolo» → la 🔔 accanto all'articolo.
leva: AVVISI_BARATTOLO_ATTIVI (accesa di serie)
pubblico: sì

## 2026-11-17 · spedisci-entro
frase: Quando vendi un oggetto da spedire, il messaggio del bot ti dice entro che giorno spedirlo, col tasto per aprire l'ordine. Nell'ordine trovi la stessa data e «📖 Come si spedisce?», una guida in quattro passi dall'imballo al tracciamento. Chi compra vede entro quando parte il pacco, e nei passi dell'ordine compaiono l'ora del pagamento e quella della spedizione.
dove: il messaggio «Hai venduto!» del bot; l'ordine del venditore, riquadro «📦 Spedisci» (riga «⏳ Spedisci entro…» e link «📖 Come si spedisce?»); i passi dell'ordine, per chi vende e per chi compra.
leva: nessuna
pubblico: sì

## 2026-11-17 · link-packlink
frase: Quando devi spedire un ordine e non hai ancora l'etichetta, nel riquadro della spedizione trovi il link «Spedisci con Packlink»: compri l'etichetta là (Poste, BRT, InPost e altri, da 5,48 €, in euro) e incolli nell'ordine il codice del corriere.
dove: l'ordine venduto, riquadro «Spedisci e inserisci il tracciamento», sotto il campo del codice.
leva: nessuna
pubblico: sì

## 2026-11-17 · chiedi-locker
frase: Se un venditore non spedisce ai locker o ai punti di ritiro, alla cassa la riga del locker adesso resta visibile, spenta, con il tasto «Chiedi al venditore se spedisce con InPost o Poste»: lui riceve un avviso dal bot (senza sapere chi ha chiesto) che lo porta a spuntare i suoi corrieri, e quando lo fa chi aveva chiesto riceve l'avviso. Una richiesta per venditore ogni 7 giorni.
dove: la cassa di un annuncio a spedizione di un venditore senza InPost, Poste o SDA, sotto «Spedizione a un indirizzo»; il messaggio del bot «Qualcuno vorrebbe ricevere … in un locker» col bottone «📦 Come spedisci».
leva: RICHIESTA_PUNTI (accesa di serie)
pubblico: sì

## 2026-11-17 · onchain-controparte
frase: Negli scambi P2P on-chain ora vedi chi c'è dall'altra parte: appena l'ordine è preso, nella pagina dello scambio compare la sua scheda con faccia, nome e stelline, come negli scambi Lightning. Toccando la faccia si apre il suo negozio.
dove: P2P → «I miei scambi» → uno scambio on-chain preso, sotto la nota dello stato.
leva: nessuna
pubblico: sì

## 2026-11-17 · onchain-annulla
frase: Negli scambi P2P on-chain chi compra può annullare con «✕ Annulla» finché chi vende non ha ancora depositato i sats, come negli scambi Lightning: prima bisognava aspettare la fine del tempo del deposito.
dove: P2P → «I miei scambi» → uno scambio on-chain preso, in attesa del deposito.
leva: nessuna
pubblico: sì

## 2026-11-17 · barattozon-onchain
frase: Barattozon adesso c'è anche on-chain: in «Vendi BTC» col tabacchino puoi toccare «On-chain» in cima al foglio e pubblicare il tuo PayCode nel libro on-chain. Serve un PayCode che scade fra almeno 12 ore; chi prende l'ordine vede il codice solo quando i tuoi sats sono confermati nel deposito di garanzia, poi lo paga al tabacchino e tocca «Ho pagato al tabacchino».
dove: Il P2P, «Vendi BTC» → la capsula Barattozon (o il + col metodo «Contanti al tabacchino»), il tasto «On-chain» in cima al foglio; nello scambio il riquadro «🧾 Il PayCode da pagare al tabacchino».
leva: P2P_ONCHAIN_BARATTOZON (accesa di serie)
pubblico: sì

## 2026-11-17 · livelli-carosello
frase: I tuoi livelli adesso si sfogliano: nel Profilo, sotto «Livello e titolo», ogni livello è una tessera da scorrere col dito. Sulla tua c'è l'anello con i tuoi XP sulla soglia del prossimo, i livelli già passati hanno la spunta, quelli davanti il lucchetto, e sotto vedi i vantaggi del livello che stai guardando: ✅ quelli già tuoi, 🔒 quelli da sbloccare.
dove: Profilo → «🎖 Livello e titolo» → «I vantaggi di ogni livello».
leva: nessuna
pubblico: sì

## 2026-11-17 · stradina-obiettivi
frase: Nel Profilo c'è «🚀 Rotta per la Luna»: un tabellone lunghissimo dalla Terra alla Luna, su una mappa in otto zone raccontate da Tappo, fino all'halving del 2028. Ogni casella è una competenza (l'incasso automatico in Lightning, il wallet on-chain, la doppia configurazione Telegram + Nostr, il primo acquisto…): fatta, diventa una moneta d'oro e Tappo avanza. I tuoi amici sono pedine sul tabellone.
dove: Profilo → «Livello e recensioni» → «🚀 Rotta per la Luna».
leva: STRADINA_ATTIVA spenta di serie
pubblico: no

## 2026-11-17 · contante-per-posta
frase: Nel P2P c'è un metodo in più, «Contante per posta»: chi compra sats spedisce le banconote a chi le vende, in una busta sigillata nascosta in un pacco, con un servizio tracciato. Le regole sono scritte nello scambio: chi spedisce filma l'imballo col numero di tracciamento in vista, chi riceve filma l'apertura prima di liberare i sats, e chi prende l'ordine blocca una piccola cauzione.
dove: P2P → «Pubblica» → «Altri metodi ▾» → «Contante per posta»; la pagina dello scambio con le regole; «Info P2P», voce «Contante per posta».
leva: P2P_POSTA_ATTIVO (nuova, spenta di serie: in produzione resta spenta per scelta di Andrea, accesa solo sul collaudo)
pubblico: no

## 2026-11-17 · chat-onchain
frase: Anche negli scambi P2P on-chain adesso c'è la chat fra chi compra e chi vende, come nel Lightning: cifrata, con foto e PDF, da quando l'ordine è preso a quando i sats vengono liberati. Quando l'altra persona ti scrive, il bot te lo dice col tasto che apre dritto la chat; in una disputa il moderatore la può leggere, e a scambio finito si cancella.
dove: la pagina di uno scambio on-chain preso, riquadro «💬 Chat con …» in fondo (il richiamo «💬 Chat» in cima porta giù); il messaggio del bot «Hai un nuovo messaggio nello scambio on-chain» col bottone «🟠 Apri lo scambio».
leva: P2P_CHAT_SCAMBIO (la stessa della chat del Lightning, accesa di serie)
pubblico: sì

## 2026-11-17 · serie-giorni
frase: Nel tuo Profilo c'è una fiamma che conta quanti giorni di fila hai aperto Barattolo, col tuo record e gli ultimi sette giorni. Basta entrare una volta al giorno. Se salti un giorno riparte da 1 e il record resta. Non dà punti né premi e la vedi solo tu: è solo la soddisfazione di non fermarla.
dove: Profilo, nel riquadro col tuo nome (riga «5 giorni di fila · record 12») e la fila dei sette giorni subito sotto; al primo accesso del giorno il saluto che compare in basso per un paio di secondi.
leva: SERIE_GIORNI_ATTIVA (accesa di serie)
pubblico: sì

## 2026-11-17 · premi-fedelta
frase: I negozi possono premiare chi torna a comprare: nel Profilo, «🎀 Premi fedeltà», chi vende scrive fino a quattro soglie in euro col suo regalo («da 100 € la borsa, da 200 € la tazza»). Barattolo conta quanto ogni cliente ha speso lì e, passata la soglia, il premio compare sul suo ordine successivo: il venditore lo mette nel pacco. Sulla pagina del negozio vedi i premi e quanto hai già speso.
dove: Profilo → «🎀 Premi fedeltà»; la pagina di un negozio, riga «🎀 Premi fedeltà» sotto le promesse; il dettaglio dell'ordine, riga «🎀 Premio fedeltà»; il messaggio del bot «Premio fedeltà!».
leva: PREMI_FEDELTA_ATTIVI (accesa di serie)
pubblico: sì

## 2026-11-17 · nip05-utenti
frase: Dal livello «Bottega avviata» puoi avere gratis il tuo nome verificato su Nostr, tipo mario@barattolo.store. Lo scegli nel Profilo, lo incolli nel campo NIP-05 del tuo profilo Nostr e le app Nostr mostrano la spunta accanto al tuo nome. Serve una chiave Nostr collegata con una firma.
dove: Profilo → «Impostazioni» → «🆔 Nostr e identità» → riga «✔️ Nome verificato su Nostr» → «Prendi questo nome» e poi «📋 Copia»; nella scala dei livelli, tra i vantaggi di «Bottega avviata».
leva: NIP05_UTENTI_ATTIVO (accesa di serie)
pubblico: sì

## 2026-11-17 · caccia-a-tappo
frase: È arrivata la Caccia a Tappo, il gioco di Barattolo. Ogni giorno Tappo si nasconde in un annuncio vero, diverso per ognuno: leggi gli indizi, apri gli annunci e tocca «Tappo è qui?». Chi lo trova vince i bulloni 🔩, accende i barattoli della dispensa, sale di grado e completa le sfide. Coi bulloni prendi cappellini, attrezzi e 5 posti in più nei preferiti. Si gioca gratis: i bulloni non sono sats.
dove: Profilo → «Livello e recensioni» → «🔩 Caccia a Tappo», nella Mini App, nell'app e sul sito; il tasto «Tappo è qui?» nella scheda di ogni annuncio, quando la caccia del giorno è aperta.
leva: GIOCO_TAPPO_ATTIVO spenta di serie
pubblico: no

## 2026-11-17 · mondo-di-tappo
frase: Sul tabellone dei livelli arrivano le missioni di Tappo: otto scene brevi a carte sulla storia del denaro, il deposito di garanzia, le tue chiavi, Lightning, la privacy e Nostr, ognuna col bottone per farlo davvero. Danno bulloni 🔩 e montano il razzo con cui Tappo vuole arrivare sulla Luna. E nella Caccia a Tappo c'è il Mondo: la dispensa da girare, coi barattoli da aprire.
dove: Profilo → «Livello e recensioni» → «🚀 Rotta per la Luna»: la missione sta subito prima della casella che insegna; tutte anche nella «🔩 Caccia a Tappo», lì accanto, schede «Sfide» e «Mondo».
leva: GIOCO_TAPPO_ATTIVO spenta di serie
pubblico: no

## 2026-11-17 · profilo-semplice
frase: Il Profilo è più semplice da leggere: ogni casella dice cosa c'è dentro. Ci sono «Annunci», «Il tuo negozio», «Spedizioni e sconti», «Quando compri», «Wallet e incassi», «Livello e recensioni», «Impostazioni» e «Aiuto».
dove: scheda Profilo, le caselle sotto il riquadro col tuo nome.
leva: nessuna
pubblico: sì

## 2026-11-17 · raccolta
frase: Su Barattolo si può aprire una raccolta fondi in sats: un obiettivo, una scadenza fino a 60 giorni e una barra che si riempie. Chi vuole sostenerla manda uno zap, che va dritto al wallet di chi raccoglie, senza commissioni. Per aprirne una servono tre vendite concluse e un indirizzo Lightning; ogni raccolta la guardano i moderatori prima della vetrina.
dove: Profilo → «Il tuo negozio» → «🎯 Raccolte fondi» (lì il bottone «🎯 Apri una raccolta»); in vetrina la tessera «Raccolte» accanto ad Aste, quando c'è almeno una raccolta; nella scheda di una raccolta il bottone «⚡ Sostieni con uno zap».
leva: RACCOLTE_ATTIVE spenta di serie (e i depositi di garanzia, RACCOLTA_GARANTITA_ATTIVA, spenti di serie)
pubblico: no

## 2026-11-17 · inglese-tappa-1
frase: Barattolo si legge anche in inglese: se il tuo Telegram o il tuo browser non sono in italiano, la vetrina, gli annunci e l'acquisto compaiono in inglese da soli, coi prezzi all'inglese (1,234.50 €). Ordini, P2P, Profilo e bot arrivano nelle prossime tappe. Per provarlo da un telefono italiano apri barattolo.store/?lingua=en (?lingua=it per tornare).
dove: tutta la Mini App e il sito per chi ha Telegram o il browser in una lingua diversa dall'italiano; la pagina «Il pagamento protetto» (barattolo.store/sicurezza) anche lei.
leva: LINGUA_INGLESE (spenta di serie dal 17 nov sera, scelta di Andrea: in produzione arriva spenta e si accende dal config; accesa sul collaudo)
pubblico: sì

## 2026-11-17 · assistenza-screenshot
frase: Nella chat con l'assistenza di Barattolo ora puoi allegare anche degli screenshot, fino a tre per messaggio: lo staff vede subito cosa vedi tu, e può risponderti anche lui con uno screenshot. Li vedete solo tu e lo staff.
dove: Profilo → «Aiuto» → «💬 Assistenza», il bottone «📎 Allega screenshot» sotto la casella.
leva: ASSISTENZA_ATTIVA (quella dell'assistenza, già accesa)
pubblico: sì

## 2026-11-17 · chiavi-dalle-parole
frase: Le chiavi degli scambi P2P adesso nascono dalle 12 parole del tuo wallet on-chain, le stesse che hanno già la loro copia nel cloud di Telegram o sui relay Nostr. Così, ovunque apri Barattolo con quelle parole, i tuoi scambi nuovi li governi da lì: telefono, Telegram Desktop o browser. Gli scambi già aperti continuano come prima, dal dispositivo dove li hai presi.
dove: lo scambio P2P (pubblicare o prendere un ordine); il foglio «Il tuo profilo di scambio» lo dice; se su un dispositivo le parole non ci sono, il primo gesto chiede di incollarle da Profilo → «Wallet e incassi».
leva: nessuna
pubblico: sì

## 2026-11-17 · onchain-rimborso-liscio
frase: Rinunciare a uno scambio P2P on-chain è più semplice. Chi vende bitcoin scrive dove riavere i sats nel foglio stesso, prima di bloccarli. Se quell'indirizzo manca, il «Rinuncio» di chi compra non dà più errore: viene registrato e il bot avvisa chi vende col tasto che apre lo scambio. E se firmi da un dispositivo senza la chiave del wallet, Barattolo la cerca da solo o ti chiede lì le 12 parole.
dove: P2P on-chain: il foglio «🔒 Blocca i sats» col riquadro «Dove tornano i sats?»; la pagina dello scambio, tasto «↩️ Rinuncio: rimborsa chi vende»; il foglio «🔑 Serve la chiave del tuo wallet»; i messaggi del bot «Chi compra vuole rinunciare» e «Ora puoi rinunciare».
leva: nessuna
pubblico: no

## 2026-11-17 · onchain-tempo-bonifico
frase: Negli scambi P2P on-chain in euro e franchi il tempo per pagare scende da 72 a 24 ore, come per USDT e monete. In cambio, da «Ho inviato» chi vende ha 48 ore per veder arrivare il bonifico e liberare i sats: se passano senza rilascio, il bot avvisa tutti e due e indica la disputa. Niente si annulla da solo: i bitcoin restano nel deposito di garanzia.
dove: P2P on-chain: la card in «I miei scambi» e la riga «Tempo per pagare» nella pagina dello scambio; nello stato «Euro inviati» la frase con le 48 ore; i messaggi del bot «Il tempo per pagare è finito» e «Sono passate 48 ore da «Ho inviato gli euro»».
leva: nessuna
pubblico: sì

## 2026-11-17 · annullo-registrato
frase: Se prendi un ordine P2P, tocchi «Annulla» e l'annullo non arriva al coordinatore, alla scadenza del tempo non ti viene più contato uno scambio non completato: il bot te lo scrive nel messaggio.
dove: P2P Lightning: la pagina dello scambio appena preso, «✕ Annulla» e «Sì, annulla»; il messaggio del bot «Non hai proseguito in tempo» con la riga «Avevi chiesto di annullare».
leva: nessuna
pubblico: no

## 2026-11-17 · onchain-ritiro
frase: Negli scambi P2P on-chain, chi si ritira dopo che l'altro ha già bloccato i sats si vede contare uno «scambio non completato», come negli scambi Lightning, e chi aveva bloccato i sats può lasciargli una recensione. Nessuna cauzione e nessuna penale in denaro. Il foglio di «Rinuncio» lo dice prima della firma. Non conta se chi vende non aveva ancora scritto dove pagare.
dove: P2P on-chain: il foglio «↩️ Rinunci allo scambio?»; la pagina dello scambio rimborsato, con la frase «scambio non completato» e il riquadro «⭐ Lascia una recensione» per chi aveva depositato; il messaggio del bot «Scambio on-chain annullato».
leva: nessuna
pubblico: sì

## 2026-11-17 · quanto-vuoto
frase: Quando prendi un ordine P2P con un intervallo (per esempio da 50 a 276 €), il campo dell'importo ora è vuoto: scrivi subito la cifra che vuoi, senza cancellare il minimo che prima c'era già scritto. Sotto ci sono i tasti «Minimo» e «Massimo» per metterla con un tocco.
dove: P2P: tocca un ordine con un intervallo, poi «Scegli»; foglio «Quanto vuoi scambiare?».
leva: nessuna
pubblico: no

## 2026-11-17 · onchain-contanti-luogo
frase: Gli ordini P2P on-chain in contanti ora hanno il luogo dello scambio, come quelli Lightning: chi pubblica scrive la zona, e la card la mostra con «📍». Vale anche lo stesso tetto in euro del contanti.
dove: P2P: «+», rete on-chain, metodo «Contanti», campo «Zona di scambio»; la card on-chain nel libro; il foglio che si apre toccandola.
leva: nessuna
pubblico: no

## 2026-11-17 · onchain-contanti-scambio
frase: Lo scambio P2P on-chain in contanti ora va come quello Lightning: chi vende scrive dove e quando vedervi, chi compra apre il navigatore, ognuno può segnare «📍 Sono qui» quando arriva, e il bottone è «Ho consegnato i contanti».
dove: P2P on-chain con metodo «Contanti»: la pagina dello scambio, riquadro «📍 Dove vedervi» e, a sats bloccati, il riquadro con «📍 Sono qui»; il bottone «💵 Ho consegnato i contanti».
leva: nessuna
pubblico: no

## 2026-11-17 · onchain-contanti-metodo
frase: Negli ordini P2P on-chain con «Contanti» insieme ad altri metodi ora scegli come pagare prima di prendere: con «Contanti» lo scambio va di persona, con appuntamento e «📍 Sono qui».
dove: P2P on-chain, tocca un ordine con più metodi fra cui «Contanti»: sotto il riassunto ci sono le pillole dei metodi.
leva: nessuna
pubblico: no

## 2026-11-17 · paracadute-su-giu
frase: Il paracadute degli ordini P2P adesso ha due scelte: una se BTC sale e una se BTC scende, ognuna 5%, 10%, 20% o nessuna. Così puoi tenere l'ordine se BTC sale e toglierlo se scende, o il contrario. Gli ordini già pubblicati restano come sono.
dove: P2P, foglio «Pubblica» → «🪂 Paracadute», le righe «📈 Se BTC sale» e «📉 Se BTC scende»; sulla card del tuo ordine «🪂 Paracadute ↑10% ↓5%».
leva: P2P_PARACADUTE (quella del paracadute, già accesa)
pubblico: sì

## 2026-11-17 · onchain-importi-grossi
frase: Per gli acquisti sopra 500 € la cassa ti propone da sola l'on-chain: nel «Come vuoi pagare?» On-chain porta «✅ Consigliato per questa cifra», perché con cifre così il Lightning spesso non passa. Il Lightning resta, con un avviso.
dove: Mercatino: un oggetto sopra 500 €, «Acquista», foglio «Come vuoi pagare?»; nel foglio della fattura Lightning la riga «⚠️ Sopra 500 € il Lightning spesso non passa».
leva: ONCHAIN_CONSIGLIATO_SOPRA_EURO accesa di serie (500)
pubblico: sì

## 2026-11-17 · inglese-tappa-2
frase: Barattolo è tutto in inglese: ordini, scambio P2P, Vendi, Profilo, aste, raccolte, avvisi e assistenza compaiono in inglese da soli se il tuo Telegram o il tuo browser non sono in italiano, coi prezzi all'inglese (1,234.50 €). Mancano solo i messaggi del bot e l'interruttore della lingua nel Profilo, in arrivo. Da un telefono italiano apri barattolo.store/?lingua=en (?lingua=it per tornare).
dove: tutta la Mini App e il sito, per chi ha Telegram o il browser in una lingua diversa dall'italiano: Ordini, P2P, Vendi, Profilo, aste, raccolte, cassa in negozio, swap, on-chain, avvisi, assistenza, privacy.
leva: LINGUA_INGLESE (spenta di serie dal 17 nov sera, scelta di Andrea: in produzione arriva spenta e si accende dal config; accesa sul collaudo)
pubblico: no

## 2026-11-17 · serie-classifica
frase: I giorni di fila adesso hanno una classifica: chi apre Barattolo da più giorni senza saltarne uno. Ci entri dal secondo giorno di fila, e a pari giorni si è a pari merito. La vede solo chi è entrato in Barattolo; se non vuoi comparire accendi «Non mostrarmi in classifica». Non dà punti né premi.
dove: Profilo, sotto la fila dei sette giorni, il bottone «Classifica Streak», con la fiamma. Per non comparire: Profilo, cassetto «Livello e recensioni», «🏆 Non mostrarmi in classifica».
leva: SERIE_GIORNI_ATTIVA (quella della serie, già accesa)
pubblico: sì

## 2026-11-17 · onchain-grossi-uscita
frase: Negli acquisti on-chain sopra 500 € chi vende riceve on-chain anche se aveva scelto Lightning, perché con cifre così il Lightning spesso non passa. L'ordine glielo dice con «Cifra grossa: ricevi on-chain».
dove: Ordini → una vendita pagata on-chain sopra 500 €, riquadro «Pagato on-chain»; il messaggio del bot quando chi compra conferma.
leva: ONCHAIN_CONSIGLIATO_SOPRA_EURO accesa di serie (500)
pubblico: sì

## 2026-11-17 · avviso-indirizzo
frase: Negli scambi on-chain chi vende sa quando chi compra ha scelto dove ricevere i sats: arriva un messaggio dal bot. E se tocca «Ricevuti» prima, Barattolo glielo dice e c'è «🔔 Ricordaglielo», che manda un promemoria a chi compra.
dove: P2P → «I miei scambi» → uno scambio on-chain con i sats nel deposito: la riga «⏳ Chi compra non ha ancora scelto il wallet» col bottone «🔔 Ricordaglielo», e il foglio di «Ricevuti: libera i sats»; il messaggio del bot «📍 Chi compra ha scelto dove ricevere».
leva: P2P_ONCHAIN_AVVISO_INCASSO accesa di serie
pubblico: sì

## 2026-11-17 · barattozon-oc-compra
frase: Barattozon on-chain adesso c'è anche in «Compra BTC»: scegli il tabacchino, tocca «On-chain» e scrivi da quanto a quanto. Chi prende l'ordine scrive il suo PayCode; tu lo vedi quando i suoi sats sono nel deposito di garanzia e lo paghi al tabacchino.
dove: Il P2P, «Compra BTC» → metodo «Contanti al tabacchino», il tasto «On-chain» in cima al foglio; chi prende tocca «🧾 Il tuo PayCode» e scrive importo, PayCode e scadenza.
leva: P2P_ONCHAIN_BARATTOZON (accesa di serie)
pubblico: sì

## 2026-11-18 · fiamma-giorno
frase: La prima volta al giorno che apri il Profilo, la tua serie te lo dice: il cerchio di oggi si accende piano come una brace e il numero dei giorni di fila sale da ieri a oggi. Una volta al giorno, e basta.
dove: Profilo, la riga «🔥 N giorni di fila» sotto il nome e la fila dei sette giorni, il cerchio «oggi».
leva: SERIE_GIORNI_ATTIVA (quella della serie, già accesa)
pubblico: sì

## 2026-11-18 · reso-spese-venditore
frase: Se in disputa l'oggetto va restituito perché era rotto, bloccato o diverso dall'annuncio, il moderatore può decidere che la spedizione di ritorno la paghi il venditore: ti manda l'etichetta prepagata nella chat dell'ordine entro 3 giorni e tu non paghi niente. Se non arriva, con un tocco avvisi i moderatori, che possono rimborsarti subito.
dove: Ordini → un ordine in reso deciso così: il riquadro «↩️ Rispedisci l'oggetto per il rimborso» con «🏷️ Il reso lo paga il venditore», e dopo 3 giorni il bottone «⏰ Il venditore non ha mandato l'etichetta». Chi vende vede «🏷️ Il reso è a tue spese» con «💬 Manda l'etichetta in chat». Il moderatore ha il bottone «📦 Reso a spese del venditore» fra le decisioni della disputa.
leva: nessuna
pubblico: sì

## 2026-11-18 · etichetta-obbligatoria
frase: Chi vende alimenti o bevande ora compila la tabella nutrizionale, come chiede la legge europea per la vendita online. Se per il suo prodotto non serve (frutta fresca, spezie, alcolici, artigianale in piccole quantità…) tocca «Non dovuta per legge» e sceglie il motivo, che chi compra legge nell'annuncio. Si possono aggiungere anche origine, conservazione, lotto e scadenza.
dove: Vendi → categoria «Alimenti e bevande» → riquadro «🏷️ Etichetta dell'alimento» (tabella, «Non dovuta per legge», Origine, Conservazione, Lotto, Scadenza); nella pagina dell'annuncio, la sezione «Etichetta» sotto la descrizione.
leva: ETICHETTA_OBBLIGATORIA (accesa di serie)
pubblico: sì

## 2026-11-18 · bitcoin-only
frase: Nel filtro del P2P ci sono due pillole nuove: «No altcoin» toglie ETH e XMR, «No stablecoin» toglie USDT e USDe; accese tutte e due restano solo euro e franchi. Il telefono si ricorda la scelta. E ricorda: quelle monete servono solo a pagare, da noi si compra e si vende sempre bitcoin.
dove: P2P → «Filtro» → «Valute», le ultime due pillole «No altcoin» e «No stablecoin», poi «Applica». Spente di serie.
leva: P2P_BITCOIN_ONLY_ATTIVO (accesa di serie)
pubblico: sì

## 2026-11-18 · ammanco-p2p-onchain
frase: Negli scambi on-chain un deposito con pochi sats in meno (succede con gli swap) non blocca più lo scambio: li copre il margine per la rete e si va avanti. Se ne mancano di più, chi ha depositato può toccare «↩️ Annulla e riprendi i sats» e riaverli sul suo wallet.
dove: P2P → «I miei scambi» → uno scambio on-chain preso: la riga «👀 Visti in rete … ne mancano N» e il bottone «↩️ Annulla e riprendi i sats» di chi ha depositato; il messaggio del bot «Sono arrivati N sats in meno».
leva: nessuna
pubblico: sì

## 2026-11-18 · sottocategorie
frase: In Esplora le categorie hanno le sottocategorie: tocchi una categoria e si apre una tendina, con il numero di annunci accanto a ogni voce. Per esempio Informatica → Computer e portatili, oppure Tablet ed e-reader. E quando pubblichi Barattolo propone la sottocategoria leggendo il titolo; puoi cambiarla tu.
dove: Esplora → «Esplora per categorie», tocca una categoria: la tendina sotto la card («Tutta la categoria» e le sottocategorie con annunci); la card accesa scrive la scelta sotto il nome. Vendi → il campo «Sottocategoria (facoltativa)» sotto la categoria.
leva: SOTTOCATEGORIE_VETRINA (accesa di serie)
pubblico: sì

## 2026-11-18 · premi-fedelta-2
frase: Premi fedeltà dei negozi: le soglie ora si scrivono in euro o in sats, e il regalo si sceglie fra gli articoli del proprio negozio. Chi ha un premio da riscuotere lo sa subito: glielo dicono il bot, la pagina del negozio e la scheda degli articoli. E ogni negozio vede la classifica dei suoi clienti per totale speso, in sats o in euro.
dove: Profilo → «🎀 Premi fedeltà»: l'interruttore «€ euro / ₿ sats», la tendina del regalo («✏️ Lo scrivo io» o un articolo 🎁), e sotto «🏆 I tuoi clienti» → «Guarda chi ha speso di più da te»; la pagina di un negozio, riga «🎁 Hai un premio da riscuotere»; la scheda di un articolo di quel negozio; i messaggi del bot «Premio fedeltà!», «Ordine pagato» e «Hai venduto».
leva: PREMI_FEDELTA_ATTIVI e CLASSIFICA_CLIENTI_ATTIVA (accese di serie)
pubblico: sì

## 2026-11-18 · apri-esplora-annuncio
frase: Negli avvisi dei nuovi annunci ogni titolo adesso è un link: toccandolo si apre la pagina di quel prodotto. Se l'annuncio nuovo è uno solo, il bottone in fondo diventa «🫙 Apri l'annuncio»; «🫙 Apri Esplora» resta per sfogliare tutti i nuovi coi tuoi filtri.
dove: il bot, l'avviso «🆕 N nuovi annunci nel mercatino» e quello «🔔 … ha pubblicato» di un venditore che segui.
leva: nessuna
pubblico: sì

## 2026-11-18 · vetrina-pulita
frase: I canali di Barattolo si puliscono da soli: quando un ordine P2P viene preso, annullato o scade, il suo post sparisce, così lì trovi solo ordini che puoi ancora prendere (l'annuncio venduto del mercatino resta, con «✅ Venduto»). E gli avvisi dei nuovi ordini P2P adesso dicono ordine per ordine se per te è un «🟢 Compra BTC» o un «🔴 Vendi BTC», e puoi sceglierli anche per metodo di pagamento.
dove: i canali Telegram di Barattolo; nel P2P la campanella 🔔 in alto (o Profilo → «🔔 Avvisi») → «Avvisami dei nuovi ordini P2P»: le chip «Compra BTC» e «Vendi BTC» e la sezione nuova «Metodo di pagamento»; il messaggio del bot «🔔 N nuovi ordini nel libro P2P».
leva: VETRINA_SI_PULISCE (accesa di serie)
pubblico: sì

## 2026-11-18 · chiedi-annullo
frase: Negli scambi on-chain chi ha messo i sats nel deposito può chiedere a chi compra di annullare: il bot glielo scrive, e se è d'accordo tocca «Rinuncio» e i sats tornano indietro. Si chiede prima che chi compra dica di aver pagato.
dove: P2P → «I miei scambi» → uno scambio on-chain col deposito fatto: il bottone «🙏 Chiedi a chi compra di annullare».
leva: nessuna
pubblico: sì

## 2026-11-19 · negozi-firma-ripiego
frase: Chi ha un negozio collegato e una chiave Nostr sua ha 3 giorni per firmare i suoi prodotti e pubblicarli a nome suo; se non lo fa, li pubblica Barattolo, così compaiono comunque su Nostr. Se firma dopo, tornano a nome suo da soli.
dove: nessun bottone nuovo: il titolare firma come sempre con «✍️ Firma i tuoi N annunci per Nostr» nel Profilo; passati 3 giorni succede da solo al giro del negozio.
leva: NEGOZI_FIRMA_RIPIEGO_GIORNI (3 di serie)
pubblico: sì

## 2026-11-18 · negozi-su-nostr
frase: I prodotti dei negozi collegati (Shopify e WooCommerce) adesso escono anche su Nostr, come tutti gli altri annunci di Barattolo: un annuncio per prodotto, con le varianti (taglie, colori) raccolte in uno solo col prezzo «da». Si aggiornano da soli quando cambiano prezzo o disponibilità, e un prodotto tolto dal negozio sparisce anche da lì.
dove: nessun bottone: succede da solo a ogni giro del negozio (una volta all'ora); i prodotti si vedono in qualunque app Nostr che mostra gli annunci (NIP-99).
leva: NEGOZI_SU_NOSTR (accesa di serie)
pubblico: sì

## 2026-11-18 · amber-da-solo
frase: Dal telefono entrare con Nostr è più comodo: tocchi «Entra con nostrconnect» e il tuo firmatario si apre da solo per chiederti l'ok, Amber su Android e Clave su iPhone. Approvi, torni su Barattolo e sei dentro, senza copiare e incollare nessuna stringa.
dove: dal sito nel browser, «…o entra con Nostr» → «📱 Entra con nostrconnect»; se l'app non si apre da sola, il bottone «📲 Apri Amber e approva» (su iPhone «Apri Clave e approva»). Dal computer resta il codice QR da inquadrare.
leva: NOSTRCONNECT_APRI_APP (accesa di serie)
pubblico: sì

## 2026-11-18 · tempo-pagamento
frase: Nel P2P chi vende sceglie con un orologio quanto tempo ha chi compra per pagare, da 15 minuti a 24 ore (sotto le 24 solo coi metodi veloci, come SEPA Instant, Revolut o USDT). Chi prende lo vede già nel libro («⏱ 30 min»), e allo scadere senza «Ho inviato» lo scambio Lightning si annulla da solo e i sats tornano a chi vende; sull'on-chain si apre la disputa.
dove: P2P → «Pubblica» → «Vendi BTC», la sezione «Tempo per pagare» (il cursore con l'anello) sotto «Chi può prendere l'ordine»; sulla card del libro il bollino «⏱ …» per i tempi sotto le 24 ore; nel dettaglio dell'ordine la riga «Se lo prendi hai…»; nella pagina dello scambio il riquadro con l'anello.
leva: P2P_TEMPO_PER_PAGARE (accesa di serie); sull'on-chain compare con la promozione, sul Lightning solo dopo la -bar10 sul nodo (patch 0013): «pubblico» diventa sì quel giorno
pubblico: no

## 2026-11-18 · cauzione-a-scelta
frase: Negli scambi P2P on-chain chi vende può chiedere una cauzione a chi prende il suo ordine, con qualunque metodo: una piccola cauzione in Lightning col QR (il 3%, almeno 1000 sats) che torna a fine scambio. Chi prende la perde se rinuncia dopo il deposito o se lascia scadere il tempo per pagare senza «Ho inviato», e metà va a chi vende.
dove: P2P → «Pubblica» → «Vendi BTC» a rete on-chain, la sezione «Cauzione di chi prende» («No» / «🔐 Chiedila») dopo «Tempo per pagare»; sulla card del libro il bollino «🔐 Cauzione»; nel foglio di chi prende la riga «Chi vende chiede una cauzione» e il foglio «🔐 Blocca la cauzione»; il foglio di «↩️ Rinuncio» lo ricorda.
leva: P2P_ONCHAIN_CAUZIONE_A_SCELTA (accesa di serie), ma vive sopra P2P_ONCHAIN_CAUZIONE e il suo macaroon (DA-FARE-ANDREA voce 20) e, a porticina chiusa, solo per i moderatori: «pubblico» diventa sì quando la cauzione on-chain si apre a tutti
pubblico: no

## 2026-11-18 · annullo-chiesto
frase: Negli scambi on-chain, se chi vende chiede di annullare e chi compra accetta toccando «Rinuncio», a chi compra non si conta più nessuno «scambio non completato»: sta facendo un favore.
dove: P2P → uno scambio on-chain dopo «🙏 Chiedi a chi compra di annullare»: il foglio di «↩️ Rinuncio» non avvisa più del «non completato».
leva: nessuna
pubblico: sì

## 2026-11-18 · connettori-ripartono
frase: Chi ha collegato un negozio Shopify o WooCommerce non deve più riaccenderlo a mano se il sito è rimasto giù per qualche ora: Barattolo riprova da solo una volta al giorno e, appena il negozio risponde, il collegamento riparte e il bot te lo dice.
dove: Profilo → «📥 Carica tanti annunci insieme» → «Catalogo esterno»: la riga del negozio fermo dice «⚠️ non risponde · riprovo da solo ogni giorno»; i messaggi del bot «Il collegamento col tuo negozio non risponde» e «Il tuo negozio risponde di nuovo».
leva: nessuna
pubblico: no

## 2026-11-18 · apri-ordine-notifica
frase: Negli avvisi dei nuovi ordini P2P ogni riga adesso apre il suo ordine: tocca «🟢 Compra BTC» o «🔴 Vendi BTC» e si apre proprio quella card, anche se è on-chain. Se l'ordine nuovo è uno solo, il tasto in fondo diventa «🫙 Apri l'ordine»; con più ordini resta «🫙 Apri il libro ordini».
dove: il bot, l'avviso «🔔 N nuovi ordini nel libro P2P»; lo stesso tocco sulla notifica del telefono apre il primo ordine.
leva: nessuna
pubblico: sì

## 2026-11-18 · sottocategorie-riga
frase: Le sottocategorie ora sono card disegnate come le categorie: tocchi Bitcoin e vedi subito tutti i suoi annunci, e sotto spunta una seconda riga con Hardware wallet, Cappellini, Spille e adesivi, Cover per telefono… ognuna col numero di annunci. Un tocco e filtri.
dove: Esplora → «Esplora per categorie», tocca una categoria: la seconda riga di card sotto la fila (solo le sottocategorie con annunci, che salgono a molla, ognuna con la sua icona disegnata), le altre categorie in grigio e la ✕ sulla categoria accesa. Ritoccando una sottocategoria torni a tutta la categoria; ritoccando la categoria, a Tutto.
leva: SOTTOCATEGORIE_VETRINA (accesa di serie)
pubblico: sì

## 2026-11-18 · chiavi-ovunque
frase: Uno scambio P2P preso dalla web app ora si porta avanti anche dalla Mini App in Telegram o dal browser del computer, e viceversa: appena apri il P2P, ogni dispositivo usa le chiavi delle tue 12 parole. E il tasto «Apri lo scambio» del bot, su un ordine ripreso, apre lo scambio di adesso e non quello annullato prima.
dove: P2P → «I miei scambi» e il tasto «⚡ Apri lo scambio» degli avvisi del bot.
leva: nessuna
pubblico: sì

## 2026-11-19 · scelte-negozio
frase: I prodotti dei negozi WooCommerce con una scelta che non cambia il prezzo (il gusto, il colore del nastro…) ora entrano come un annuncio solo, col titolo giusto e le sue tendine: chi compra sceglie prima di pagare, e la scelta arriva al venditore con l'ordine.
dove: la scheda di un prodotto importato da WooCommerce con tendine «Qualsiasi» (per esempio la Box Natale di Uhmami): le tendine sotto il prezzo, e di nuovo alla cassa in «🎁 Le tue scelte» (anche nel carrello). Il venditore la legge nella nota dell'ordine.
leva: nessuna
pubblico: sì

## 2026-11-19 · filtri-p2p-ricordati
frase: Il Filtro del P2P ora si ricorda: valute, metodi, premio, reputazione e Lightning/on-chain restano come li hai lasciati anche quando esci e rientri.
dove: P2P → la pillola «Filtro» sopra il libro: scegli, tocca «Applica», esci e rientra. «Azzera» lo toglie. Vale su quel telefono o browser.
leva: nessuna
pubblico: sì

## 2026-11-19 · fattura-rifatta-conto
frase: Se la fattura Lightning ti scade e la rigeneri dall'ordine, ora il foglio del pagamento ti rimostra il conto intero (articolo, spedizione, protezione e totale in sats) e, se il negozio regala la spedizione sopra una soglia, quanto ti manca per arrivarci.
dove: Ordini → un ordine «Da pagare» con la fattura scaduta → «⚡ Genera una nuova fattura»: le righe sotto il titolo del foglio, e la riga «🚚 Ti mancano … per la spedizione gratis».
leva: nessuna
pubblico: sì

## 2026-11-19 · ritorno-nel-libro
frase: Nel P2P, se chi prende il tuo ordine non paga in tempo, l'ordine non sparisce più: torna nel libro uguale, e la garanzia torna a te. E il tempo per pagare parte solo quando dici dove vuoi gli euro, non prima. Sull'on-chain l'ordine rinasce nel libro anche quando chi l'ha preso annulla, non deposita o si ritira.
dove: P2P, uno scambio col tempo per pagare: alla presa il riquadro «⏱ Hai … per pagare» coi tre passi; nella pagina dello scambio l'anello che parte da «Indica dove ricevere gli euro» e la riga rossa negli ultimi dieci minuti; il bot avvisa dieci minuti prima della fine. Sull'on-chain l'avviso «🔁 Il tuo ordine è tornato nel libro» con «🚫 Non ripubblicarlo». Sul Lightning il ritorno nel libro arriva con l'aggiornamento del nodo.
leva: nessuna
pubblico: sì

## 2026-11-19 · chiavi-dal-conto
frase: Uno scambio P2P preso dal sito si porta avanti anche dalla Mini App, e viceversa, senza fare niente: le chiavi degli scambi tornano dal tuo account, come prima del 17 novembre.
dove: P2P → «I miei scambi»: prendi un ordine dal sito, poi tocca «⚡ Apri lo scambio» nel bot. Nella Mini App i bottoni del passo ci sono, senza «Le chiavi di questo scambio non sono in questo browser».
leva: nessuna
pubblico: sì

## 2026-11-19 · chiave-moderatore-dal-conto
frase: Per i moderatori: la chiave di moderatore ora segue l'account. Il dispositivo che ce l'ha ne lascia una copia chiusa col conto, e sul PC, sul sito o su un altro telefono arriva da sola alla prima apertura delle dispute.
dove: Pannello 👑 → «⚖️ Moderazione P2P»: aprila una volta dal dispositivo che ha la chiave, poi dall'altro; compare «🔑 La tua chiave di moderatore è arrivata anche qui» e i bottoni per prendere e decidere ci sono.
leva: nessuna
pubblico: no

## 2026-11-19 · parole-casa
frase: Quando Barattolo ti chiede le 12 parole del wallet on-chain, ti dice da dove riprenderle: cloud di Telegram, browser del sito o relay Nostr.
dove: Profilo → «₿ On-chain»; nel foglio «🔑 Serve la chiave del tuo wallet» e nel riquadro «Il tuo wallet è su un altro dispositivo» la frase dice dove stanno le parole (cloud di Telegram, browser del sito, relay Nostr).
leva: nessuna
pubblico: sì

## 2026-11-19 · cassetta-telegram
frase: Il wallet on-chain nasce sia dal sito sia dalla Mini App, ed è sempre uno solo. Le 12 parole raggiungono da sole il cloud di Telegram e, se hai Nostr collegato, i relay: Barattolo le porta chiuse e non le può leggere.
dove: Nato sul sito: apri Barattolo dentro Telegram una volta, poi riapri il sito, poi di nuovo la Mini App: le parole ci sono, senza incollarle. Con Nostr collegato: entra nel sito con la tua chiave Nostr e le parole arrivano anche lì.
leva: nessuna
pubblico: sì

## 2026-11-19 · regole-sulla-card
frase: Nel P2P, quando apri un ordine col tempo per pagare, la prima cosa che leggi è quanto tempo avrai e di toccare subito «Ho inviato gli euro» dopo aver pagato, anche sugli ordini on-chain. E se prendi un ordine, il bot ti manda un messaggio col tempo che resta che si aggiorna da solo ogni minuto, senza suonare ogni volta.
dove: P2P → tocca una card col tempo per pagare: la riga «⏱ Se lo prendi hai …» in cima al foglio (on-chain: in cima a «Compra»). Dopo la presa, nel bot, il messaggio «⏳ Tempo per pagare: mancano …» con «Apri lo scambio».
leva: P2P_CONTO_ALLA_ROVESCIA (accesa di serie) per il messaggio del bot; la riga nel foglio nessuna
pubblico: sì

## 2026-11-19 · riprendi-scaduto
frase: Negli scambi P2P on-chain, se chi ha preso il tuo ordine non tocca «Ho inviato gli euro» entro il tempo per pagare, puoi riprenderti i sats con un tocco su «↩️ Riprendi i sats»: Barattolo firma il rimborso senza aspettare un moderatore, tu metti la seconda firma, e l'ordine torna nel libro.
dove: P2P → «I miei scambi» → uno scambio on-chain col deposito fatto e il tempo per pagare finito: il bottone «↩️ Riprendi i sats», poi «✍️ Metti la seconda firma».
leva: P2P_ONCHAIN_RIPRENDI_SCADUTO (accesa di serie) con P2P_ONCHAIN_RIPRENDI_SCADUTO_SOLO_ADMIN chiusa di serie, cioè solo per i moderatori: «pubblico» diventa sì quando si apre a tutti
pubblico: no

## 2026-11-19 · cauzione-tornata
frase: Negli scambi P2P on-chain con la cauzione, quando la cauzione ti torna il bot te lo dice: «La cauzione è tornata nel tuo wallet», con i sats.
dove: Il bot di Barattolo, dopo uno scambio on-chain chiuso in cui avevi bloccato la cauzione: il messaggio «🔐 La cauzione è tornata nel tuo wallet» con «Apri lo scambio».
leva: P2P_ONCHAIN_CAUZIONE spenta di serie (in produzione accesa solo per i moderatori)
pubblico: no

## 2026-11-19 · onchain-passi
frase: Negli scambi P2P on-chain i passi sono quelli di uno scambio Lightning: chi vende scrive prima dove vuole gli euro, chi compra paga e tocca «Ho inviato gli euro», e solo allora chi vende vede «Ricevuti: libera i sats». E il bot avvisa appena la rete vede il deposito, prima ancora della conferma.
dove: P2P → «I miei scambi» → uno scambio on-chain: col deposito visto «Deposito inviato» senza più «Blocca i sats»; coi sats nel deposito, a chi vende «💶 Indica dove ricevere gli euro».
leva: nessuna
pubblico: sì

## 2026-11-19 · meta-cauzione-auto
frase: Negli scambi P2P on-chain con la cauzione, se chi ha preso la perde, la metà che spetta a chi vende parte da sola verso il suo indirizzo Lightning del Profilo, senza aspettare un moderatore.
dove: Il bot di Barattolo: «🔐 Metà della cauzione di chi ha preso è tua: … in arrivo sul tuo wallet». Senza indirizzo Lightning nel Profilo il bot chiede di scriverlo, e la metà parte appena c'è.
leva: P2P_ONCHAIN_CAUZIONE_META_AUTO (accesa di serie, senza tetto: P2P_ONCHAIN_CAUZIONE_META_TETTO = 0); la cauzione stessa P2P_ONCHAIN_CAUZIONE, in produzione solo per i moderatori
pubblico: no

## 2026-11-19 · contanti-oc-cinque-minuti
frase: Negli scambi P2P on-chain in contanti di persona i passi sono quelli del Lightning: chi compra consegna i contanti e tocca «Ho consegnato i contanti», poi chi vende li conta e libera i sats. E chi deve pagare riceve dal bot un promemoria anche a cinque minuti dalla fine del tempo.
dove: P2P → «I miei scambi» → uno scambio on-chain in contanti; il bot di Barattolo, promemoria «⏰ Mancano 5 minuti: hai già mandato gli euro?».
leva: nessuna
pubblico: sì

## 2026-11-19 · bollini-home
frase: Le card «Scambi P2P» della home mostrano gli stessi bollini del libro: «⏱ 30 min» quando chi vende ha scelto un tempo per pagare sotto le 24 ore, e «🔐 Cauzione» quando chi pubblica un ordine on-chain la chiede a chi lo prende.
dove: Home (Esplora) → la fila «Scambi P2P»: i bollini sotto i metodi di pagamento.
leva: P2P_ONCHAIN_CAUZIONE per il solo «🔐 Cauzione» (in produzione solo per i moderatori); il «⏱» non ha leva
pubblico: sì

## 2026-11-19 · notifica-account
frase: Se tieni aperti più account sullo stesso telefono, toccando una notifica Barattolo apre da solo l'account a cui è arrivata, e le tendine dei prodotti importati mostrano l'apostrofo giusto.
dove: Una notifica sul telefono per un account diverso da quello aperto: il tocco passa a lui («🔁 Apro …: l'avviso è suo») e apre la pagina dell'avviso. Le tendine «Scegli…» delle box importate da WooCommerce.
leva: nessuna
pubblico: sì

## 2026-11-19 · avvisi-bz-lato
frase: Negli avvisi dei nuovi ordini P2P Barattozon è diventato un metodo di pagamento: così puoi farti avvisare solo degli ordini Barattozon in «Compra BTC», o solo di quelli in «Vendi BTC». Le scelte che avevi già fatto restano uguali.
dove: P2P → la campanella 🔔 (o Profilo → «🔔 Avvisi») → «Avvisami dei nuovi ordini P2P»: «Tipo di ordini» ha «Compra BTC» e «Vendi BTC», e «Barattozon» è la prima pillola di «Metodo di pagamento».
leva: nessuna
pubblico: sì

## 2026-11-19 · push-attive
frase: Con più account sullo stesso telefono, la voce «📲 Notifiche sul telefono» ti dice per quale account arrivano: sugli altri trovi «Attiva qui», che le sposta su quello.
dove: Profilo → «🔔 Avvisi» → «📲 Notifiche sul telefono», su un account diverso da quello che riceve le notifiche: la nota «Su questo telefono ora arrivano le notifiche di un altro tuo account…» e il tasto «Attiva qui».
leva: WEB_PUSH_ATTIVO (accesa di serie)
pubblico: sì

## 2026-11-19 · pubblica-col-tempo
frase: Negli scambi P2P Lightning, se chi vende ha scelto un tempo per pagare corto, quando qualcuno prende l'ordine ha lo stesso tempo anche lui per bloccare i sats, invece di tre ore: chi compra non resta ad aspettare.
dove: P2P → «I miei scambi» → lo scambio appena preso: «Chi ha pubblicato ha fino a 30 minuti per rispondere»; nel foglio «Pubblica», sotto «Tempo per pagare».
leva: nessuna
pubblico: no

## 2026-11-19 · onchain-tempo-deposito
frase: Negli scambi P2P on-chain chi vende con un tempo per pagare corto ha lo stesso tempo per inviare il deposito quando qualcuno prende l'ordine (basta che parta, la conferma arriva dopo), e il tempo più corto da scegliere è 30 minuti.
dove: P2P → «Pubblica» → «Vendi BTC» on-chain → «Tempo per pagare» (il cursore parte da 30 minuti, e la nota sotto lo dice); nello scambio, il foglio «🔒 Blocca i sats»: «⏱ Basta che il deposito parta entro le …».
leva: P2P_ONCHAIN_DEPOSITO_COL_TEMPO (accesa di serie)
pubblico: sì

## 2026-11-19 · recapito-nel-tempo
frase: Negli scambi P2P col tempo per pagare, anche chi vende ha quel tempo per dire dove vuole gli euro (o gli USDT): riceve i promemoria e vede quanto resta. Se non lo dice in tempo, su Lightning l'ordine torna nel libro, on-chain lo scambio si annulla e i sats tornano a lui; chi compra non deve mandare niente e non gli si conta niente.
dove: P2P → «I miei scambi» → lo scambio preso, sotto lo stato: «Hai ancora … per toccare «Indica dove ricevere gli euro»» (a chi compra: «Chi vende ha ancora …»); nel riquadro della presa, il primo passo dice anche il tempo di chi vende.
leva: P2P_RECAPITO_NEL_TEMPO (accesa di serie)
pubblico: sì

## 2026-11-20 · conto-chi-aspetta
frase: Negli scambi P2P col tempo per pagare, anche chi vende riceve su Telegram un messaggio che si aggiorna da solo ogni minuto, «⏳ Chi compra ha ancora … per pagare»: sai quanto manca senza aprire l'app.
dove: Telegram, chat del bot: quando parte il tempo per pagare di chi compra (Lightning e on-chain), il messaggio «⏳ Chi compra ha ancora … per pagare» col bottone dello scambio.
leva: P2P_CONTO_ALLA_ROVESCIA (accesa di serie)
pubblico: sì

## 2026-11-20 · sessioni-attive
frase: Nel Profilo c'è «💻 Sessioni attive»: vedi dove è aperto il tuo account (la Mini App e ogni browser in cui sei entrato) e chiudi quelle che non riconosci. Come su Telegram, da una sessione chiudi solo quelle aperte dopo; dalla Mini App le chiudi tutte.
dove: Profilo → gruppo «Impostazioni» → «💻 Sessioni attive».
leva: nessuna
pubblico: sì

## 2026-11-20 · ritorno-da-solo-oc
frase: Negli scambi P2P on-chain è come sul Lightning: se il tempo per pagare finisce e chi compra non ha toccato «Ho inviato gli euro», Barattolo firma da solo il ritorno dei sats a chi vende, che mette la seconda firma, e l'ordine torna nel libro. Non vale col tabacchino e col contanti di persona.
dove: P2P → «I miei scambi» → lo scambio on-chain a tempo finito: «⏰ Il tempo per pagare è finito…» e il tasto «✍️ Metti la seconda firma»; prima di prendere, il riquadro «⏱ Hai … per pagare» dice «lo scambio scade e i sats tornano a chi vende, anche se hai pagato».
leva: P2P_ONCHAIN_RITORNO_DA_SOLO (accesa di serie)
pubblico: sì

## 2026-11-20 · cassa-presenza
frase: In Barattolo Negozio la cassa al banco ha due cose nuove. Sul QR c'è «🔁 Gira verso il cliente»: il telefono mostra a chi paga solo la cifra, i pezzi e un QR grande, e quando paga compare «✅ Pagato, grazie!». E nella scheda «Vendite» c'è la chiusura di cassa di oggi o di ieri: vendite, sats, Lightning e on-chain, i pezzi usciti, e il riepilogo da copiare.
dove: Profilo → «🏪 Cassa in negozio» → «Incassa» → «🔁 Gira verso il cliente»; e la scheda «📒 Vendite» → «📒 Chiusura di cassa».
leva: CASSA_ATTIVA (accesa di serie)
pubblico: sì

## 2026-11-20 · dettaglio-schede
frase: La pagina di uno scambio P2P è più ordinata: in alto tre schede, «📋 Passi», «💰 Importi» e «💬 Chat». Entrando vedi subito i passi, lo stato e il bottone da toccare; il conto e la chat sono a un tocco, con un pallino rosso quando ti hanno scritto.
dove: P2P → «I miei scambi» → uno scambio (Lightning o on-chain): le schede sotto il titolo «Nel dettaglio», ferme in alto anche scorrendo.
leva: nessuna
pubblico: sì

## 2026-11-20 · pubblica-passi
frase: Pubblicare un ordine P2P adesso va a passi, una pagina alla volta: «1. Cosa», «2. Quanto», «3. Regole» e «4. Rileggi», col riepilogo prima di pubblicare. Si va con «Avanti →» e si torna con «← Indietro» o toccando un passo già fatto. La scelta fra ⚡ Lightning e ₿ On-chain resta in cima a ogni passo, e le scelte sono le stesse di prima.
dove: P2P → il + → «Pubblica» (Vendi BTC o Compra BTC). Con Barattozon il foglio resta quello di sempre, coi suoi passi.
leva: nessuna
pubblico: sì

## 2026-11-20 · cassa-vetrina
frase: Barattolo Negozio adesso si apre sulla pagina del tuo negozio, uguale a quella che vede chi compra. Tocchi le card per mettere i pezzi nel conto, in fondo c'è la barra del carrello, e «Controlla e incassa» porta al conto e al QR: i sats vanno dritti al tuo wallet, senza deposito di garanzia.
dove: Profilo → «🏪 Cassa in negozio»: la vetrina del tuo negozio, la barra in fondo «Controlla e incassa», e in alto «📒 Vendite».
leva: CASSA_ATTIVA (accesa di serie)
pubblico: sì

## 2026-11-20 · abbonamento-canale
frase: Su Barattolo si può comprare un mese di accesso al canale Telegram privato di un negozio. Paghi in sats, apri l'ordine e con «🔓 Rivela» trovi il tuo link d'invito personale: lo tocchi e il bot ti fa entrare. Per restare rinnovi ricomprando lo stesso annuncio, e Barattolo ti avvisa prima della scadenza.
dove: nella scheda dell'annuncio, la nota «🔑 Abbonamento di 30 giorni a…»; dopo il pagamento, l'ordine → «🔓 Rivela».
leva: ABBONAMENTI_CANALE (accesa di serie; attiva solo coi canali collegati in CANALI_ABBONAMENTO)
pubblico: sì

## 2026-11-20 · app-negozio-sola
frase: Barattolo Negozio diventa un'app Android tutta sua, con la sua icona (due barattoli sul bancone di un mercato) e il suo nome. Si apre sulla cassa del tuo negozio, l'indietro la chiude invece di portarti al mercatino, e se non sei ancora entrato ti fa entrare col tuo account di Barattolo, con Telegram o con Nostr.
dove: Zapstore → «Barattolo Negozio» (accanto a Barattolo, stesso firmatario).
leva: CASSA_ATTIVA (accesa di serie)
pubblico: no

## 2026-11-20 · ripubblica-semplice
frase: La ripubblica degli ordini P2P è più semplice: pubblicando ti chiediamo solo «Vuoi ripubblicarlo?». Con Sì, se nessuno prende l'ordine nei suoi 7 giorni, alla scadenza torna nel libro uguale, da solo, ogni volta. Se hai messo il paracadute, si ripubblica solo finché BTC resta dentro le soglie del giorno in cui l'hai pubblicato.
dove: P2P → il + → «Pubblica» → «3. Regole» → «🔁 Ripubblica».
leva: P2P_RIPUBBLICA (accesa di serie)
pubblico: sì


## 2026-11-21 · filtri-negozio
frase: Se hai collegato il tuo negozio WooCommerce o Shopify, adesso scegli tu cosa entra su Barattolo: tutto tranne alcune categorie o tag, solo quelli che vuoi, o prodotto per prodotto. Il negozio resta sincronizzato ogni ora, e quello che togli non si cancella: va in panchina e lo riaccogli quando vuoi, con lo stesso annuncio.
dove: Profilo → «📥 Carica tanti annunci insieme / catalogo esterno» → il tuo negozio → «🧺 Cosa entra».
leva: CONNETTORI_NEGOZIO_APERTI (il cassetto dei negozi collegati)
pubblico: sì

## 2026-11-22 · carica-prodotti-menu
frase: «Carica prodotti» è più semplice: scegli prima da dove arrivano i tuoi prodotti, da un file CSV, da Shopify o da WooCommerce, e si apre solo quello che ti serve, con «‹ Indietro» per cambiare. E sugli annunci che arrivano dal tuo negozio collegato il bottone dice «Rimuovi da qui»: spariscono da Barattolo, non dal tuo e-commerce.
dove: Profilo → «📥 Carica prodotti».
leva: CONNETTORI_NEGOZIO_APERTI (il cassetto dei negozi collegati)
pubblico: sì


## 2026-11-22 · onchain-prodotti-costosi
frase: Sopra 500 € gli acquisti del mercatino si pagano solo on-chain, e chi vende riceve on-chain: con cifre così il Lightning non passa. Chi pubblica un oggetto sopra 500 € lo vede già in «Come vuoi ricevere», e l'annuncio dice «Preferisce ricevere on-chain». E il mercatino on-chain non ha più un tetto: anche un oggetto da 2 BTC si compra col deposito di garanzia 2-di-3.
dove: Mercatino: un oggetto sopra 500 €, «Acquista», foglio «Come vuoi pagare?» (Lightning spento con «Sopra 500 € si paga solo on-chain.»); Vendi, «Come vuoi ricevere per questo oggetto?» con «Sopra 500 € si riceve solo on-chain.».
leva: ONCHAIN_SOLO_SOPRA_SOGLIA accesa di serie (soglia ONCHAIN_CONSIGLIATO_SOPRA_EURO, 500)
pubblico: sì

## 2026-11-23 · promozioni
frase: Adesso puoi far vedere di più quello che vendi, pagando in sats. Dalla scheda dell'annuncio, «Promuovi»: «In cima» lo riporta primo e lo fa riuscire nel canale Barattolo Vetrina, «In evidenza» lo mette nella nuova fila in home. Il tuo negozio può avere la sua card in «Da scoprire» per 30 giorni. E sul telefono «Da scoprire» scorre da sola.
dove: Scheda dell'annuncio → «Promuovi»; Profilo → cassetto del banner del negozio → «Promuovi»; home: la fila «In evidenza» sotto «Da scoprire».
leva: PROMOZIONI_ATTIVE (accesa di serie)
pubblico: sì

## 2026-11-23 · barattozon-rinasce
frase: Anche gli ordini Barattozon on-chain in «Vendi BTC» tornano nel libro da soli se chi li prende annulla prima del deposito, con lo stesso PayCode, finché al PayCode mancano più di 8 ore.
dove: P2P → un tuo ordine Barattozon on-chain preso e annullato da chi l'ha preso → avviso «🔁 Il tuo ordine è tornato nel libro».
leva: P2P_ONCHAIN_BARATTOZON (accesa di serie)
pubblico: no

## 2026-11-23 · profilo-mio
frase: Adesso puoi mettere su Barattolo un nome e una foto tuoi, gratis. Li guarda un moderatore, poi si vedono ovunque nel mercatino e nel P2P. Il tuo profilo Telegram o Nostr non cambia.
dove: Profilo → «🆔 Nostr e identità» → «✏️ Nome e foto su Barattolo» → «✏️ Scegli nome e foto»; approvati, la scelta «✏️ Mia» in «📷 La tua foto».
leva: PROFILO_MIO_ATTIVO (accesa di serie)
pubblico: sì

## 2026-11-23 · nascondi-annuncio
frase: Adesso puoi nascondere un annuncio solo, senza mettere in ferie tutto il negozio e senza una data di rientro. Nella sua scheda tocca «🙈 Nascondi dalla vetrina»: nessuno lo vede più. Lo ritrovi in «I tuoi annunci», da dove con «👁 Rimetti in vetrina» torna quando vuoi.
dove: Scheda del tuo annuncio → «🙈 Nascondi dalla vetrina»; Profilo → «I tuoi annunci» → «👁 Rimetti in vetrina».
leva: NASCONDI_ANNUNCIO (accesa di serie)
pubblico: sì

## 2026-11-24 · foto-varianti
frase: Le foto del tuo annuncio adesso si mettono in ordine con le frecce ◀ ▶ (la prima è la copertina), e ognuna può avere una breve descrizione che si legge a schermo intero. In «Modifica» le foto restano: ne aggiungi altre e togli quella che non vuoi. E ci sono le varianti: «Colore: rosso, blu, verde», anche con un prezzo e dei pezzi diversi per ognuna.
dove: Vendi → le foto (frecce ◀ ▶ e «Descrizione della foto (facoltativa)»), «🎨 Varianti (facoltative)» sotto la quantità, «Prezzo o pezzi diversi per ogni variante»; I tuoi annunci → Modifica → «Le tue foto (fino a 5)».
leva: nessuna
pubblico: sì

## 2026-11-24 · avvisi-p2p-valute
frase: Negli avvisi dei nuovi ordini P2P adesso le valute si scelgono una per una, e puoi accenderne più di una insieme: per esempio «Euro» e «USDT». Ci sono anche Ethereum, Monero e USDe: un ordine in Monero ti arriva solo se hai acceso «Monero» (o lasciato «Tutte»).
dove: Libro P2P → la campanella 🔔 → «Valuta»; Profilo → «🔔 Avvisi» → «Valuta».
leva: P2P_COIN_ATTIVO (le monete; accesa di serie)
pubblico: sì

## 2026-11-24 · home-card-pulite
frase: La home è più pulita. Le card degli scambi P2P sono più corte, col tempo per pagare e la cauzione come due icone, e accanto a «Scambi P2P» c'è un interruttore per nasconderle. Gli annunci in evidenza stanno sopra due onde arancio che scorrono mentre sfogli le card. Le offerte a tempo e gli sconti sono due banner dopo i primi sei annunci, e i negozi di «Da scoprire» si aprono subito.
dove: Esplora → «Scambi P2P» (l'interruttore accanto al titolo); la fila «In evidenza» sotto «Da scoprire»; i due banner fra gli annunci.
leva: nessuna
pubblico: no

## 2026-11-24 · p2p-incasso-da-solo
frase: Nel P2P, quando compri sats e hai salvato un indirizzo Lightning negli incassi, non devi più dire ogni volta dove riceverli: l'app lo manda da sola appena prendi l'ordine, e lo scambio parte subito. Se l'indirizzo non passa, si apre il foglio di sempre.
dove: P2P → prendi un ordine di chi vende sats → «⚡ Ricevi su …»; per riceverli on-chain, «₿ Ricevi on-chain» nel foglio dell'ordine prima di «Compra»; Profilo → «⚡ Attiva incassi automatici» per salvare l'indirizzo.
leva: P2P_INCASSO_DA_SOLO (accesa di serie)
pubblico: no

## 2026-11-24 · foto-in-fila-incolla
frase: Sul computer le foto del tuo annuncio stanno in fila, una accanto all'altra, e non scendono più per mezzo schermo. La descrizione di una foto adesso si legge anche sulla foto nella scheda dell'annuncio, non solo a schermo intero. E puoi incollare uno screenshot con Ctrl+V nell'assistenza e nella chat di un ordine, senza salvarlo prima.
dove: Vendi → le foto (sul computer); la scheda di un annuncio → la foto; Assistenza e chat dell'ordine → Ctrl+V nella casella.
leva: nessuna
pubblico: sì

## 2026-11-25 · cerco-richieste
frase: Se nel mercatino non trovi quello che cerchi, adesso puoi chiederlo: scrivi cosa ti serve (un buono, un voucher, buoni carburante…), la categoria e, se vuoi, il budget massimo in euro o in sats. Barattolo sceglie i venditori più adatti e il bot li avvisa: chi ce l'ha ti fa un'offerta, che compri col deposito di garanzia come ogni annuncio. In home i riquadri nuovi: «Offerte», «Sconti» e «Cerco».
dove: Esplora → il riquadro «Cerco» sotto «Offerte» e «Sconti»; oppure una ricerca senza risultati → «🙋 Chiedilo a tutti».
leva: RICHIESTE (accesa di serie, aperta a tutti)
pubblico: no

## 2026-11-26 · cerco-avvisi
frase: In «Cerco» il budget si scrive anche in euro, e scegli per quanto tenere aperta la richiesta: 30, 60 o 90 giorni. E se vuoi sapere quando qualcuno cerca qualcosa, nel Profilo c'è «🙋 Avvisami delle nuove richieste di Cerco»: ti arriva un messaggio col tasto «Offri», per le categorie scelte negli avvisi, al massimo 3 al giorno.
dove: Esplora → «Cerco»; Profilo → Impostazioni → Avvisi → blocco «Mercatino».
leva: RICHIESTE (accesa di serie); l'interruttore resta spento finché non lo accendi
pubblico: no

## 2026-11-26 · chat-spunte
frase: Nella chat degli scambi e degli ordini adesso sotto i tuoi messaggi ci sono le spunte: una ✓ quando il messaggio è partito, due ✓✓ quando è arrivato sul telefono dell'altra persona, e le due ✓✓ diventano arancioni quando l'ha letto. E se hai messo la pausa ai tuoi ordini P2P e poi parti, la pausa segue da sola il fuso orario del tuo telefono, con le stesse ore.
dove: La chat di uno scambio P2P, di un ordine o di uno scambio on-chain → accanto all'ora dei tuoi messaggi; «I miei scambi» → «⏸ Pausa degli ordini».
leva: CHAT_SPUNTE (le spunte; accesa di serie)
pubblico: no

## 2026-11-26 · spinta-intervallo
frase: Quando vendi sats nel P2P, sotto l'importo adesso trovi in evidenza: «Con un intervallo (es. 20–250 €) il tuo ordine viene preso molto più spesso.» La prima volta che tocchi l'importo te lo dice anche in cima al foglio.
dove: P2P → Vendi BTC → Pubblica ordine → l'importo (prezzo di mercato, in euro).
leva: nessuna
pubblico: no

## 2026-11-26 · non-hai-sats-franchi
frase: «Non hai sats?» funziona anche in franchi svizzeri: se il telefono è in Svizzera, l'app cerca chi vende sats in CHF e paghi con TWINT o Revolut. Nel profilo, in «💱 Paga senza sats», scegli Automatica, Euro o Franchi.
dove: la cassa di un oggetto → «Non hai sats?»; Profilo → Incassi e pagamenti → «💱 Paga senza sats».
leva: VIA_EURO_SOLO_ADMIN (oggi solo moderatori) e il P2P in franchi (P2P_CHF_ATTIVO)
pubblico: no

## 2026-11-26 · vetrina-tendine
frase: Nella scheda di un annuncio compaiono due tendine: «Info di spedizione», che dice per ogni strada (indirizzo, locker, ritiro a mano) dove spedisce il venditore e a che prezzo, e «Altri articoli del negozio», coi primi 10 articoli e il tasto «Vedi tutto il negozio». Anche nel P2P i metodi di pagamento accettati stanno in una tendina nella pagina dell'ordine.
dove: La scheda di un annuncio, sotto la descrizione («Info di spedizione») e in fondo («Altri articoli del negozio»); P2P → Libro ordini → un ordine → «Metodi di pagamento accettati».
leva: nessuna
pubblico: sì

## 2026-11-26 · negozio-ordini-p2p
frase: Nel negozio di chi scambia sul P2P compare «I suoi ordini P2P»: le card dei suoi ordini aperti, come nella fila della home. Un ordine scaduto o preso sparisce da solo. Il primo è JJ, che porta su Barattolo gli scambi in contanti del suo gruppo Telegram.
dove: Il negozio di un venditore, sopra «In vetrina in questo negozio».
leva: nessuna
pubblico: sì

## 2026-11-26 · estrazioni
frase: Puoi mettere in palio un tuo annuncio con «🎁 Apri un'estrazione»: partecipa chi apre un link nuovo dedicato, oppure chi si iscrive col tuo link d'invito. Ognuno riceve un numero, e alla chiusura il vincitore lo sceglie il primo blocco Bitcoin minato dopo la scadenza: nessuno lo può truccare. Partecipano solo account Telegram.
dove: La scheda di un tuo annuncio → «🎁 Apri un'estrazione»; in vetrina l'annuncio porta il nastro «🎁 In palio».
leva: nessuna
pubblico: no

## 2026-11-27 · intervallo-onchain
frase: Anche gli ordini P2P on-chain possono avere un intervallo, «da 20 a 100 €», come quelli Lightning: chi pubblica a prezzo di mercato scrive due cifre, e chi prende sceglie quanto. Con un intervallo il tuo ordine viene preso molto più spesso.
dove: P2P → + → «On-chain» → l'importo, secondo campo; nel libro la card «da … a …, scegli tu» → «Scegli» → «Quanto vuoi scambiare?».
leva: P2P_ONCHAIN_INTERVALLO (accesa di serie)
pubblico: sì

## 2026-11-27 · intervallo-obbligatorio
frase: Gli ordini P2P a prezzo di mercato ora sono sempre a intervallo: nel foglio Pubblica scrivi «Fino a» quanto vuoi scambiare, e accanto il «Da» parte già da 10 €. Se non vuoi ordini piccoli lo alzi tu. Più ampio è l'intervallo, più spesso il tuo ordine viene preso. Vale in Compra e in Vendi, su Lightning e on-chain; a prezzo fisso, con Barattozon e nelle monete l'importo resta uno solo.
dove: P2P → + → «2. Quanto» → «Fino a» e «Da».
leva: nessuna
pubblico: sì

## 2026-11-27 · estrazione-verificabile
frase: Le estrazioni ora si controllano da soli: la lista dei biglietti è pubblica già mentre l'estrazione è aperta, senza nomi, e ognuno vede il suo numero al suo posto. Alla chiusura l'impronta della lista arriva in chat a tutti, e a estrazione fatta c'è il conto intero col blocco Bitcoin.
dove: La scheda di un annuncio «🎁 In palio» → «La lista dei biglietti»; in chat dal bot il tuo numero, l'impronta e il conto finale.
leva: nessuna
pubblico: no

## 2026-11-27 · tendine-canali
frase: Anche i post nei canali Telegram hanno le tendine: «Info di spedizione» (strada per strada, dove si spedisce e a che prezzo, e il locker solo se il venditore consegna davvero ai punti di ritiro), «Altri articoli del negozio» (fino a 10, col «Vedi tutto il negozio ›») e, per gli scambi P2P, «Metodi di pagamento accettati». Si aprono con un tocco.
dove: I canali Telegram di Barattolo, sotto ogni nuovo annuncio e ogni ordine P2P.
leva: nessuna
pubblico: sì

## 2026-11-27 · cerco-nei-canali
frase: Le richieste di «Cerco» escono anche nei canali Telegram: chi cerca una cosa la vede in piazza, con il budget e il tasto «Fai un'offerta su Barattolo» che apre la richiesta. Quando la richiesta si chiude o scade, il post sparisce da solo.
dove: I canali Telegram di Barattolo; la richiesta nasce da Cerco → «📣 Chiedilo a tutti».
leva: POST_CERCO_CANALI (accesa di serie)
pubblico: sì

## 2026-11-28 · canali-rich
frase: Le tendine dei post nei canali Telegram diventano vere tendine: «Info di spedizione», «Altri articoli del negozio» (tutti e dieci, senza tagli) e «Metodi di pagamento accettati» si aprono con un tocco e stanno chiuse di serie, con la foto in cima al post.
dove: I canali Telegram di Barattolo, sotto ogni nuovo annuncio, ordine P2P e richiesta di Cerco.
leva: POST_CANALI_RICH (accesa di serie)
pubblico: sì

## 2026-11-29 · falso-annullo
frase: Quando gli euro arrivano da un conto (bonifico, Revolut, Satispay, Wise, PayPal, TWINT), chi vende, prima di liberare i sats, legge di controllare che non sia un pagamento con carta: quello si può annullare dopo.
dove: La pagina dello scambio P2P (Lightning e on-chain) e «Non hai sats?»: la conferma «Liberi i sats?».
leva: nessuna
pubblico: no

## 2026-11-30 · podio-p2p
frase: Nel Podio di Barattolo contano anche gli scambi P2P: uno scambio concluso vale un trentesimo di una vendita del mercatino della stessa cifra (1000 € venduti nel P2P come un terzo di 100 € nel mercatino), uno non completato toglie il triplo, e le recensioni degli scambi contano come le altre.
dove: Profilo → «Il Podio di Barattolo»; il 🤝 accanto a ogni nome conta anche gli scambi P2P.
leva: CLASSIFICA_P2P accesa di serie
pubblico: no

## 2026-11-30 · mappa-regioni
frase: La mappa dei contanti di persona nel P2P mostra anche le offerte on-chain, e chi scrive una regione invece di un comune («Lazio») compare al centro della regione; chi ne nomina più d'una («Umbria-Marche-Lazio») ha un pallino in ognuna.
dove: Libro P2P → il tondo 🗺️ accanto alla campanella.
leva: nessuna
pubblico: no

## 2026-11-30 · in-palio
frase: Nella home del mercatino, sotto «Cerco», arriva «🎁 In palio»: un tocco e la vetrina mostra solo gli oggetti messi in palio, e nella loro scheda al posto di «Acquista» c'è «🎟 Partecipo». Accanto c'è la nuova card «Aste» col martelletto. Chi regala sceglie se far entrare solo gli account Telegram o tutti, Nostr compresi, e il bot gli scrive a 3, 10, 20, 40… partecipanti.
dove: Home del mercatino, la fila sotto «Cerco»; «🎁 Apri un'estrazione» nella scheda del proprio annuncio.
leva: ESTRAZIONI_IN_HOME (accesa di serie)
pubblico: sì

## 2026-11-30 · estrazioni-in-ordini
frase: In «Ordini» c'è la nuova pillola «Estrazioni»: lì ritrovi le estrazioni a cui partecipi, col tuo numero e il codice del biglietto, quando si estrae e quanti siete, e poi se hai vinto.
dove: Ordini → la pillola «Estrazioni» accanto a «Tutti · Acquisti · Vendite» (compare a chi ha almeno un biglietto).
leva: nessuna
pubblico: sì

## 2026-12-02 · bunker-backup
frase: Se il tuo firmatario Nostr (per esempio Amber) smette di rispondere, il backup delle 12 parole non resta più bloccato: Barattolo ti chiede di ricollegarlo e la copia sui relay parte da sola. E non sostituisce mai la copia di altre 12 parole senza chiedertelo.
dove: Profilo → «₿ On-chain» → «🔗 Ricollega il firmatario».
leva: nessuna
pubblico: sì

## 2026-12-02 · chat-mostro-esterni
frase: Nel P2P, se l'altra persona scambia da un'altra app Mostro (per esempio Mostro Mobile), adesso nella pagina dello scambio c'è la chat per scrivervi: i suoi messaggi arrivano e i tuoi le arrivano nella sua app.
dove: P2P → I miei scambi → lo scambio → «💬 Chat».
leva: nessuna
pubblico: sì

## 2026-12-02 · cambio-indirizzo
frase: Hai sbagliato o cambiato l'indirizzo di spedizione dopo aver pagato? Dall'ordine puoi chiedere al venditore di spedire a un indirizzo nuovo: il cambio vale solo se lui lo accetta, perché il pacco potrebbe essere già partito. Ricevete tutti e due un avviso, sia per la richiesta sia per la risposta.
dove: Ordini → l'ordine → «📦 Il tuo indirizzo di spedizione» → «✏️ Mostra o chiedi un cambio» → «📮 Chiedi di cambiare l'indirizzo»; per chi vende, nel riquadro «📦 Spedisci a»: «✅ Accetta il nuovo indirizzo» o «✖️ Rifiuta».
leva: nessuna
pubblico: sì

## 2026-12-03 · estrazioni-minimo
frase: Nelle estrazioni col biglietto a pagamento ora puoi mettere un minimo di biglietti: chi partecipa paga, ma il pagamento resta in sospeso. Se entro 48 ore si arriva al minimo l'estrazione si fa, altrimenti i sats tornano da soli a tutti, senza costi.
dove: la scheda del tuo annuncio → «🎁 Apri un'estrazione» → «Prezzo del biglietto» e «Minimo di biglietti».
leva: ESTRAZIONI_BIGLIETTO_A_PAGAMENTO (e il macaroon delle hold sul server)
pubblico: sì

## 2026-12-03 · premio-da-vendi
frase: Ora un premio si mette in palio direttamente dal tasto «Vendi», passo per passo: descrivi il premio, scegli chi partecipa e quando si estrae, e pubblichi. E l'estrazione può partire quando arrivate a un numero di partecipanti, per esempio 100, senza una data: al centesimo la lista si chiude e il blocco Bitcoin sceglie il vincitore.
dove: Vendi → «Cosa vuoi fare?» → «🎁 Mettere in palio»; dalla scheda di un annuncio, «🎁 Apri un'estrazione» → «Quando si estrae».
leva: nessuna
pubblico: sì

## 2026-12-03 · intestatario-onchain
frase: Negli scambi P2P on-chain, quando chi vende indica dove ricevere il bonifico, ora oltre all'IBAN c'è il campo per il nome dell'intestatario: chi compra li vede insieme e li copia con un tocco.
dove: P2P → pubblica o apri uno scambio on-chain col bonifico → «Dove vuoi gli euro» → «Intestatario (nome e cognome)».
leva: nessuna
pubblico: sì

## 2026-12-03 · mensola-frase
frase: Le card sulla mensola della home adesso si riconoscono: sono scure e al posto del titolo hanno una frase d'effetto scritta apposta per quell'annuncio. Quando promuovi un annuncio sulla mensola, l'app ti propone la frase; se non ti piace, «Un'altra frase» te ne propone subito un'altra.
dove: la home, la mensola sotto «Da scoprire»; per chi vende, la scheda dell'annuncio → «Promuovi» → «Mensola» → «La frase della tua card».
leva: PROMOZIONI_ATTIVE (la frase la scrive l'AI con la chiave del server; senza, una frase di riserva)
pubblico: sì

## 2026-12-03 · escludi-vincitore
frase: Fai un'estrazione ogni mese? Ora puoi spuntare «Escludi chi ha vinto la mia estrazione precedente»: chi ha vinto l'ultima stavolta non partecipa, e glielo diciamo noi. Così il premio gira.
dove: Vendi → «🎁 Mettere in palio», oppure la scheda di un annuncio → «🎁 Apri un'estrazione» → sotto «Con quali account».
leva: ESTRAZIONI_ESCLUDI_VINCITORE
pubblico: sì

## 2026-12-03 · sconto-sbaratto
frase: Chi vende può offrire lui il costo del cambio a chi compra pagando in euro con «Non hai sats?»: nel Profilo c'è il cassetto «$₿aratto: offri la commissione» (fino al 7 dicembre «⚡ Sbaratto gratis»), si sceglie fino a quanto (3%, 5% o 10%) una volta sola, e chi compra manda circa il prezzo dell'oggetto. Lo sconto si vede in cassa (dal 7 dicembre niente più bollino sugli annunci).
dove: Profilo → «$₿aratto: offri la commissione»; per chi compra, la scheda dell'annuncio → «Non hai sats?».
leva: SBARATTO_SCONTO_ATTIVO (e «Non hai sats?», oggi solo per i moderatori)
pubblico: no

## 2026-12-03 · offri-dalla-notifica
frase: Quando il bot ti avvisa che qualcuno cerca una cosa, il tasto «Offri» ora ti porta dritto a quella richiesta nella pagina «Cerco», bordata d'arancio, invece che in cima alla pagina.
dove: l'avviso «🙋 Qualcuno cerca…» del bot → «Offri».
leva: nessuna
pubblico: no

## 2026-12-03 · cerco-contatta
frase: In «Cerco», sotto «Offri» di ogni richiesta ora vedi chi la cerca: foto e nome (toccali per aprire il suo negozio) e i tondi per scrivergli su Telegram o su Nostr, prima di fare l'offerta.
dove: Esplora → «Cerco» → «Cercano», sotto «Offri» di ogni richiesta.
leva: RICHIESTE
pubblico: sì

## 2026-12-03 · palio-riservata
frase: Nel filtro «🎁 In palio» ora trovi anche le estrazioni riservate agli iscritti di un venditore: la card lo dice, e nella scheda trovi il tasto per il suo negozio.
dove: home → «🎁 In palio» → la card con «🔒 Riservata agli iscritti di …».
leva: ESTRAZIONI_IN_HOME
pubblico: sì

## 2026-12-03 · invito-da-scheda
frase: Nelle estrazioni riservate agli iscritti di un venditore, se sei nuovo su Barattolo ora entri dalla scheda: tocchi «🎟 Partecipa: entra con l'invito di …» e il biglietto arriva subito.
dove: la scheda di un annuncio in palio «🔒 Riservata agli iscritti di …».
leva: ESTRAZIONI_IN_HOME
pubblico: sì

## 2026-12-03 · contatta
frase: Su ogni annuncio, sotto «Acquista», e su ogni richiesta di «Cerco», sotto «Offri», c'è il tasto «💬 Contatta»: scrivi a chi vende o a chi cerca dentro Barattolo, con una chat cifrata fra voi due, anche se uno sta su Telegram e l'altro su Nostr. I messaggi li ritrovi in Ordini → «💬 Messaggi», e il numerino sulla voce «Ordini» ti dice quando qualcuno ti ha scritto.
dove: la scheda dell'annuncio → «💬 Contatta»; Esplora → «Cerco» → «💬 Contatta» sotto «Offri»; Ordini → «💬 Messaggi».
leva: CONTATTA_ATTIVO
pubblico: sì

## 2026-12-03 · card-p2p-biglietto
frase: Le card del libro P2P sono più semplici: ogni ordine è un biglietto con la cifra in euro grande e, sotto la riga tratteggiata, i metodi e chi l'ha pubblicato. Gli Ottimo e Super affare si vedono subito in arancio, Barattozon è blu coi tre passi di come funziona, il contante di persona ha la fascia a ologramma, e la card del prezzo di bitcoin diventa verde o rossa a seconda di come va il mercato.
dove: P2P → libro, in «Compra BTC» e «Vendi BTC».
leva: nessuna
pubblico: sì

## 2026-12-03 · scambi-biglietto
frase: Anche le card di «I miei scambi» sono a biglietto, come il libro: quanto ricevi in grande e sotto quanto invii. Quando tocca a te la casella dello stato si accende di arancio, mentre aspetti resta spenta, e a scambio concluso diventa verde.
dove: P2P → «I miei scambi».
leva: nessuna
pubblico: sì

## 2026-12-03 · vetrina-p2p-biglietto
frase: Anche le card degli scambi P2P nella home sono a biglietto, come nel libro: la foto delle monete in alto, «Compra BTC» o «Vendi BTC» sopra la cifra grande, e sotto i metodi. Sono più corte di prima, e gli affari si vedono in arancio.
dove: home → la fila «Scambi P2P».
leva: nessuna
pubblico: sì

## 2026-12-03 · libro-p2p-stelline-pulite
frase: Sulle card del libro P2P la riga di chi ha pubblicato è più pulita: la stella, il voto e quanti scambi ha fatto, per esempio «⭐ 4,8 · 19 scambi», senza altre icone.
dove: P2P → il libro ordini, in fondo a ogni card.
leva: nessuna
pubblico: sì

## 2026-12-03 · libro-p2p-metodi-corti
frase: Le card del libro P2P sono più ordinate: i metodi stanno su una riga («Satispay, SEPA +1»), negli affari il tempo e la cauzione scendono sotto «Ottimo affare», «⚡ Risponde in fretta» è un segno piccolo nella riga grigia, e sulle card Barattozon i passi stanno sotto la linea tratteggiata, con chi ha pubblicato accanto all'ultimo.
dove: P2P → il libro ordini.
leva: nessuna
pubblico: sì

## 2026-12-03 · vetrina-p2p-corta
frase: Le card degli scambi P2P nella home sono più corte: gli affari si riconoscono dal colore arancio, e la scritta «Ottimo affare» resta nel libro.
dove: home → la fila «Scambi P2P».
leva: nessuna
pubblico: sì

## 2026-12-03 · p2p-vetro-cinema
frase: Di sera le card P2P sono di vetro, senza contorno, nel libro, nella home e in «I miei scambi»; il prezzo «1 BTC adesso» in cima al libro è un vetro lucido che si accende di rosso quando bitcoin scende e di verde quando sale; e davanti ai metodi di pagamento non c'è più l'icona della carta.
dove: P2P → il libro ordini, la home, I miei scambi.
leva: nessuna
pubblico: sì

## 2026-12-04 · vetrina-p2p-dieci
frase: Nella home la fila «Scambi P2P» mostra fino a 10 ordini invece di 6, e il prezzo «1 BTC adesso» è più scuro e contrastato, col colore solo intorno alla linea.
dove: home → la fila «Scambi P2P»; P2P → il libro ordini.
leva: nessuna
pubblico: sì

## 2026-12-04 · p2p-loghi-in-alto
frase: Sulle card P2P le icone in alto a destra, quelle che dicono cosa dai e cosa ricevi, sono un po' più grandi; e in fondo alla card i metodi in USDT o in un'altra moneta si scrivono col solo nome, senza il logo piccolo.
dove: P2P → il libro ordini e I miei scambi.
leva: nessuna
pubblico: sì

## 2026-12-04 · tasto-sbaratto
frase: Alla cassa ora scegli «⚡ Paghi in sats» o «€ Paghi in euro»: in euro compare il tasto nero «$₿aratto» con la cifra accanto, e paghi con bonifico istantaneo, Satispay, Revolut o TWINT mentre chi vende riceve sats.
dove: la scheda di un oggetto → «🔒 Compra in sicurezza» → in fondo alla cassa.
leva: VIA_EURO_SOLO_ADMIN (finché è accesa «Non hai sats?» è solo dei moderatori)
pubblico: no

## 2026-12-04 · messaggi-pulizia
frase: In Ordini → «💬 Messaggi» ora vedi solo le chat dove qualcuno ha scritto davvero, e ognuna ha la sua ✕ per cancellarla: sparisce per te e per l'altra persona, messaggi compresi.
dove: Ordini → «💬 Messaggi» → la ✕ su una chat.
leva: CONTATTA_ATTIVO
pubblico: sì

## 2026-12-04 · p2p-dettaglio-cassetti
frase: Il dettaglio di un ordine P2P è più ordinato: in cima la cifra grande con le pillole del premio, del tempo e della cauzione, e sotto tre cassetti da aprire, «Il conto», «Le regole» e «Come funziona».
dove: P2P → il libro ordini → tocca un ordine.
leva: nessuna
pubblico: sì

## 2026-12-04 · p2p-prezzo-copertina
frase: Il prezzo «1 BTC adesso» in cima al libro P2P ha un vestito nuovo, da film: nero con la luce di un proiettore dall'alto, la cifra grande e la linea del prezzo che attraversa tutta la card, verde se bitcoin sale e rossa se scende.
dove: P2P → il libro ordini, in cima.
leva: nessuna
pubblico: sì

## 2026-12-04 · sbaratto-pagina-semplice
frase: Chi paga un oggetto in euro con $₿aratto ha una pagina dell'ordine tutta sua, in tre passi: ti prepariamo il pagamento, mandi gli euro coi dati che ti diamo, il venditore ti consegna. Niente sats, niente scambio P2P da capire: tutto avviene dietro le quinte.
dove: Ordini → l'ordine pagato con $₿aratto.
leva: VIA_EURO_SOLO_ADMIN (lo Sbaratto è ancora dei moderatori)
pubblico: no

## 2026-12-04 · p2p-barattozon-cassetti
frase: Anche gli ordini Barattozon on-chain hanno il dettaglio nuovo, ordinato: in cima «Ti paga il tuo ordine Amazon» con la cifra grande, sotto i cassetti «Il conto» e «Le regole».
dove: P2P → Vendi BTC → tocca un ordine Barattozon.
leva: nessuna
pubblico: sì

## 2026-12-04 · sbaratto-avvisi-venditore
frase: Se vendi sats nel P2P e li prende chi paga un oggetto in euro con $₿aratto, il bot ti avvisa forte: «blocca i sats adesso, chi compra aspetta te», col tasto «⚡ Blocca». Se dopo dieci minuti la garanzia manca ancora, arriva il secondo avviso.
dove: Telegram, il messaggio del bot quando ti prendono un ordine di vendita.
leva: VIA_EURO_SOLO_ADMIN (lo Sbaratto è ancora dei moderatori)
pubblico: no

## 2026-12-04 · blocco-automatico
frase: Chi vende sats nel P2P col wallet collegato può accendere «⚡ Blocco automatico»: quando qualcuno prende il tuo ordine, la garanzia parte da sola dal wallet, fino a 300 €, senza aprire niente. Funziona con l'app aperta, e chi paga in euro con $₿aratto ti preferisce.
dove: Profilo → wallet collegato → «⚡ Blocco automatico».
leva: P2P_BLOCCO_AUTO (per ora solo i moderatori)
pubblico: no

## 2026-12-04 · sbaratto-pagina-onchain
frase: Anche quando l'oggetto si paga on-chain, chi lo paga in euro con $₿aratto vede la pagina semplice: «Paghi 42 € con $₿aratto» nella card, poi i tre passi coi dati del bonifico. Niente QR on-chain, niente sats.
dove: Ordini → l'ordine on-chain pagato con $₿aratto.
leva: VIA_EURO_SOLO_ADMIN (lo Sbaratto è ancora dei moderatori)
pubblico: no

## 2026-12-04 · x-scambi-onchain
frase: In «I miei scambi» del P2P anche gli scambi on-chain finiti hanno la ✕ in basso a destra, come quelli Lightning: un tocco, «Togli», e la card sparisce dalla lista su tutti i tuoi dispositivi.
dove: P2P → I miei scambi → card on-chain conclusa o annullata.
leva: nessuna
pubblico: sì

## 2026-12-04 · premio-nel-carrello
frase: Se un negozio ti ha dato un premio fedeltà, adesso lo vedi anche nel carrello: «🎀 Premio in omaggio: la borsa · 0 sats». Non lo devi aggiungere tu e non cambia il totale: arriva nel pacco del tuo prossimo ordine lì. E chi ha un negozio, quando sceglie il regalo dalla tendina dei premi fedeltà, vede accanto a ogni articolo il suo prezzo, in euro o in sats come le soglie.
dove: il carrello di quel negozio, e «Controlla il carrello» prima di pagare; Profilo → 🎀 Premi fedeltà.
leva: PREMI_FEDELTA_ATTIVI
pubblico: sì

## 2026-12-04 · miei-annunci-card
frase: «I tuoi annunci» nel Profilo ha le card del mercatino, due per riga: vedi subito foto, prezzo, spedizione (🚚, 🚚 gratis, 🤝), sconti e offerte lampo col tempo che resta («⚡ −20% · 2h 13m»), e le promozioni pagate col loro tempo («In vetrina · 18h 19m», «Mensola · 5g 2h»). Sotto ogni card i tasti Modifica e 🗑, senza aprire l'annuncio.
dove: Profilo → Annunci → I tuoi annunci.
leva: nessuna
pubblico: sì

## 2026-12-04 · distintivi-leggeri
frase: Meno distintivi, ma che dicono qualcosa: da tredici a sei. Restano 🟣 Nostrano, 🛡️ Specchiato, 🌱 Pioniere, ⭐ Stimato, 🚀 Fulmine e 📍 Punto di ritiro. Quelli che arrivavano a tutti al primo giro non si vedono più, e chi li aveva non perde niente. Via anche il titolo «🏪 Bottegaio», che avevano tutti, e ogni distintivo ha un simbolo solo anche come titolo.
dove: Profilo → Livello e recensioni → 🏅 Distintivi e 🎖 Livello e titolo.
leva: nessuna
pubblico: sì

## 2026-12-04 · cerco-senza-login
frase: Sul sito barattolo.store «Cerco» adesso si vede anche senza essere entrati: chi passa dalla vetrina legge cosa cercano le persone e quanto pagano. Per chiedere, offrire o scrivere a chi cerca basta entrare con Telegram o con Nostr.
dove: barattolo.store → Esplora → il riquadro «Cerco» col megafono.
leva: RICHIESTE
pubblico: sì

## 2026-12-04 · salvadanaio
frase: Chi vende sats ha un cassetto nuovo nel Profilo, «🐷 Salvadanaio di vendita»: versa dei sats, sceglie il premio e dove riceve gli euro, e chi paga un oggetto in euro con $₿aratto li prende subito, senza aspettarlo. Quando gli euro arrivano tocca «Ho ricevuto gli euro» dal bot; ha lo 0,1% di sconto sulla commissione e ritira quando vuole.
dove: Profilo → Wallet e incassi → il cassetto «Salvadanaio» (il «Salvadanaio $₿aratto»; fino al 7 dicembre «🐷 Salvadanaio di vendita»); per chi compra, la cassa di un annuncio → «€ Paghi in euro».
leva: SALVADANAIO_ATTIVO (per ora solo i moderatori)
pubblico: no

## 2026-12-04 · avvisi-telegram-in-privato
frase: Se entri con Nostr (anche da Tor) puoi ricevere gli avvisi dei tuoi ordini e scambi anche nella chat del bot Telegram, senza unire gli account: chi tratta con te non vede il tuo Telegram. Tocchi «Collega», scrivi al bot il codice che compare, e da lì arrivano anche lì. Con «Senza dettagli» il bot scrive solo «Novità su Barattolo».
dove: Profilo → 🔔 Avvisi → «✈️ Avvisi anche su Telegram (in privato)».
leva: AVVISI_PRIVATI_ATTIVO
pubblico: sì

## 2026-12-04 · avvisi-dicono-quale-ordine
frase: Gli avvisi dei tuoi ordini del mercatino ora cominciano col titolo dell'oggetto e sotto hanno il tasto «📦 Apri l'ordine»: con più ordini aperti capisci subito di quale parlano, e un tocco ti porta proprio lì. Sul bot, nei messaggi Nostr e in «📬 I tuoi avvisi».
dove: Telegram, i messaggi del bot sugli ordini; Profilo → «🔔 Avvisi» → «📬 I tuoi avvisi».
leva: nessuna
pubblico: sì

## 2026-12-04 · distintivi-medaglie
frase: I distintivi nel Profilo hanno una faccia nuova: in alto le tue medaglie d'oro, sotto quelli che ti mancano, ognuno con quanto ti manca e una barra («Ancora 2 recensioni, con media da 4,5 in su · 3/5»). Tocca una medaglia per sapere cosa vuol dire.
dove: Profilo → Livello e recensioni → 🏅 Distintivi.
leva: nessuna
pubblico: sì

## 2026-12-04 · versato-p2p
frase: Negli scambi P2P on-chain chi mette i sats vede quanto ha versato davvero. Sotto il conto c'è il cassetto «Il tuo deposito»: dentro trovi «Hai versato» e, se hai mandato di più, «In più del dovuto». Quei sats ti tornano sul tuo wallet quando lo scambio si chiude. In fondo c'è il link per guardare il deposito su mempool.
dove: P2P → I miei scambi → lo scambio on-chain → 💰 Importi.
leva: nessuna
pubblico: sì

## 2026-12-04 · prova-tor
frase: Cinque ritocchi nati da una prova da Tor Browser con la chiave Nostr. I link di «📬 I tuoi avvisi» restano sul sito da cui sei entrato, anche .onion. Un avviso resta «Nuovo» finché non lo tocchi. «I tuoi annunci» mostra «📦 1 ordine in corso ›». In Ordini c'è «🙋 Offerte per quello che cerchi». Nella chat P2P una riga rossa avvisa chi compra finché i sats non sono bloccati.
dove: la riga in cima alla home e Profilo → 🔔 Avvisi → 📬 I tuoi avvisi (per chi entra con Nostr); Profilo → Annunci → I tuoi annunci; Ordini; la chat dello scambio P2P.
leva: nessuna
pubblico: sì

## 2026-12-04 · p2p-prezzo-riquadro
frase: Il prezzo «1 BTC adesso» in cima al libro P2P cambia ancora vestito: ora è un riquadro marrone come Offerte e Sconti della home, più basso, con la linea del prezzo che diventa un nastro di luce dorato e un pallino verde se bitcoin sale, rosso se scende.
dove: P2P → il libro ordini, in cima.
leva: nessuna
pubblico: sì

## 2026-12-04 · premio-sats
frase: Hai vinto un premio «In palio» e non vuoi aspettare? Adesso chi regala può scegliere «⚡ Sats, da soli»: versa i sats a Barattolo quando apre l'estrazione, e a estrazione fatta arrivano da soli sul Lightning address di chi vince. Nessuno deve scrivere a nessuno. Se l'estrazione non si fa, i sats tornano a chi li ha messi.
dove: scheda del tuo annuncio → 🎁 Apri un'estrazione (o Vendi → 🎁 Mettere in palio) → ultimo passo, «Come arriva il premio a chi vince».
leva: ESTRAZIONI_PREMIO_SATS
pubblico: sì

## 2026-12-04 · telefono-di-traverso
frase: Gira il telefono e Barattolo si gira con te: in orizzontale la pagina usa tutto lo schermo, gli annunci stanno su più colonne, la ricerca in cima scorre via e l'annuncio mette la foto accanto al prezzo. Dentro Telegram va anche a schermo intero, e torna normale quando rimetti il telefono dritto. Nella Mini App e nel sito, senza fare niente.
dove: ovunque nell'app, col telefono in orizzontale.
leva: nessuna
pubblico: sì

## 2026-12-04 · prova-tor-secondo-giro
frase: Due ritocchi in più dalla prova da Tor. Negli scambi P2P on-chain chi compra legge in chat la riga rossa «⛔ I sats non sono ancora bloccati» finché chi vende non li ha depositati. E a chi entra solo con Nostr i link dei messaggi Nostr aprono il sito di Barattolo, non più Telegram; da Tor Browser la barra propone la stessa pagina sul sito .onion.
dove: la chat dello scambio on-chain; i messaggi Nostr di Barattolo.
leva: nessuna
pubblico: sì

## 2026-12-04 · segna-tutti-letti
frase: In «📬 I tuoi avvisi», quando hai due o più avvisi nuovi, in cima c'è il tasto «✓ Segna tutti come letti»: li segna tutti insieme, senza toccarli uno a uno. Un avviso che arriva dopo resta nuovo.
dove: la riga degli avvisi in cima alla home, o Profilo → 🔔 Avvisi → 📬 I tuoi avvisi (per chi entra con Nostr).
leva: nessuna
pubblico: sì

## 2026-12-04 · punto-a-casa
frase: Se tu e il venditore vi accordate per spedire a un indirizzo invece che al punto di ritiro, ora si cambia dentro l'ordine: tocchi «📦 Preferisco riceverlo a un indirizzo», scrivi l'indirizzo e mandi la richiesta. Vale quando il venditore la accetta, e da lì può spedire con qualunque corriere.
dove: Ordini → l'ordine con il punto di ritiro → «📦 Preferisco riceverlo a un indirizzo»; chi vende la trova in «📦 Spedisci a».
leva: nessuna
pubblico: sì

## 2026-12-04 · bitvero
frase: In «Da scoprire» arriva Bitvero, formazione Bitcoin e self-custody col SeedSigner: tocca la card col loro SeedSigner acceso per la loro pagina, la community e i loro SeedSigner in vendita.
dove: Esplora → «Da scoprire» → la card del SeedSigner (dopo che Andrea pubblica la pagina).
leva: nessuna
pubblico: no

## 2026-12-04 · offerte-p2p-quiete
frase: Ricevi troppe offerte sui tuoi ordini P2P? Sotto il messaggio del bot c'è «🔕 Non avvisarmi delle offerte», e nel Profilo, in Avvisi, la riga «💰 Offerte sui tuoi ordini P2P»: le offerte arrivano lo stesso e le vedi nell'ordine, ma il bot non ti scrive più. E dopo un tuo «Rifiuta», la stessa persona aspetta 6 ore prima di rifarti un'offerta su quell'ordine.
dove: il messaggio del bot «💰 Nuova offerta sul tuo ordine P2P»; Profilo → 🔔 Avvisi → «💰 Offerte sui tuoi ordini P2P».
leva: P2P_OFFERTA_ATTESA_ORE
pubblico: sì

## 2026-12-04 · posta-onchain
frase: Il «Contante per posta» del P2P si scambia solo on-chain, nel deposito 2-di-3, dove i sats non scadono mentre la busta viaggia. Si spedisce solo col servizio di Poste Italiane per denaro e valori, che rimborsa fino a 3.000 €: chi spedisce in altro modo perde la disputa. Chi ha l'indirizzo ha 48 ore per spedire, la busta 7 giorni per arrivare.
dove: P2P → «Pubblica» on-chain → «Altri metodi ▾» → «Contante per posta»; la pagina dello scambio on-chain, riquadro delle regole e «✉️ Ho spedito i contanti»; «Info P2P», voce «Contante per posta».
leva: P2P_POSTA_ATTIVO spenta di serie
pubblico: no

## 2026-12-05 · estrazione-tutti-articoli
frase: «🎁 Apri un'estrazione» adesso c'è su tutti i tuoi annunci, non solo su quelli da un pezzo. Su un servizio, un articolo con più pezzi o uno che arriva dal tuo negozio WooCommerce o Shopify, il tasto apre «Mettere in palio» già compilato con quell'articolo: nasce il premio, e l'annuncio di partenza resta in vendita com'è.
dove: la scheda di un tuo annuncio → «🎁 Apri un'estrazione».
leva: nessuna
pubblico: sì

## 2026-12-05 · biglietto-gratis-o-a-pagamento
frase: Vuoi far pagare i biglietti della tua estrazione? Al passo «Quando si estrae» la prima scelta è il biglietto: «🎟 Gratis» o «⚡ A pagamento», e con «A pagamento» scrivi subito quanti sats. Se vuoi chiudere a un numero di partecipanti col biglietto a pagamento, scegli «⏱ Il primo dei due».
dove: «🎁 Apri un'estrazione» nella scheda del tuo annuncio, o «Vendi» → «🎁 Mettere in palio», passo 3.
leva: ESTRAZIONI_BIGLIETTO_A_PAGAMENTO
pubblico: sì

## 2026-12-05 · avvisi-nostr-semplici
frase: Entri con Nostr e gli avvisi non ti arrivano nella tua app Nostr? Ora Barattolo te lo dice e lo sistema lui: tocchi «🟣 Imposta per me», approvi la firma una volta sola, e gli avvisi arrivano in 0xchat, Amethyst o nella tua app. Con «🟣 Mandami un DM di prova» controlli subito che arrivino.
dove: il cartello «📭» all'apertura (solo se servono); Profilo → 🔔 Avvisi → «🟣 Imposta per me» e «🟣 Mandami un DM di prova».
leva: nessuna
pubblico: sì

## 2026-12-05 · avvisi-col-titolo-ovunque
frase: Con più trattative aperte capisci subito di quale annuncio parla un avviso: adesso il titolo in testa c'è anche nei messaggi nuovi della chat di un ordine, in «💬 Contatta» (su Cerco la tua richiesta), negli avvisi di chi paga in euro con $₿aratto e nel promemoria dei sats da incassare. Al posto del numero dell'ordine, il titolo dell'oggetto.
dove: gli avvisi del bot, i messaggi Nostr e «📬 I tuoi avvisi» nel Profilo.
leva: nessuna
pubblico: sì

## 2026-12-06 · pagina-a-passi-ovunque
frase: Ogni ordine ora si legge come una ricetta: passi numerati, la spunta verde su quelli fatti e un riquadro che dice cosa fare adesso, col tasto dentro. Vale per gli ordini del mercatino (chi compra e chi vende) e per gli scambi P2P, e nella lista «Ordini» e in «I miei scambi» una barra ti dice a che punto sei.
dove: la scheda «Ordini» e la pagina di ogni ordine; nel P2P, «I miei scambi» e la scheda «📋 Passi» di ogni scambio.
leva: nessuna
pubblico: sì

## 2026-12-06 · niente-bitsa
frase: Negli scambi P2P in contanti la zona è solo il posto dell'incontro: ricariche Bitsa, buoni, gift card e codici non si accettano, perché un codice si usa una volta sola e, se qualcosa va storto, nessuno può provare chi ha ragione. Per pagare dal tabacchino c'è Barattozon.
dove: il foglio «Pubblica» del P2P, alla voce «Zona di scambio».
leva: nessuna
pubblico: no

## 2026-12-06 · ordini-messaggi-schede
frase: Nella scheda «Ordini» i due tasti «📦 Ordini» e «💬 Messaggi» ora sono schede fisse in alto: restano visibili mentre scorri, quella dove sei è arancione, e toccando l'altra cambia solo la parte sotto. Dalle chat torni agli ordini con un tocco, senza cercare l'uscita.
dove: la scheda «Ordini» della barra in basso.
leva: nessuna
pubblico: sì

## 2026-12-06 · profilo-pc
frase: Sul computer il Profilo è in ordine: a sinistra la tua scheda e i giorni di fila, a destra i cassetti uno sotto l'altro, come sul telefono. Aprendone uno si allunga solo lui, e Tutorial ed Esci stanno in fondo.
dove: il sito nel browser del computer → Profilo.
leva: nessuna
pubblico: sì

## 2026-12-06 · info-p2p-pc
frase: Sul computer «Info P2P» non è più un muro di testo: a sinistra l'indice dei capitoli, a destra se ne legge uno alla volta.
dove: il P2P nel browser del computer, voce «Info P2P».
leva: nessuna
pubblico: no

## 2026-12-06 · altri-articoli-e-carrello
frase: Nella scheda di un annuncio gli altri articoli dello stesso negozio si vedono subito: un riquadro con quattro foto, quanti sono e le promesse del negozio. Un tocco apre il carrello con tutti i suoi articoli, e «🛒 Aggiungi al carrello» ora sta subito sotto «Acquista».
dove: la scheda di un annuncio, in fondo («Altri articoli del negozio») e nel riquadro verde del pagamento protetto.
leva: nessuna
pubblico: sì

## 2026-12-07 · p2p-reti-onchain
frase: Negli scambi P2P on-chain in USDe o in USDT puoi spuntare più reti nello stesso ordine, come su Lightning: chi prende sceglie la sua alla presa («Su che rete? Scegli la rete.») e a te arriva l'avviso con la rete scelta. Con più reti l'indirizzo dove ricevere le monete lo scrivi nello scambio dopo la presa, sulla rete scelta. Un ordine solo al posto di tre, e il libro più pulito.
dove: il foglio «Pubblica» del P2P on-chain (valuta USDe o USDT, voce delle reti) e la conferma della presa.
leva: nessuna
pubblico: sì

## 2026-12-07 · velo-18
frase: Gli articoli per adulti ora hanno un velo 🔞: nella lista vedi titolo, prezzo e zona, con la foto sfocata e il bollo 18+. Per aprire foto e dettagli confermi una volta sola di avere almeno 18 anni, e non escono nei canali. Chi vende può segnarlo da solo in Vendi con «🔞 Articolo per adulti».
dove: le card del mercatino, la scheda dell'annuncio e il foglio Vendi, sotto la descrizione.
leva: ARTICOLI_ADULTI_VELO
pubblico: no

## 2026-12-07 · vietati-minori
frase: Il velo 🔞 ora copre anche quello che si vende solo ai maggiorenni: alcolici, tabacco e sigarette elettroniche, CBD e softair. Nella lista la card mostra titolo, prezzo e zona, con la foto sfocata e il bollo 18+; per vedere foto e dettagli confermi una volta sola di avere almeno 18 anni. Questi annunci restano nella home e nei canali come gli altri.
dove: le card del mercatino e la scheda dell'annuncio.
leva: ARTICOLI_ADULTI_VELO
pubblico: no

## 2026-12-07 · abbonamento-satispay
frase: Gli abbonamenti ai canali Telegram si possono pagare anche con Satispay, dove il negozio lo accetta: sotto «Acquista» c'è «Paga 25 € con Satispay». Paghi, tocchi «✅ Ho pagato», e quando chi vende conferma il tuo link personale arriva in chat. Promemoria e rinnovo restano quelli di sempre.
dove: la scheda di un annuncio-abbonamento (per ora il negozio AndreAI, «Bitcoin ON»), sotto il riquadro verde di «Acquista».
leva: SATISPAY_ABBONAMENTO
pubblico: no

## 2026-12-07 · p2p-monete-nuove
frase: Nel P2P puoi pagare anche in SOL, BNB, LTC, TRX, DOGE, ZEC e USDC (su Ethereum, Arbitrum, Base o Solana), e gli USDT anche su Solana. Funzionano come ETH: le scegli in cima al foglio «Pubblica», scrivi l'importo nella moneta e l'app controlla l'indirizzo della rete giusta. Ogni moneta ha il suo explorer pubblico, così chi vende vede arrivare il pagamento e in una disputa la prova c'è.
dove: il foglio «Pubblica» del P2P (in cima, la valuta), il libro e la fila della home con le card nuove.
leva: P2P_MONETE_NUOVE_ATTIVO
pubblico: sì

## 2026-12-07 · testa-miei-scambi-compatta
frase: In cima a «I miei scambi» le monete bitcoin ed euro restano grandi, e accanto ci sono «Recenti», «Filtro» e il tasto del tema: la parte ferma in alto è più bassa e vedi più scambi senza scorrere.
dove: il P2P → «I miei scambi».
leva: nessuna
pubblico: no

## 2026-12-07 · dove-ricevi-gli-euro
frase: Nel Profilo c'è «💶 Dove ricevi gli euro»: scrivi una volta il tuo IBAN, il RevTag di Revolut, il numero Satispay o TWINT. Quando vendi sats nel P2P, dopo il blocco il foglio per chi ti paga è già compilato e basta toccare Invia. Restano solo sul tuo telefono.
dove: il Profilo → «Wallet e incassi» → «💶 Dove ricevi gli euro».
leva: nessuna
pubblico: sì

## 2026-12-07 · salvadanaio-onchain
frase: Il salvadanaio di vendita ha anche la parte «₿ On-chain»: chi vende bitcoin on-chain li versa prima, e quando qualcuno paga in euro con $₿aratto un oggetto on-chain partono da lì, dritti al deposito dell'ordine, appena tocca «Ho ricevuto gli euro». Premio e metodi sono quelli del cassetto; fino a 1.000.000 di sats a persona; si ritirano quando si vuole.
dove: Profilo → Wallet e incassi → «$₿aratto Salvadanaio» → «On-chain».
leva: SALVADANAIO_ONCHAIN (per ora solo i moderatori)
pubblico: no

## 2026-12-07 · completa-profilo-fatte
frase: In «Completa il profilo» le voci già fatte restano in fondo con la ✅, per esempio «Dove ricevi on-chain: fatto, lo cambi qui»: un tocco apre il cassetto dove cambiarlo. Quando hai fatto tutto, il riquadro sparisce come prima.
dove: il Profilo → «Completa il profilo».
leva: nessuna
pubblico: no

## 2026-12-07 · scambi-schede
frase: In «I miei scambi» ci sono due schede in alto, «In corso» e «Le tue offerte»: da una parte gli scambi con qualcuno dall'altra parte, dall'altra i tuoi ordini che aspettano nel libro. La pagina si apre da sola su quella che ti serve: «In corso» se hai almeno uno scambio in corso, altrimenti «Le tue offerte». Un'idea di un utente.
dove: il P2P → «I miei scambi».
leva: nessuna
pubblico: sì

## 2026-12-07 · premio-fasce
frase: Negli ordini P2P on-chain a prezzo di mercato puoi mettere un secondo premio sopra una cifra: un ordine solo invece di due. Per esempio da 10 a 999 €, +10% fino a 150 € e +7% sopra. Nel foglio «Pubblica», sotto il premio, tocchi «＋ Premio diverso sopra una cifra». Sopra quella cifra il premio deve convenire di più a chi prende, e chi prende vede nel conto quello della sua cifra.
dove: il foglio «Pubblica» del P2P on-chain (sotto il premio), la card dell'ordine e il conto della presa.
leva: P2P_PREMIO_FASCE
pubblico: sì

## 2026-12-07 · salvadanaio-senza-commissione
frase: Chi vende dal salvadanaio di vendita non paga commissione, e i suoi sats li usa solo $₿aratto. Il cassetto è nuovo, nero col logo $₿aratto: i sats pronti, l'1,5% barrato, le tasche Lightning e On-chain, e il premio che vuoi fino al 10%, anche a fasce («Sopra 150 € il premio è 5 %»). Nel foglio di «Vendi BTC» una riga 💡 lo ricorda.
dove: Profilo → Wallet e incassi → «$₿aratto Salvadanaio»; nel P2P, in cima al foglio per pubblicare un ordine «Vendi BTC».
leva: SALVADANAIO_VENDE_GRATIS accesa di serie (il salvadanaio è per ora solo dei moderatori)
pubblico: no

## 2026-12-07 · sbaratto-articolo
frase: Chi vende può offrire la commissione di $₿aratto anche su un articolo solo: nella scheda dell'annuncio, sotto l'offerta lampo, tocca «$₿aratto: offri la commissione» (così si chiama ora anche il cassetto del Profilo). In home il tasto nero $₿aratto, con sotto «Non hai sats? Paga in euro», spiega in tre passi come comprare in euro e mostra gli articoli con lo sconto.
dove: la scheda del proprio annuncio (sotto «⚡ Lancia un'offerta lampo») e la home sotto «In palio».
leva: SBARATTO_SCONTO_ATTIVO
pubblico: no

## 2026-12-07 · range-monete
frase: Negli scambi P2P, on-chain e Lightning, anche gli ordini in moneta possono avere un minimo e un massimo: per esempio «da 0,01 a 0,3 ETH» o «da 20 a 500 USDC», come gli ordini in euro. Chi prende sceglie quanto mandare e vede il conto di quella cifra. Vale con ETH, Monero, USDe, SOL, BNB, Litecoin, Tron, Dogecoin, Zcash e USDC, e anche col premio diverso sopra una cifra.
dove: il foglio «Pubblica» del P2P, on-chain e Lightning, scelta una moneta («Fino a» e «Da»), la card dell'ordine e «Quanto vuoi scambiare?» di chi prende.
leva: P2P_INTERVALLO_MONETE
pubblico: sì

## 2026-12-07 · sbaratto-usdt
frase: Con $₿aratto ora paghi anche in USDT, su Tron, Ethereum o Solana: in cassa, nella linguetta sopra il tasto nero, scegli € Euro o USDT. Chi vende dal salvadanaio di vendita può ricevere USDT, e in home la linguetta dice «Non hai sats? Paga in euro o USDT».
dove: la cassa di un oggetto (sotto il tasto «$₿aratto»), la pagina dell'ordine («Manda N USDT su …»), il cassetto «Salvadanaio» del Profilo, il «Salvadanaio $₿aratto» («Come ricevi euro o USDT») e la home.
leva: VIA_EURO_USDT
pubblico: no

## 2026-12-07 · screenshot-paycode
frase: Con Barattozon non devi più copiare a mano il PayCode: tocca «📷 Carica lo screenshot del PayCode» e scegli lo screenshot dell'app di Amazon (o del PDF). Il telefono legge da solo importo, PayCode, scadenza e codice a barre e riempie i campi; tu controlli e vai avanti. Lo legge il tuo telefono: l'immagine non parte e non si salva.
dove: il foglio «🧾 Il tuo PayCode Amazon» quando prendi un Barattozon in «Compra BTC», e il foglio «Pubblica» di Barattozon in «Vendi BTC».
leva: BZ_SCREENSHOT_ATTIVO
pubblico: sì

## 2026-12-07 · ton-xrp-hype
frase: Nel P2P si paga anche in GRAM (la moneta di TON, ex Toncoin), XRP e HYPE (solo sulla rete HyperEVM). Con GRAM e XRP il memo o il tag è obbligatorio: chi riceve dice se il suo indirizzo lo vuole, chi paga lo vede in grande col tasto «Copia» e conferma di averlo scritto prima di «Ho inviato». Così nessuno perde i soldi su un exchange.
dove: il foglio «Pubblica» del P2P (valute Gram, XRP e HYPE), il foglio dei recapiti sotto l'indirizzo, la pagina dello scambio di chi paga, on-chain e Lightning.
leva: P2P_GRAM_XRP_HYPE_ATTIVO
pubblico: sì

## 2026-12-07 · ferie-programmate
frase: Le ferie del negozio ora si programmano in anticipo. In «🌴 Negozio in ferie» scegli anche il giorno in cui chiudi: fino ad allora vendi come sempre, chi visita il tuo negozio e i tuoi annunci vede «Dal 20 dicembre al 7 gennaio il negozio è in ferie: se ti serve, ordina entro il 19 dicembre», e quel giorno il negozio si chiude da solo. Il giorno prima il bot te lo ricorda.
dove: Profilo → «Il tuo negozio» → «🌴 Negozio in ferie» (campo «Chiudo il», facoltativo); l'avviso nella scheda degli annunci e in cima alla pagina del negozio.
leva: FERIE_PROGRAMMATE
pubblico: sì

## 2026-12-07 · chat-risposte
frase: Nelle chat di Barattolo adesso puoi rispondere a un messaggio citandolo e lasciare una reazione: tocca il messaggio, scegli 👍 ❤️ 😂 🙏 🔥 ⚡ oppure «↩️ Rispondi». Col tasto 😊 accanto alla graffetta mandi le emoji. Tutto resta cifrato: lo leggete solo voi due.
dove: la chat di uno scambio P2P, di un ordine del mercatino, di uno scambio on-chain e di «💬 Contatta» (tocco sul messaggio, e il 😊 accanto al 📎).
leva: CHAT_RISPOSTE (accesa di serie)
pubblico: no

## 2026-12-07 · amazon-link
frase: Vuoi qualcosa su Amazon e hai dei sats? Quando nel P2P c'è chi paga il PayCode al tabacchino con un buon premio, la barra di ricerca diventa blu Barattozon e ti dice lo sconto. Tocca, scrivi il prezzo e vedi quanto spendi in sats. Poi su Amazon scegli «Paga in contanti» e vendi i tuoi sats a chi paga il PayCode.
dove: la barra di ricerca della home (solo con un'offerta conveniente), il foglio «Quanto ti costa con Barattozon» coi tre passi, e le card di Barattozon in cima al P2P (una per lato).
leva: BZ_AMAZON_ATTIVO
pubblico: sì

## 2026-12-08 · solo-locker
frase: Spedisci solo con InPost o a un punto di ritiro? Adesso lo puoi dire: nel foglio «Vendi», sotto la riga del locker, spunta «Spedisco solo al locker / punto di ritiro». Chi compra potrà scegliere solo un locker o un punto di ritiro in Italia, senza indirizzo e senza estero. E la riga del prezzo ora dice chiaro «📦 A un indirizzo · Italia».
dove: il foglio «Vendi» e «Modifica» (spedizione, sotto la riga «Locker / punto»), la tendina «🚚 Info di spedizione» della scheda, la cassa e i post nei canali.
leva: nessuna
pubblico: sì

## 2026-12-08 · mensola-amati
frase: Nei posti liberi della mensola in home ci sono gli annunci che piacciono di più: quelli che più persone hanno messo nel barattolo 🫙. Chi promuove il suo annuncio sta sempre davanti.
dove: la mensola della home (sotto «Da scoprire»), dopo gli annunci promossi.
leva: MENSOLA_PIU_AMATI (accesa di serie)
pubblico: sì

## 2026-12-08 · conclusi-e-ordini
frase: «I miei scambi» e «Ordini» hanno una veste nuova, uguale. In cima una vetrina col titolo e quanti sono in corso, sotto una barra sempre in vista: nel P2P «In corso», «I tuoi ordini» e «Conclusi», negli Ordini «In corso», «I tuoi annunci» e «Conclusi». In tutte e due «💬 Messaggi» nella vetrina apre le chat. Anche lo Swap ha la sua vetrina. Negli Ordini trovi pure i tuoi scambi Barattozon.
dove: P2P → «I miei scambi»; «Ordini» nella barra in basso (le schede al posto di «Solo attivi» e delle pillole); «Swap».
leva: nessuna
pubblico: sì

## 2026-12-08 · natale
frase: È arrivato il Natale anche su Barattolo 🎄 La ₿ del logo in home ha il berretto di Babbo Natale e in cima alla home scende la neve. Resta fino al 7 gennaio, poi la home torna quella di sempre.
dove: la home, in alto (il marchio «₿arattolo» e la testata con la barra «Cerca»).
leva: NATALE_ATTIVO (accesa di serie, con le date NATALE_DAL e NATALE_AL)
pubblico: sì

## 2026-12-08 · card-profilo-xp
frase: La card col tuo nome nel Profilo è nuova: scura, con un fascio di luce, e più corta («★ 4,9 (28) · 34 scambi conclusi»). Sotto c'è la barra dei tuoi XP: toccala e vedi cosa hai adesso e cosa sblocchi al prossimo livello. La barra la vedi solo tu: gli altri vedono «Lv. 3» accanto al tuo nome, nel negozio, negli annunci e nel P2P.
dove: Profilo, in cima; il negozio di ogni utente; la scheda di un annuncio; il P2P (chi ha pubblicato e l'altra parte).
leva: nessuna
pubblico: sì

## 2026-12-08 · risparmio-sbaratto
frase: Vendi i tuoi sats dal Salvadanaio $₿aratto? Adesso vedi quanto ti ha reso: nel cassetto c'è «Quanto hai guadagnato», in sats con gli euro di oggi sotto, diviso fra quello che hai preso coi premi che hai scelto e la commissione che non hai pagato rispetto al P2P.
dove: il cassetto «Salvadanaio» del Profilo, sotto «Pronti per chi paga in euro».
leva: SALVADANAIO_ATTIVO (per ora solo moderatori, SALVADANAIO_SOLO_ADMIN)
pubblico: no

## 2026-12-08 · togli-estero
frase: Hai tanti annunci e non vuoi spedire all'estero? In «✏️ Modifica più annunci» c'è «🌍 Togli l'estero»: scegli gli annunci, anche tutti insieme, e smettono di spedire all'estero. Il prezzo per l'Italia resta quello di prima, e per 24 ore puoi annullare.
dove: Profilo → «I tuoi annunci» → «✏️ Modifica più annunci».
leva: MODIFICA_MASSIVA_ATTIVA
pubblico: sì

## 2026-12-08 · profilo-cassetti
frase: Il Profilo è più ordinato. Sotto la tua scheda c'è il Podio di Barattolo, e la Classifica Streak si apre toccando i sette giorni. Poi un solo tasto nero $₿aratto: dentro «Quando compri» (in che valuta paghi) e «Quando vendi» («Offri la commissione» e il Salvadanaio). «Annunci» e «Spedizioni e sconti» ora sono un gruppo solo, «Quando vendi».
dove: scheda Profilo: il Podio sotto la tua scheda, il riquadro dei sette giorni, il gruppo nero «$₿aratto» e il gruppo «Quando vendi».
leva: nessuna
pubblico: sì

## 2026-12-08 · premi-fedelta-tutti
frase: Premi fedeltà: se in un negozio hai più premi da riscuotere, adesso arrivano tutti nello stesso pacco, e nel carrello vedi una riga «🎀 Premio in omaggio» per ognuno. E se il negozio cambia le soglie o i regali, i premi che non hai ancora ricevuto seguono la lista nuova.
dove: il carrello di quel negozio e «Controlla il carrello»; la scheda degli articoli e la pagina del negozio; Profilo → 🎀 Premi fedeltà.
leva: PREMI_FEDELTA_ATTIVI
pubblico: sì

## 2026-12-08 · salvadanaio-caselle
frase: Paghi volentieri in USDT? Nel Profilo, in «$₿aratto» → «Paga in euro», ora c'è anche il tasto «USDT»: in cassa parti già in USDT. E nel Salvadanaio $₿aratto i dati per ricevere hanno le loro caselle (intestatario, IBAN, telefono…), già riempite con quelli che hai salvato, e se incolli un indirizzo USDT della rete sbagliata te lo dice subito.
dove: Profilo → $₿aratto → «💶 Paga in euro» e «🐷 Salvadanaio».
leva: VIA_EURO_USDT
pubblico: no

## 2026-12-08 · pagina-sbaratto
frase: $₿aratto ha la sua pagina. Tocca il tasto nero $₿aratto nella home o in cima al Profilo: dentro trovi il Salvadanaio $₿aratto, i tre passi per pagare in euro e «Offri la commissione», tutto in un posto solo.
dove: home → tasto nero $₿aratto; Profilo → tasto nero «$₿aratto» in cima.
leva: nessuna
pubblico: sì

## 2026-12-09 · conto-rete-onchain
frase: Compri un oggetto da chi preferisce ricevere on-chain? Adesso il conto ti dice già quanto costa la rete Bitcoin se paghi on-chain, prima di toccare Paga. In Lightning quella riga non la paghi.
dove: la cassa di un annuncio con «Preferisce ricevere on-chain», sotto «Spedizione».
leva: nessuna
pubblico: no

## 2026-12-09 · foto-doppia
frase: Più sicuri nel P2P: chi usa la stessa foto di un account iscritto prima ora ha la foto nascosta e il bollino «⚠️ Foto uguale a un altro account», e i suoi ordini P2P non possono avere un premio oltre il 3%. Se prendi un suo ordine, resta nella chat dello scambio, non aprire link e libera i sats solo quando vedi gli euro sul tuo conto.
dove: P2P → libro ordini, e «Chi ha pubblicato quest'ordine» nel foglio di un ordine.
leva: FOTO_DOPPIA_ATTIVO
pubblico: sì

## 2026-12-09 · nome-doppio
frase: Più sicuri nel P2P, anche coi nomi: chi si mette il nome di uno dello staff o di un negozio Consigliato ora ha il bollino «⚠️ Nome uguale a un account conosciuto», e i suoi ordini P2P non possono avere un premio oltre il 3%. Se prendi un suo ordine, resta nella chat dello scambio e libera i sats solo quando vedi gli euro sul conto.
dove: P2P → libro ordini, e «Chi ha pubblicato quest'ordine» nel foglio di un ordine.
leva: NOME_DOPPIO_ATTIVO
pubblico: sì

## 2026-12-09 · assistenza-reazioni
frase: Anche nell'Assistenza adesso puoi rispondere a un messaggio citandolo e lasciare una reazione: tocca il messaggio e scegli 👍 ❤️ 😂 🙏 🔥 ⚡ oppure «↩️ Rispondi».
dove: Profilo → Aiuto → «💬 Assistenza» (tocco sul messaggio); per lo staff Amministrazione → «💬 Assistenza clienti».
leva: CHAT_RISPOSTE (accesa di serie)
pubblico: no

## 2026-12-09 · prezzi-chf
frase: Barattolo parla anche svizzero: puoi mettere il prezzo dei tuoi annunci in franchi. Nel modulo Vendi il tasto della valuta passa anche da CHF, e chi è in Svizzera lo trova già pronto. Chi compra vede «45,00 CHF» e paga in sats al cambio del momento, o in franchi con $₿aratto.
dove: Vendi → il tasto della valuta accanto al prezzo («CHF ⇄»).
leva: MERCATINO_CHF_ATTIVO (accesa di serie)
pubblico: no

## 2026-12-09 · incentivi-salvadanaio
frase: Chi vende dal Salvadanaio $₿aratto ora ricompra nel P2P senza commissione, fino a quanto ha venduto: a scambio concluso la commissione torna nel salvadanaio. Il bot avvisa quando c'è chi vuole pagare in euro e i salvadanai sono vuoti; dopo 3 vendite arriva il distintivo 💧 Fornitore di liquidità. Il premio del salvadanaio si sceglie con una barra, da −20% (uno sconto per vendere prima) a +15%.
dove: pagina $₿aratto → salvadanaio; P2P → I miei scambi → dettaglio di uno scambio in cui compri.
leva: SALVADANAIO_RIACQUISTO e SALVADANAIO_AVVISO_DOMANDA accese di serie (il salvadanaio è per ora solo dei moderatori)
pubblico: no

## 2026-12-09 · nav-salvadanaio
frase: Nella barra in basso arriva il maialino $₿aratto: un tocco e sei nella pagina $₿aratto. Lo Swap si sposta nella barra del P2P, e la guida «Info P2P» la trovi nella «i» in alto a destra nel libro ordini.
dove: barra in basso del mercatino (quarta voce) e del P2P (quinta voce); libro P2P → tondo «i» in alto a destra.
leva: nessuna
pubblico: no

## 2026-12-09 · offerta-onchain
frase: Hai fatto un'offerta e il venditore l'ha accettata? Ora la puoi pagare anche on-chain, alla cifra che avete concordato. Lo stesso vale per i codici sconto.
dove: un annuncio con l'offerta accettata → «🔒 Compra in sicurezza» → tasto «On-chain» in cima al foglio del pagamento.
leva: nessuna
pubblico: sì

## 2026-12-09 · tasto-sbaratto-home
frase: In home il tasto $₿aratto sale fra la mensola e «Esplora per categorie», e ti dice subito quanto costa oggi pagare in euro invece che in sats («Oggi +3,2%»). Quando chi vende i sats fa uno sconto diventa verde e lo dice: «Sconto 1,5%», paghi meno che in sats.
dove: home del mercatino, fra la mensola e «Esplora per categorie»; il tocco apre la pagina $₿aratto su «Quando compri».
leva: nessuna
pubblico: no

## 2026-12-09 · carrello-commissione
frase: Sul tasto $₿aratto vedi sempre la commissione di adesso: se il bollino è verde, paghi meno che in sats. Se con altri articoli dello stesso negozio la commissione scende, sotto il tasto compare il filo di luce: porta il pallino in fondo e ti diciamo quanto aggiungere. E con $₿aratto ora paghi anche tutto il carrello di un negozio, in un colpo solo.
dove: cassa di un articolo o del carrello → «Paghi in euro» → tasto $₿aratto; pagina del carrello.
leva: SBARATTO_CONSIGLIO (accesa di serie)
pubblico: no

## 2026-12-09 · carrello-onchain
frase: Il carrello di un negozio ora si paga anche on-chain: un solo pagamento per tutti gli articoli, protetto dal deposito di garanzia 2-di-3. Puoi pagarlo coi tuoi sats o in euro con $₿aratto.
dove: carrello di un negozio → cassa → «🔒 Compra in sicurezza» → tasto «On-chain» in cima al foglio del pagamento.
leva: CARRELLO_ONCHAIN (accesa di serie)
pubblico: no

## 2026-12-10 · carrello-piu-negozi
frase: Con $₿aratto il carrello ora prende articoli fino a 3 negozi diversi: paghi una volta sola, in euro o in USDT, e in «Ordini» trovi un ordine per negozio, ognuno col suo deposito di garanzia. Ogni negozio spedisce il suo pacco allo stesso indirizzo.
dove: scheda di un articolo → «🛒 Aggiungi al carrello» anche da un altro negozio; pagina del carrello, pillole dei negozi; cassa → tasto $₿aratto.
leva: CARRELLO_PIU_NEGOZI (accesa di serie)
pubblico: no

## 2026-12-10 · giorni-spedizione
frase: Quando pubblichi puoi dire fra quanti giorni spedisci: 7, 10, 14, 21 o 30 giorni dal pagamento. Chi compra lo legge prima di pagare, e la data «Da spedire entro» dell'ordine e i promemoria si spostano insieme. Utile se sei in viaggio o se l'oggetto è da preparare.
dove: Vendi → costi di spedizione → «⏳ Spedisco entro»; nella scheda dell'articolo «🚚 Info di spedizione» e nella pagina d'acquisto la riga «⏳ Spedisce entro 10 giorni dal pagamento».
leva: GIORNI_SPEDIZIONE_ANNUNCIO (accesa di serie)
pubblico: sì

## 2026-12-10 · ricarica-tocco
frase: Hai venduto sats dal Salvadanaio $₿aratto? Quando nel P2P c'è un'offerta che con i tuoi euro ti ridà più sats di quelli che hai venduto, il bot te lo dice: un tocco su «🔄 Ricompra», il bonifico, e la commissione te la rendiamo nel salvadanaio.
dove: avviso del bot «🔄 Puoi ricomprare i tuoi sats»; pagina $₿aratto → Salvadanaio → «🔔 Avvisami quando posso ricomprare più sats di quelli che ho venduto».
leva: SALVADANAIO_RICARICA (accesa di serie)
pubblico: no

## 2026-12-10 · sbaratto-crypto
frase: Con $₿aratto ora paghi con tutte le crypto del P2P: USDT, USDC, USDe, ETH, XMR, SOL, BNB, LTC, TRX, DOGE, ZEC, GRAM, XRP e HYPE. In cassa resta l'euro; tocca «Crypto ▾» e scegli la moneta, la più economica è in cima. Chi vende dal salvadanaio può ricevere stablecoin e altcoin, ognuna sulla sua rete.
dove: la cassa di un oggetto (sotto il tasto «$₿aratto», «Crypto ▾»), il Profilo → «Quando compri» → tasto Crypto, il «Salvadanaio $₿aratto» («Come ricevi euro o crypto», cassetti Euro, Stablecoin, Altcoin) e la home («Paga in euro o crypto»).
leva: VIA_EURO_CRYPTO (accesa di serie)
pubblico: no

## 2026-12-10 · salvadanaio-ammessi
frase: Il Salvadanaio $₿aratto si apre a pochi venditori, a posti limitati. Chi viene scelto riceve l'invito dal bot di Barattolo con il tasto «🙋 Mi interessa», e quando lo staff apre il salvadanaio arriva «🐷 Il tuo Salvadanaio $₿aratto è pronto!».
dove: messaggio privato del bot di Barattolo; poi la pagina $₿aratto → Salvadanaio.
leva: nessuna
pubblico: no

## 2026-12-10 · salvadanaio-paracadute
frase: Il 🪂 Paracadute arriva nel Salvadanaio $₿aratto: scegli «Se BTC sale» o «Se BTC scende» (5, 10 o 20%) e, se BTC si muove troppo dal prezzo di quando premi Salva, il salvadanaio smette di vendere. I sats restano tuoi, e riparte da solo quando BTC torna dentro.
dove: pagina $₿aratto → Salvadanaio → sotto «1 Il premio che vuoi», «🪂 Paracadute»; in pausa il riquadro «⏸️ Salvadanaio in pausa» con «▶️ Riparti dal prezzo di oggi», e l'avviso del bot.
leva: SALVADANAIO_PARACADUTE (accesa di serie)
pubblico: no

## 2026-12-10 · compri-vendi-mercatino
frase: Nella pagina $₿aratto le due sezioni dicono chiaro di cosa parlano: «Compri nel mercatino» (un articolo, pagando in euro) e «Vendi nel mercatino» (i tuoi articoli, a chi paga in euro).
dove: pagina $₿aratto, sotto il Salvadanaio: «Compri nel mercatino» coi tre passi e «Vendi nel mercatino» con «🏷 Offri la commissione».
leva: nessuna
pubblico: no

## 2026-12-10 · indirizzo-p2p
frase: Nel Profilo puoi mettere un indirizzo Lightning solo per gli scambi P2P, diverso da quello del negozio: per esempio il negozio con Phoenix (incolli una fattura a ogni vendita) e il P2P sul wallet della tua Bolt Card. Se lo lasci vuoto, il P2P usa quello del negozio come prima.
dove: Profilo → Wallet e incassi → Lightning address, sotto l'indirizzo del negozio: «⚡ Indirizzo per il P2P (facoltativo)».
leva: P2P_INDIRIZZO_SEPARATO (accesa di serie)
pubblico: no

## 2026-12-11 · lista-invitati
frase: Nel cassetto «💌 I tuoi inviti» ora vedi anche chi hai invitato: la lista delle persone arrivate col tuo link o col tuo codice, col nome che mostrano su Barattolo. Tocca un nome e si apre il suo negozio.
dove: Profilo → «💌 I tuoi inviti», sotto «Hai invitato N persone»: «Chi hai invitato».
leva: nessuna
pubblico: no

## 2026-12-11 · ordini-quantita
frase: Nella scheda «Ordini» ogni card dice quanti pezzi hai comprato o venduto («×2»), e un ordine con più oggetti diversi mostra un carrello col numero dei pezzi e «N prodotti» al posto della foto del primo. E se apri un ordine e torni indietro, la lista resta dov'eri.
dove: Ordini → «In corso» e «Conclusi», sulle card degli ordini.
leva: nessuna
pubblico: no

## 2026-12-11 · miei-scambi-conclusi
frase: In «I miei scambi» del P2P la scheda «Conclusi» mostra prima tutti gli scambi conclusi: gli annullati stanno sotto «Mostra gli annullati», e in fondo «Mostra altri» apre anche quelli più vecchi. I conclusi restano in lista un anno. E nella pagina di uno scambio ora trovi il suo numero, da copiare con un tocco se scrivi all'assistenza.
dove: P2P → I miei scambi → Conclusi; dentro uno scambio, in fondo: «Numero dello scambio».
leva: nessuna
pubblico: no

## 2026-12-11 · blocco-p2p
frase: Qualcuno ti fa perdere tempo sui tuoi ordini P2P? Se la stessa persona ha preso due tuoi ordini e tutti e due gli scambi sono saltati, ora puoi bloccarla con «🚫 Blocca»: non vedrà più i tuoi ordini, non potrà prenderli né farti offerte. Il blocco vale solo per te, e lo togli quando vuoi dal Profilo.
dove: P2P → I miei scambi → Annullati → lo scambio → sotto la card di chi aveva preso il tuo ordine (dalla seconda volta saltata); Profilo → Impostazioni → «🚫 Persone bloccate».
leva: P2P_BLOCCO_ATTIVO
pubblico: sì

## 2026-12-11 · segna-disputa
frase: Più sicuri nel P2P: chi è stato bloccato da altre persone e i moderatori hanno segnato (lo propone uno e lo conferma un secondo) ha il bollino «⚠️ Segnalato dai moderatori» sul profilo e accanto al nome negli scambi, e la reputazione che Barattolo pubblica su Nostr per lui scende a 1.
dove: P2P → libro ordini e «Chi ha pubblicato quest'ordine»; il profilo del negozio. Per lo staff: Profilo → Amministrazione → «💬 Scrivi a un utente» e «⚠️ Segnalati».
leva: SEGNALATI_ATTIVO
pubblico: no

## 2026-12-12 · salvadanai-divisi
frase: Pagare in euro con $₿aratto ora funziona anche per gli oggetti più cari: se nessun Salvadanaio $₿aratto ha da solo abbastanza sats, Barattolo ne unisce due e tu paghi in 2 parti, una a ciascuno. I sats passano all'acquisto solo quando sono arrivate tutte e due.
dove: Cassa → tasto $₿aratto («✌️ Paghi in 2 parti»); poi Ordini → l'ordine → «✌️ Perché 2 pagamenti?» e i due riquadri «Parte 1 di 2», «Parte 2 di 2».
leva: SALVADANAIO_DIVISO (accesa di serie)
pubblico: no

## 2026-12-12 · causale-sbaratto
frase: Paghi in euro con $₿aratto e non sai cosa scrivere nella causale? Adesso te lo diciamo noi: fra i dati del bonifico c'è la riga «Causale: Pagamento», col suo «Copia». Una parola semplice, così la tua banca non ha motivo di fermare il bonifico.
dove: Ordini → l'ordine pagato con $₿aratto → «Manda N € a questi dati», ultima riga; e nel messaggio del bot «💶 Manda N €».
leva: nessuna
pubblico: no

## 2026-12-12 · consegna-a-mano
frase: Se hai venduto un oggetto con la spedizione e poi lo consegni di persona, scegli «Consegna a mano» quando segni la consegna: l'ordine dice «Consegnato a mano», e quando chi compra conferma la spedizione torna a lui da sola. A te arrivano i sats degli articoli.
dove: Ordini → l'ordine → «📦 Spedisci» → corriere «Consegna a mano».
leva: nessuna
pubblico: sì

## 2026-12-12 · carrello-chiaro
frase: Nel carrello puoi mettere articoli di negozi diversi, fino a 3, e pagare una volta sola con $₿aratto. Adesso si vede: tocca «＋ Altro negozio» in cima al carrello, scegli un articolo di un altro negozio e tocca «🛒 Aggiungi al carrello». Il tasto c'è anche nei negozi che hanno un articolo solo.
dove: Carrello → «＋ Altro negozio»; scheda dell'articolo → «🛒 Aggiungi al carrello» sotto Acquista.
leva: CARRELLO_PIU_NEGOZI (accesa di serie)
pubblico: no

## 2026-12-12 · premi-a-scelta
frase: I premi fedeltà li scegli tu: alla cassa c'è la casella «🎀 Usa il premio», già spuntata; togli la spunta e il premio resta tuo per un ordine dopo. Se ne hai più di uno, ne usi uno per ordine e scegli quale. E chi vende, in «🏆 I tuoi clienti», vede i premi già riscossi e quelli ancora da riscuotere.
dove: Cassa → «🎀 Usa il premio»; per chi vende: Profilo → Quando vendi → 🎀 Premi fedeltà → «🏆 I tuoi clienti».
leva: PREMI_FEDELTA_ATTIVI (già accesa)
pubblico: sì

## 2026-12-13 · ripubblica-onchain-vista
frase: Gli ordini P2P on-chain dicono se si ripubblicano: sulla card «🔁 Si ripubblica alla scadenza», nella pagina dell'ordine il tasto «Non ripubblicarlo più» e «🔗 Condividi», come su Lightning. E un ordine Barattozon on-chain in «Compra BTC» col «Sì» adesso si ripubblica davvero.
dove: P2P → I miei scambi → il tuo ordine on-chain nel libro.
leva: P2P_RIPUBBLICA (già accesa)
pubblico: no

## 2026-12-13 · payjoin-venditore
frase: Vendi on-chain? Accendi «🔀 PayJoin per chi ti compra»: se chi compra paga con un wallet che lo sa fare (BlueWallet, Sparrow), nella sua transazione entra anche una moneta di Barattolo, e da fuori non si capisce chi ha pagato né quanto. Costa 1.000 sats a vendita, tolti da quello che ricevi, solo se il PayJoin va davvero in rete. Sennò paga normale e non ti togliamo niente.
dove: Profilo → 📥 Come ricevi → «🔀 PayJoin per chi ti compra»; nell'ordine la riga «🔀 PayJoin fatto: −1.000 sats».
leva: PAYJOIN_ATTIVO (spenta oggi in produzione: si riaccende sul VPS)
pubblico: no

## 2026-12-13 · sezioni
frase: Il mercatino si divide in sezioni. Sopra il Market ci sono le linguette B&B, Libri, Motori, Lavoro e Gift card: ognuna apre una pagina tutta sua, con i suoi annunci e il suo «Esplora per…». Case e stanze, libri, mezzi, chi sa fare le cose e i buoni regalo adesso hanno un posto loro.
dove: Esplora → le linguette sopra «Esplora per categorie».
leva: MACRO_SEZIONI (accesa di serie)
pubblico: no

## 2026-12-13 · prestolo
frase: I libri adesso si prestano. Chi prende blocca il valore del libro nel deposito di garanzia, ha 40 giorni per leggerlo e lo rimanda: quando torna, i sats tornano a lui. Se se lo tiene, vanno a chi l'ha prestato.
dove: Libri → «Prendi in prestito»; per prestare: Vendi → «Libri e media» → «📚 Prestalo invece di venderlo».
leva: PRESTOLO_ATTIVO (accesa di serie)
pubblico: no

## 2026-12-13 · prenotazioni-bnb
frase: Nel B&Barattolo adesso si prenota davvero. Scegli le date nel calendario della casa, chiedi, e chi affitta ti risponde entro 24 ore. Poi paghi in sats o in euro con $₿aratto, e i soldi restano nel deposito di garanzia fino a dopo la partenza. Annulli gratis fino a 7 giorni prima. Chi ha una casa o una stanza: in «Vendi» tocca «🏡 Affittare».
dove: Esplora → B&B → una casa → «📅 Scegli le date»; Ordini → «🛏️ Prenotazioni».
leva: PRENOTAZIONI_BNB (accesa di serie)
pubblico: no

## 2026-12-13 · ordini-gruppo
frase: Gli ordini di gruppo. Un negozio raccoglie le prenotazioni dei suoi clienti per un ordine grosso al fornitore: prenoti senza pagare, e se l'ordine parte hai 48 ore per pagare la tua parte, coi soldi nel deposito di garanzia fino al ritiro o alla consegna. Se non c'è un ordine aperto, «🔔 Avvisami al prossimo ordine».
dove: Il negozio → la card «🧺 Ordine di gruppo»; chi vende (abilitato dallo staff): il suo negozio → «🧺 Apri un ordine di gruppo».
leva: ORDINI_GRUPPO_ATTIVO (accesa di serie)
pubblico: no

## 2026-12-13 · brum-brum
frase: Nasce ₿rum ₿rum: le spedizioni a tappe fatte dalla community. Chi fa già una strada in auto o in scooter dichiara la sua tratta e porta i pacchi di Barattolo che passano di lì, incassando in sats la sua parte della spedizione (divisa per km). Ogni passaggio di mano si firma col telefono, e chi compra ritira firmando con la sua chiave.
dove: Profilo → «🚗 ₿rum ₿rum» per fare il driver; nell'ordine a spedizione «🚗 Spedisci con ₿rum ₿rum» per chi vende e «✍️ Ritira con la firma» per chi compra.
leva: BRUM_BRUM_ATTIVO (accesa di serie, per ora solo moderatori: BRUM_BRUM_SOLO_ADMIN)
pubblico: no

## 2026-12-14 · ferie-da-parte
frase: Negozio in ferie? Adesso puoi farti mettere da parte quello che ti interessa. Nella scheda dell'annuncio tocca «📌 Mettimelo da parte» e scegli quanti pezzi: nessuno te li porta via, e quando il negozio riapre hai 48 ore per comprarli.
dove: la scheda di un annuncio di un negozio in ferie → «📌 Mettimelo da parte»; chi vende: Profilo → «🌴 Negozio in ferie» → «Accetta prenotazioni».
leva: FERIE_PRENOTAZIONI (accesa di serie)
pubblico: no

## 2026-12-14 · case-e-soggiorni
frase: Hai una casa o una stanza da affittare? In «Vendi» c'è «🏡 Affittare»: il modulo diventa quello di una casa, con il prezzo a notte, le notti minime e gli ospiti, e l'annuncio va dritto nel B&Barattolo. Le case hanno anche la loro categoria, «Case e soggiorni», separata dai buoni.
dove: Vendi → «Cosa vuoi fare?» → «🏡 Affittare»; Esplora per categorie → «Case e soggiorni».
leva: nessuna
pubblico: no

## 2026-12-14 · video-youtube-descrizione
frase: I video di YouTube adesso si guardano dentro Barattolo! Se nella descrizione di un annuncio c'è il link di un video, sotto compare il riquadro col play: lo tocchi e il video parte lì, senza uscire dall'app.
dove: la scheda di un annuncio con un link YouTube nella descrizione → «▶️ Guarda il video qui».
leva: nessuna
pubblico: no

## 2026-12-14 · tutorial-youtube
frase: Sei nuovo su Barattolo? C'è il video tutorial che spiega tutta l'app in un quarto d'ora, sul canale YouTube di Barattolo: https://youtu.be/L50GY2lDNjo
dove: il riquadro «📣 Le novità di Barattolo» all'apertura → «🎬 Guarda il tutorial»; anche all'ultima tappa del tour di benvenuto.
leva: TUTORIAL_VIDEO_LINK (di serie il video; vuoto = niente tasto) e TUTORIAL_CANALE_POST (dentro Telegram il post fissato 217)
pubblico: no

## 2026-12-14 · plugin-woocommerce
frase: Hai un negozio WooCommerce collegato? Adesso quello che vendi su Barattolo nasce da solo anche sul tuo sito, col nome e l'email che Barattolo chiede alla cassa: il tuo negozio manda le sue email e i biglietti, anche quelli di FooEvents, e scala il magazzino. I soldi restano nel deposito di garanzia come sempre. La chiave del plugin la dà un moderatore: chiedila all'assistenza.
dove: Profilo → «📥 Carica prodotti» → WooCommerce → il tuo negozio → «🧩 Il plugin per il tuo sito».
leva: WOO_PLUGIN (accesa di serie; la chiave la dà un moderatore con /woo @utente)
pubblico: no

## 2026-12-14 · casa-come-booking
frase: Chi affitta una casa adesso può dire com'è fatta: metri quadri, camere, letti, bagni, i servizi (Wi-Fi, cucina, aria condizionata, parcheggio…) e la vista. Chi la guarda li trova nella scheda, come sui siti delle vacanze. E le notti in cui la casa non c'è si chiudono già mentre la pubblichi.
dove: Vendi → «🏡 Affittare» → «Si prenota a notti» → «📅 Giorni in cui la casa non c'è», «🏠 La casa», «✨ Servizi», «🌅 Vista».
leva: PRENOTAZIONI_BNB (con PRENOTAZIONI_BNB_SOLO_ADMIN)
pubblico: no

## 2026-12-14 · dash
frase: Nel P2P e in $₿aratto si paga anche in Dash (DASH). Si sceglie la valuta «Dash» quando pubblichi, l'indirizzo comincia con X o 7 e l'app lo controlla da sola; chi vende verifica l'invio su Blockchair. Con InstantSend il pagamento è bloccato in un paio di secondi, e anche dopo il CoinJoin l'invio resta controllabile.
dove: il foglio «Pubblica» del P2P (valuta Dash), Lightning e on-chain; in $₿aratto la linguetta «Crypto ▾»; la pillola «Dash» negli avvisi dei nuovi ordini.
leva: P2P_DASH_ATTIVO
pubblico: sì

## 2026-12-15 · presta-un-libro
frase: Prestare un libro adesso è una scelta a sé. In Vendi, in «Cosa vuoi fare?», c'è «📚 Prestare un libro», e nei Libri, sotto la categoria, i tasti «Lo vendo | Lo presto». In «Prendi in prestito» c'è il tasto «Presta un libro» per mettere il tuo.
dove: Vendi → «📚 Prestare un libro»; Libri → «Prendi in prestito» → «📚 Presta un libro».
leva: PRESTOLO_ATTIVO (con PRESTOLO_SOLO_ADMIN)
pubblico: no

## 2026-12-15 · bnb-camere-annullo
frase: Chi affitta più camere uguali adesso le mette in un annuncio solo: ogni notte si prenotano finché ne resta una libera, e il prezzo è per camera. E sceglie la sua regola se chi prenota annulla: rimborso intero fino a qualche giorno prima, poi una parte, poi niente. Chi prenota la legge con le date vere prima di pagare.
dove: Vendi → «🏡 Affittare» → «🛏 Camere da affittare», «👥 Ospiti per camera», «↩️ Se chi prenota annulla»; nella scheda della casa e nel calendario.
leva: PRENOTAZIONI_BNB (con PRENOTAZIONI_BNB_SOLO_ADMIN)
pubblico: no

## 2026-12-15 · strade-brum-mappa
frase: Sulla mappa del mercatino adesso ci sono due schede: «📍 Punti», la mappa di sempre col ritiro a mano, e «🛣 Strade», le strade dei driver di ₿rum ₿rum nei prossimi 14 giorni, con la macchinina che le percorre. Tocchi una strada e vedi città e giorni, e con «🛍 Annunci lungo questa strada» trovi le cose che un driver può portarti. Solo città: mai indirizzi né nomi.
dove: Esplora → il tondo della mappa 🗺️ → «🛣 Strade».
leva: BRUM_BRUM_ATTIVO (con BRUM_BRUM_SOLO_ADMIN)
pubblico: sì

## 2026-12-15 · brum-fisso-a-pacco
frase: Chi fa il driver di ₿rum ₿rum adesso può chiedere anche un fisso per ogni pacco, da 0 a 20 €, oltre al minimo al km: copre le soste per uscire dalla strada, ritirare e consegnare. Con 2 € fissi e 3 centesimi al km, 100 km fanno almeno 5 €.
dove: Profilo → «🚗 ₿rum ₿rum» → «➕ Aggiungi una tratta o un viaggio» → «Fisso per ogni pacco».
leva: BRUM_BRUM_ATTIVO (con BRUM_BRUM_SOLO_ADMIN)
pubblico: sì

## 2026-12-16 · etichetta-fibre-pezzo
frase: Nell'etichetta degli alimenti adesso ci sono anche le fibre, e chi vende può mostrare i valori anche per pezzo: la colonna «Per pezzo (120 g)» si calcola da sola dal peso netto. Sotto la tabella c'è posto per una nota, per esempio «Prodotto artigianale: i valori sono medi stimati».
dove: Vendi → «Alimenti e bevande» → «🏷️ Etichetta dell'alimento»; nella pagina dell'annuncio, sezione «Etichetta».
leva: ETICHETTA_ALIMENTI
pubblico: sì

## 2026-12-16 · brum-viaggio-a-mano
frase: Fai un viaggio con date su ₿rum ₿rum e vendi cose a mano? Accendi «🤝 Mostralo sui miei annunci a mano»: i tuoi annunci a mano dicono giorni e città del viaggio, ed escono in «Annunci lungo questa strada». Chi compra paga col deposito di garanzia e il posto lo decidete in chat.
dove: Profilo → «🚗 ₿rum ₿rum» → sotto il tuo viaggio; nella pagina dell'annuncio a mano.
leva: BRUM_BRUM_ATTIVO (con BRUM_BRUM_SOLO_ADMIN)
pubblico: sì

## 2026-12-16 · filtro-come-lo-ricevi
frase: Nel Filtro della vetrina adesso scegli come vuoi ricevere l'articolo: a un indirizzo, al locker o a un punto di ritiro, di persona senza spedizione, o col codice online. Restano solo gli annunci che arrivano così.
dove: Esplora → «Filtro» → «Come lo ricevi».
leva: nessuna
pubblico: sì

## 2026-12-16 · ripubblica-promemoria
frase: Hai scelto «Sì» alla ripubblica e il tuo ordine Lightning è scaduto, ma non hai ancora aperto Barattolo? Dopo 24 ore il bot te lo ricorda una volta, col tasto «🔁 Ripubblica ora»: apri l'app e l'ordine torna nel libro uguale.
dove: Il bot di Barattolo, 24 ore dopo l'avviso della scadenza (fra le 10 e le 22).
leva: P2P_RIPUBBLICA_PROMEMORIA
pubblico: sì

## 2026-12-16 · ebook-autore
frase: Hai scritto un libro? Adesso puoi venderne l'ebook in sats. Nel modulo Vendi scegli Libri e media › «Ebook e PDF», carichi il file EPUB o PDF e spunti «L'ho scritto io». Quando qualcuno paga, Barattolo gli consegna il file da solo, e nessuno lo vede prima di pagare. Solo chi scrive o ha i diritti: gli ebook comprati altrove non si rivendono.
dove: Vendi → «Libri e media» → «Ebook e PDF»; nei Libri la pillola «📖 Ebook»; nell'ordine «📥 Scarica l'ebook».
leva: EBOOK_ATTIVO
pubblico: sì

## 2026-12-16 · canale-col-nodo
frase: Hai un tuo nodo Lightning? Adesso puoi aprire un canale direttamente col nodo di Barattolo: nel Profilo trovi l'indirizzo con 📋 e il QR, e quattro passi. Paghi su Barattolo senza passare da altri nodi, e i sats del canale restano tuoi. Il nostro nodo si raggiunge solo via Tor: attivalo nel tuo wallet.
dove: Profilo → «Wallet e incassi» → «⚡ Apri un canale con Barattolo».
leva: NODO_PUBBLICO_ATTIVO
pubblico: sì

## 2026-12-16 · annulla-swap
frase: Hai preparato uno swap da Lightning a bitcoin e hai cambiato idea? Adesso c'è «✕ Annulla lo swap», sotto la richiesta da pagare: il modulo torna libero per uno swap nuovo. Nessun sats si muove; se l'avevi già pagato, i bitcoin arrivano lo stesso.
dove: Swap → la richiesta Lightning da pagare → «✕ Annulla lo swap».
leva: nessuna
pubblico: sì

## 2026-12-16 · ferie-viaggio-mano
frase: Il negozio è in ferie ma stai girando col camper e la merce te la porti dietro? Se sotto il tuo viaggio ₿rum ₿rum hai acceso «🤝 Mostralo sui miei annunci a mano», i tuoi annunci a mano si comprano lo stesso, solo a mano lungo il viaggio. Le spedizioni restano ferme fino al rientro.
dove: Profilo → «🚗 ₿rum ₿rum» → sotto il tuo viaggio; nella pagina dell'annuncio a mano, «🌴 Il negozio è in ferie: lo compri solo a mano, lungo il viaggio.»
leva: BRUM_BRUM_ATTIVO (con BRUM_BRUM_SOLO_ADMIN)
pubblico: sì

## 2026-12-16 · vetrina-paesi
frase: Barattolo si apre agli altri paesi: in home c'è la pillola 🌍, e la vetrina ti mostra prima gli annunci del tuo paese, poi quelli che spediscono da te, poi tutto il resto. Dal menu scegli «Solo Italia», «Solo Spagna» o «Solo Svizzera». Chi mette un prezzo fisso in sats ora si vede subito: prezzo arancio col lucchetto 🔒.
dove: Home → la pillola «🌍 IT ▾» accanto al logo.
leva: VETRINA_PAESI
pubblico: sì

## 2026-12-16 · modifica-esauriti
frase: Un tuo annuncio è esaurito e vuoi sistemarlo prima di rifornirlo? Adesso anche sugli esauriti trovi la matita per modificarlo, il duplica e il widget. Nel modulo la quantità parte da 0: se la lasci così l'annuncio resta esaurito, se scrivi quanti pezzi hai torna in vendita.
dove: la pagina del tuo annuncio esaurito (icone in alto) e Profilo → «I tuoi annunci» (la ✏️ accanto a «🔄 Rifornisci»).
leva: nessuna
pubblico: sì

## 2026-12-16 · filtro-prezzo-sats
frase: Cerchi chi mette il prezzo in sats e basta? Nel Filtro della vetrina c'è «🔒 Prezzo fisso in sats»: restano solo gli annunci prezzati in sats, niente listini in euro o in franchi.
dove: Home → Filtro → «🔒 Prezzo fisso in sats».
leva: nessuna
pubblico: sì

## 2026-12-17 · ical-bnb
frase: Affitti una casa o una stanza anche sul tuo sito, su Booking o su Airbnb? Collega il calendario: incolla il link iCal e le notti prenotate là si chiudono da sole su Barattolo. E con il link del Calendario di Barattolo fai il contrario, così nessuno prenota due volte la stessa notte.
dove: la tua casa → Modifica → sotto «📅 Giorni in cui la casa non c'è», «🔗 Collega il calendario del tuo sito» e «📤 Calendario di Barattolo».
leva: BNB_ICAL_ATTIVO accesa di serie
pubblico: no

## 2026-12-17 · connettore-prestashop
frase: Hai un negozio PrestaShop? Ora lo colleghi a Barattolo come Shopify e WooCommerce: indirizzo del sito e una chiave del Webservice in sola lettura, e i tuoi prodotti entrano da soli e restano in pari ogni ora, prezzi IVA inclusa, giacenze e foto. I prodotti con combinazioni (taglie, colori) arriveranno in un secondo passo.
dove: Profilo → «📥 Carica prodotti» → «PrestaShop».
leva: nessuna
pubblico: sì

## 2026-12-17 · importa-beb
frase: Hai il mini sito di Bed-and-Breakfast.it? Non riscrivere le tue camere: in Vendi scegli «Affittare», tocca «📥 Importa da beb.it» e incolla il link. Ogni camera arriva nel modulo con titolo, descrizione, foto, ospiti e servizi: tu scrivi il prezzo a notte e pubblichi.
dove: Vendi → «🏡 Affittare» → «📥 Importa da beb.it».
leva: BNB_IMPORTA_BEB_ATTIVO accesa di serie
pubblico: no

## 2026-12-17 · import-store
frase: Vendi già su Etsy? Scarica il file dei tuoi annunci e caricalo su Barattolo: titoli, descrizioni, prezzi e foto entrano tutti insieme, e li controlli prima di pubblicarli. Hai l'annuncio su Vinted o Subito? Incolla il link in Vendi: titolo, zona e categoria li scrive Barattolo, tu aggiungi foto e prezzo.
dove: Profilo → «📥 Carica tanti annunci insieme» → «Porta i tuoi annunci da un altro store»; e Vendi → «🔗 Incolla il link del tuo annuncio Vinted o Subito».
leva: IMPORTA_STORE accesa di serie
pubblico: no

## 2026-12-17 · brum-mappa
frase: La mappa delle strade di ₿rum ₿rum ora ti dice quando passa: tocca una strada e vedi giorno per giorno in quali città arriva, con gli annunci che può portarti. E sulle mappe la pagina scorre col dito: la mappa si muove con due dita.
dove: Mercatino → il tondo 🗺️ → «🛣 Strade»: la lista sotto la mappa, o una strada sulla mappa.
leva: BRUM_BRUM_ATTIVO
pubblico: sì

## 2026-12-17 · bandiera-card
frase: Con «Tutti i paesi», gli annunci che partono da un altro paese hanno la sua bandiera sulla card: 🇪🇸, 🇨🇭 o 🇮🇹. Capisci subito da dove arriva il pacco, nel Market e in tutte le sezioni.
dove: Esplora e le sezioni → la card, accanto al 🚚 o al luogo.
leva: VETRINA_PAESI
pubblico: sì

## 2026-12-17 · sezioni-sats-toggle
frase: Anche nelle sezioni (B&B, Libri, Motori, Lavoro, Gift card) chi mette un prezzo fisso in sats si vede subito: cartellino arancio col lucchetto 🔒. E nella barra di ricerca di ogni sezione ci sono € e ₿ per leggere i prezzi nella valuta che preferisci; gli altri annunci mostrano tutte e due le cifre.
dove: Esplora → una linguetta delle sezioni → la barra di ricerca in cima e le card degli annunci.
leva: MACRO_SEZIONI (accesa di serie, con MACRO_SEZIONI_SOLO_ADMIN)
pubblico: no

## 2026-12-17 · lucchetto-spiega
frase: Hai visto il lucchetto 🔒 che si muove sul prezzo arancio? Toccalo: ti dice che chi vende ha fissato il prezzo in sats, e paghi sempre quella cifra.
dove: Esplora e sezioni → una card col prezzo arancio → il lucchetto.
leva: VETRINA_PAESI
pubblico: sì

## 2026-12-17 · annunci-tradotti
frase: Leggi Barattolo in inglese o in spagnolo? Gli annunci ora arrivano tradotti nella tua lingua: titoli già pronti nelle card, descrizione tradotta appena apri la scheda. Sotto c'è «Vedi l'originale», se vuoi leggere le parole di chi vende.
dove: Esplora → una card → la scheda dell'annuncio, sotto la descrizione.
leva: ANNUNCI_TRADOTTI (conta per chi ha l'inglese o lo spagnolo, per ora solo i moderatori)
pubblico: no

## 2026-12-17 · vendi-ordini-pc
frase: Sul computer «Vendi» è in ordine: a sinistra le foto, ferme mentre scorri, a destra i campi uno sotto l'altro, come sul telefono. E in «Ordini» le card dei tuoi annunci hanno la misura di quelle della vetrina, non più due giganti per riga.
dove: il sito nel browser del computer → «＋ Vendi» e «Ordini» → «I tuoi annunci».
leva: nessuna
pubblico: sì

## 2026-12-17 · xp-a-chi-compra
frase: Da oggi nel mercatino chi compra prende tutti i punti XP dell'affare: 10 più 1 per ogni euro. Chi vende ne prende il 60%. Premiamo chi fa girare i sats.
dove: Profilo → «🎖 Livello e titolo».
leva: nessuna
pubblico: sì

## 2026-12-17 · cure-sbaratto
frase: $₿aratto più chiaro: un messaggio solo quando il pagamento arriva, nella moneta giusta (euro, USDT o crypto), il tasto per annullare prima di mandare i soldi, e chi vende può dire «Li ho ricevuti» anche dopo «Non li vedo». I metodi del salvadanaio si salvano da soli.
dove: Profilo → $₿aratto, e la pagina dell'ordine.
leva: VIA_EURO_SOLO_ADMIN
pubblico: no

## 2026-12-17 · cure-sbaratto-2
frase: $₿aratto, i messaggi del salvadanaio: i promemoria dicono «⏰ Promemoria», e se chi compra si dimentica di toccare «Ho inviato» ti chiediamo noi, prima dell'annullo, se i soldi ti sono arrivati. Quando il salvadanaio resta vuoto te lo diciamo, e chi compra riceve un messaggio in meno.
dove: Profilo → $₿aratto → il salvadanaio, e i messaggi del bot.
leva: VIA_EURO_SOLO_ADMIN
pubblico: no

## 2026-12-17 · cure-sbaratto-3
frase: Il salvadanaio $₿aratto si legge meglio: in alto tutti i tuoi sats, con quelli in vendita e quelli bloccati per gli acquisti in corso, i numeri che scorrono quando cambiano, e il cassetto «Movimenti» con ogni versamento, vendita e ritiro. Chi paga con $₿aratto vede il tempo che scorre.
dove: Profilo → $₿aratto → il salvadanaio, e la pagina dell'ordine.
leva: VIA_EURO_SOLO_ADMIN
pubblico: no

## 2026-12-17 · brum-citta
frase: Compri e vendi nella stessa città? Con ₿rum ₿rum il pacco arriva OGGI: alla cassa scegli «🚗 ₿rum ₿rum · oggi» e una persona di Barattolo che è in giro lo passa a prendere e te lo porta in qualche ora. E se sei dal livello 3 puoi portarle tu: scheda «🏙 In città», premi «🟢 Sono in giro» e le corse vicino a te arrivano a te.
dove: la cassa di un annuncio → Consegna; Profilo → «🚗 ₿rum ₿rum» → «🏙 In città».
leva: BRUM_CITTA_ATTIVO (accesa di serie, aperta a tutti)
pubblico: no

## 2026-12-17 · cure-sbaratto-4
frase: Con $₿aratto dal salvadanaio paghi al centesimo, non più all'euro intero: un oggetto da 2 € costa poco più di 2 €, non 3 €. Se chi vende non vede i soldi, prima ti chiediamo di controllare, e solo alla terza volta decidono i moderatori.
dove: La cassa con $₿aratto e la pagina dell'ordine.
leva: VIA_EURO_SOLO_ADMIN
pubblico: no

## 2026-12-17 · lnurl-incassi
frase: Per incassare da solo ora va bene anche un LNURL per ricevere (lnurl1…), non solo l'indirizzo con la @: lo incolli nel Profilo e i sats arrivano lì quando chi compra conferma. Negli scambi P2P serve ancora l'indirizzo con la @.
dove: Profilo → Wallet e incassi → Lightning address.
leva: nessuna
pubblico: no

## 2026-12-18 · accordo-altro-indirizzo
frase: Hai venduto con consegna al locker ma vi siete accordati in chat per spedire a un altro indirizzo? Ora lo dici tu: quando segni la spedizione con un corriere che il locker non accetta, spunta «Ci siamo accordati in chat» e metti il corriere vero col suo codice. Chi compra viene avvisato e conferma quando arriva, e la spedizione resta tua.
dove: Ordini → l'ordine col punto di ritiro → «Segna come spedito».
leva: nessuna
pubblico: no

## 2026-12-18 · inpost-punti-veri
frase: Comprando con un locker InPost ora non lo scrivi più a mano: cerchi la città o il CAP, tocchi «🔎 Cerca» e scegli il locker vero dall'elenco di InPost. Così un locker che non esiste non passa più, e il pacco parte senza intoppi. E chi vende vede meglio la riga «📮 Locker / punto»: se la lascia vuota, il locker costa come l'indirizzo.
dove: alla cassa, nel passo «Dove?» quando il venditore spedisce con InPost; Vendi → Costo di spedizione.
leva: INPOST_PUNTI_ATTIVO
pubblico: no

## 2026-12-18 · prezzi-persona
frase: Affitti una camera? Ora il prezzo può seguire le persone, come su Bed-and-Breakfast.it: dici quante persone sono comprese nel prezzo a notte, quanto paga una persona sola, il letto aggiunto con lo sconto per neonati e bambini e lo sconto per i soggiorni lunghi. Chi prenota sceglie adulti, bambini e neonati e vede il conto a righe prima di chiedere.
dove: Vendi → 🏡 Affittare → sotto «👥 Ospiti per camera»; il calendario della casa (contatori Adulti, Bambini, Neonati).
leva: BNB_PREZZI_PERSONA_ATTIVO
pubblico: no

## 2026-12-18 · chat-dalle-parole
frase: La chat dei tuoi ordini ora è la stessa sul telefono e sul computer, con tutti i messaggi: le sue chiavi nascono dalle 12 parole del tuo wallet, e Barattolo non la può leggere. Se apri il sito dal computer col solo login Telegram, tocca una volta «🔗 Collega questo browser» e conferma dalla Mini App: il computer riceve solo la chiave delle chat, le 12 parole restano sul telefono.
dove: La chat di un ordine, di uno scambio on-chain o di «💬 Contatta».
leva: nessuna
pubblico: no

## 2026-12-18 · sezioni-mangiare-olistica
frase: Due sezioni nuove sopra il Market. ₿anchetto: cene in casa, corsi di cucina, ristoranti, pizzerie, bar e pub, con le prossime cene in calendario, il prezzo a persona e i posti liberi. ₿enessere: yoga, qigong, meditazione e trattamenti, con l'orario della settimana giorno per giorno. Chi organizza o insegna le pubblica da «Vendi» in un minuto.
dove: le linguette «Mangiare» e «Olistica» in home; Vendi → «🍽️ Organizza una cena» o «🧘 Insegna una disciplina».
leva: SEZIONE_MANGIARE
pubblico: sì

## 2026-12-18 · prenoti-e-paghi-il-posto
frase: Le cene di ₿anchetto e le lezioni di ₿enessere ora si prenotano davvero: tocchi una data, scegli quanti siete e paghi subito in sats. I posti sono contati e i sats restano nel deposito di garanzia finché, dopo, non confermi che è andato tutto bene; sennò, tre giorni dopo, vanno a chi organizza. Annulli con rimborso intero fino al termine della scheda; se la data salta, i soldi tornano a tutti.
dove: la scheda di una cena o di una lezione → «📅 Le prossime date» → «Prenota»; Ordini → «📅 La tua prenotazione».
leva: TURNI_PRENOTA_ATTIVO
pubblico: sì

## 2026-12-18 · bnb-pasti-vincoli
frase: Chi affitta una camera ora dice se la colazione è inclusa o a parte, se si può prenotare la cena (prezzo, menu, cucina) e la tassa di soggiorno. Chi prenota spunta colazione e cena e le paga con la camera; la tassa la vede sempre nel conto e la paga sul posto. Si sceglie anche con quanto anticipo si accettano prenotazioni e fin dove, fino a 24 mesi.
dove: Vendi → «🏡 Affittare» → «🍳 Pasti», «🏛 Tassa di soggiorno», «⏰ Con quanto anticipo…», «📆 Fin dove…»; il calendario della casa.
leva: BNB_PASTI_ATTIVO
pubblico: sì

## 2026-12-18 · ferie-solo-merce
frase: In ferie ma affitti una camera, fai cene o vendi servizi? Ora le ferie fermano solo gli articoli da spedire o da consegnare a mano: prenotazioni del B&B, posti di ₿anchetto e ₿enessere, servizi e digitale si comprano come sempre. E se viaggi con la merce, in «🤝 Cosa porti con te» spunti solo quello che hai con te: si compra a mano lungo la strada.
dove: Profilo → «🌴 Negozio in ferie»; ₿rum ₿rum → sotto il viaggio, «🤝 Cosa porti con te».
leva: nessuna
pubblico: sì

## 2026-12-18 · prenota-un-tavolo
frase: In ₿anchetto ora si prenota anche il tavolo: ristoranti, pizzerie e bar mettono le loro fasce della settimana coi coperti, tu scegli giorno, ora e quanti siete e paghi subito una piccola caparra in sats, che il locale scala dal conto.
dove: ₿anchetto → un ristorante → «🍴 Prenota un tavolo»; chi ha un locale: Vendi → «🍽️ Organizza una cena» → «🍴 Locale» → «🍴 Tavoli da prenotare».
leva: TURNI_PRENOTA_ATTIVO
pubblico: sì

## 2026-12-19 · cancella-ordini-conclusi
frase: Vuoi togliere davvero un vecchio ordine dalla tua lista? Apri un ordine del mercatino concluso da almeno 14 giorni: in fondo c'è «🗑 Cancella per sempre». Sparisce dai tuoi Ordini e non torna più, nemmeno da «mostrali». Vale solo per te: per l'altra persona resta com'è. La ✕ sulla card continua a nasconderlo soltanto.
dove: Ordini → «Conclusi» → apri l'ordine → in fondo «🗑 Cancella per sempre».
leva: CANCELLA_CONCLUSI_ATTIVO
pubblico: sì

## 2026-12-19 · servizi-benessere-casa
frase: Hai una casa o un B&B con sauna, idromassaggio o una sala per lo yoga? Ora li spunti tra i servizi, ognuno con la sua icona, e chi cerca li vede nella scheda.
dove: Vendi → «Case e soggiorni» → «✨ Servizi»; lo stesso in «Modifica».
leva: nessuna
pubblico: sì

## 2026-12-19 · ora-di-fine-e-altre-date
frase: In ₿anchetto ora si vede subito se una cena o un corso ha più date: sotto il giorno, sulla card, c'è «+2 date». E chi organizza non scrive più i minuti: sceglie l'ora d'inizio e l'ora di fine, e la scheda dice «20:00–23:00». Lo stesso per le lezioni di ₿enessere.
dove: ₿anchetto → «Le prossime cene»; Vendi → «🍽️ Organizza una cena» → «🕔 Finisce alle».
leva: TURNI_PRENOTA_ATTIVO
pubblico: sì

## 2026-12-19 · mappa-coi-prezzi
frase: Cerchi una casa o qualcuno che lavori vicino a te? In B&Barattolo e nella ₿ottega ora c'è «🗺️ Mappa»: l'Italia coi prezzi sopra, come su Booking. Tocchi un prezzo e apri l'annuncio; dove ce ne sono tanti vedi «da 60 €» e il tocco ti mostra solo quelli. Il punto sta al centro del comune, mai sull'indirizzo.
dove: B&Barattolo → accanto a «📅 Quando?» → «🗺️ Mappa»; ₿ottega → sotto il campo di ricerca → «🗺️ Mappa».
leva: SEZIONI_MAPPA
pubblico: sì

## 2026-12-21 · magazzino-per-gli-altri
frase: Non hai spazio o tempo per spedire? Ora puoi lasciare la merce da un magazzino di Barattolo: in Vendi scegli «🏬 Dove sta la merce», porti i pezzi, e quando qualcuno compra la spedisce lui. Tu incassi come sempre.
dove: Vendi → «🏬 Dove sta la merce»; chi tiene un magazzino: Profilo → «🏬 Il mio magazzino».
leva: MAGAZZINI_ATTIVO
pubblico: sì

## 2026-12-21 · punti-barattolo-cure
frase: I punti di ritiro di Barattolo sono più sicuri: il punto fotografa il pacco quando arriva, il pacco aspetta 10 giorni (al 7° ti ricordiamo di ritirarlo) e prima di sbloccare i sats ti chiediamo se l'hai ritirato e se è tutto a posto.
dove: Ordini → l'ordine con un punto Barattolo; chi tiene un punto: Profilo → i pacchi in arrivo.
leva: PUNTI_GIACENZA_ATTIVA
pubblico: no

## 2026-12-21 · garanzia-prima-di-prendere
frase: Vuoi vendere i tuoi sats prendendo un ordine «Compra BTC» nel P2P? Prima di prenderlo ora Barattolo ti dice quanto tempo hai per bloccare i sats in garanzia (30 minuti) e cosa succede se non lo fai. Prendilo solo se hai già i sats nel wallet.
dove: Scambi P2P → un ordine «Compra BTC» → «Vendi» → riquadro «🔒 Hai 30 minuti per bloccare i sats».
leva: nessuna
pubblico: sì

## 2026-12-21 · prestito-chiedi-tenerlo
frase: Un libro prestato torna a casa: chi l'ha preso non può più tenerselo da solo. Ora può solo chiedere «🛒 Chiedi di tenerlo», e l'ultima parola è di chi l'ha prestato. E chi presta sceglie la «Cauzione», anche più alta di quanto vale il libro.
dove: Ordini → il libro in prestito → «🛒 Chiedi di tenerlo»; Vendi → «📚 Prestare un libro» → «Cauzione».
leva: PRESTOLO_ATTIVO
pubblico: sì

## 2026-12-22 · sezioni-responsive
frase: Le sezioni (B&Barattolo, Li₿rattolo, ₿enzina, ₿ottega, Gift₿ox, ₿anchetto, ₿enessere) dal computer usano tutta la finestra anche quando è stretta: due annunci per riga invece di una colonna da telefono. E sul telefono i tasti piccoli si prendono più facilmente.
dove: Esplora → una linguetta delle sezioni, dal browser del computer.
leva: nessuna
pubblico: no

## 2026-12-22 · tedesco-francese
frase: Barattolo ora parla anche tedesco e francese: tutta l'app, i messaggi del bot e gli avvisi, più i titoli e le descrizioni degli annunci tradotti in automatico. Tocca la 🌍 in home e scegli 🇩🇪 Deutsch o 🇫🇷 Français.
dove: home → pillola 🌍 → «Lingua» e «Vedi annunci da»; oppure Profilo → «🌐 Lingua».
leva: LINGUA_TEDESCO
pubblico: sì

## 2026-12-22 · sezioni-tablet-e-monitor
frase: Le sezioni di Barattolo ora stanno larghe anche sul tablet (dritto o girato) e nella Mini App di Telegram Desktop, con due o tre annunci per riga; sui monitor grandi la pagina cresce fino a cinque annunci per riga.
dove: Esplora → una linguetta delle sezioni (B&B, Libri, Motori, Lavoro, Gift card, Mangiare, Olistica), da tablet o computer.
leva: nessuna
pubblico: sì

## 2026-12-22 · sbaratto-scontato
frase: Paghi in euro con $₿aratto? Ora vedi subito gli articoli dove chi vende ti sconta la commissione: hanno la scritta «$₿aratto scontato» sotto il prezzo, e in home c'è un tasto che mostra solo quelli. La pagina $₿aratto ora parte da due domande: «Vuoi comprare nel mercatino?» e «Vendi un articolo? Offri la commissione», e in alto dice quanto costa oggi.
dove: home → riquadro «$₿aratto scontato», sotto «Aste» e «In palio»; tasto nero «$₿aratto» → pagina $₿aratto. Chi vende: pagina $₿aratto → «🏷 Vendi un articolo? Offri la commissione».
leva: SBARATTO_SCONTO_ATTIVO
pubblico: sì

## 2026-12-22 · fase2-salvadanaio
frase: Hai sats da vendere? Dalla pagina $₿aratto ti iscrivi alla fase 2 del Salvadanaio $₿aratto: metti i tuoi sats, chi paga in euro li compra da te al premio che scegli tu. La fase 1 è al completo: ti avvisiamo quando tocca a te.
dove: tasto nero «$₿aratto» → pagina $₿aratto → «🐷 Hai sats da vendere? Iscriviti alla fase 2» → «Iscriviti alla fase 2».
leva: nessuna
pubblico: no

## 2026-12-22 · avviso-commissione-sbaratto
frase: Vuoi comprare in euro quando costa meno? Ora $₿aratto ti avvisa quando la commissione scende sotto la percentuale che scegli tu. Puoi farlo per tutte le valute o solo per quelle che usi, per esempio solo euro o solo USDT. Al massimo un messaggio al giorno.
dove: tasto nero «$₿aratto» → pagina $₿aratto → 🔔 «Avvisami quando scende», sotto la commissione di oggi. Anche in Profilo → Avvisi.
leva: SBARATTO_AVVISO_COMMISSIONE accesa di serie
pubblico: sì

## 2026-12-22 · sbaratto-liquidita
frase: Nel Salvadanaio $₿aratto una riga ti dice con che cosa adesso non si può pagare perché nessuno lo accetta, per esempio Monero o Revolut: se lo aggiungi, chi vuole pagare così può comprare da te. E il bot ti avvisa anche quando chi apre la cassa per pagare in euro non trova nessuna offerta.
dove: Pagina $₿aratto, Salvadanaio, «2 Come ricevi euro o crypto», la riga «💡 Adesso mancano…».
leva: nessuna
pubblico: no

## 2026-12-23 · sbaratto-costa-meno
frase: Paghi in euro con $₿aratto? Adesso Barattolo ti propone sempre l'offerta che costa meno, anche di poco: guarda insieme quelle Lightning e quelle on-chain. Se vince l'on-chain spendi meno ma aspetti un po' di più, perché serve la conferma della rete.
dove: un articolo → la cassa → «Non hai sats?» → il tasto «$₿aratto» col bollino della commissione.
leva: nessuna
pubblico: sì

## 2026-12-23 · paracadute-15
frase: Il 🪂 Paracadute ha una scelta in più: 15%, fra 10% e 20%. C'è nel Salvadanaio $₿aratto e negli ordini P2P, sia per «Se BTC sale» sia per «Se BTC scende». Le soglie che hai già scelto restano come sono.
dove: Pagina $₿aratto → Salvadanaio → «Paracadute»; P2P, foglio «Pubblica» → «Paracadute».
leva: nessuna
pubblico: no

## 2026-12-23 · paracadute-prezzo
frase: Nel 🪂 Paracadute del Salvadanaio $₿aratto ora puoi scegliere «A prezzo»: scrivi la cifra sotto cui non vuoi vendere, per esempio 40.000 €, e il salvadanaio si ferma e riparte da solo. Sotto ogni percentuale vedi il prezzo di BTC a cui scatta, e in fondo a quanto vendi col tuo premio.
dove: Pagina $₿aratto → Salvadanaio → «Paracadute» → «A prezzo».
leva: SALVADANAIO_PARACADUTE
pubblico: sì

## 2026-12-23 · sbaratto-onchain-sei-ore
frase: Paghi in euro e vince un'offerta on-chain? Una riga prima di «Continua» ti dice che costa meno, ma può volerci qualche ora. Chi ti vende i bitcoin ha al massimo 6 ore per inviarli: se non lo fa l'ordine si annulla da solo, non hai pagato niente, e per qualche ora la cassa ti propone altri.
dove: un articolo → la cassa → «Non hai sats?» → il tasto «$₿aratto» → la riga sopra «Continua»; poi la pagina del pagamento, sotto «Stiamo preparando il pagamento».
leva: P2P_ONCHAIN_DEPOSITO_COL_TEMPO accesa di serie
pubblico: no

## 2026-12-23 · metodi-in-cassa
frase: Paghi in euro con $₿aratto? Sotto il tasto nero ora trovi un tasto per ogni metodo che ha un'offerta per quella cifra: Revolut, Satispay, bonifico istantaneo. Il più economico è già scelto. Se non ce l'hai tocca il tuo, e il totale si aggiorna.
dove: un articolo → la cassa → «Non hai sats?» → i tasti sotto «$₿aratto»; gli stessi nel foglio che si apre dopo.
leva: nessuna
pubblico: sì

## 2026-12-23 · sconto-carrello
frase: Se chi vende offre lo sconto con $₿aratto, adesso vale anche nel carrello, con uno o più negozi, e quando si paga on-chain. In cassa, pagando in euro, vedi già la cifra scontata. Ogni negozio sconta solo sui suoi articoli e mai più di quanto ha scelto.
dove: carrello → Acquista → «Non hai sats?» → il tasto «$₿aratto».
leva: nessuna
pubblico: sì

## 2026-12-22 · cashback-sbaratto
frase: Al tuo primo acquisto pagato in euro con $₿aratto Barattolo ti dà l'1% in sats, fino a 1.000, una volta sola: i tuoi primi sats. Per prenderli basta un indirizzo Lightning, e se non hai un wallet ti spieghiamo come aprirlo. Hai 30 giorni.
dove: cassa → $₿aratto, la riga 🎁 prima di «Continua»; a ordine concluso, il messaggio del bot e il riquadro «🎁 I tuoi primi sats» in cima alla pagina $₿aratto.
leva: CASHBACK_SBARATTO_ATTIVO spenta di serie
pubblico: no

## 2026-12-22 · magazzino-avvisi
frase: Se la tua merce sta da un magazzino di Barattolo, adesso ti arriva un avviso quando la riceve, coi pezzi contati, e quando te la restituisce. E se un ordine non parte, il promemoria va a chi ha il pacco in mano, con una copia a te.
dove: gli avvisi del bot; Profilo → «🏬 Il mio magazzino» per chi tiene la merce.
leva: MAGAZZINI_ATTIVO
pubblico: sì

## 2026-12-23 · sconto-conto-euro
frase: Quando paghi in euro con $₿aratto, adesso il conto ti mostra anche lo sconto del negozio: il prezzo pieno, quanto ti viene tolto e il totale. Il totale è lo stesso di prima.
dove: cassa → «Non hai sats?» → «Il conto», riga «Sconto».
leva: nessuna
pubblico: no

## 2026-12-23 · ordine-carrello
frase: Quando paghi un carrello con $₿aratto, il carrello si svuota da solo e torni nei tuoi ordini. E nell'ordine trovi l'elenco di tutto quello che hai comprato: foto, quantità, prezzi e premio fedeltà. Se il pagamento salta, gli articoli tornano nel carrello.
dove: carrello → $₿aratto → «Ho inviato gli euro»; poi Ordini → l'ordine → tocca il riquadro in alto.
leva: nessuna
pubblico: sì

## 2026-12-23 · mappa-unica
frase: Una mappa sola per tutto quello che ha un luogo: servizi, oggetti da ritirare a mano e P2P in contanti. Scegli il tipo, il comune, il raggio e la mansione, tocca un segnaposto e apri l'annuncio. I segnaposto stanno al centro del comune, mai a casa di qualcuno.
dove: una delle mappe di Barattolo (ritiro a mano, ₿ottega, contanti del P2P) → «🗺️ Tutto su una mappa sola», oppure barattolo.store/map.
leva: MAPPA_UNICA accesa di serie
pubblico: sì

## 2026-12-23 · mappa-ovunque
frase: La mappa adesso è una sola e la trovi in ogni pagina: tocca «🗺️ Mappa» in Esplora, P2P, Aste, Ordini, $₿aratto, B&Barattolo o ₿ottega. Si apre già su quello che stavi guardando, e con «Tutto» vedi il resto. Poi torni indietro da dove eri partito.
dove: il tondo 🗺️ in Esplora e nel P2P, il tasto «🗺️ Mappa» nelle altre pagine; sul computer anche in alto.
leva: MAPPA_UNICA accesa di serie
pubblico: sì

## 2026-12-24 · giftcard-p2p
frase: Nel P2P la richiesta di una gift card adesso dice «Compra BTC, paghi con una gift card», e nel filtro c'è la voce «Gift card». Quando qualcuno prende l'ordine lo trovi in «I miei scambi», con lo stato e a chi tocca. Toccandolo si apre lo stesso ordine.
dove: P2P → «Compra BTC» e il Filtro; P2P → I miei scambi, schede «In corso» e «Conclusi».
leva: BITPOST_ATTIVO spenta di serie
pubblico: no

## 2026-12-24 · prestito-cauzione
frase: Quando presti un libro la cauzione la scegli tu, fino al doppio di quanto vale il libro: se il libro non torna, va a te. E se stai vendendo un libro, sotto il prezzo trovi il consiglio di prestarlo invece di venderlo.
dove: Vendi → «Libri e media» → sotto il prezzo «Vuoi rivederlo? Puoi prestarlo…» col tasto «📚 Lo presto».
leva: PRESTOLO_SOLO_ADMIN accesa di serie
pubblico: no

## 2026-12-24 · wallet-non-risponde
frase: Nel P2P, se il tuo wallet non risponde quando ti mandiamo i sats, adesso te lo diciamo chiaramente: i sats sono al sicuro e restano tuoi. Puoi riprovare con lo stesso indirizzo in un tocco, e se preferisci una fattura ti spieghiamo come farla.
dove: P2P → I miei scambi → lo scambio, bottone «⚡ Riprova o dai una fattura».
leva: nessuna
pubblico: sì

## 2026-12-25 · foto-nella-modifica
frase: Hai lasciato un feedback e ti sei dimenticato la foto? Adesso, quando lo modifichi, puoi anche aggiungere foto, fino a 3 in tutto. Come prima, si modifica una volta sola ed entro 7 giorni.
dove: Ordini → un ordine concluso → sotto il feedback che hai lasciato, «✏️ Modifica» → «📷 Aggiungi foto».
leva: nessuna
pubblico: sì

## 2026-12-25 · link-in-lingua
frase: Il link a un negozio o a un annuncio si apre nella lingua di chi lo riceve, anche senza entrare. Inglese e spagnolo ora sono di tutti, e chi vende può copiare il link del suo negozio nella lingua che vuole.
dove: Profilo → «Il tuo negozio» → «Copia il link in…»
leva: nessuna
pubblico: sì

## 2026-12-25 · negozio-in-lingua
frase: Metti il link del tuo negozio in un gruppo tedesco o su un sito spagnolo: l'anteprima esce già in quella lingua, e le descrizioni dei tuoi annunci si traducono da sole.
dove: Profilo → «Il tuo negozio» → «Copia il link in…»
leva: nessuna
pubblico: sì

## 2026-12-26 · cassa-meno-cara
frase: $₿aratto ti mostra sempre l'offerta che costa meno, anche dal sito e anche se non hai ancora il wallet on-chain: nasce da solo quando compri.
dove: la cassa di un oggetto, «Non hai sats?».
leva: nessuna
pubblico: no

## 2026-12-26 · avvisi-simplex
frase: Gli avvisi di Barattolo adesso arrivano anche su SimpleX, l'app di messaggi cifrati senza numero di telefono. Funziona anche se usi Tor: inquadri un codice e sei collegato.
dove: Profilo → 🔔 Avvisi → «💬 Avvisi anche su SimpleX» → «Collega».
leva: SIMPLEX_ATTIVO accesa di serie
pubblico: no

## 2026-12-25 · codice-dopo-rimborso
frase: Quando un acquisto digitale viene rimborsato, il codice (o il file) non si legge più dall'ordine. Se l'ordine aveva più codici, restano visibili quelli pagati al venditore.
dove: Ordini, la pagina di un acquisto digitale rimborsato, riquadro «↩️ Contenuto non più disponibile».
leva: nessuna
pubblico: no

## 2026-12-26 · woo-solo-cassa
frase: Hai un negozio WooCommerce? Puoi avere solo $₿aratto nella cassa del tuo sito, senza copiare gli ordini di Barattolo: i tuoi clienti pagano in euro e tu ricevi sats. Scegli tu se mostrarlo sempre o solo se conviene al cliente, e quanta commissione coprire.
dove: Profilo → «📥 Carica prodotti» → WooCommerce → il tuo negozio → «🧩 $₿aratto sul tuo sito»: «Quando mostrarlo» e «Commissione coperta da te», dopo «🔌 Prova il collegamento».
leva: WOO_CASSA (accesa di serie; al negozio la dà un moderatore con /woo @utente cassa)
pubblico: no

## 2026-12-26 · spesa-per-la-piu-bassa
frase: Quando paghi con $₿aratto, la cassa ti dice quanto devi spendere per avere la commissione più bassa e con quale moneta, per esempio «Se spendi da 222 a 399 €: 5,6% in USDT».
dove: Cassa di un articolo o del carrello → «Non hai sats?»: la riga verde sotto il tasto $₿aratto, e l'etichetta «⭐ Commissione più bassa» nella tendina «Con che moneta paghi?».
leva: SBARATTO_CONSIGLIO accesa di serie
pubblico: no

## 2026-12-27 · woo-cassa-onchain
frase: Se hai $₿aratto sul tuo sito WooCommerce, ora funziona anche con gli ordini più grandi: da 50 € in su la cassa usa anche i sats on-chain. Nel riquadro del tuo negozio leggi fino a che cifra è disponibile in quel momento. Nella pagina dei plugin c'è il link alle impostazioni.
dove: Profilo → «Carica prodotti» → WooCommerce, riquadro «🧩 $₿aratto sul tuo sito»; sul sito del negozio, la cassa e la pagina dei plugin (versione 1.1.4).
leva: WOO_CASSA_ONCHAIN accesa di serie
pubblico: no

## 2026-12-27 · compra-senza-account
frase: Ora chi apre il link di un annuncio può comprare senza account: niente Telegram, niente Nostr, niente email. Paga e riceve un link personale per seguire l'ordine. Vale per gli oggetti spediti o ritirati a mano, fino a 100 €.
dove: Dal browser, senza essere entrati: un annuncio → «Acquista» → «Compra senza account» → «Salva il tuo link»; poi la scheda «Ordini».
leva: COMPRA_DA_OSPITE accesa di serie
pubblico: no

## 2026-12-28 · woo-cassa-prezzo
frase: Se hai $₿aratto sul tuo sito WooCommerce, ora i tuoi clienti vedono quanto pagano prima di sceglierlo: la cifra sta accanto a «Paga in euro con $₿aratto», da confrontare col totale dell'ordine.
dove: Sul sito del negozio, nella cassa. Serve il plugin 1.1.5: Profilo → «Carica prodotti» → WooCommerce → «⬇️ Scarica il plugin», poi in WordPress Plugin → Aggiungi nuovo → Carica plugin → «Sostituisci l'attuale con quello caricato». La chiave resta.
leva: nessuna
pubblico: no

## 2026-12-28 · amber-da-tor
frase: Da Tor Browser per Android, che non lascia più aprire le altre app dai link, Barattolo ora dice come arrivare ad Amber per entrare con Nostr.
dove: Entra con Nostr, «📱 Entra con nostrconnect», l'avviso «Non si è aperto nessun firmatario», aperto da Tor Browser per Android.
leva: nessuna
pubblico: no

## 2026-12-28 · ora-italiana
frase: Le ore e i giorni che il bot scrive nei messaggi (appuntamenti per il ritiro, scadenze, chiusura delle estrazioni) ora sono in ora italiana, con l'ora legale d'estate. Prima uscivano un'ora indietro d'inverno e due d'estate.
dove: Negli avvisi del bot: per esempio fissando un ritiro alle 18:30, il messaggio dice «alle 18:30».
leva: ORA_ITALIANA accesa di serie
pubblico: no

## 2026-12-28 · velo-nei-widget
frase: Gli articoli per adulti ora hanno il velo anche nei widget da incollare nei siti: al posto della foto c'è il segno 🔞, titolo e prezzo restano.
dove: Il widget di un annuncio o di un negozio incollato in un sito (dalla scheda del proprio annuncio, icona </>).
leva: nessuna
pubblico: no

## 2026-12-28 · plugin-woocommerce-canone
frase: Il plugin per il tuo sito WooCommerce ora costa 49 € l'anno, pagati in sats: lo chiedi all'assistenza, lo attivi dal Profilo e la chiave compare subito dopo il pagamento. Chi aveva già la chiave non paga. Vale lo stesso prezzo per il plugin intero e per il solo $₿aratto nella cassa del sito.
dove: Profilo → «📥 Carica prodotti» → WooCommerce → il tuo negozio → «Attiva per 49 €».
leva: WOO_PREZZO_EURO (49 di serie; 0 = gratis per tutti)
pubblico: no

## 2026-12-28 · ospite-niente-punti
frase: Un acquisto fatto senza account funziona come sempre, ma non dà recensioni, XP o vendite contate, né a chi compra né a chi vende: così nessuno può gonfiarsi il profilo comprando da sé stesso. Chi ha comprato può collegare Telegram e lasciare il feedback.
dove: Nella pagina di un ordine concluso comprato senza account, al posto di «⭐ Lascia un feedback».
leva: nessuna
pubblico: no

## 2026-12-28 · woo-cassa-da-dieci-euro
frase: Se hai $₿aratto sul tuo sito WooCommerce, ora i sats on-chain valgono già per gli ordini da 10 €, non più da 50: $₿aratto compare molto più spesso alla cassa.
dove: Sul sito del negozio, nella cassa. Da che cifra a che cifra è disponibile adesso: Profilo → «Carica prodotti» → WooCommerce, riquadro «🧩 $₿aratto sul tuo sito». Il plugin non si aggiorna.
leva: WOO_CASSA_ONCHAIN accesa di serie
pubblico: no

## 2026-12-29 · digitale-senza-vendite
frase: Ora puoi vendere codici e buoni con la consegna digitale anche alla tua prima vendita: non servono più vendite già concluse.
dove: In «Vendi», con la spunta «Invio del codice online».
leva: DIGITALE_MIN_VENDITE (0 di serie)
pubblico: no

## 2026-12-29 · woo-copia-iban
frase: Chi paga con $₿aratto su un sito WooCommerce ora copia IBAN, intestatario o numero di telefono con un tocco, e poi tocca «Ho pagato con Satispay» o «Ho pagato con bonifico»: così chi vende i sats sa dove guardare.
dove: Sul sito del negozio, nella pagina dell'ordine. Serve il plugin 1.1.6: Profilo → «Carica prodotti» → WooCommerce → «⬇️ Scarica il plugin», poi in WordPress Plugin → Aggiungi nuovo → Carica plugin.
leva: nessuna
pubblico: no

## 2026-12-29 · plugin-woo-da-soli
frase: Hai un sito WooCommerce? Ora il plugin per incassare sats con $₿aratto lo compri da solo: scrivi l'indirizzo del tuo sito, paghi 49 € l'anno in sats, e la chiave è subito tua. I tuoi clienti pagano in euro.
dove: barattolo.store/plugin-woocommerce, oppure Profilo → «Quando vendi» → «🧩 $₿aratto sul tuo sito».
leva: WOO_ACQUISTO_LIBERO accesa di serie
pubblico: no

## 2026-12-29 · giftcard-deposito-in-attesa
frase: Negli ordini di gift card, appena paghi il deposito l'ordine si presenta come uno scambio on-chain del P2P: il conto, i passi, i sats visti in rete e il link al deposito. Lo vede anche chi vende, e la pagina si aggiorna da sola.
dove: «I miei scambi», card dell'ordine di gift card, e la pagina «🎁 Gift card» dell'ordine.
leva: BITPOST_SOLO_ADMIN accesa di serie
pubblico: no

## 2026-12-29 · giftcard-da-a
frase: Chi pubblica un annuncio di gift card sceglie la fascia da due menu, «Da» (di serie 5 €, o il primo taglio che Bitpost accetta) e «Fino a», e chi compra vede solo i tagli e le quantità che ci stanno.
dove: P2P → «Pubblica» → «🎁 Gift card Shoppy Code»; la card dell'annuncio nel libro.
leva: BITPOST_SOLO_ADMIN accesa di serie
pubblico: no

## 2026-12-29 · plugin-woo-si-aggiorna
frase: Il plugin di Barattolo per WooCommerce ora si aggiorna da WordPress, come gli altri: quando c'è una versione nuova lo vedi in Plugin, tocchi «Aggiorna ora» e la chiave resta al suo posto.
dove: Sul tuo sito, in Plugin. Per averlo si carica lo zip a mano un'ultima volta (versione 1.2.0): Profilo → «Quando vendi» → «🧩 $₿aratto sul tuo sito» → «⬇️ Scarica il plugin».
leva: nessuna
pubblico: no

## 2026-12-29 · locker-amazon
frase: Ora nel mercatino si può scegliere anche un locker Amazon: chi vende ordinando su Amazon lo accende nel Profilo, chi compra lo sceglie alla cassa e trova il codice di ritiro nell'ordine.
dove: Chi vende: Profilo → «📦 Come spedisci» → «Amazon». Chi compra: alla cassa, «Punto di ritiro».
leva: nessuna
pubblico: sì

## 2026-12-26 · sconto-solo-scambio
frase: Nel P2P, quando accetti un'offerta sul tuo ordine, lo sconto vale solo per quello scambio. Il resto dell'ordine, l'ordine ripubblicato e quello che nessuno prende entro 10 minuti tornano al premio che avevi scelto tu. Lo leggi sotto «Accetta», prima di decidere.
dove: P2P → la pagina di un tuo ordine con un'offerta → sotto «Accetta», «Rifiuta», «Un'altra cifra».
leva: P2P_FAI_OFFERTA_SOLO_ADMIN accesa di serie
pubblico: no

## 2026-12-26 · causale-metodi
frase: Negli scambi P2P chi vende può consigliare una causale non solo per il bonifico SEPA, ma anche per Bonifico CH, Revolut, Satispay, PayPal, Wise e TWINT. Chi compra la legge coi dati di pagamento e la copia con un tocco.
dove: scambio P2P → «🤝 I vostri recapiti» → «Causale consigliata (facoltativa)».
leva: nessuna
pubblico: sì

## 2026-12-29 · vm18-alcolici-nitidi
frase: Le foto di vino, birra e liquori ora si vedono normalmente, senza sfocatura. Per aprire l'annuncio si conferma sempre di avere almeno 18 anni.
dove: Mercatino → la card di un annuncio di alcolici in vetrina e nella ricerca.
leva: nessuna
pubblico: sì

## 2026-12-29 · cassa-continua-su-barattolo
frase: Hai pagato con $₿aratto sul sito di un negozio? Ora, se vuoi, porti l'ordine nel tuo account Barattolo: lo ritrovi in «Ordini» con lo stesso numero del negozio. Se non hai un account ne nasce uno al momento, senza email.
dove: Sul sito del negozio, nella pagina dell'ordine, dopo «Ho pagato con …»: «Continua su Barattolo». Poi in Barattolo, scheda «Ordini», «🛍️ Dai siti dei negozi». Serve il plugin 1.2.1.
leva: nessuna
pubblico: no

## 2026-12-29 · giftcard-commissione
frase: Quando chiedi, vendi o compri una gift card vedi la commissione di Bitpost di oggi e la parte di ciascuno prima di confermare; se cambia mentre confermi non nasce niente: vedi le cifre nuove e decidi se confermare di nuovo.
dove: P2P → una card «Gift card» → «Pubblica la richiesta» o «Compra» → il conto in fondo al modulo e la conferma.
leva: BITPOST_ATTIVO spenta di serie
pubblico: no

## 2026-12-30 · xaut
frase: Nel P2P e in $₿aratto si paga anche in XAUT (Tether Gold, l'oro di Tether) su Ethereum. Si sceglie la valuta «XAUT» quando pubblichi, l'indirizzo comincia con 0x e l'app lo controlla; chi vende verifica l'invio su Etherscan.
dove: P2P → «Pubblica» → la valuta in cima; in cassa $₿aratto, «Crypto ▾».
leva: P2P_XAUT_ATTIVO (con P2P_MONETE_NUOVE_ATTIVO)
pubblico: sì

## 2026-12-30 · via-del-pagamento-fuori
frase: Nell'ordine del mercatino leggi subito se i sats sono arrivati on-chain o in Lightning, anche a ordine concluso: la riga sta sotto «Pagamento al venditore», senza aprire niente.
dove: Ordini → un ordine concluso → la riga sotto «✅ Pagamento al venditore».
leva: nessuna
pubblico: no

## 2026-12-30 · voto-appena-liberi
frase: Quando compri nel mercatino puoi lasciare il feedback appena liberi i sats, senza aspettare che chi vende apra Barattolo.
dove: Ordini → l'ordine che hai confermato → il riquadro «Hai confermato ✓».
leva: nessuna
pubblico: sì

## 2026-12-30 · modifica-offerta-p2p
frase: Hai un'offerta nel P2P che nessuno ha ancora preso? Ora la modifichi senza ritirarla a mano: si apre il foglio già pieno, cambi quel che serve e pubblichi. Quella di prima esce dal libro solo in quel momento. Il link cambia: condividi quello nuovo.
dove: P2P → «I miei scambi» → il tuo ordine ancora libero → «✏️ Modifica», sotto «🔗 Condividi».
leva: nessuna
pubblico: sì

## 2026-12-30 · incasso-oltre-i-cinque
frase: Quando incassi una vendita in Lightning e il pagamento scade prima di arrivare al tuo wallet, Barattolo continua a riprovare da solo circa ogni ora, per due giorni. Se metti il Lightning address di un altro wallet, prova subito da lì.
dove: Ordini → la vendita → «💸 In pagamento al venditore»
leva: nessuna
pubblico: no

## 2026-12-30 · ospite-come-gli-altri
frase: Chi compra senza account ora non ha più il tetto di 100 €: compra a qualunque prezzo. E i suoi ordini valgono come tutti gli altri: a ordine concluso chi compra e chi vende possono lasciarsi un feedback, e tutti e due prendono gli XP.
dove: Dal browser, senza essere entrati: un annuncio → «Acquista» → «Compra senza account»; a ordine concluso, nella scheda «Ordini», «⭐ Lascia un feedback».
leva: COMPRA_DA_OSPITE accesa di serie
pubblico: no

## 2026-12-31 · barattolo-podcast
frase: Barattolo Podcast ha la sua sezione: AndreAI e un ospite, uno di fronte all'altro, su Bitcoin, soldi e privacy. Le puntate si guardano dentro Barattolo, e con la campanella il bot ti avvisa quando ne esce una nuova. Volti e voci sono cloni AI.
dove: Esplora → la card del Podcast nella fila grande in cima. Link diretto: barattolo.store/podcast
leva: PODCAST_ATTIVO accesa di serie
pubblico: sì

## 2026-12-31 · guide-su-barattolo-online
frase: «Info P2P» e «Il pagamento protetto» sono più corte: c'è quello che serve mentre compri o scambi. Le guide complete e tutte le novità, mese per mese, stanno su barattolo.online.
dove: Profilo → Aiuto → «📖 Guide e novità»; «Leggi tutto» in «Info P2P» e in «Il pagamento protetto».
leva: nessuna
pubblico: no

## 2026-12-31 · tappo-sul-sito
frase: Sul sito di Barattolo c'è Tappo in basso a destra: tocchi il logo e gli chiedi come funziona, anche senza accesso, e ti porta alla pagina giusta.
dove: Il sito aperto dal browser, logo di Tappo in basso a destra → la chat, i tasti «Vai a…» e «🙋 Scrivi a una persona».
leva: ASSISTENTE_SITO_ATTIVO spenta di serie
pubblico: sì
