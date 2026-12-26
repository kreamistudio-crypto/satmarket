# Guida P2P passo per passo — i testi esatti, per i tutorial video

Studio in sola lettura del 7 ottobre 2026, chiesto da Andrea per scrivere
i testi dei tutorial video del P2P. **Aggiornata lo stesso giorno** coi
testi del cantiere «I testi del P2P che confondevano» (i tredici punti di
«Notato strada facendo», in fondo, sono chiusi) e con gli avvisi
annullo/recapito dell'altra sessione. Letto sul codice di `origin/main` a
`566730c` (`miniapp.html`, `server.py`, `config_esempio.py`), non a
memoria; i valori che vivono FUORI dal codice (config del VPS, settings
del nodo) sono detti come tali, con la fonte.

Come si legge:

- **🧑 Chi** fa il gesto, **📱 Schermo** cosa vede, **⚠️ Storto** cosa può
  andare storto, col messaggio che compare.
- Fra «caporali» c'è il testo ESATTO, come lo scrive il codice. Dove il
  testo ha un pezzo variabile lo scrivo fra parentesi angolari:
  `«<nome>»`, `<cifra>`. Il nome dell'altra persona compare solo dove la
  pagina dello scambio lo mostra; altrimenti il testo dice «Chi vende» /
  «Chi compra».
- **✈️ Telegram** è l'avviso del bot (lo stesso testo va su Nostr a chi
  entra da lì). Arriva solo a chi ha gli avvisi P2P accesi, e MAI a chi
  ha fatto il gesto (tranne la garanzia pagata, che arriva a tutti e
  due: la si paga da un wallet esterno).
- Le parole in grassetto dei messaggi Telegram sono il `<b>` del bot.
- Le cifre in sats l'app le scrive col mezzo spazio fra le migliaia
  («500 000 sats»); gli euro con la virgola («50,00 €»).

Le leve che cambiano quel che si vede (valori al 7 ott 2026; i
tetti in euro al 23 dic 2026):

| Leva | Nel codice | In produzione |
|---|---|---|
| `P2P_ATTIVO` + `P2P_PROVA_IDS` | spento / vuota | acceso per i soli tester fino al lancio del 10 ott |
| `P2P_IN_VETRINA` (card P2P in home) | False | si accende il 10 ott 2026 |
| `fee` del coordinatore (letta viva) | — | 0,03 = 3% in tutto, 1,5% per parte (NODO-MOSTRO) |
| `P2P_COMMISSIONE_PERCENTO` (listino) | 2 | 4 = 2% per parte (PRODUZIONE) |
| `P2P_SCONTO_FEDELTA_PERCENTO` | 0 | 0,5 → 1% per parte a Pionieri e livello 5 (PRODUZIONE) |
| `max_order_amount` del coordinatore | — | 1 300 000 sats dal 5 dic 2026, prima 500 000 (NODO-MOSTRO) |
| `P2P_MAX_EURO` (ordini Lightning) | 0 (spento) | 500 € dal 5 dic 2026, prima 250 € |
| `P2P_ONCHAIN_MAX_EURO` (ordini on-chain) | 999 € | 999 € |
| `P2P_CONTANTI_MAX_EURO` | 250 € | 1000 € nel config del VPS; vale anche il tetto della rete, quindi 500 € in Lightning e 999 € on-chain |
| `BARATTOZON_MIN_EURO` | 25 € | 25 € se il config non dice altro |
| `P2P_CAUZIONE` | False | da guardare nel pannello (il nodo -bar6 la chiede) |
| `expiration_hours` (vita nel libro) | default client 168 h | 168 h = 7 giorni (NODO-MOSTRO) |
| `expiration_seconds` (tempo per passo) | default client 900 s | 900 s = 15 minuti fino al 10 ott 2026, poi 1800 s = 30 minuti (si gira sul nodo: app e avvisi lo leggono da soli, §9) |

Il glossario che i video devono usare, perché è quello dell'app:
**garanzia** (i sats bloccati), **recapito** (dove mandare gli euro),
**coordinatore** (Mostro, che fa girare Barattolo), **libro degli
ordini**, **premio/sconto** (lo scostamento dal prezzo di mercato).

---

## 1. Primo accesso al P2P

### Da dove si entra

1. **La barra in basso, voce «P2P»** (icona ₿).
   - 📱 Prima del lancio (leva spenta, o non sei fra i tester) si apre la
     pagina «Qualcosa di nuovo è in arrivo» / «Stiamo preparando
     qualcosa per i tuoi sats.» col bottone «🔔 Avvisami» (diventa
     «✓ Ti avviseremo»), il conto «Sii il primo» / «1 lo aspetta» /
     «<N> lo aspettano» e la promessa «Un solo messaggio, il giorno
     che arriva.»
   - 📱 Dopo il lancio si apre il **Libro ordini**, già sul lato
     «Compra BTC».
2. **La card in «Da scoprire»** della home: «Scambio P2P: in arrivo il
   10/10/26» fino al 10 ottobre; passata la data col P2P chiuso «in
   arrivo a breve»; col P2P aperto a tutti «Ora disponibile», e porta
   dritta al libro. Prima di «Ora disponibile» porta sempre alla
   pagina «Qualcosa di nuovo è in arrivo», anche ai tester.
3. **La fila «Scambi P2P» nella home** (con `P2P_IN_VETRINA` accesa):
   card con il volto di chi ha pubblicato e all'angolo lo **scudo
   Staff** o la **stellina** (vedi §11). Toccandola:
   - se sei entrato e il P2P vale per te, si apre il dettaglio
     dell'ordine (come dal libro);
   - altrimenti il foglio «Lo scambio P2P»: «Qui compri e vendi sats in
     euro direttamente con un'altra persona: chi compra manda gli euro
     (bonifico, Revolut, contanti…), chi vende manda i sats.» / «Finché
     gli euro non sono arrivati, i sats restano bloccati in un deposito
     di garanzia: chi vende non può riprenderseli a metà strada.» e poi
     «Gli scambi si fanno dall'app di Barattolo su Telegram.» col bottone
     «Apri Barattolo su Telegram», oppure «Per te non è ancora aperto:
     arriva a breve.» con «Ho capito».
   - La fila si spegne dal Profilo: «🔁 Scambi P2P nella home» —
     «Attivo» / «Spento».
4. **Il canale Telegram «Barattolo Vetrina»**: ogni ordine pubblicato
   esce come post «🔁 **Compra BTC su Barattolo**» (o «Vende BTC»), «💶
   <cifra> €», «🏷️ <premio>» (solo Barattozon), «💳 <metodo>» (il
   contanti di persona: «💵 Contanti», anche accanto ad altri), «📍
   <zona>» (solo in contanti, se c'è), «🔒 Sats
   bloccati in un deposito di garanzia fino allo scambio», il link «🫙
   Apri lo Scambio P2P su Barattolo», la firma di chi l'ha pubblicato e
   «#p2p #barattolo».
5. L'indirizzo diretto `barattolo.store/p2p`.

### Dentro il P2P: la barra cambia

📱 Nel P2P la barra in basso diventa: **«Libro ordini»**, il **+**
tondo al centro, **«I miei scambi»** (col pallino quando qualcosa tocca
a te), **«Info P2P»**. In cima al libro i due lati **«Compra BTC»**
(verde) e **«Vendi BTC»** (rosso), con il logo che scuote, e il
banner della fee (vedi §12). Fuori dal libro il + diventa grigio e
riporta al libro su «Compra BTC».

### Il tour della prima volta

🧑 Parte da solo la prima volta che si apre il libro.
📱 Sei cartoline, coi bottoni «Salta» e «Avanti»:

1. «Qui scambi bitcoin ed euro direttamente con altre persone. Tu
   scegli quanto, come e a che prezzo.»
2. «Chi vende blocca i sats prima che tu paghi. Nessuno può scappare con
   i soldi: si sbloccano solo a scambio concluso.»
3. «SEPA, Revolut, Satispay, contanti — e con Barattozon i tuoi contanti
   dal tabaccaio diventano sats.»
4. «I recapiti e la chat restano fra voi due, cifrati. Barattolo non li
   legge, e a fine scambio la chat si cancella.»
5. «Chi è onesto nel mercatino è onesto anche qui: la reputazione è una
   sola. Guarda le stelle prima di scambiare.»
6. (col marchio Barattozon) «Con Barattozon chi vende sats prepara il
   suo ordine Amazon da pagare in contanti alla cassa e ti passa il
   PayCode. Tu paghi quel PayCode dal tabaccaio, e i sats in garanzia
   si sbloccano verso di te.»

Il finale: per un attimo «Controllo il tuo account…», poi una di queste:

- Pioniere: «Sei un Pioniere!», la cifra grande «1%», «In beta la tua
  fee P2P è dell'1% invece dell'1,5%».
- Livello 5: «Sei al livello 5!» con la stessa cifra e la stessa nota.
- Tutti gli altri: «In beta la fee P2P è dell'1,5% per parte» e sotto
  «Dal livello 5 avrai uno sconto dello 0,5%».
- Senza fee letta: «La fee P2P la trovi nel conto dello scambio»; a fee
  zero: «In questo momento lo scambio non ha commissione».

Subito dopo, il **giro guidato** (sette fumetti che indicano le cose
vere sullo schermo, si salta come il tour):

1. su «Compra BTC»: «Vuoi **comprare** bitcoin? Parti da qui.»
2. su una card (se il libro è vuoto, una card finta con l'etichetta
   «Esempio»): «Qui trovi chi è disposto a venderti bitcoin. Tocca una
   card per vederla e prenderla.»
3. sul +: «Non trovi l'affare giusto? Pubblica qui il tuo annuncio e
   aspetta chi lo prende.»
4. su «Vendi BTC»: «Vuoi **vendere** bitcoin? Da qui.»
5. su una card: «Qui ci sono gli annunci di chi vuole comprare i tuoi
   bitcoin.»
6. sul +: «Pubblica il tuo annuncio di vendita e aspetta che qualcuno lo
   prenda.»
7. sul logo Barattozon sotto il +: «**Barattozon**: ti pagano in
   contanti l'ordine Amazon, tu dai i sats. Trascina il + giù.» (qui il
   + si può trascinare davvero).

### Telegram o Nostr: chi sei, qui dentro

- **Da Telegram** 🧑 non c'è niente da creare: il **profilo di
  scambio** lo ricava il server dal tuo account, ed è lo stesso dal bot,
  dal sito e dall'app. 📱 Lo si guarda da «🔐 Il patto sui tuoi dati, per
  intero» (fondo di «Info P2P») → «👤 Il tuo profilo di scambio»: foglio
  «👤 Il tuo profilo di scambio» con «Profilo attivo dal <data>.», la
  riga dei tuoi numeri (dal 10 ott 2026) «✅ **3** scambi P2P completati»
  (le parole intere dal 13 ott 2026: «✅ **1** scambio P2P completato») e,
  solo da due in su negli ultimi 90 giorni, «· ⚠️ **2 non completati**
  negli ultimi 90 giorni» (il primo si tollera e non si scrive),
  «Questo profilo **torna da solo** ogni volta che entri, su qualunque
  dispositivo: non c'è niente da salvare. Il codice segreto serve solo
  se vuoi portarlo fuori da Barattolo.», i bottoni «🔑 Mostra il codice
  segreto» (poi «📋 Copia il codice segreto», «✓ L'ho salvato») e «🗑
  Dimentica il profilo su questo dispositivo» (per un account nato su
  Nostr, dal 13 ott 2026: «🗑 Dimentica il profilo», e la domanda dice
  «Il profilo di scambio sparisce da questo dispositivo, e la sua copia
  cifrata viene tolta dai relay: su un altro dispositivo non tornerà più
  da solo.»; a chi è entrato con la nsec: «…viene tolta dai relay. È
  legato alla tua chiave Nostr: se rientri con quella, rinasce uguale e
  la copia torna sui relay.»). Dopo, nel foglio: «Tolgo la copia cifrata
  dai relay…», poi «✓ Copia cifrata tolta dai relay (3 su 3).» oppure
  «⚠️ Copia cifrata tolta da 2 relay su 3: 1 non risponde.» (o «su 1 c'è
  ancora, sempre cifrata») col bottone «🔁 Riprova a toglierla dai
  relay»; senza firmatario: «Per togliere la copia cifrata dai relay
  serve la tua chiave: entra con l'estensione, il bunker o la nsec e
  riprova.» Prima del primo scambio:
  «Non hai ancora un profilo di scambio: nasce da solo al primo scambio,
  legato al tuo account, e le recensioni che guadagni restano attaccate
  a lui.»
- **Dal sito senza essere entrato** 🧑 tocca una card o il +.
  📱 Foglio «🫙 Ti aspettiamo su Telegram» con «Per scambiare sats in
  euro con altre persone serve un account: il tuo profilo di scambio
  nasce qui dentro, e i sats restano custoditi in garanzia fino alla
  fine dello scambio.», il bottone per il bot e «…o entra con Nostr».
  Dall'indirizzo .onion: «🧅 Entra con la tua chiave» e «Entra con
  Nostr».
- **Con una chiave Nostr, il profilo di scambio** (12 ott 2026) 🧑 una
  npub, un profilo, comunque entri: al login si cerca prima la copia
  cifrata sui tuoi relay; se non c'è, con la **nsec** il profilo si
  ricava dalla tua chiave qui nel browser e la copia parte, col
  **bunker** o con l'**estensione** nasce e la copia parte. 📱 Nel foglio
  del profilo, entrando con la nsec: «Questo profilo è legato alla **tua
  chiave Nostr**, che non viene mai inviata: una copia cifrata sta sui
  tuoi relay, così **torna da solo** comunque tu entri — nsec, bunker o
  estensione. Il codice segreto serve solo se vuoi portarlo fuori da
  Barattolo.» (anche quando il profilo è nato col bunker e la nsec lo ha
  ritrovato dalla copia: il testo vale per tutt'e due) Se un browser ha un profilo suo con una
  storia e l'account ne ha un altro sui relay: «Questo profilo è nato su
  **questo dispositivo**, e il tuo account ne ha un altro — quello che usi
  altrove. Gli scambi e le recensioni restano attaccati al profilo con cui
  li hai fatti.» col bottone «🔁 Usa il profilo del tuo account» (che
  aspetta la fine degli scambi aperti: «Hai uno scambio ancora aperto:
  finiscilo prima di cambiare profilo»). Per tutti, la riga della copia
  sui relay: «✓ Una **copia cifrata** del profilo sta sui tuoi relay Nostr
  (dal <data>): la apre solo la tua chiave. Entrando con la stessa
  chiave, da qualunque browser, torna da sola.» — o, se non è riuscita,
  «⚠️ Non siamo riusciti a mettere una copia cifrata del profilo sui
  tuoi relay: riproviamo al prossimo scambio. Intanto salva il codice
  segreto.» / «⚠️ Il tuo firmatario non ha concesso di cifrare una copia
  del profilo sui relay: salva il codice segreto, o concedi il permesso e
  riprova.» / «Nessun firmatario automatico (estensione o bunker) con cui
  cifrare una copia del profilo sui relay: salva il codice segreto.», col
  bottone «🔁 Riprova la copia sui relay». Fuori da Telegram la prima
  riga dice «Vale in questo browser. ⚠️ Con Tor Browser o la navigazione
  privata la memoria del browser si svuota alla chiusura, e con lei il
  profilo e gli scambi aperti.» (non per un profilo che torna da solo).
  Se NESSUNA delle due strade ti copre, alla PRIMA presa si apre il
  foglio «🔑 Metti al sicuro il profilo di scambio»: «Le chiavi dei tuoi
  scambi vivono **solo in questo browser**…», «⚠️ Con Tor Browser o la
  navigazione privata la memoria del browser si svuota **a ogni
  chiusura**.» (su Tor: «Sei su Tor Browser: …»), il codice segreto con
  👁, «📋 Copia il codice segreto», «✓ L'ho salvato, vai avanti» e «Non
  ora» (toast «Presa rimandata: prima metti al sicuro il profilo di
  scambio»). Su Tor, sopra il libro: «🧅 Su Tor Browser la memoria si
  svuota a ogni chiusura, e con lei le chiavi dei tuoi scambi: entra
  sempre con la stessa chiave Nostr, o salva il codice segreto del
  profilo da «I tuoi dati».»
- **Con una chiave Nostr** 🧑 dal 12 ott 2026 quando PRENDI un ordine
  sei riconosciuto dall'altra persona come chi entra da Telegram: vede il
  tuo profilo e potete recensirvi. Non c'è un interruttore: per restare
  anonimo si entra con una chiave Nostr nuova. Chi scambia da un'altra
  app Mostro legge «L'altra persona scambia da un'altra app, non da
  Barattolo: qui non ha un profilo…»; sugli scambi di prima del 12 ott
  «L'altra persona è su Barattolo ma resta anonima: lo scambio è di
  prima del 12 ottobre 2026…»; finché il coordinatore non ha detto chi
  è: «Chi è l'altra persona non lo sappiamo ancora…». Nessun avviso al
  login: la regola sta nel patto «I tuoi dati» («Negli scambi l'altra persona vede il tuo profilo Barattolo: il nome e la foto che hai scelto, le recensioni, il livello, da quanto sei iscritto, gli scambi completati e non completati e, se li hai, il tuo @username Telegram e la tua chiave Nostr (npub), così potete scrivervi. Non vede mai il tuo numero di telefono, da dove ti colleghi, i tuoi recapiti né cosa hai comprato. Se vuoi scambiare senza profilo, entra con una chiave Nostr nuova.»).
- **Gli avvisi**, per tutti, nel cassetto «🔔 Avvisi»: «⚡ Avvisi sugli
  scambi P2P» — «Quando il tuo ordine viene preso, quando lo scambio si
  chiude e quando tocca a te. Spenti, non ti scriviamo nulla dello
  scambio.» — «Attivi» / «Spenti». Toast: «⚡ Avvisi sugli scambi
  attivi» / «Avvisi sugli scambi spenti: non ti scriviamo più».

### Il wallet Lightning

Il P2P non ha un wallet suo: serve un **wallet Lightning esterno**.

- **Per bloccare i sats (chi vende) o la cauzione (chi prende in
  contanti)**: si paga una «richiesta» dal proprio wallet. 📱 Il foglio
  ha il QR, la richiesta scritta, la scadenza col bottone «⚡ Apri nel
  wallet» e «📋 Copia la richiesta» (toast «Richiesta di pagamento
  copiata 📋»). Si chiude da solo quando il pagamento arriva: «non c'è
  niente da confermare».
- **Per ricevere i sats (chi compra)**: l'app consiglia l'**indirizzo
  Lightning** (quello con la @), oppure una fattura. Se nel Profilo hai
  salvato l'indirizzo degli incassi compare «⚡ Usa l'indirizzo dei
  tuoi incassi: <indirizzo>». Se hai collegato un wallet (NWC) che sa
  fare fatture, la fattura la chiede l'app da sola: «⚡ Chiedo la
  fattura al wallet…» → «⚡ Fattura fatta dal wallet e inviata ✅».
- ⚠️ **Wallet of Satoshi**: il suo indirizzo non passa la verifica.
  📱 «⚠️ Il tuo indirizzo Wallet of Satoshi qui non funziona: incolla una
  fattura dal tuo wallet.» (La fattura di Wallet of Satoshi passa: non
  passa solo il suo indirizzo.) È l'unico avviso su Wallet of Satoshi
  che vede: la riga generica dei due fogli, in quel caso, non compare.
  La stessa riga, col nome del suo wallet, la legge chi ha salvato
  l'indirizzo di un altro servizio che si sa che non passa: 📱 «⚠️ Il
  tuo indirizzo <nome del wallet> qui non funziona: incolla una fattura
  dal tuo wallet.»
- ⚠️ **Un indirizzo che il servizio di scambio non riesce a
  verificare** (può capitare con qualunque wallet, anche se
  l'indirizzo è giusto): 📱 «Non sono riuscito a verificare questo
  indirizzo: usa una fattura del tuo wallet.» Se era l'indirizzo dei
  tuoi incassi, per quello scambio la scorciatoia sparisce e al suo
  posto c'è 📱 «⚠️ Il tuo indirizzo <indirizzo> qui non è passato:
  incolla una fattura dal tuo wallet.»

⚠️ Storto all'ingresso: «Nel demo si guarda soltanto: gli scambi veri
vivono nell'app 🔁»; «Rete assente: riprova»; «Non ci sono riuscito,
riprova».

---

## 2. Comprare BTC

### 2a. Il libro, lato «Compra BTC»

🧑 Chi compra tocca «Compra BTC» (è già lì all'ingresso).
📱 Ogni card dice, dall'alto:

- «Invia 50 €» (la cifra grande) e «Ricevi ≈ 72 000 sats» (la ≈ dice
  che è una stima al cambio di adesso; senza ≈ se i sats sono fissati);
- in alto a destra la coppia: due quadratini con la freccia, da quel che
  invii a quel che ricevi (stelle dell'Europa o Tether → fulmine; sul lato
  «Vendi BTC» fulmine → stelle), dal 12 nov 2026;
- il cartellino del prezzo: «al prezzo di mercato», oppure «<N>% più
  conveniente» (verde) / «<N>% meno conveniente», e dal 10% «⚡ Ottimo
  affare», oltre il 15% «⚡⚡ Super affare»;
- i metodi: «💳 Revolut, SEPA» (Barattozon col suo logo);
- la reputazione di chi ha pubblicato, con la sua faccia a sinistra:
  stella, media, numero di recensioni e scambi fatti, «★ 4,9 · 👤 24 ·
  ✅ 22 scambi P2P»;
- sul proprio ordine: «È il tuo ordine — tocca per aprirlo»;
- sul bordo di sotto la riga del tempo che resta (se ci passi sopra:
  «scade fra 3 g», «scade fra 5 h», «scade fra 12 min»): si accorcia,
  arancio negli ultimi tre giorni, rossa che lampeggia nell'ultimo.

Ordinamento (in cima): «Recenti» / «Convenienza» / «Più grandi» / «Più
piccoli». C'è anche un «Filtro». Accanto alla levetta del tema, sulla
stessa riga, la campanella 🔔 (dal 9 ott 2026; piena e arancio se gli
avvisi sono accesi, vuota se spenti): apre un foglio dal basso con, in
cima, il solo interruttore «🔔 Avvisami dei nuovi ordini P2P»
(Spenti/Attivi, spento di serie); sotto «Tipo di ordini» («Compra BTC»
/ «Vendi BTC», a scelta multipla; fino al 19 nov 2026 c'era anche
«Barattozon», che adesso è il primo dei metodi), «Metodo di pagamento»
(«Tutti» o le pillole «Barattozon», «SEPA», …) e «Convenienza»
(«Tutti» / «Con un limite», e con la seconda le chip «Fino a 10%
peggio» / «Fino a 5% peggio» / «Fino a 2% peggio» / «A prezzo di
mercato o meglio» / «Almeno 2% meglio» / «Almeno 5% meglio»; dal 14 nov
2026, prima era «Solo se conveniente» con le ultime tre) — grigie e
non toccabili finché l'interruttore è spento —; in fondo una riga sola,
«Arriva nella chat del bot Telegram» (chi entra da Telegram) o «Arriva
come messaggio Nostr» (chi entra con Nostr). Lo stesso blocco sta nel
cassetto «🔔 Avvisi» del Profilo. L'avviso che arriva: «🔔 2 nuovi ordini nel libro P2P /
vendita BTC: 2 / Il più conveniente per te: vendita BTC da 50,00 € via
SEPA, 3% più conveniente / 🫙 Apri il libro ordini».

### 2b. Ordine a importo fisso

1. 🧑 Chi compra tocca la card.
   📱 Foglio «**Stai comprando sats**» con, in ordine:
   - «Metodo di pagamento — come invii gli euro»: le pillole dei metodi.
     Con più metodi «Compra» è acceso anche senza scelta: toccato
     senza metodo non parte niente, la pagina risale fin qui, sopra le
     pillole compare in arancio «Scegli con quale metodo vuoi inviare
     gli euro.» (chi vende: «… ricevere gli euro.») e la sezione si
     accende un attimo, con una vibrazione leggera. Scelto il metodo,
     «Compra» fa il suo. Prima delle 10:00 del 10 ott (chi non è
     moderatore) il bottone resta spento e dice «Dalle 10:00 di domani».
     Dal 10 ott 2026 il bottone resta **spento** anche quando il server
     dice di no, e sopra i bottoni compare il riquadro arancio: «🚫
     Quest'ordine è solo per chi ha almeno 3 scambi P2P completati (tu
     ne hai 1).», oppure «🚫 Quest'ordine accetta solo chi
     non ha scambi non completati negli ultimi 30 giorni: tu ne hai 2.
     Potrai riprenderli dal 12 novembre.», oppure — dal 10 ott 2026 —
     «🚫 Quest'ordine accetta solo chi non ha dispute perse negli ultimi
     90 giorni: tu ne hai 1. Potrai riprenderli dal 8 gennaio.»,
     oppure — su qualunque ordine — «🚫 Hai già 2 scambi presi in attesa
     del tuo primo gesto: finiscili (o lascia che scadano) prima di
     prenderne un altro.», oppure — dal 10 ott 2026, sempre su qualunque
     ordine — «🚫 Hai già 2 scambi in cui chi vende aspetta i tuoi euro
     da più di un'ora: inviali (o annulla quegli scambi) prima di
     prenderne un altro.» (contano gli scambi con la garanzia bloccata da
     più di un'ora, il recapito ricevuto e gli euro non ancora segnati;
     non quelli pagabili in contanti di persona); una presa partita lo
     stesso si ferma con lo stesso avviso in un toast;
   - (solo contanti) la regola e il tetto, vedi §6;
   - «Chi ha pubblicato quest'ordine»: media, recensioni, volto (il
     tocco porta al suo negozio) e, dal 10 ott 2026, se ne ha almeno due
     negli ultimi 90 giorni, «⚠️ **2 scambi non completati** negli
     ultimi 90 giorni» (lo scambio «non completato» si conta a chi
     prende un ordine e non fa il suo primo gesto in tempo — la garanzia
     se vende, la fattura se compra —, mai a chi ci ha provato; a chi ha
     PUBBLICATO si conta solo dal 12 ott 2026, con la leva e col nodo che
     gli dà le sue tre ore: vedi §9, «Il tempo di chi pubblica»);
   - (solo se chi ha pubblicato ha messo il filtro) «🛡️ Solo per chi
     ha almeno 3 scambi P2P completati, nessuno
     scambio non completato negli ultimi 30 giorni e nessuna disputa
     persa negli ultimi 90»;
   - «Tempo rimasto: <6g 23:47:17>»;
   - il **conto**: «**50 €**» con «≈ <N> sats» a fianco (dal 20 nov 2026
     senza «Controvalore di»), poi (se c'è) «<N>% più
     conveniente» / «<N>% meno conveniente» con sotto «Premio richiesto
     dall'utente», «Premio offerto dall'utente», «Sconto offerto
     dall'utente» o «Sconto richiesto dall'utente», e «Subtotale», poi «Fee P2P **1,5%**» col cartellino («beta», «🌱
     Pioniere», «Lv. 5»), e in fondo «Ricevi <sats>» e «Totale da
     inviare 50 €»;
   - «Come funziona»: «Indichi dove ricevere i sats» → «Chi vende li
     mette in garanzia» → «Invii gli euro col metodo scelto» → «I sats
     arrivano a te»;
   - in fondo «Annulla» e «**Compra**».
2. 🧑 Tocca «Compra».
   📱 «Sto prendendo l'ordine…», poi si apre la **pagina dello scambio**
   («Nel dettaglio»): in alto il conto, sotto i quattro passi «Ordine
   preso / Di' dove ricevere i sats», «Sats bloccati / Chi vende li ha
   messi in garanzia», «Euro inviati / Al recapito che ti dà chi vende»,
   «Scambio concluso / I sats sono arrivati a te», e il riquadro dello
   stato: «**Dove vuoi i sats?**» «👉 tocca a te» «Indica il tuo
   indirizzo Lightning, o incolla una fattura: è lì che arriveranno alla
   fine dello scambio.»
   Toast: «⚡ Tocca a te: indica dove ricevere i sats». Bottone «💸
   Dove ricevere i sats».
   ✈️ A chi aveva pubblicato: «⚡ **Il tuo ordine è stato preso da
   <nome>!** Vendi <N> sats per 50,00 € via Revolut.» + «Appena chi
   compra indica dove ricevere i sats, tocca a te bloccare la
   garanzia.»
3. 🧑 Tocca «💸 Dove ricevere i sats».
   📱 Foglio «💸 Dove ricevere i sats»: «Riceverai **<N> sats**.» —
   «**⚡ Indirizzo Lightning (consigliato)** / Quello che finisce per
   @qualcosa. Non scade mai. / ⚠️ Wallet of Satoshi non funziona qui:
   con quello incolla una fattura.» — «**🧾 Oppure una fattura dal tuo
   wallet** / Senza importo, o di <N> sats esatti. Meglio se dura almeno
   un giorno: se scade prima te ne chiediamo un'altra.» — «📋 Copia la
   cifra: <N>» — campo
   «Dove vuoi ricevere i sats» (segnaposto «tuonome@wallet.com oppure
   lnbc…») — bottone «Invia». Hai i minuti che dice il coordinatore (§9, «Il tempo di ogni passo»).
   Se il coordinatore rifiuta
   la fattura (dal 10 ott 2026): «La richiesta di pagamento è stata
   rifiutata. L'importo deve essere esattamente <N> sats, e la richiesta
   deve valere ancora più di 60 minuti quando arriva. Rifalla dal wallet
   con questi numeri e incollala qui. Il tentativo è registrato: non
   conta come scambio non completato.»
   📱 Dopo: toast «Inviato ✅», stato «**Chi vende sta bloccando i
   sats**» «Appena sono al sicuro in garanzia te lo diciamo: da lì potrai
   inviare gli euro.»
   ✈️ A chi vende: «🔒 **Paga la garanzia: la richiesta è nell'app.**
   <nome> ha indicato dove ricevere i sats, ora tocca a te.» e, a capo,
   «⏳ **Hai <n> minuti**, poi lo scambio si annulla.» (§9).
4. Chi vende blocca i sats (§3, passo 2).
   ✈️ A chi compra: «🔒 **<nome> ha bloccato i sats in garanzia.** Appena
   ti indica dove inviare 50,00 €, tocca a te.»
   📱 Stato «**Sats in garanzia**». Il bottone «✅ Ho inviato gli euro» c'è
   ma è spento: «Si accende quando arriva il recapito. Te l'ha già dato
   per un'altra strada?» (il link apre «Hai già il recapito?» — «Qui
   dentro non è arrivato. Se chi vende ti ha detto dove mandare gli euro
   per un'altra strada, accendi il bottone — ma invia gli euro solo a un
   recapito che ti ha dato LUI, e solo perché questa pagina dice «Sats
   in garanzia».» — «Sì, ce l'ho»).
5. Chi vende manda il recapito (§3, passo 3).
   ✈️ «💶 **<nome> ti ha indicato dove inviare 50,00 €: tocca a te.**
   Apri Barattolo → P2P → I miei scambi: il recapito è lì, cifrato fra
   voi due. *Invia solo se la pagina dello scambio dice «Sats in
   garanzia»: lo dice il coordinatore, non chi vende.*»
   📱 Toast «💶 <nome> ti ha indicato dove inviare gli euro: tocca a te».
   Riquadro «💶 Dove mandare gli euro» col recapito (per esempio
   «Revolut: @mariorossi»), e lo stato «Sats in garanzia» «I sats sono al
   sicuro in garanzia. Ora manda gli euro al recapito indicato da chi
   vende, poi dillo qui.» Il bottone si accende.
6. 🧑 Manda gli euro FUORI dall'app (banca, Revolut…), poi tocca «✅ Ho
   inviato gli euro».
   📱 «Hai inviato gli euro?» — «Dillo solo dopo aver davvero mandato
   50,00 € con il metodo concordato. Chi vende lo vedrà e libererà i
   sats. Da qui non potrai più annullare: se qualcosa va storto, resta la
   disputa.» — «Sì, li ho inviati» → «Sto avvisando che hai pagato…» →
   «Fatto ✅». Stato «**Euro inviati**» «Hai detto di aver mandato gli
   euro: appena chi vende li vede, libera i sats.»
7. Chi vende libera (§3, passo 5).
   📱 Stato «**Sats liberati: in pagamento**» «Chi vende ha liberato i
   sats e il pagamento verso il tuo wallet è in corso. Se non riesce te lo
   diciamo qui, e potrai dare una fattura nuova.» Poi «**Scambio
   concluso**» «È andato tutto a buon fine.» e il riquadro «⭐ Lascia una
   recensione» (§11).
   ✈️ «✅ **Scambio concluso!** <N> sats in arrivo al tuo recapito.» +
   «Lascia una recensione: la trovi nella pagina dello scambio.»

### 2c. Ordine a intervallo («Scegli»)

1. 📱 La card dice «Invia da 20 a 100 €, scegli tu» e «Ricevi ≈ da <x> a
   <y> sats».
2. 🧑 Tocca la card. 📱 Al posto del conto «Scegli quanto vuoi inviare
   per vedere il dettaglio», e il bottone in fondo è arancione e dice
   **«Scegli»**.
3. 🧑 Tocca «Scegli». 📱 Foglio «**Quanto vuoi scambiare?**»: «Quest'offerta
   va da **20 €** a **100 €**: scegli tu quanto vuoi inviare.», campo
   «Quanti euro» (solo cifre intere) che nasce VUOTO col segnaposto
   «20 – 100» (dal 17 nov 2026), sotto i due tasti «Minimo · 20 €» e
   «Massimo · 100 €» che scrivono la cifra nel campo, poi la stima
   «Riceverai circa <N> sats.» e il bottone «Continua».
4. 📱 Di ritorno nel dettaglio: «Importo scelto: **50 €** (da 20 a 100)»
   col bottoncino «Cambia», il conto vero sulla cifra scelta, e il
   bottone torna «**Compra**». Da qui è uguale al fisso (2b dal passo 2).
5. Nella pagina dello scambio, finché la cifra non è fissata, il conto
   dice «L'importo lo sceglie chi prende: il dettaglio compare dopo la
   presa».

### ⚠️ Cosa può andare storto (comprando)

- Le chiavi dello scambio non sono in questo browser (un altro
  dispositivo, o la memoria svuotata da Tor Browser / navigazione
  privata; 12 ott 2026): sulla card «🔑 Le chiavi di questo scambio non
  sono in questo browser: qui lo segui, i gesti si fanno da dove l'hai
  aperto.», nella pagina la stessa frase più «Le ritrovi sul dispositivo
  dove hai preso lo scambio, o entrando con la stessa chiave Nostr se il
  profilo deriva da lei. Se quella memoria è andata persa (Tor Browser,
  navigazione privata, telefono cambiato), scrivici subito:
  @ilbarattolobot o su Nostr njump.me/npub….» Niente bottoni; col PayCode
  il riquadro dice «I sats sono al sicuro in garanzia. Il PayCode sta nel
  browser dove hai preso lo scambio: da là vai al tabacchino, paga in
  contanti, tieni lo scontrino e segna «pagato».» e sotto il solo tempo,
  letto dal libro pubblico: «🧾 Il PayCode sta nel browser dove hai preso
  lo scambio», «Scade il …», «Tempo che resta: …», «La scadenza è quella
  scritta nel libro pubblico dell'ordine: il codice e i gesti stanno dove
  lo scambio è stato aperto.»
- Il PayCode non è ancora arrivato (sats già in garanzia): «Il PayCode
  da pagare arriva cifrato da chi vende: appena è qui sotto, vai al
  tabacchino…», la riga «✋ Aspetta — Chi vende deve mandarti il
  PayCode», e il riquadro «🧾 Il PayCode non è ancora arrivato» col tempo.
- Fuori dalla fascia: toast «Scegli una cifra fra 20 e 100 €.»
- Contanti sopra il tetto: «In contanti di persona il massimo è 1000 €
  per scambio: sopra, si divide in più ordini»
- Ordine sparito: «Quest'ordine non c'è più: aggiorna il libro»
- Il tuo ordine: «È il tuo ordine: non puoi prenderlo» (e nel dettaglio
  «È il tuo ordine: l'hai pubblicato tu, e non si può prendere.» con
  solo «Indietro»).
- La presa non risponde: stato «**Nessuna risposta**» «La risposta non è
  arrivata. Puoi riprovare: se l'ordine è ancora libero, viene riservato
  a te.» col bottone «↻ Riprova»; varianti «La risposta sta tardando»
  («…Resta su questa pagina: se arriva si aggiorna da sola…») e «Il
  messaggio non è partito» («Nessuno ha preso in consegna la
  richiesta…»). Rifiutata: «**Ordine non preso**» «La richiesta non è
  stata accettata.»
- Errori nel foglio dei sats: «Serve un indirizzo o una richiesta di
  pagamento.»; «Questa richiesta di pagamento non si legge: controlla di
  averla copiata tutta.»; «La richiesta è di <x> sats, ma ne devi
  ricevere <y>. Rifalla dell'importo esatto, oppure lascia l'importo
  libero.»; «Questa richiesta scade fra <n> minuti, e viene accettata
  solo se vale ancora più di <m> minuti quando arriva…»; «Non sembra un
  indirizzo Lightning né una richiesta di pagamento.»; «Non sono
  riuscito a verificare questo indirizzo: usa una fattura del tuo
  wallet.»
- Non dai il recapito sats in tempo (i minuti del coordinatore, §9): ✈️ «🔄 **Non hai proseguito in
  tempo:** l'ordine è tornato in vetrina. Se ti interessa ancora, puoi
  riprenderlo.» e, dal 10 ott 2026, se ti è stato contato: «Questo conta
  come scambio non completato. Il primo è tollerato; con un secondo
  nello stesso mese non potrai prendere gli ordini con filtro (1+, 3+,
  5+) per 30 giorni, e da due in 90 giorni comparirà sul tuo profilo.»
  (dal secondo: «…con questo sono 2 negli ultimi 90 giorni, e sul tuo
  profilo compare «⚠️ 2 non completati». Fino al 12 novembre non puoi
  prendere gli ordini con filtro (1+, 3+, 5+); gli altri sì.» — la data
  è 30 giorni dopo il secondo mancato più recente; se nel mese ne hai
  uno solo: «Finché ce n'è più di uno nell'ultimo mese, chi pubblica con
  un filtro non ti accetta.»). Chi ci ha provato — fattura mandata,
  anche rifiutata — è scusato, ma dal 10 ott 2026 **una volta ogni 30
  giorni**, e glielo si dice: «Questa volta non conta: risulta che ci
  hai provato. Vale una volta ogni 30 giorni: alla prossima, anche
  provandoci, conta come scambio non completato.» Se la scusa l'ha già
  usata nel mese il giro si conta, e la riga comincia così: «Risulta
  che ci hai provato, ma quella scusa vale una volta ogni 30 giorni e
  l'hai già usata. Questo conta come scambio non completato…».
  Nell'app: «Il giro si è chiuso senza
  garanzia: l'ordine è tornato nel libro», e sotto, se ti è stato
  contato, la stessa riga del messaggio in un riquadro «⚠️».
- Il pagamento dei sats non passa: ✈️ «⚠️ **Il pagamento dei sats non è
  passato** (<motivo>): apri lo scambio e dai una fattura
  nuova. *I sats restano fermi per te finché il pagamento non passa.*»
  (motivi: «non si è trovata una strada fino al tuo wallet», «non è
  arrivato in tempo al tuo wallet», «sul nodo mancava liquidità in quel
  momento», «la fattura non è più valida», «la fattura è scaduta»). 📱
  Toast «⚠️ Il pagamento dei tuoi sats non è riuscito: sono al sicuro,
  apri lo scambio», stato «**Serve una fattura nuova**», bottone
  «⚡ Dai una fattura nuova», foglio «⚡ Una fattura nuova» con «⚠️ Il
  pagamento dei tuoi sats non è riuscito.» e la causa («**la fattura che
  avevi dato è scaduta**…» oppure «…di solito vuol dire che il pagamento
  non ha trovato una strada fino al tuo wallet.»), poi «Incolla una
  fattura dal tuo wallet, senza importo o di <N> sats esatti. La paghiamo
  subito.» / «⚠️ Wallet of Satoshi: va bene la fattura, non
  l'indirizzo.» — «📋 Copia la cifra: <N>» — campo — «Invia». In «Sats
  liberati» c'è anche «⚡ I sats non arrivano? Dai una fattura nuova»:
  stesso foglio, con in cima «Se i sats non ti sono arrivati, qui puoi
  dare una richiesta di pagamento nuova.»
- Il wallet di chi compra non risponde (l'indirizzo Lightning non dà una
  fattura): ✈️ «⚠️ **Il tuo wallet non ha risposto:** non siamo riusciti a
  mandarti i sats. Apri lo scambio: puoi riprovare con lo stesso indirizzo
  o incollare una fattura. *I sats sono al sicuro e restano tuoi.*» 📱
  Stato «**Il tuo wallet non ha risposto**», bottone «⚡ Riprova o dai una
  fattura», foglio «⚡ Ricevi i tuoi sats» col bottone «🔁 Riprova con
  <indirizzo>» (c'è anche quando non si è trovata la strada). Se tace
  ancora: «Il tuo wallet non risponde ancora: riprova fra qualche minuto,
  oppure incolla una fattura.»
- In tutti e due i casi il foglio spiega «**🧾 Come si fa la fattura** / Nel
  tuo wallet tocca «Ricevi», scegli Lightning e scrivi <N> sats. / Copia il
  testo che inizia con lnbc e incollalo qui sotto. / Se vedi solo il QR,
  cerca «Copia» o «Condividi».»
- Pagamento che si ritenta: «**Pagamento non riuscito**» «L'invio dei
  sats si riprova da solo. Se non riesce potrai indicare un altro
  indirizzo.»

---

## 3. Vendere BTC

1. 🧑 Chi vende tocca «**Vendi BTC**». 📱 Card rosse di chi vuole comprare:
   «Ricevi 50 €» e «Invia ≈ <N> sats». Tocca una card: foglio «**Stai
   vendendo sats**», «Metodo di pagamento — come ricevi gli euro», il
   conto (in fondo «Invia <sats>» e «Ricevi 50 €»), «Come funziona»:
   «Metti i sats in garanzia» → «Ricevi gli euro col metodo scelto» →
   «Controlli che siano arrivati» → «Liberi i sats a chi compra»
   (contanti: «Ricevi i contanti di persona» → «Li conti» → «Liberi i
   sats sul posto»), bottone «**Vendi**».
2. 🧑 Tocca «Vendi». 📱 «Sto preparando la garanzia…», poi toast «⚡ Tocca a
   te: blocca i sats in garanzia», passi «Ordine preso / Invia i sats»,
   «Sats bloccati / Restano in garanzia fino alla fine», «Euro inviati /
   Al recapito che hai indicato», «Scambio concluso / I sats sono arrivati
   al compratore», stato «**Blocca i sats**» «Paga la richiesta: i sats
   restano bloccati in garanzia e non escono finché non li liberi tu.»,
   bottone «🔒 Blocca i sats».
   🧑 Lo tocca. 📱 Foglio «🔒 Blocca i sats»: «Paga **<N> sats** dal tuo
   wallet: i sats restano **bloccati in garanzia** e non escono finché non
   li liberi tu. Hai circa <n> minuti.», QR, «⚡ Apri nel wallet», «📋
   Copia la richiesta», «Quando i sats sono in garanzia questo foglio si
   chiude da solo: non c'è niente da confermare.» e in fondo «💡 Su
   Phoenix e altri wallet il pagamento resta "in sospeso": è normale, i
   sats sono bloccati finché lo scambio non si chiude. Non pagare due
   volte. Se dice «commissione insufficiente», riprova fra un minuto;
   dopo 3 tentativi prova un altro wallet.» (la stessa riga sta nel
   foglio della cauzione). Il numero da pagare è i sats PIÙ la tua metà
   di commissione.
   📱 Pagato dal wallet, il foglio si chiude da solo entro pochi secondi
   (l'app chiede a che punto è ogni 5 secondi) e resta la pagina dello
   scambio col passo dopo. Se per mezzo minuto l'app non riesce a
   chiederlo, nel foglio compare «⚠️ Non riesco a controllare se il
   pagamento è arrivato: riprovo da solo. Non pagare due volte.»
   ✈️ A te, che hai pagato da fuori: «🔒 **Garanzia bloccata ✓:** appena
   chi compra indica dove ricevere i sats, tocca a te indicare dove
   ricevere gli euro.» (se l'ordine era tuo e chi compra ha già dato
   l'indirizzo: «🔒 **Garanzia bloccata ✓:** ora indica dove ricevere gli
   euro.»).
   ✈️ A chi aveva pubblicato (compra): «⚡ **Il tuo ordine è stato preso
   da <nome>!** Compri <N> sats per 50,00 € via SEPA.» + «Appena chi vende
   blocca la garanzia, tocca a te indicare dove ricevere i sats.»
3. **Il recapito.** 📱 A garanzia bloccata (e solo allora) compare «👉
   tocca a te» e il bottone «**💶 Indica dove ricevere gli euro**».
   🧑 Lo tocca. 📱 Foglio «**🤝 I vostri recapiti**»:
   - se l'ordine ha più metodi e la scelta non è ancora arrivata: «Con
     quale metodo ricevi gli euro» con le pillole; altrimenti «💶 Il
     metodo dello scambio è **<metodo>**»;
   - i campi del metodo (tabella in §5), già scritti se li avevi salvati
     in uno scambio prima: **non partono da soli**, li invii tu;
   - il bottone «💶 Invia a chi compra»;
   - sempre: «🔒 Lo vedete solo tu e l'altra persona, nemmeno Barattolo.
     Resta salvato su questo dispositivo per i prossimi scambi.» e «⚠️ Non
     scrivere password o codici. Quello che vi dite fuori da Barattolo non
     conta in caso di disputa.»
   🧑 Tocca «💶 Invia a chi compra». 📱 «Invio…» → toast «Recapito inviato
   a chi compra ✓». Il foglio ora dice «💶 Aggiorna il recapito» e sotto
   «✓ Recapito inviato. Se lo cambi, vale l'ultimo: cambialo solo se chi
   compra non ha ancora pagato.»
   **Cosa scrivere:** solo dove ricevere gli euro (IBAN e intestatario,
   RevTag, numero Satispay, email PayPal). Niente password, codici,
   messaggi.
   **Se lo cambio:** riapri il foglio col bottone «🤝 I vostri recapiti» della pagina dello
   scambio (compare a chi vende dopo il primo invio),
   correggi e tocca «💶 Aggiorna il recapito». Vale l'ultimo: nella pagina
   di chi compra il riquadro cambia, e gli arriva ✈️ «📮 **<nome> ha
   aggiornato il recapito.** Controlla il nuovo prima di inviare gli
   euro.» — e se chi compra ha già segnato gli euro come inviati: «📮
   **<nome> ha aggiornato il recapito dopo che hai segnato gli euro come
   inviati.** Se li hai già inviati al recapito precedente, scrivilo
   nella chat dello scambio: non inviarli una seconda volta.» Ogni cambio
   avvisa, fino a **dieci** avvisi per scambio; lo stesso recapito
   rimandato uguale non riavvisa.
4. 📱 Stato «**Sats in garanzia**» «I tuoi sats sono bloccati. Aspetta che
   chi compra mandi gli euro.»
   ✈️ Quando chi compra dice di aver pagato: «💶 **<nome> dice di aver
   inviato 50,00 €:** controlla il conto e rilascia i sats. *Rilascia solo
   quando gli euro sono arrivati davvero.*»
   📱 Stato «**Euro inviati**» «Chi compra dice di aver mandato gli euro.
   Controlla di averli ricevuti: poi libera i sats.» e bottone «🔓 Libera
   i sats».
5. 🧑 Controlla la banca, poi tocca «🔓 Libera i sats».
   📱 «Liberi i sats?» — «Fallo solo se hai ricevuto 50,00 € davvero. I
   sats partono verso chi compra e non tornano indietro.» — «Sì, libero
   i sats» → «Sto liberando i sats…» → «Sats liberati ✅». Stato «**Sats in
   pagamento**» «Hai liberato i sats: sono in pagamento verso chi compra.»
   ✈️ Se dopo un minuto il pagamento non è ancora passato: «⏳ **Sats in
   pagamento.** Hai liberato i sats: sono in pagamento verso chi compra.
   *Quando il pagamento passa, te lo diciamo qui.*» (o la variante «Il
   pagamento verso chi compra non è passato. Chi compra deve dare una
   fattura nuova: non devi fare niente.»).
   ✈️ A pagamento passato: «✅ **Scambio concluso!** Hai venduto <N> sats
   per 50,00 €, in tutto <M> sats commissione compresa.» (+ l'invito
   alla recensione).

### ⚠️ Cosa può andare storto (vendendo)

- «La richiesta di pagamento non è ancora arrivata» (toast, se tocchi
  «🔒 Blocca i sats» troppo presto).
- Non blocchi in tempo (i minuti del coordinatore, §9): se l'ordine era di un altro ✈️ «🔄 **Non hai
  proseguito in tempo:** l'ordine è tornato in vetrina…» (con la riga del
  conto, come sopra, se non avevi nemmeno aperto la richiesta); se era tuo ✈️
  «⏰ **Non hai proseguito in tempo:** il tuo ordine è stato annullato.
  Puoi ripubblicarlo quando vuoi.» All'altra persona: «🔄 **Chi aveva
  preso il tuo ordine non ha proseguito.** È tornato in vetrina: non devi
  fare niente.» oppure «⏰ **Chi aveva pubblicato l'ordine non ha
  proseguito in tempo:** lo scambio è annullato, non devi fare niente.»
  Nell'app: «Scambio annullato prima della garanzia: nessun sat si è
  mosso».
- Recapito: «Non si sa ancora con chi stai scambiando»; «Compila:
  <campo>»; «Questo IBAN non sembra completo: controllalo»; «Non è
  partito: <motivo>».
- Chi compra non dice niente per ore: per circa quattro giorni non
  succede niente da solo (vedi §9); si scrive o si apre una disputa.

---

## 4. Pubblicare un ordine

🧑 Dal libro, sul lato giusto («Compra BTC» = pubblico un ordine di
acquisto, «Vendi BTC» = di vendita), tocca il **+** verde o rosso (da
computer: la pillola «Pubblica» in alto).
📱 Foglio «**Vuoi comprare Bitcoin**» / «**Vuoi vendere Bitcoin**», con
le sezioni in quest'ordine:

1. «Seleziona la valuta con cui invierai» / «…riceverai»: «🇪🇺 EUR»
   (l'unica). Con Barattozon questo riquadro non c'è (§7).
2. «Come vuoi inviare — puoi sceglierne più di uno» / «Come vuoi
   ricevere — puoi sceglierne più di uno»: la tendina «Seleziona metodi
   di pagamento», con le voci da spuntare (✓). Barattozon c'è solo
   vendendo, e da solo (§7). Coi contanti compare la regola: «💵
   **Contanti di persona** — al massimo **1000 €** per scambio: sopra, si
   divide in più ordini. <regola> Vedetevi in un posto pubblico e di
   giorno — un bar, un incontro bitcoin —, contate le banconote insieme, e
   mai grosse cifre da soli.»
3. «Inserisci l'importo in EUR che vuoi inviare» / «…ricevere»: la riga
   «Importo». Al tocco si apre dal basso il foglio «💶 L'importo» (dal 9
   ott 2026, lo stesso di Barattozon): «Euro interi, senza centesimi.»
   (più «Fase beta: max <cifra>.» se c'è un tetto), la cifra grande con
   «€», il tastierino (1-9, 0, ⌫: niente virgola), «Conferma» e
   «Annulla». **Sempre a intervallo (dal 27 nov 2026), a prezzo di
   mercato:** a sinistra, grande, «Fino a» con la riga «Importo» (l'unico
   campo che serve, foglio «💶 Fino a»); a destra, piccolo, «Da» già pieno
   con «10 €» (foglio «💶 Da»: chi non vuole ordini piccoli lo alza; vuoto
   torna 10). Sotto, la scatola
   arancione «💡 Più ampio è l'intervallo, più spesso il tuo ordine viene
   preso.» e sotto, più piccola, «Per una cifra fissa, scrivi lo stesso
   numero nei due campi.». Sotto i 10: «Troppo pochi: il minimo è 10 €» (CHF, USDT);
   «Fino a» uguale al «Da» = un importo solo. Vale in Compra e in Vendi,
   Lightning e on-chain; a prezzo fisso, con Barattozon e in ETH, Monero o
   USDe resta la riga «Importo» unica di prima, e Barattozon in Compra
   tiene la sua fascia coi due campi di prima, «Importo» e «Importo
   massimo» (foglio «💶 L'importo massimo»). Oltre un limite il foglio dice la frase di sempre — «Troppi:
   il massimo è <cifra> €», «L'importo massimo deve superare il primo»,
   quella dei contanti — e «Conferma» resta spento. Se c'è un tetto, sotto
   la riga resta «Fase beta: max <cifra>». A **prezzo fisso** la riga
   «Quantità di sats» apre lo stesso foglio, «⚡ La quantità di sats»:
   «Sats interi. Da <min> a <max> sats.» coi limiti del coordinatore, la
   cifra con «sats», il tastierino senza virgola, e le frasi «Troppi: il
   massimo è <N> sats» / «Troppo pochi: il minimo è <N> sats».
4. «Tipo di prezzo» (con la ⓘ): «**Prezzo di mercato**» o «**Prezzo
   fisso**», con l'interruttore «Mercato». La ⓘ spiega: «• Scegli Prezzo di
   mercato se vuoi usare il prezzo che ha Bitcoin quando qualcuno prende
   la tua offerta.» / «• Scegli Prezzo fisso se vuoi definire tu
   l'importo esatto di sats che scambierai.» — «Ho capito».
5. Solo a prezzo fisso: «Inserisci la quantità di sats che vuoi comprare»
   / «…vendere», campo «Quantità di sats», e «A prezzo fisso il cambio lo
   decidi tu: chi prende paga gli euro che hai scritto per questi sats.»
   A prezzo fisso **niente intervallo**: «A prezzo fisso l'importo è uno
   solo: un ordine a intervallo non può fissare la quantità di sats.»
6. Solo a prezzo di mercato: «Premio (%)» (con la ⓘ) e il cursore da
   **−20%** a **+20%**, e sotto la nota che cambia col cursore: a zero
   «Vuoi comprare Bitcoin al prezzo di mercato: quello del momento in cui
   qualcuno prende l'offerta.»; comprando sopra zero «…chi vende riceve i
   tuoi euro e consegna **meno** sats. Un ordine più appetibile per chi
   vende.», sotto zero «…chi vende consegna **più** sats per i tuoi euro.
   Conviene a te, meno a chi vende.»; vendendo sopra zero «…consegni
   **meno** sats per gli stessi euro. Conviene a te, meno a chi compra.»,
   sotto zero «…consegni **più** sats per gli stessi euro. Un ordine più
   appetibile per chi compra.» La ⓘ: «Il premio è quanto ti scosti dal
   prezzo di mercato. Sopra lo zero passano meno sats a parità di euro;
   sotto lo zero ne passano di più. Più il tuo premio è generoso per chi
   legge, prima qualcuno prende l'offerta. A zero vale il prezzo di
   mercato del momento in cui l'offerta viene presa.»
7. «Chi può prendere l'ordine» (dal 10 ott 2026): le quattro pillole
   «Tutti» (accesa di serie, e sotto niente), «1+ scambi», «3+ scambi»,
   «5+ scambi»; scelta una soglia, sotto una riga sola: «Solo per chi ha
   almeno 3 scambi P2P completati e non ha nessun «non completato»
   segnalato negli ultimi 30 giorni né dispute perse negli ultimi 90.»
   (con 1: «…almeno 1 scambio P2P completato e…»). Sulla card
   del libro compare il segno piccolo «🛡️ Solo per chi ha almeno 3
   scambi P2P completati» (con 1: «…almeno 1 scambio P2P completato»;
   fino al 13 ott 2026 diceva «🛡️ Da 3 scambi completati»).
8. «Quanto si può, e quanto costa»: per esempio «Al momento si accettano
   ordini fino a 500 000 sats — la fee P2P è dell'1,5% per parte» (a un
   Pioniere: «…la fee P2P è dell'1,5% per parte, e tu hai uno sconto
   dello 0,5%, quindi paghi l'1% di fee»).
9. Il bottone «**⚡ Pubblica ordine**».

🧑 Tocca «⚡ Pubblica ordine». 📱 «Sto pubblicando…» → «Ordine
pubblicato». Si apre la pagina del tuo ordine: «**Ordine pubblicato**»
«È nel libro: aspetta che qualcuno ti venda i sats. Puoi ritirarlo quando
vuoi, finché nessuno lo prende.» (vendendo: «…che qualcuno ti compri i
sats…»), passo 1 «Ordine pubblicato / Aspetta chi ti vende i sats», e il
bottone «✕ Annulla l'ordine». Nel libro la card ha «È il tuo ordine —
tocca per aprirlo», e l'ordine esce anche nel canale «Barattolo Vetrina»
col tuo nome.

Quando qualcuno lo prende: ✈️ «⚡ **Il tuo ordine è stato preso da
<nome>!** Compri/Vendi <N> sats per <cifra> via <metodo>.» con la frase
del passo dopo (vedi §2 e §3). Da qui lo scambio va come in §2 (se
compri) o §3 (se vendi), con una differenza: **chi ha preso fa sempre il
primo gesto**. Su un tuo ordine di vendita preso da chi compra, lui dà
l'indirizzo e poi tu blocchi la garanzia; su un tuo ordine di acquisto
preso da chi vende, lui blocca la garanzia e poi tu dai l'indirizzo.

### ⚠️ Cosa può andare storto (pubblicando)

La sezione col problema lampeggia e un toast dice cosa manca:

- «Scrivi l'importo in euro»; «L'importo massimo deve superare il primo»
- «Troppi: il massimo è <x> €»; «Troppi: il massimo è <x> sats»;
  «Troppo pochi: il minimo è <x> sats»; «Scrivi quanti sats»
- «Scegli almeno un metodo di pagamento»
- «In contanti di persona il massimo è 1000 € per scambio: sopra, si
  divide in più ordini»
- «Il premio va da −20 a +20%, a numeri interi»
- «Aspetta un attimo: sto leggendo il cambio»
- Cambiando metodo con un importo già scritto: «<cifra> → senza
  Barattozon gli ordini sono in euro interi» (e il campo si svuota).
- La pubblicazione non risponde: «**Nessuna risposta**» «La risposta non è
  arrivata: l'ordine potrebbe non essere nel libro. Puoi riprovare a
  pubblicarlo con la stessa chiave: se era già stato registrato, te lo
  dice.» col bottone «↻ Riprova a pubblicare»; rifiutata: «**Ordine non
  pubblicato**» «La pubblicazione non è stata accettata.»; e il toast
  «Non si e' potuto pubblicare: <motivo>».

---

## 5. Metodi di pagamento

L'elenco è chiuso, nell'ordine dell'app: **SEPA**, **SEPA Instant**,
**Revolut**, **Satispay**, **PayPal**, **Wise** (dal 2 nov 2026),
**Contanti**, **Contanti al tabacchino** (che nell'app si vede col logo
**Barattozon**). Chi pubblica ne sceglie uno o più; chi prende ne sceglie
uno nel dettaglio.

La tendina del foglio «Pubblica» (dal 2 nov 2026) mostra subito **SEPA**,
**Revolut**, **Satispay** e **Contanti**; sotto c'è **«Altri metodi ▾»**,
che apre **SEPA Instant**, **PayPal**, **Wise** e il tabacchino. Un
metodo già scelto resta sempre in vista; il filtro del libro li mostra
tutti. Gli euro
non passano da Barattolo: viaggiano fra le due persone.

Cosa chiede il foglio «🤝 I vostri recapiti» a chi vende, per metodo:

| Metodo | Campi (etichetta → esempio nel campo) | Cosa riceve chi compra |
|---|---|---|
| SEPA, SEPA Instant | «Intestatario (nome e cognome)» → «Mario Rossi»; «IBAN» → un IBAN italiano d'esempio; «Causale consigliata (facoltativa)» → «es. Pagamento» (dal 9 ott 2026: al più 140 caratteri; dal 26 dic 2026 il campo c'è anche su Bonifico CH, Revolut, Satispay, PayPal, Wise e TWINT, dove vale il solo tetto dei 140; le lettere accentate diventano da sole la lettera semplice, «caffè» → «caffe», e il campo mostra il testo convertito; restano solo lettere, numeri, spazi e . , - / ( ) ' + ? : — il resto, es. € ! «, si rifiuta dicendo quali togliere; non si ricorda: a ogni nuovo scambio nasce vuota, nome e IBAN restano ricordati) | «Bonifico SEPA / Intestatario: … / IBAN: …» e, solo se scritta, «/ Causale consigliata: …» (con SEPA Instant: «Bonifico SEPA Instant / …»); chi compra ha il «📋 Copia» su intestatario, IBAN e causale |
| Revolut | dal 9 nov 2026 tre bottoni sotto «Come vuoi ricevere su Revolut»: **RevTag** (di serie) → «Il tuo RevTag» → «@mariorossi»; **Telefono** → «Il numero di telefono del tuo Revolut» → «+39 333 1234567»; **IBAN** → «Intestatario (nome e cognome)» → «Mario Rossi» e «IBAN del tuo conto Revolut» → «LT12 3250 0000 0000 0000» | col RevTag «Revolut: @…»; col telefono «Revolut / Telefono: …»; con l'IBAN «Revolut / Intestatario: … / IBAN: …»; col «📋 Copia» sui dati |
| Satispay | «Numero di telefono Satispay» → «333 1234567» | «Satispay: …» |
| PayPal | «Email o link paypal.me» → «mario@esempio.it» | «PayPal: …» |
| Wise | «Il tuo Wisetag, l'email Wise o l'IBAN del conto Wise» → «@mariorossi» | «Wise: …», col «📋 Copia» |
| Contanti | «📍 Dove proponi di vedervi», «🕒 Quando» (§6) | l'appuntamento |
| Contanti al tabacchino | parte da solo, vedi §7 | il PayCode |
| un metodo che arriva da un'altra app | «Dove vuoi ricevere gli euro (<metodo>)» → «IBAN, @tag, numero…» | «<metodo>: …» |

Il bottone di chi compra cambia nome col metodo: «✅ Ho inviato gli
euro» (bonifico, Revolut, Satispay, PayPal, Wise), «✅ Ho consegnato i
contanti» (contanti di persona), «✅ Ho pagato al tabacchino»
(Barattozon).

---

## 6. Contanti di persona

### Prima: il tetto e la cauzione

- **Tetto**: al massimo **1000 €** per scambio in contanti, per chi
  pubblica e per chi prende. In «Info P2P»: «**Il tetto:** al massimo
  **1000 €** per scambio in contanti, sia per chi pubblica sia per chi
  prende. Sopra, si divide in più scambi: il rischio di ogni incontro si
  ferma lì.»
- **La regola**, ripetuta nel foglio Pubblica e nel dettaglio: a chi
  compra «Consegna i contanti solo quando chi vende preme «Libera i sats»
  davanti a te, e controlla che lo scambio risulti concluso prima di
  andare via.»; a chi vende «Conta i contanti davanti a chi ti paga, poi
  premi «Libera i sats» lì, davanti a lui: chi compra deve vedere lo
  scambio concluso prima di andare via.»
- **La zona di scambio** (dal 10 ott 2026): nel foglio «Pubblica»,
  appena fra i metodi c'è «💵 Contanti», sotto compare la sezione «Zona
  di scambio» col campo «Città o zona, es. Milano centro» e la riga
  «Solo indicativa: non scrivere il tuo indirizzo. Col nome del comune compari sulla mappa, al suo centro» (la seconda frase dal 31 ott 2026, con la mappa). È obbligatoria, al
  massimo 40 caratteri: senza, «⚡ Pubblica ordine» avvisa «Scrivi la
  zona di scambio: una città o una zona, come «Milano centro»». Dalla
  seconda volta il campo parte già compilato con l'ultima zona usata, e
  si può cambiare. Poi si legge sulla card del libro, sotto i metodi,
  nel dettaglio, sulla card «Scambi P2P» della home e nel post del
  canale: «📍 Milano centro». Gli ordini in contanti pubblicati prima
  non la mostrano. Sulle card del libro la voce è un'etichetta verde,
  «💵 Contanti».
- **La cauzione** (solo se accesa: leva `P2P_CAUZIONE` E coordinatore
  che la chiede; sul nodo: 3% dei sats, almeno 1.000 sats, solo a chi
  PRENDE, solo col metodo «Contanti»):
  1. 📱 Nel dettaglio: «🔐 **La cauzione di chi prende.** Per prendere
     quest'ordine in contanti blocchi una piccola cauzione di circa
     **<N> sats** (il 3%, almeno 1 000 sats): resta nel tuo wallet e
     **torna a fine scambio**. La perdi solo se un moderatore decide che
     non ti sei presentato all'incontro. Finché non è bloccata, l'ordine
     resta nel libro e qualcun altro può prenderlo.» Il primo passo
     diventa «Blocchi la cauzione e indichi dove ricevere i sats» (o «…e
     metti i sats in garanzia»).
  2. 🧑 Prende l'ordine. 📱 Toast «🔐 Tocca a te: blocca la cauzione»,
     stato «**Blocca la cauzione**» «Paga la richiesta: è una piccola
     cauzione che resta in sospeso nel tuo wallet e torna a fine scambio.
     Finché non è bloccata l'ordine resta nel libro, e qualcun altro può
     prenderlo prima di te.», riquadro «🔐 Cauzione da bloccare: <N>
     sats…», bottone «🔐 Blocca la cauzione» → foglio «🔐 Blocca la
     cauzione» («…Resta in sospeso nel tuo wallet e **torna a fine
     scambio**; la perdi solo se un moderatore decide che non ti sei
     presentato. Hai circa <n> minuti: scaduta, l'ordine resta nel libro
     e va ripreso.»).
  3. ✈️ Pagata da fuori: «🔐 **Cauzione bloccata ✓:** ora indica dove
     ricevere i sats.» (o «…ora paga la garanzia, la richiesta è
     nell'app.»). 📱 «🔐 Cauzione bloccata: <N> sats, in sospeso nel tuo
     wallet. Torna a fine scambio.»
  4. ⚠️ Non pagata in tempo: «**La cauzione non è stata bloccata in
     tempo**» «La richiesta è scaduta e l'ordine è tornato nel libro:
     nessun sat si è mosso. Se ti interessa ancora, riprendilo.» col
     bottone «↻ Riprendi l'ordine»; toast «Chiuso prima che la cauzione
     fosse bloccata: nessun sat si è mosso»; «La richiesta è scaduta:
     riprendi l'ordine, ne arriva una nuova».
  5. A fine scambio: ✈️ «🔐 La cauzione che avevi bloccato torna nel tuo
     wallet.» 📱 «🔐 Cauzione restituita: <N> sats sono tornati nel tuo
     wallet.»
  Spenta, «Info P2P» dice: «**La cauzione di chi prende:** in questo
  momento non c'è: chi prende un ordine in contanti non blocca niente
  prima dell'incontro.»

### L'appuntamento

1. 🧑 Chi vende, a garanzia bloccata, vede «📍 **Indica dove e quando
   vedervi**» (al posto di «Indica dove ricevere gli euro»).
2. 📱 Foglio «🤝 I vostri recapiti» coi campi «📍 Dove proponi di vedervi»
   (esempio «Bar Sport, piazza Garibaldi…») e «🕒 Quando»: la riga
   «**Scegli giorno e ora ▾**», che toccata apre sotto il **Giorno**
   (otto bottoni: «Oggi», «Domani», «mer 14»…), l'**Ora** e i
   **Minuti** a quarti d'ora — niente selettore del telefono, dal 12 ott
   2026 — e poi dice la scelta («mar 13 ott, 18:30»). Entro una
   settimana. Mentre scrive
   arrivano indirizzi veri («Indirizzi da © OpenStreetMap»), e c'è «📍 Usa
   la mia posizione». Sotto il luogo, una di queste:
   - «🧭 Indirizzo riconosciuto: chi compra avrà «Apri nel navigatore».»
     (o «🧭 Il punto è la tua posizione di adesso…») con «Togli»;
   - «👆 Scegline uno e chi compra avrà «Apri nel navigatore». A mano va
     bene, ma senza link.»;
   - «✋ Indirizzo non riconosciuto: chi compra non avrà il link al
     navigatore. Scegline uno dai suggerimenti o usa la tua posizione.»
3. 🧑 Tocca «📍 Invia a chi compra». 📱 Toast «Appuntamento inviato a chi
   compra ✓»; poi il bottone diventa «📍 Aggiorna l'appuntamento» con
   «✓ Appuntamento inviato. Se lo cambi, vale l'ultimo e chi compra viene
   avvisato.» e «🔒 Lo vedete solo tu e l'altra persona, nemmeno
   Barattolo. Il luogo resta salvato su questo dispositivo, l'ora no.»
4. Chi compra: ✈️ «📍 **<nome> ti ha indicato dove e quando vedervi.**
   Apri Barattolo → P2P → I miei scambi: giorno, ora e luogo sono lì,
   cifrati fra voi due. *Vai all'incontro solo se la pagina dello scambio
   dice «Sats in garanzia»: lo dice il coordinatore, non chi vende.*» Se
   cambia: «🕒 **<nome> ha cambiato l'appuntamento.**» (stessa coda).
   📱 In cima alla pagina: «🕒 Appuntamento: **<giorno, ora>**», «📍
   <luogo>», «🧭 Apri nel navigatore» (o «Indirizzo scritto a mano: niente
   link al navigatore. Se non lo trovi, chiedi a chi vende.»). Chi vende
   lì ha «✏️ Cambia l'appuntamento».
5. ⚠️ Errori: «Scegli giorno e ora dell'incontro»; «L'ora dell'incontro è
   già passata: scegline una nuova»; «Fissa l'incontro entro una
   settimana»; «I suggerimenti non rispondono: puoi scrivere l'indirizzo a
   mano.»

### All'incontro: «📍 Sono qui»

📱 Il riquadro dei contanti: in alto la regola breve («💶 Consegna i
contanti solo quando chi vende preme «Libera i sats» davanti a te.» / «💶
Conta i contanti davanti a chi ti paga, poi premi «Libera i sats» lì,
davanti a lui.»), poi «**1 📍 Sono qui** quando arrivi · facoltativo» con
«Registra ora e posizione: facoltativo, ma aiuta a risolvere le
dispute.» e il bottone «📍 Sono qui», le due righe delle presenze, la
regola della disputa e «Consigli per l'incontro», poi «2 Poi, al momento
di pagare» (chi compra) / «2 Poi, contati i contanti» (chi vende).

1. 🧑 Ognuno, arrivato, tocca «📍 Sono qui» dal suo telefono (il telefono
   chiede la posizione: si può dire di no). 📱 «Registro ora e posizione…»
   → toast «📍 Presenza registrata alle <ora>» oppure «…, SENZA posizione:
   il telefono non l'ha data». Righe: «✓ Hai segnato la presenza alle
   <ora> · con la posizione» / «Chi vende non ha ancora segnato la
   presenza» → «✓ Chi vende ha segnato la presenza alle <ora>». Poi c'è
   «📍 Segna di nuovo». L'altro vede l'ora, mai la posizione.
2. 🧑 Chi compra consegna e tocca «✅ Ho consegnato i contanti». 📱 «Hai
   consegnato i contanti?» — «Dillo quando consegni 50,00 € a chi vende,
   lì di persona. <regola> Da qui non potrai più annullare: se qualcosa va
   storto, resta la disputa.» — «Sì, li ho consegnati». Se non aveva
   segnato la presenza, prima: «📍 Non hai segnato «Sono qui». Se chi vende
   dice di non aver ricevuto i contanti e non c'è la prova d'incontro, in
   disputa si dà ragione a chi vende. Puoi tornare indietro e segnarlo
   adesso, o proseguire.» con «Indietro». Stato «**Contanti consegnati**»
   «Hai detto di aver consegnato i contanti: chi vende li conta e libera i
   sats davanti a te.»
3. Chi vende: ✈️ «💶 **<nome> dice di averti consegnato 50,00 € in
   contanti:** contali e libera i sats, lì di persona. *Libera solo dopo
   averli contati, davanti a chi ti paga.*» 🧑 Conta, tocca «🔓 Libera i
   sats». 📱 «Hai contato i contanti davanti a chi ti ha pagato?» — «Libera
   i sats solo lì, davanti a chi ti ha dato 50,00 € in contanti, dopo
   averli contati insieme. I sats partono verso chi compra e non tornano
   indietro.» — «Sì, li ho contati: libero i sats».

### Se uno non si presenta

- Non c'è nessun gesto automatico: i sats restano in garanzia (§9).
  Le strade sono l'**annullo d'accordo** (§8) o la **disputa** (§10).
- In disputa vale la regola scritta prima: «Se chi vende dice di non aver
  ricevuto i contanti e non c'è la prova d'incontro, in disputa si dà
  ragione a chi vende. Ma se chi compra ha segnato la presenza all'ora e
  vicino al luogo dell'appuntamento e chi vende no, la disputa non va in
  automatico a chi vende: decide il moderatore.»
- Con la cauzione accesa il moderatore può **bruciarla** a chi non si è
  presentato. ✈️ A lui: «🔐 **La tua cauzione è stata bruciata: <N>
  sats.** Un moderatore ha deciso che non ti sei presentato all'incontro:
  metà va a <l'altro>, metà al servizio.» All'altro: «⚖️ **Metà della
  cauzione di <l'altro> è tua: <N> sats.** Apri la pagina dello scambio
  nell'app e dai una fattura di quell'importo entro quindici giorni: dopo,
  il servizio se la tiene.» 📱 Riquadro «⚖️ Metà della cauzione
  dell'altra persona è tua: <N> sats. Dai una fattura entro il <data>:
  dopo, il servizio se la tiene.» con «⚡ Incassa <N> sats» → foglio «⚖️
  Incassa la cauzione» (fattura di quell'importo esatto; errori «Questa
  non sembra una fattura Lightning», «La fattura deve essere di <N> sats
  esatti: questa è di <M>») → «⚡ Fattura inviata ✅», poi «⚖️ Cauzione
  incassata: <N> sats sono arrivati nel tuo wallet.»

---

## 7. Barattozon (Contanti al tabacchino)

Il metodo in una riga, come lo dice l'app a chi vende: «Con Barattozon
fai pagare in contanti alla cassa del tabacchino un tuo ordine Amazon:
chi lo paga riceve cifrati codice, importo e scadenza appena prende
l'ordine, e paga solo quando la pagina dice «Sats in garanzia». Non vede
nome, indirizzo né cosa hai comprato. Per pagare non serve alcun
documento. Chi paga tiene lo scontrino in caso di
disputa.»

### 7a. Chi pubblica (vende sats)

1. 🧑 Fa un ordine su Amazon con «paga in contanti nel punto vendita».
   Amazon manda una mail con PayCode (nove cifre), importo coi centesimi
   e scadenza (72 ore). Non vale per Amazon Warehouse, contenuti
   digitali, oro, abbonamenti a Prime, buoni regalo e acquisti 1-Click.
2. 🧑 Nel libro, **solo su «Vendi BTC»**, entra in Barattozon in uno di
   tre modi: tocca la linguetta col logo Barattozon sotto il +; tiene
   premuto il + e lo **trascina giù** sul logo (la linguetta si illumina,
   si lascia lì sopra); oppure apre il + e sceglie «Contanti al
   tabacchino» fra i metodi (gli altri metodi si spengono).
   📱 Il titolo del foglio diventa il logo Barattozon. Il riquadro della
   valuta sparisce (il PayCode è sempre in euro) e quello dei metodi si
   chiama «Chi prende paga il tuo ordine Amazon» (in «Compra BTC»: «Paghi
   in contanti l'ordine Amazon di chi vende»), dal 19 nov 2026. Poi il «Tipo di
   prezzo», con la nota: a mercato «A prezzo di mercato i sats si
   calcolano quando qualcuno prende l'ordine, col premio del passo 4. Per
   quel calcolo l'importo è arrotondato per eccesso all'euro intero: la
   differenza la metti tu.»; a fisso «A prezzo fisso i sats li calcoli
   adesso, sui centesimi esatti e al cambio di oggi: chi prende li vede
   fermi, e la convenienza si muove col bitcoin.»
   Poi il percorso, con la testata «Passo 1 di 4 · Il PayCode» (e via
   così) e il riquadro «🧾 …» qui sopra:
   - **1 Il PayCode** — una riga, «Incolla il PayCode» (poi le nove
     cifre, «479-868-518»), che al tocco apre dal basso il foglio «🧾 Il
     PayCode» (dal 9 ott 2026, sera): «Le nove cifre della mail di Amazon,
     coi trattini o senza. Viaggia cifrato: lo legge solo chi prende
     l'ordine.», un campo grande, «📋 Incolla dagli appunti» (prende le
     nove cifre anche da una riga intera della mail), «Conferma» e
     «Annulla». Se gli appunti non si leggono: «Non riesco a leggere gli
     appunti: tieni premuto sul campo e scegli «Incolla»». Dal 16 ott
     2026, fra «Incolla» e «Conferma», «**Codice a barre** (facoltativo)»:
     «Incolla il link del PDF di Amazon o il numero lungo sotto le barre:
     alla cassa si mostra lo stesso codice.», un campo («https://… oppure
     0100…»). Incollato il link del PDF (anche nel campo del PayCode) si
     riempiono tutti e due; sotto compare il codice piccolo e «✓ Codice di
     Amazon, col tuo PayCode dentro.». Se il codice è di un altro
     PayCode: «Questo codice a barre è di un altro PayCode: dentro non c'è
     il 479-868-518» e «Conferma» spento; se non è un codice Amazon: «Non è
     il codice a barre di un PayCode Amazon: copia il link del PDF o il
     numero lungo sotto le barre». Sotto la riga
     restano «Nove cifre, coi trattini o senza. È il codice che chi
     compra dà alla cassa del tabacchino: viaggia cifrato, e lo legge
     solo chi prende l'ordine.» e la riga delle esclusioni Amazon.
   - **2 L'importo esatto** — una riga, «Scrivi l'importo» (poi «23,47
     €»), che apre il foglio «💶 L'importo esatto»: «Da 25 € a 999 €, coi
     centesimi della mail di Amazon.», la cifra grande, il tastierino
     (1-9, virgola, 0, ⌫), «Conferma» e «Annulla». Sotto la riga resta
     «Quello scritto sulla mail di Amazon, coi centesimi: al tabacchino si
     paga esattamente quella cifra. Amazon accetta i contanti fino a
     **999 €** per ordine, senza commissione; un PayCode Barattozon vale
     almeno **25 €**.»
   - **3 Quando scade il PayCode** — una riga, «Scegli quando scade»
     (poi «Scade lunedì 12 ottobre alle 14:30»), che al tocco apre dal
     basso il foglio «⏳ Quando scade il PayCode» (dal 9 ott 2026, al
     posto del selettore di sistema): «Copiala dalla mail di Amazon:
     deve stare fra un'ora e 72 ore da adesso. Prima il giorno, poi
     l'ora e i minuti.», le chip del **Giorno** («Oggi», «Domani», poi
     «dom 11 ott», «lun 12 ott»), la griglia delle **Ore** (00-23) e
     quella dei **Minuti** (di cinque in cinque; le celle fuori dalla
     finestra sono spente), la riga «Scade lunedì 12 ottobre alle 14:30
     · fra 2 giorni e 23 ore», i bottoni «Conferma» e «Annulla». Sotto
     la riga resta l'aiuto: «⏳ Amazon dà 72 ore dal checkout: copia la
     scadenza dalla mail. Deve stare fra un'ora e 72 ore da adesso. Nel
     libro l'ordine resta fino a **due ore prima** di quella scadenza,
     per lasciare a chi paga il tempo di andare al tabacchino; poi esce
     da solo.» (Dal 12 ott 2026 quel «due ore» è il margine VERO: dove
     chi pubblica ha tre ore per rispondere si legge «**4 ore e 30
     minuti prima**».)
   - **4 Il premio** — cursore da −20 a +20 (si può anche scrivere a
     mano, toccando la cifra con la matita), e la riga che fa il conto:
     «Chi paga al tabacchino riceve circa <N> sats al cambio di adesso,
     cioè il 5% in meno del cambio: risparmi tu. La cifra esatta si fissa
     alla presa, su 26 €.» (a premio negativo «…in più del cambio: lo
     paghi tu per la comodità.»; a zero «…, il cambio pieno.»). Sotto: «Da
     −20 a +20%, a numeri interi: il segno decide il verso. **Premio più
     basso = più conveniente per chi paga = più probabile che qualcuno lo
     prenda in tempo.**»
   - Fatti i quattro: «Tutti e quattro i passi sono fatti: rileggi e
     pubblica.» Ogni passo fatto ha il tondo col ✓.
3. **La ✕ rossa**: se il valore del passo 2 o del passo 3 è sbagliato, il
   tondo col numero diventa **rosso con la ✕** e sotto il campo compare
   la frase in rosso. Per l'importo sotto i 25 €: «Un PayCode Barattozon
   vale almeno 25 €: sotto non si pubblica». Altre: «Amazon accetta il
   pagamento in contanti fino a 999 € per ordine»; «Scrivi l'importo
   dell'ordine Amazon, coi centesimi se servono»; «La scadenza è già
   passata: serve un PayCode nuovo»; «Scade troppo presto: serve almeno
   un'ora perché qualcuno vada al tabacchino»; «Troppo lontana: un PayCode
   vale al massimo 72 ore»; «Troppo lontana: la garanzia copre al massimo
   <n> ore da adesso». Mentre si scrive la ✕ aspetta: compare dopo circa
   0,7 secondi di pausa, o uscendo dal campo; corretto il valore, sparisce.
4. 🧑 Tocca «[logo] **Rileggi e pubblica**». 📱 Riepilogo «**Il tuo PayCode,
   in breve**»: «PayCode: …», «Importo: 25,47 €», «Scade il: …», «Prezzo:
   di mercato, sats calcolati alla presa» (o «fisso, sats calcolati
   adesso»), «Premio: …», la riga del conto, «Per il calcolo dei sats
   l'importo è arrotondato a 26 €: la differenza di 0,53 € la metti tu.»
   (a fisso: «Tu blocchi <N> sats in garanzia, e l'ordine Amazon lo paga
   chi li riceve.»), «Nel libro fino alle <ora> del <giorno>, poi esce da
   solo.» Bottone «Pubblica». Poi come §4.
5. Quando qualcuno prende: ✈️ «🧾 **Il tuo PayCode è stato preso da
   <nome>!** Vendi <N> sats per 25,47 €.» + il passo dopo. Il PayCode
   **parte da solo** verso chi ha preso, appena il server riconosce chi è:
   toast «🧾 PayCode, importo e scadenza sono partiti verso chi compra ✓».
   ⚠️ Se non lo riconosce: «🧾 Il PayCode non è partito da solo: non
   sappiamo ancora chi ha preso» (o «…chi ha preso usa un'app esterna a
   Barattolo») e il bottone «🧾 Mandalo da qui lo stesso» → «Mandare il
   PayCode a mano?».
6. Si blocca la garanzia come in §3. Stato «**Sats in garanzia**» «I tuoi
   sats sono bloccati. Chi compra paga al tabacchino col tuo PayCode e
   segna «pagato»: poi controlli su Amazon e liberi i sats.», con la riga
   «✋ Aspetta · Chi compra deve pagare il tuo PayCode al tabacchino» (dal
   15 ott 2026; prima «…deve inviarti gli euro»). Il bottone grigio che
   riapre il foglio è «🧾 **Il PayCode**».
   ⚠️ Se il PayCode NON è partito (dal 15 ott 2026: l'app era chiusa
   quando l'ordine è stato preso, per esempio la garanzia pagata da
   Phoenix): riaprendo l'app parte da solo, dopo qualche secondo («Il
   PayCode sta partendo da solo verso chi compra.»), col toast di sopra.
   Se non può partire da solo (un altro dispositivo, o il server non sa
   ancora chi ha preso): «👉 tocca a te» con «Il PayCode non è ancora
   arrivato a chi compra: toccalo qui sotto per mandarlo.» e il bottone
   «🧾 **Manda il PayCode a chi compra**», che apre il foglio «🧾 **Il
   PayCode per chi compra**» coi tre campi (PayCode, importo, scadenza),
   il quarto facoltativo dal 16 ott 2026 («Codice a barre (facoltativo):
   link del PDF di Amazon o numero lungo»; storto non parte, con la frase
   del foglio di pubblicazione) e
   lo stesso bottone «🧾 Manda il PayCode a chi compra»; dopo l'invio il
   bottone è «🧾 Aggiorna il PayCode» e sotto «✓ PayCode inviato. Se lo
   cambi, vale l'ultimo: cambialo solo se chi compra non ha ancora
   pagato.» ✈️ A
   garanzia bloccata: «🔒 **Garanzia bloccata ✓:** ora manda il PayCode
   a chi compra: tocca «🧾 Manda il PayCode a chi compra» nella pagina
   dello scambio.»
7. Quando chi compra segna «pagato»: ✈️ «🧾 **PayCode pagato: controlla su
   Amazon.** <nome> dice di aver pagato 25,47 € in contanti al
   tabacchino. Apri il tuo ordine su Amazon: se risulta saldato libera i
   sats, se no apri una disputa — dalla pagina dello scambio. *Non esiste
   una conferma automatica e i sats non si liberano da soli. Hai 24 ore a
   vista: te lo ricordiamo qui.*» 📱 Stato «**PayCode pagato: controlla su
   Amazon**» e il riquadro «🔎 Controlla su Amazon che l'ordine risulti
   pagato» con «Decidi entro le <ora> del <giorno>: <conto alla
   rovescia>» e i due bottoni «✅ **Risulta pagato: libera i sats**» e
   «🚨 **Non risulta pagato: apri una disputa**», più «Se non fai niente,
   i sats restano in garanzia e chi ha pagato può aprire lui la disputa: a
   decidere sarà un moderatore, e lo scontrino conta. Ti ricordiamo su
   Telegram dopo un'ora, sei ore e venti ore.»
   ✈️ I tre promemoria (dopo 1 h, 6 h, 20 h, solo se lo scambio è fermo):
   «🧾 Promemoria: un'ora fa chi compra ha detto di aver pagato il tuo
   PayCode al tabacchino…», «🧾 Sono passate sei ore…», «⏰ Venti ore da
   quando chi compra ha detto di aver pagato il tuo PayCode: le 24 ore
   stanno finendo…».
   🧑 Libera: «Liberi i sats?» — «Fallo solo se su Amazon il tuo ordine da
   25,47 € risulta pagato davvero. I sats partono verso chi compra e non
   tornano indietro.» In «I miei scambi» resta «Amazon pagato: 25,47 € per
   <N> sats» (finché è aperto, dal 19 nov 2026: «Amazon da pagare: 25,47 €
   per ≈ <N> sats»; annullato: «Amazon 25,47 € · per <N> sats»).

### 7b. Chi prende (compra sats pagando il PayCode)

1. 📱 Su «Compra BTC» la card ha il logo Barattozon. Nel dettaglio
   («Stai comprando sats») c'è «📖 Come funziona, passo per passo» (porta
   a «Info P2P») e, se mancano meno di sei ore: «⏳ Occhio al tempo:
   questo ordine esce dal libro fra meno di sei ore (o «…di un'ora»), e il
   PayCode scade almeno due ore dopo. Devi fare in tempo ad andare al
   tabacchino e pagare: se il PayCode scade prima, lo scambio va annullato
   e non ricevi i sats.» Passi: «Indichi dove
   ricevere i sats» → «Chi vende li mette in garanzia» → «Paghi il PayCode
   al tabacchino» → «I sats arrivano a te».
2. 🧑 Compra, dà l'indirizzo sats (come §2b). ✈️ A garanzia bloccata: «🔒
   **<nome> ha bloccato i sats in garanzia.** Appena ti manda il PayCode,
   tocca a te.» (o, se è già arrivato, «🔒 **<nome> ha bloccato i sats in
   garanzia e ti ha già mandato il PayCode:** tocca a te.»; dal 15 ott
   2026, prima «…dove inviare 25,47 €»). 📱 Il riquadro «🧾 Il PayCode
   da pagare al tabacchino» compare con codice (e «📋»: «PayCode copiato
   📋»); sotto (dal 16 ott 2026), se chi vende ha dato il codice a barre,
   il bottone «**📊 Mostra il codice alla cassa**»: il codice del PDF di
   Amazon a tutto schermo, fondo bianco, girato sul lato lungo, col
   PayCode in chiaro, «39,99 € in contanti · scade …» e «Alza la
   luminosità dello schermo · tocca per chiudere» (si chiude anche con
   «indietro»); se non l'ha dato: «Il codice a barre non c'è: chiedi a
   chi vende il PDF di Amazon, o fai digitare il PayCode alla cassa.».
   Poi «Importo 25,47 € in contanti», «Scade il …», «Tempo che resta:
   <conto>», e i quattro passi, NUMERATI da 1 a 4 (dal 10 ott 2026: dove
   andare, cosa dire, cosa guardare): «**Trova un punto abilitato**:
   mappa di Amazon. Senza account Amazon: cerca per CAP su PuntoLis e
   spunta «Amazon Paga in Contanti».» (due link: «mappa di Amazon» apre
   https://www.amazon.it/cpe/locations/paycode, che chiede di entrare con
   un account Amazon, uno qualsiasi; «PuntoLis» apre
   https://www.puntolis.it/it/servizi-al-cittadino.html, pubblica: si
   scrive il CAP, si tocca il tasto dei filtri e sotto «Servizi al
   cittadino» si spunta «Amazon Paga in Contanti») / «Mostra il codice
   alla cassa:
   **«Devo pagare un ordine Amazon in contanti con un PayCode»**. Non una
   ricarica, non un buono regalo.» / «Controlla lo scontrino: **pagamento
   dell'ordine**, non «codice acquisto» o buono. Tienilo: è la tua
   prova.» / «Torna qui e tocca **«Ho pagato al tabacchino»**». Sotto i
   passi, su fondo rosso tenue: «⚠️ **Ti danno un buono regalo?** Non
   toccare «Ho pagato»: scrivi a chi vende e decidete insieme.»
   Finché la garanzia non c'è: «⚠️ **Non
   inviare ancora niente:** aspetta che questa pagina dica «Sats in
   garanzia».»
3. 📱 A garanzia bloccata: «**Sats in garanzia**» «I sats sono al sicuro in
   garanzia. Vai al tabacchino col PayCode qui sotto, paga in contanti alla
   cassa, tieni lo scontrino e poi torna qui a segnare «pagato».»
4. 🧑 Va in un **punto abilitato al PayCode** (la mappa di Amazon, o il
   CAP scritto a chi vende), mostra il codice e dice «devo pagare un
   ordine Amazon in contanti con un PayCode» — non una ricarica, non un
   buono regalo —, paga in contanti alla cassa, **controlla e tiene lo
   scontrino**, torna e tocca «✅
   Ho pagato al tabacchino». 📱 «Hai pagato il PayCode al tabacchino?» —
   «Dillo solo dopo aver pagato davvero 25,47 € in contanti alla cassa.
   Tieni lo scontrino: chi vende controlla su Amazon che l'ordine risulti
   saldato e libera i sats. Da qui non potrai più annullare: se qualcosa va
   storto, resta la disputa.» e, in una riga sua, «⚠️ Se ti hanno dato un
   buono regalo, non confermare.» — «Sì, ho pagato». Stato «**PayCode pagato**»
   «Hai detto di aver pagato al tabacchino. Chi vende controlla su Amazon
   che l'ordine risulti saldato e libera i sats: tieni lo scontrino, è la
   tua prova.»
5. ✈️ Alla fine: «✅ **Sats rilasciati!** <N> sats in arrivo al tuo
   recapito.» In «I miei scambi»: «Hai ricevuto <N> sats pagando 25,47 € al
   tabacchino».

### ⚠️ Barattozon: le scadenze e cosa va storto

- Alla cassa emettono un **buono regalo Amazon** (o una ricarica) invece di
  pagare il PayCode (successo il 10 ott 2026 in una tabaccheria PuntoLis):
  l'ordine di chi vende non risulta pagato. 🧑 Chi compra **non tocca «Ho
  pagato al tabacchino»**: scrive prima a chi vende e decidono insieme. Lo
  dicono l'avviso rosso sotto i quattro passi e «Info P2P» («**Se ti danno
  un buono regalo.**»).
- Chi paga non ha un account Amazon (la mappa lo chiede): cerca per CAP su
  PuntoLis (il link nel primo passo), oppure scrive il suo CAP
  a chi vende. 📱 A chi vende, a sats in garanzia, sotto lo stato: «🗺️ Se
  chi paga ti scrive il suo CAP, cercagli un punto abilitato sulla mappa
  di Amazon.» («mappa di Amazon» è lo stesso link).
- Il PayCode si avvicina alla scadenza (a sats in garanzia): 📱 «Il PayCode
  scade fra meno di sei ore» / «Il PayCode scade fra meno di un'ora» /
  «Il PayCode è scaduto», con la frase per lato (a chi compra, scaduto:
  «Non si può più pagare al tabacchino. Se non l'hai pagato in tempo,
  tocca «✕ Annulla»: i sats tornano a chi li ha bloccati. Se l'hai pagato
  prima della scadenza, tieni lo scontrino: chi vende lo vede pagato su
  Amazon e libera.»). Il bottone «✕ Annulla» diventa arancione.
  ✈️ «⏳ Un tuo scambio in contanti al tabacchino scade fra circa sei
  ore…» e «⏰ Un tuo scambio in contanti al tabacchino scade fra meno di
  un'ora…».
- Nessuno prende entro la scadenza del libro: ✈️ «⏰ **Nessuno ha pagato
  il tuo PayCode entro la scadenza del libro:** l'ordine è uscito dalla
  vetrina (…). La scadenza del libro cade almeno due ore prima di quella Amazon…
  Quando scade anche lui, l'ordine Amazon va rifatto e ripubblicato con un
  PayCode nuovo.»
- Errori nel foglio del recapito (se il PayCode si manda a mano): «Il
  PayCode ha 9 cifre, come 479-868-518»; «Scrivi la scadenza come
  17/09/2026 alle 14:30»; «L'importo dell'ordine e' una cifra in euro,
  coi centesimi se servono (23,47)».

---

## 8. Annullare

### Da solo, prima che qualcuno prenda il mio ordine

1. 🧑 Chi ha pubblicato apre il suo ordine (dal libro «È il tuo ordine —
   tocca per aprirlo», o da «I miei scambi» → gruppo «Nel libro») e tocca
   «**✕ Annulla l'ordine**».
2. 📱 «**Annulli l'ordine?**» — «L'ordine esce dal libro. Nessuno ha ancora
   scambiato niente con te.» — «Sì, annulla» / «Indietro».
3. 📱 «Sto annullando l'ordine…» → «Ordine annullato ✓». La pagina resta
   aperta e dice «**Ordine annullato**» «È uscito dal libro prima che
   qualcuno lo prendesse: nessun sat si è mosso.» Nessun avviso a nessuno.

### Dopo la presa, prima della garanzia

🧑 Una delle due parti tocca «**✕ Annulla**». 📱 Il foglio dice «**Annulli
lo scambio?**» — «Lo scambio si annulla subito, senza bisogno del sì
dell'altra persona, e nessuno perde niente: se i sats erano già bloccati,
tornano a chi li ha bloccati.» — «Sì, annulla». Il coordinatore annulla
davvero subito: toast «Scambio annullato ✓», e si torna a «I miei
scambi». (I sats possono essere già bloccati quando chi vende ha preso un
ordine di acquisto: paga la garanzia prima che chi compra dia la fattura.)
✈️ All'altra persona: se ha annullato chi aveva preso, a chi aveva
pubblicato «🔄 **<nome> ha annullato lo scambio.** Il tuo ordine è tornato
in vetrina: non devi fare niente.»; se ha annullato chi aveva pubblicato,
a chi aveva preso «❌ **<nome> ha annullato lo scambio.** I sats
eventualmente in garanzia tornano a chi vende.» A chi vende e aveva già
bloccato i sats, al posto di quella frase (o in coda al ritorno in
vetrina): «I sats che avevi bloccato in garanzia sono tornati a te.»
✈️ E a chi ha annullato: «❌ **Hai annullato lo scambio con <nome>.**»
— più «I sats che avevi bloccato in garanzia sono tornati a te.» se li
aveva bloccati, e la riga della cauzione se l'aveva messa.

### D'accordo con l'altro, a sats in garanzia

1. 🧑 A propone: «✕ Annulla» → «Annulli lo scambio?» (come sopra) →
   «Chiedo di annullare…» → «Richiesta di annullo inviata».
   📱 A vede «**Hai chiesto di annullare**» «Serve anche il sì dell'altra
   persona.»
2. ✈️ B riceve: «↩️ **<nome> chiede di annullare lo scambio.** Se sei
   d'accordo, annulla anche tu dalla pagina dello scambio; se no non fare
   niente, e lo scambio continua.»
   📱 B vede «**L'altra persona vuole annullare**» «Se sei d'accordo, i sats
   tornano a chi li ha bloccati.» col bottone «🤝 Accetta di annullare».
3. 🧑 B accetta: «**Accetti di annullare?**» — «Lo scambio si chiude e i
   sats tornano a chi li aveva bloccati. Nessuno perde niente.» — «Sì,
   annulliamo» → «Accetto di annullare…» → «Scambio annullato ✓».
4. ✈️ A riceve: «❌ **<nome> ha accettato di annullare: lo scambio è
   annullato.** I sats eventualmente in garanzia tornano a chi vende.»
   (se A vende: «…I sats che avevi bloccato in garanzia sono tornati a
   te.»). ✈️ B riceve: «❌ **Hai accettato di annullare: lo scambio con
   <nome> è annullato.**» — più la stessa frase dei sats, se a vendere è
   B.
   📱 Tutti e due: «**Scambio annullato**» «Nessuno ha perso niente: i sats
   sono tornati a chi li aveva bloccati.» (e la riga della cauzione, se
   c'era).

Se B non fa niente, lo scambio continua. **Dopo «Ho inviato gli euro» il
bottone «✕ Annulla» non c'è più**: resta solo «⚠️ Apri una disputa» (dal
13 ott 2026; prima «⚠️ C'è un problema»). In disputa si può ancora annullare d'accordo: «La disputa è
aperta, ma potete ancora chiuderla fra voi: se anche l'altra persona è
d'accordo lo scambio si annulla, la disputa si chiude e i sats tornano a
chi li ha bloccati.» (a chi compra in più: «Se hai già inviato gli euro
non annullare: aspetta il moderatore.»).

⚠️ Storto: «Aspetta: la risposta non è ancora arrivata»; «Risulta già una
tua richiesta di annullare: ora serve il sì dell'altra persona. Se non
l'avevi chiesto tu, scrivici»; «Non è riuscito: <motivo>»; «La risposta
tarda: controllo com'è andata…».

---

## 9. Scadenze

| Cosa | Quanto | Cosa succede |
|---|---|---|
| Un ordine nel libro | 7 giorni (168 h, dal nodo) | «Info P2P»: «Un ordine vive nel libro **7 giorni**. Scaduto quello sparisce da solo, e non è successo niente.» ✈️ a chi l'ha pubblicato: «⏰ **Il tuo ordine è scaduto** senza che la presa fosse completata: vendevi/compravi <N> sats per <cifra> via <metodo>. Puoi ripubblicarlo quando vuoi.» |
| Un ordine Barattozon | fino a 2 h prima della scadenza del PayCode (mai oltre 72 h) | esce da solo, avviso dedicato (§7) |
| Ogni passo dopo la presa | <n> minuti, letti dal coordinatore (15 fino al 10 ott 2026, poi 30) | «Preso l'ordine, **ogni passo ha <n> minuti**, e il primo tocca sempre a chi l'ha preso: se compri, dici dove vuoi i sats e poi chi vende li blocca; se vendi, blocchi i sats e poi chi compra dice dove li vuole. Il cronometro **riparte a ogni mossa**.» Se manca chi ha **preso**, l'ordine torna nel libro; se manca chi ha **pubblicato**, si chiude. Nessuno perde niente. |
| Il primo passo di chi ha PUBBLICATO (col nodo alla `-bar8`) | 3 ore, lette dal coordinatore | l'ordine torna nel libro; alla seconda presa di fila senza risposta si toglie. Dal 12 ott 2026, con la leva, a chi ha pubblicato conta come scambio non completato (vedi «Il tempo di chi pubblica») |
| La richiesta della cauzione | qualche minuto (lo dice il foglio) | l'ordine torna nel libro, va ripreso |
| Sats in garanzia fino alla scadenza, col recapito ricevuto e gli euro mai segnati | circa quattro giorni | dal 10 ott 2026 a chi **compra** conta come scambio non completato. ✈️ in coda a «La garanzia è arrivata a scadenza…»: «Gli euro non risultano inviati. Questo conta come scambio non completato. Il primo è tollerato; …» (la riga di §3). Senza recapito, o col «pagato» segnato, o con una disputa, non si conta a nessuno. |
| Sats già in garanzia | circa quattro giorni | «Coi sats in garanzia avete **circa quattro giorni**. Se chi compra non ha ancora detto di aver pagato, allo scadere i sats **tornano da soli a chi vende**; se l'ha detto, si apre una disputa.» Dal sorgente della 0.19.0: il coordinatore si muove a ~92 ore; una disputa già aperta e non decisa la chiude LND a ~94 ore, coi sats a chi vende. ✈️ «⏰ **La garanzia è arrivata a scadenza: lo scambio è annullato.** I sats tornano a chi vende.» |
| Barattozon, dopo «pagato» | 24 ore «a vista» per chi vende | promemoria a 1, 6, 20 ore; poi nulla di automatico |
| Sats in garanzia, recapito non ancora dato | nessuna scadenza prima dei quattro giorni | ✈️ a chi vende un promemoria a 1 e 6 ore dalla garanzia bloccata (dal 10 ott 2026, sera) |
| Sats in garanzia, euro non ancora segnati | nessuna scadenza prima dei quattro giorni | ✈️ a chi compra un promemoria a 1, 6 e 24 ore dalla garanzia bloccata (dal 10 ott 2026; non col contanti di persona) |
| Dopo «pagato», ogni altro metodo | nessuna scadenza prima dei quattro giorni | ✈️ a chi vende un promemoria a 1, 6 e 20 ore (dal 10 ott 2026) |
| La fattura di chi compra | meglio almeno un giorno | se scade prima del rilascio: «Serve una fattura nuova» |
| Appuntamento in contanti | entro una settimana | «Fissa l'incontro entro una settimana» |
| Metà della cauzione vinta | 15 giorni per incassarla | dopo «il servizio se la tiene» |
| Righe chiuse in «I miei scambi» | 30 giorni (24 h le prese rifiutate) | spariscono da sole; restano i conclusi senza recensione |

📱 Il tempo si vede: la riga sul bordo della card del libro, «Tempo rimasto: …» nel
dettaglio, l'orologio dentro il foglio da pagare.

---

### Il tempo di ogni passo: l'avviso, il promemoria, il conto alla rovescia (10 ott 2026)

Due gesti hanno un cronometro sul coordinatore: **bloccare la garanzia**
(chi vende) e **dire dove ricevere i sats** (chi compra). I minuti li
decide il coordinatore (`expiration_seconds`) e li leggono da soli sia
l'app sia gli avvisi: qui sotto `<n>` è quel numero (15 fino al 10 ott
2026, 30 da quando il nodo è stato girato).

- ✈️ **Il primo avviso dice quanto tempo c'è.** In coda a «Paga la
  garanzia: la richiesta è nell'app.», a «…indica dove ricevere i sats.»
  e alle due «Cauzione bloccata ✓» compare una riga a capo: «⏳ **Hai
  <n> minuti**, poi lo scambio si annulla.» Se il server non ha ancora
  letto il numero dal coordinatore (i primi secondi dopo un riavvio) la
  riga non c'è.
- ✈️ **A metà tempo, un promemoria** a chi non ha ancora fatto il
  gesto: «⏳ **Restano circa <m> minuti per bloccare la garanzia**,
  altrimenti lo scambio si annulla.» (a chi compra: «…per indicare dove
  ricevere i sats…»), con sotto il bottone «**⚡ Apri lo scambio**» che
  porta alla pagina di quello scambio. Su Nostr il bottone è una riga in
  coda col link. Uno solo per scambio e per gesto; non parte se il gesto
  è già fatto, se lo scambio è annullato o se non resta nemmeno un
  minuto. Arriva anche a chi ha preso con l'app in mano e poi l'ha
  posata.
- 📱 **Nella pagina dello scambio**, sopra il bottone del gesto, una
  riga arancio tenue col conto alla rovescia: «⏱ Hai ancora **<mm:ss>**
  per bloccare i sats, poi lo scambio si annulla.» (a chi compra: «…per
  dire dove ricevere i sats…»). A tempo finito diventa grigia: «⌛ Il
  tempo per bloccare i sats è finito: lo scambio sta per annullarsi.» —
  non dice «annullato», perché lo decide il coordinatore, che passa una
  volta al minuto. Nel foglio «🔒 Blocca i sats» resta la riga di sempre
  («⏱ Scade tra <mm:ss>»), con la stessa scadenza.

### Il tempo di chi pubblica: le sue ore, la pausa, il badge (12 ott 2026)

⚠️ DUE INTERRUTTORI, e prima di girare si guardano tutt'e due. La leva
del VPS (`P2P_TEMPO_DI_CHI_PUBBLICA`, pannello «⚙️ Stato delle leve»)
accende pausa, badge e avvisi; le ORE di chi pubblica le dà il nodo
(dalla `-bar8`: tre ore, e l'ordine che torna nel libro). Con la leva
accesa e il nodo di prima, chi pubblica ha ancora i minuti di tutti e
le frasi qui sotto restano quelle di §«Il tempo di ogni passo».

**I due tempi (col nodo alla `-bar8`).**
- 📱 «Info P2P» → «I tempi»: «Preso l'ordine, il primo passo tocca sempre
  a chi l'ha preso, che ha **30 minuti**: ha il telefono in mano. Poi
  tocca a chi l'ha pubblicato, che ha **3 ore**: non sa quando glielo
  prenderanno. …» e sotto: «Se il tempo scade **prima** che i sats siano
  bloccati, la richiesta di pagamento si annulla e **nessuno perde
  niente**: l'ordine **torna nel libro** per qualcun altro. Se a non
  rispondere è chi l'ha *pubblicato*, alla **seconda presa di fila**
  senza risposta l'ordine si toglie.»
- ✈️ **A chi ha pubblicato, il primo avviso**: in coda a «Paga la
  garanzia: la richiesta è nell'app.» la riga «⏳ **Hai 3 ore**, poi
  l'ordine torna nel libro e ti conta come scambio non completato.»
- ✈️ **Tre promemoria** a chi ha pubblicato e non ha ancora fatto il
  gesto: a **10 minuti**, a **un'ora** e **mezz'ora prima** della fine:
  «⏳ **Restano circa 2 ore e 50 minuti per bloccare la garanzia**,
  altrimenti l'ordine torna nel libro e ti conta come scambio non
  completato.», col bottone «**⚡ Apri lo scambio**». A chi ha PRESO resta
  il promemoria solo, a metà dei suoi 30 minuti.
- 📱 **Nella pagina dello scambio di chi ha pubblicato**: «⏱ Hai ancora
  **2:58:56** per bloccare i sats, poi l'ordine torna nel libro.» (il
  conto passa le ore). A tempo finito: «⌛ Il tempo per bloccare i sats è
  finito: l'ordine sta per tornare nel libro.»
- 📱 **Nella pagina dello scambio di chi ha PRESO**, mentre tocca
  all'altro, sopra «✕ Annulla»: «⏱ Chi ha pubblicato ha fino a 3 ore
  per rispondere (ancora **2:58:55**). Puoi annullare quando vuoi, senza
  penalità.»
- ✈️ **Se chi ha pubblicato non risponde**: a lui «⏰ **Non hai risposto
  in tempo:** il tuo ordine è tornato nel libro. Se anche la prossima
  presa resta senza risposta, viene tolto.» (con sotto la riga del
  conto, se gli è stato contato); a chi aveva preso «⏰ **Chi aveva
  pubblicato l'ordine non ha risposto in tempo:** lo scambio è
  annullato, non devi fare niente.» Alla seconda di fila, a chi ha
  pubblicato: «⏰ **Non hai risposto a due prese di fila:** il tuo ordine
  è stato tolto dal libro. Puoi ripubblicarlo quando vuoi.»

**La pausa degli ordini (con la leva accesa).**
- 📱 **Dove si apre** (dal 12 ott 2026, sera: prima stava solo nel profilo
  di scambio, e nessuno la trovava). Sono quattro posti, e tutti aprono
  lo stesso foglio:
  1. **nel foglio che pubblica un ordine** (il «+»), la scatola «Pausa
     degli ordini» dopo «Chi può prendere l'ordine»: lo stato e il
     bottone «**⏸ Imposta la pausa**». Il foglio della pausa si apre
     SOPRA, e chiudendolo quel che si stava scrivendo nell'ordine è
     ancora lì;
  2. **in cima a «I miei scambi»**: lo stato e il bottone «**⏸ Pausa
     degli ordini**» (a pagina vuota e senza una pausa impostata la riga
     non c'è);
  3. **dal bottone sotto l'avviso «⚡ Il tuo ordine è stato preso»**: su
     Telegram «**⏸ Imposta la pausa**», che apre l'app sul foglio; nel
     messaggio Nostr la riga «⏸ Imposta la pausa: https://barattolo.store/p2p?pausa=1».
     Solo a chi ha pubblicato, solo alla presa, non sugli ordini
     Barattozon;
  4. **dal profilo di scambio** («👤 Il tuo profilo di scambio»), com'era:
     sotto i propri numeri la riga «Quando non ci sei puoi mettere in
     pausa i tuoi ordini.» e il bottone «**⏸ Pausa degli ordini**».
- 📱 **Lo stato, in una riga** (nel foglio che pubblica e in «I miei
  scambi»), è una di tre frasi: «Nessuna pausa: i tuoi ordini si possono
  prendere sempre» · «⏸ Pausa: notti 22-6, lun-ven 8-20» (le fasce
  impostate, quando adesso gli ordini si possono prendere) · «⏸ In
  pausa fino a domani alle 06:00» (quando adesso sono fermi). Con una
  pausa impostata, e sempre quando si sta pubblicando un ordine
  Barattozon, sotto c'è «Gli ordini Barattozon si prendono sempre: hanno
  già la scadenza del PayCode.»
- 📱 **Gli ordini Barattozon in pausa non ci vanno**: si prendono anche
  mentre gli altri ordini della stessa persona sono fermi, e sulla loro
  card non compare né «⏸ In pausa…» né «⏸ Puoi prenderlo tra…».
- 📱 Il foglio «⏸ Pausa degli ordini» (CORTO, dal 12 ott 2026 notte:
  niente selettori del telefono, è uguale su Android, iPhone, Telegram
  e sito). In cima una riga sola: «In pausa i tuoi ordini restano nel
  libro in grigio: nessuno può prenderli.» Poi **Ogni settimana**: «**＋ Aggiungi
  una fascia**» mette una scatola coi sette giorni in tondi (L M M G V
  S D, verdi quelli scelti: si toccano per accenderli e spegnerli), le
  due righe «**Dalle 22:00 ▾**» e «**Alle 06:00 ▾**» (la prima proposta
  è la notte, tutti i giorni) e la ✕ per toglierla. Toccando «Dalle» o
  «Alle» si apre, DENTRO la scatola, il selettore: **Ora** (le 24 ore in
  griglia) e **Minuti** (**:00 :15 :30 :45**); un secondo tocco sulla
  riga lo richiude. Sotto ogni scatola la fascia in poche parole («Ogni
  giorno 22–6 · fino al giorno dopo», «Lun–ven 8–20»). Fino a sei
  fasce. Poi **Una volta sola**: la riga dice «**No ▾**»; toccandola si
  apre sotto il selettore — **Giorno** (otto bottoni: «Oggi», «Domani»,
  «mer 14»…), **Ora** (quelle già passate sono spente), **Minuti** — e
  la riga diventa «**Fino a domani alle 08:00 ▾**», con la ✕ per
  toglierla; sotto, «Da adesso, al massimo 7 giorni.» Poi, se nel
  foglio c'è scritta una pausa, UNA RIGA CHE DICE SE VALE ADESSO (dal 13
  ott 2026): «⏸ Attiva adesso: nessuno può prendere i tuoi ordini fino
  a domani alle 07:00.» oppure «Adesso non è attiva: i tuoi ordini si
  possono prendere.» — cambia mentre si toccano giorni e ore, PRIMA di
  salvare; se la pausa è stata tolta per stanotte dice «Tolta fino a
  domani alle 07:00: adesso i tuoi ordini si possono prendere.» E «**Salva**», che riporta
  dov'eri (nel foglio dell'ordine, metodo e importo sono ancora lì). In fondo «**ℹ️ Come funziona ▾**», chiuso; aperto dice tre
  righe: «La scadenza dei tuoi ordini non si ferma.» · «Vale dentro
  Barattolo: da un'altra app collegata i tuoi ordini si prendono lo
  stesso.» · «Gli ordini Barattozon si prendono sempre: hanno già la
  scadenza del PayCode.»
- 📱 I toast: «Pausa salvata: i tuoi ordini sono in pausa ⏸» (se la
  pausa è già attiva), «Pausa salvata ⏸» (se comincia più tardi), «Pausa
  tolta: i tuoi ordini si possono prendere».
- 📱 **Sul proprio ordine**, nel libro, nel dettaglio e sulla sua card in
  «I miei scambi» (finché è «Ordine pubblicato»): «⏸ In pausa fino
  a domani alle 06:00» (oggi: «fino alle 06:00»). Nel profilo: «⏸ Adesso
  i tuoi ordini sono in pausa fino a domani alle 06:00.»
- 📱 **Per gli altri l'ordine RESTA nel libro, in grigio** (dal 13 ott
  2026; il 12 spariva): la carta è spenta, col bordo tratteggiato, e in
  cima porta la scritta arancio «**⏸ Puoi prenderlo tra 6 h 35 min**»
  (sotto l'ora: «tra 35 min»; a ore tonde: «tra 6 h»; oltre il giorno:
  «tra 2 g 3 h»), che scende da sola. Il conto «N offerte» la conta, e i
  filtri la trattano come ogni altra offerta. **Toccandola non si apre
  e non si prende**: la carta fa un breve scuotimento di lato e il
  telefono dà la vibrazione d'avviso. Con «riduci movimento» (del
  telefono, o «🌗 Aspetto») lo scuotimento non c'è e resta la
  vibrazione — è l'unico punto dell'app che vibra anche coi movimenti
  ridotti. **Allo scadere della pausa la carta torna normale da sola**,
  senza ricaricare, e da lì si tocca e si prende. Nella fila «Scambi
  P2P» della home l'ordine in pausa invece non c'è. Chi lo apre da un
  link trova «Compra» spento e il riquadro «🚫 Chi ha pubblicato
  quest'ordine è in pausa fino a domani alle 06:00: riprova più tardi.»
- 📱 **Il libro vuoto dice quale vuoto è** (dal 13 ott 2026): senza
  offerte «**Nessun ordine aperto**»; con offerte che il filtro ferma
  «**Nessun ordine col tuo filtro**» — «C'è 1 offerta, ma non passa il
  filtro.» / «Ci sono 3 offerte, ma nessuna passa il filtro.» — col link
  «**Togli il filtro**», che compare SOLO lì (prima diceva «Ci sono 1
  offerte», e il link c'era anche a filtro spento).
- 🔔 **L'avviso «nuovo ordine nel libro» aspetta la fine della pausa**
  (dal 13 ott 2026): per un ordine pubblicato mentre il suo autore è in
  pausa non parte niente; quando la pausa finisce parte, se l'ordine è
  ancora nel libro. Gli ordini Barattozon non aspettano (si prendono
  sempre). La cifra di un intervallo si legge «da 50,00 a 100,00 €»
  (prima «da da»).
- 📱 **Pubblicare mentre si è in pausa** (dal 13 ott 2026; non per gli
  ordini Barattozon): toccando «⚡ Pubblica ordine» si apre prima la
  domanda «**Pubblichi durante la pausa?**» — «Sei in pausa fino a
  domani alle 07:00: il tuo ordine si vedrà in grigio e si potrà
  prendere solo da allora.» — con DUE tasti: «**Pubblica lo stesso**»
  (l'ordine parte e resta fermo, in grigio, fino alla fine della pausa)
  e «**Togli la pausa per stanotte**» (di giorno: «Togli la pausa per
  adesso»), che toglie SOLO la pausa aperta adesso — le fasce restano,
  da domani sera è quella di sempre —, dice «Pausa tolta: il tuo ordine
  si può prendere subito» e pubblica. Non c'è «Annulla»: per ripensarci
  si chiude il foglio col gesto di sempre (il tocco fuori, il gesto
  indietro), e il foglio dell'ordine è ancora lì. Se la pausa non si
  toglie (rete): «La pausa non si è tolta: controlla la connessione e
  riprova», e l'ordine NON parte.

**Il badge «⚡ Risponde in fretta» (con la leva accesa).**
- 📱 Sulla card del libro, sotto le stelline: «⚡ Risponde in fretta». Nel
  riquadro «Chi ha pubblicato quest'ordine»: «⚡ Risponde in fretta
  quando gli prendono un ordine». Nel proprio profilo di scambio: «⚡
  Risponde in fretta quando ti prendono un ordine».
- La regola, in «Info P2P» → «Se pubblichi un ordine»: «Compare accanto
  al tuo nome se negli ultimi 30 giorni hai concluso almeno tre scambi
  pubblicati da te, con tre persone diverse, rispondendo di solito entro
  dieci minuti. Si perde alla prima presa lasciata senza risposta.»

### Il paracadute (13 ott 2026)

⚠️ UN INTERRUTTORE: la leva del VPS `P2P_PARACADUTE` (pannello «⚙️ Stato
delle leve»). A leva spenta niente di questa sezione esiste.

**Pubblicando.**
- 📱 Nel foglio «Vuoi vendere Bitcoin» / «Vuoi comprare Bitcoin», dopo
  «Pausa degli ordini»: la sezione «**🪂 Paracadute**» con DUE righe
  (dal 17 nov 2026), «**🟢 Se BTC sale**» e sotto «**🔴 Se BTC
  scende**», ognuna con quattro scelte, «**Nessuna**» · «**5%**» ·
  «**10%**» · «**20%**». Di serie è accesa «Nessuna» in tutte e due, e
  sotto: «Scegli se togliere l'ordine quando BTC sale, quando scende, o
  tutte e due. Senza penalità.» Toccato «Se BTC scende» 5%: «Se BTC
  scende più del 5% da adesso, l'ordine si annulla da solo. Senza
  penalità.» Con «sale» 10% e «scende» 5%: «Se BTC sale più del 10% o
  scende più del 5% da adesso, …»; con lo stesso numero nelle due righe
  la frase è quella di sempre, «Se BTC sale o scende più del 5% da
  adesso, …». La volta dopo il foglio riparte da «Nessuna»: la scelta
  vale per un ordine solo (dal 13 ott sera). Con un ordine Barattozon la
  sezione non c'è.
- 📱 In «I miei scambi», sulla card dell'ordine pubblicato, sotto
  «Ordine pubblicato»: «**🪂 Paracadute ↓5%**» (con le due righe
  «**🪂 Paracadute ↑10% ↓5%**»: la freccia in su è la salita, quella in
  giù la discesa; gli ordini di prima del 17 nov, con una soglia sola,
  dicono «↑5% ↓5%»). Lo vede solo chi l'ha
  pubblicato. La stessa riga sta sulla SUA card nel libro (una vendita
  si trova nel tab «Compra BTC»), sopra «È il tuo ordine — tocca per
  aprirlo».
- 📱 Nella pagina del suo ordine: «🪂 Paracadute ↓5%: se BTC scende più
  del 5% da 100.000 €, l'ordine si annulla da solo. Senza penalità.» (il
  prezzo è quello del momento della pubblicazione; con le due soglie
  uguali «🪂 Paracadute ↑5% ↓5%: se BTC sale o scende più del 5% da
  100.000 €, …»).

**Quando il prezzo si muove oltre la soglia** (due letture di fila, a
un minuto l'una dall'altra, e solo se nessuno l'ha ancora preso).
- ✈️ **A chi aveva pubblicato**: «🪂 **Il paracadute si è aperto**: BTC
  è passato da 100.000 € a 94.000 € (−6,0%), il tuo ordine di vendita da
  50,00 € è stato annullato. Nessuna penalità.» e a capo «Apri Barattolo
  per toglierlo anche dalle altre app collegate.», col bottone «**🔁
  Ripubblica al prezzo nuovo**» (apre la pagina di quell'ordine).
- 📱 **Chi guarda il libro**: l'ordine sparisce (entro un minuto se il
  libro è aperto, subito tirando giù). Chi lo aveva già aperto e tocca
  il bottone per prenderlo legge «🚫 Quest'ordine non è più disponibile:
  chi l'ha pubblicato aveva scelto di ritirarlo se il prezzo di BTC si
  muoveva troppo.»
- 📱 **Chi aveva pubblicato, alla prima apertura dell'app** (su
  qualunque pagina): il telefono annulla l'ordine da solo, e passa
  «🪂 Il paracadute si è aperto: ordine annullato». In «I miei scambi»
  → «Filtro» → «Annullati» la card dice «**🪂 Annullato dal
  paracadute**». Nella pagina dell'ordine: «🪂 Il paracadute si è
  aperto: BTC è passato da 100.000 € a 94.000 € (−6,0%). L'ordine è
  stato annullato, senza penalità.» e il bottone «**🔁 Ripubblica al
  prezzo nuovo**».
- 🧑 «🔁 Ripubblica al prezzo nuovo» apre il foglio che pubblica coi
  campi di prima: a prezzo fisso gli stessi euro e i sats rifatti al
  prezzo di adesso (50.000 sats a 100.000 € diventano 53.191 a 94.000
  €), a mercato tutto com'era. Non pubblica da solo: si rilegge e si
  tocca «Pubblica ordine». Il paracadute nel foglio è acceso sulla
  soglia dell'ordine di prima (qui sì: è una scelta già fatta).

**Se lo prendono prima, o da un'altra app.**
- Preso PRIMA che la soglia scatti: il paracadute non fa niente, lo
  scambio va avanti come sempre. Se l'ordine torna nel libro, il
  paracadute è di nuovo armato col prezzo della pubblicazione.
- ✈️ Preso da un'altra app DOPO l'apertura (finché il telefono non ha
  annullato, lì l'ordine si vede ancora): sotto «Il tuo ordine è stato
  preso» la riga «🪂 Il paracadute di quest'ordine era già aperto: puoi
  annullare senza penalità.»
- ✈️ Se la presa era di un attimo prima dell'apertura e l'avviso
  dell'annullamento era già partito: sotto «Il tuo ordine è stato preso»
  la riga «🪂 Il paracadute non vale: l'ordine era stato preso un attimo
  prima che si aprisse. Lo scambio va avanti come sempre.»

**La regola, in «Info P2P» → «Se pubblichi un ordine».** «🪂 Il
paracadute. Pubblicando puoi scegliere una soglia — 5%, 10%, 15%, 20% — e se
il prezzo di BTC sale o scende più di così rispetto a quel momento,
l'ordine esce dal libro da solo, senza penalità, e ti avvisiamo. …»

### I promemoria a garanzia bloccata: gli euro e il rilascio (10 ott 2026)

Dopo la garanzia bloccata il coordinatore non ha più un cronometro corto
(restano i quattro giorni della tabella). Da qui in poi ricorda
Barattolo, su Telegram (o nel DM Nostr), sempre col bottone «**⚡ Apri lo
scambio**». Ogni promemoria parte una volta sola, e solo se lo scambio è
ancora fermo a quel punto; chi ha spento gli avvisi P2P non li riceve.

- ✈️ **A chi vende, finché non dice dove ricevere gli euro** (dal 10 ott
  2026, sera) — a 1 ora e a 6 ore dalla garanzia bloccata. Parte solo se
  il recapito manca ancora e lo scambio lo aspetta; se ne va appena chi
  vende lo dà, e non parte dopo «pagato», una disputa o un annullo. Solo
  quando chi compra è su Barattolo.
  1. «💶 Promemoria: i tuoi sats sono in garanzia da un'ora, ma chi compra
     non sa ancora dove mandarti gli euro. Apri la pagina dello scambio e
     tocca «💶 Indica dove ricevere gli euro»: senza, non può pagarti.»
  2. «💶 Sono passate sei ore: i tuoi sats sono fermi in garanzia e chi
     compra aspetta ancora di sapere dove mandarti gli euro. Tocca «💶
     Indica dove ricevere gli euro» nella pagina dello scambio. Se non
     vuoi più proseguire tocca «✕ Annulla»: chi compra deve accettare, e
     i sats ti tornano.»
  Col solo **Contanti**: «📍 Promemoria: … chi compra non sa ancora dove e
  quando vedervi. Apri la pagina dello scambio e tocca «📍 Indica dove e
  quando vedervi».» Con **Barattozon** (se il PayCode non è partito da
  solo): «🧾 Promemoria: … a chi compra non risulta arrivato il PayCode
  da pagare. Apri la pagina dello scambio e mandaglielo da lì: senza, non
  può andare al tabacchino.»
- ✈️ **A chi compra, finché non segna gli euro come inviati** — a 1 ora,
  6 ore e 24 ore dalla garanzia bloccata. Parte solo se chi vende ha già
  indicato dove ricevere gli euro; non parte dopo «pagato», dopo una
  disputa, dopo una richiesta di annullo, né sugli ordini che si possono
  pagare in **contanti di persona** (lì ci si dà appuntamento).
  1. «💶 Promemoria: i sats sono in garanzia da un'ora e aspettano i tuoi
     euro. Inviali al recapito che trovi nella pagina dello scambio, poi
     tocca «Ho inviato gli euro». Se li hai già inviati, segnalo lì: chi
     vende aspetta quel gesto.»
  2. «💶 Sono passate sei ore: i sats di chi vende sono fermi in garanzia
     e gli euro non risultano inviati. Inviali e tocca «Ho inviato gli
     euro». Se non puoi più, tocca «✕ Annulla» nella pagina dello
     scambio: chi vende deve accettare, e i sats gli tornano.»
  3. «⏰ È passato un giorno: i sats di chi vende sono ancora fermi in
     garanzia per te. Invia gli euro e tocca «Ho inviato gli euro»,
     oppure tocca «✕ Annulla» nella pagina dello scambio. Chi vende può
     aprire una disputa: a decidere sarà un moderatore.»
  Con **Barattozon** le parole sono quelle del PayCode: «🧾 Promemoria: i
  sats sono in garanzia da un'ora e aspettano il pagamento del PayCode.
  Pagalo in contanti al tabacchino, poi tocca «Ho pagato al tabacchino»
  nella pagina dello scambio…», «🧾 Sono passate sei ore: … il PayCode
  non risulta pagato…», «⏰ È passato un giorno: … un PayCode non vale
  per sempre…». Tutt'e tre finiscono con la frase della conferma (dal 10
  ott 2026): «…a decidere sarà un moderatore. Se ti hanno dato un buono
  regalo, non confermare.»
- ✈️ **A chi vende, dopo «pagato», finché non libera** — a 1 ora, 6 ore e
  20 ore, per ogni metodo (Barattozon tiene i suoi, §7). Non parte dopo
  il rilascio, una disputa o un annullo.
  1. «💶 Promemoria: un'ora fa chi compra ha detto di aver inviato gli
     euro. Controlla il conto: se sono arrivati, libera i sats dalla
     pagina dello scambio. Se non li vedi ancora aspetta pure — un
     bonifico può metterci fino a un giorno lavorativo — e libera solo
     quando ci sono davvero.»
  2. «💶 Sono passate sei ore da quando chi compra ha detto di aver
     inviato gli euro, e i sats sono ancora in garanzia. Controlla il
     conto: se gli euro ci sono libera i sats; se qualcosa non torna,
     apri una disputa dalla pagina dello scambio.»
  3. «⏰ Venti ore da quando chi compra ha detto di aver inviato gli
     euro, e i sats sono ancora in garanzia. Controlla il conto: se gli
     euro ci sono libera i sats. Se è un bonifico ancora in viaggio — nel
     fine settimana capita — aspetta pure; se invece qualcosa non torna
     apri una disputa, e a decidere sarà un moderatore.»
  Col solo **Contanti**: «💶 Promemoria: un'ora fa chi compra ha detto di
  averti consegnato i contanti. Se li hai contati, libera i sats dalla
  pagina dello scambio; se non li hai ricevuti, apri una disputa.», poi
  «💶 Sono passate sei ore da quando chi compra ha detto di averti
  consegnato i contanti…» e «⏰ Venti ore da quando chi compra ha detto
  di averti consegnato i contanti…».

## 10. Disputa

- **Quando**: solo a sats **già in garanzia** — negli stati «Sats in
  garanzia», «Pagamento non riuscito», «Euro inviati» / «Contanti
  consegnati» / «PayCode pagato». Prima non c'è niente da contendere.
- **Il bottone**: «⚠️ **Apri una disputa**» (rosso, in fondo alla pagina
  dello scambio; dal 13 ott 2026 — prima si chiamava «⚠️ C'è un problema»,
  e chi aveva solo una domanda lo toccava per chiedere aiuto); per chi
  vende in Barattozon è «🚨 Non risulta pagato: apri una disputa».
- 🧑 Lo tocca. 📱 «**Sei sicuro?**» — «La disputa ferma lo scambio e chiama
  un moderatore. Se è solo una domanda, scrivi all'altra persona nella
  chat. Se la apri, i moderatori potranno leggere la chat di questo
  scambio.» (dal 13 ott 2026). I bottoni sono due, in quest'ordine:
  «**Torna alla chat**» (sopra, arancio: chiude il foglio e porta al
  riquadro della chat) e «**Apri la disputa**» (sotto, rosso). Dove la
  chat non c'è (§13) il testo è «La disputa ferma lo scambio e chiama un
  moderatore. Se è solo una domanda o un ritardo, prova prima a sentire
  l'altra persona.» e il primo bottone è «Indietro».
  «Apri la disputa» → «Apro la disputa…» → «Disputa aperta».
- 📱 Stato per tutti e due: «**Disputa aperta**» «Un moderatore esaminerà
  lo scambio. I sats restano bloccati fino alla decisione.»
- **Chi vende può rilasciare anche a disputa aperta** (dal 13 ott 2026),
  chiunque l'abbia aperta e anche se un moderatore l'ha già presa. 📱 Nella
  sua pagina, dove stava «Libera i sats»: «Hai ricevuto il pagamento? Puoi
  rilasciare i sats anche adesso: la disputa si chiude.» e il bottone
  «✅ **Rilascia i sats**». 🧑 Lo tocca. 📱 «**Rilasci i sats?**» —
  «Rilascia solo se hai ricevuto il pagamento: la disputa si chiude. I
  sats partono verso chi compra e non tornano indietro.» — «Sì, rilascio i
  sats» → «Sto rilasciando i sats…» → «Sats rilasciati ✅ La disputa è
  chiusa». Lo scambio prosegue come dopo ogni rilascio («Sats in
  pagamento», poi «Scambio concluso»), a nessuno viene segnata una disputa
  persa, e ai moderatori arriva «✅ **Disputa P2P chiusa dalle parti**
  (ordine <codice>): chi vende ha liberato i sats, i sats vanno a chi
  compra. Non c'è più niente da decidere.»
- **Chi compra e l'ha aperta per sbaglio** non la può ritirare (il
  coordinatore non ha un gesto per farlo). 📱 Sul telefono da cui l'ha
  aperta: «💡 Aperta per sbaglio? Scrivilo nella chat: chi vende può
  rilasciare i sats e la disputa si chiude.» (senza chat: «…Dillo
  all'altra persona: chi vende può rilasciare i sats e la disputa si
  chiude.»).
- ✈️ All'altra persona: «⚖️ **<nome> ha aperto una disputa sullo scambio
  da 50,00 €:** i moderatori vi contatteranno.» Se l'altra persona è chi
  **vende**, dal 13 ott 2026 l'avviso continua, in una riga sua: «Se il
  pagamento ti è arrivato, puoi rilasciare i sats da Barattolo e la
  disputa si chiude.»
- **Chi la gestisce**: i moderatori del coordinatore, cioè lo **staff di
  Barattolo** (quelli col bollino «Staff»). ✈️ Ai moderatori: «⚖️
  **Disputa P2P aperta** sull'ordine <codice>, da **chi compra**.» con
  compra, vende, importo, metodo, «Garanzia bloccata dal …» e «I sats
  restano in garanzia finché un moderatore non decide o le due parti non si
  accordano.» Se il moderatore è una delle parti: «⚠️ **Sei una delle due
  parti:** questa disputa la decide un altro moderatore.» Il moderatore
  decide dalla pagina «⚖️ Moderazione P2P», scrive un motivo (almeno 20
  caratteri), conferma due volte («Conferma definitiva» — «…La decisione
  resta nel registro, col tuo nome.») e sceglie una delle due: «I sats
  vanno a chi compra» o «I sats tornano a chi vende» (nei contanti può
  anche spuntare «🔐 **Brucia la cauzione di …**»).
- **La colpa a chi perde** (dal 10 ott 2026). Sopra il motivo c'è una
  spunta, spenta di serie: «⚖️ **Segna la colpa a chi perde**: a chi non
  riceve i sats viene segnata una **disputa persa**. Compare sul suo
  profilo per 90 giorni, in quei 90 giorni non può prendere gli ordini
  con filtro, e questo scambio non gli vale come completato. Lasciala
  spenta se è stato un malinteso in buona fede.» Con la spunta, le due
  conferme dicono chi è: «A chi vende viene segnata una disputa persa:
  compare sul suo profilo per 90 giorni.» (o «A chi compra…», se i sats
  tornano a chi vende). ✈️ **A chi perde lo si dice subito**, in coda al
  suo messaggio di chiusura (qui sotto) e solo a lui: «Il moderatore ha
  segnato la disputa come persa per te: comparirà sul tuo profilo per 90
  giorni. Fino al 8 gennaio non puoi prendere gli ordini con filtro (1+,
  3+, 5+); gli altri sì.» (la data è 90 giorni dopo la disputa persa più
  recente). Da quel momento accanto al suo nome — sugli ordini che
  pubblica, nella card che vede l'altra persona, nel negozio, nel suo
  profilo di scambio — compare «⚖️ **1 disputa persa**» (nel riquadro:
  «⚖️ 1 disputa persa negli ultimi 90 giorni»), già dalla prima; chi
  pubblica con un filtro non lo accetta finché quella scritta c'è (il
  riquadro arancio di §2 lo dice, con la data); e se i sats sono andati
  a chi compra, a chi ha perso quello scambio non conta fra i completati.
- **Cosa succede ai sats**: restano fermi in garanzia finché il
  moderatore non decide (o le parti non annullano d'accordo). Due strade
  sole. ✈️ Esiti: «⚖️ **Un moderatore ha chiuso la disputa: i sats vanno a
  chi compra.**» (poi «✅ Scambio concluso!») oppure «⚖️ **Un moderatore ha
  annullato lo scambio.** I sats eventualmente in garanzia tornano a chi
  vende.» (a chi vende: «…I sats che avevi bloccato in garanzia sono
  tornati a te.»). Se l'avviso del coordinatore si perde, quello dal libro: «⚖️ **La
  disputa è stata chiusa: lo scambio è andato in porto.**» / «⚖️ **La
  disputa è stata chiusa: lo scambio è stato annullato.** I sats in
  garanzia tornano a chi vende.»
- «Tieni le prove di quello che hai fatto: la ricevuta del bonifico, la
  schermata del pagamento. Sono quelle che guarda chi decide.» Le chat
  fuori da Barattolo non contano.
- Dopo una disputa chiusa in porto la recensione si può lasciare. Dal 10
  ott 2026 anche dopo una disputa che il **moderatore** ha chiuso
  rimandando i sats a chi vende: lo scambio risulta «Annullato», ma nella
  sua pagina compare lo stesso riquadro «⭐ Lascia una recensione», per
  tutte e due le parti. Un annullo qualunque (d'accordo, o a tempo) non
  apre nessuna recensione.
- ⚠️ Storto: «Non è riuscita: <motivo>».

---

## 11. Dopo lo scambio

### La recensione

- 📱 A scambio concluso, se l'altra persona ha un profilo su Barattolo,
  nella pagina dello scambio: «**⭐ Lascia una recensione**» «Com'è andata
  con <nome>? Le stelle e il commento vanno sul suo profilo di Barattolo,
  nella stessa media del mercatino. È definitiva: non potrà essere
  modificata.», le cinque stelle, il campo «Commento (facoltativo, max 200
  caratteri)», il bottone «⭐ Invia la recensione» (se c'è anche il voto
  del circuito: «Le stelle viaggiano anche sul circuito degli scambi, che è
  la reputazione di chi scambia fuori da Barattolo; il commento resta
  qui.»).
- 🧑 Sceglie le stelle, tocca invia. 📱 «**Invii questa recensione?**» «È
  definitiva: non potrà essere modificata.» → «⭐ Invio la recensione…» →
  «⭐ Grazie per la recensione!». Poi il riquadro diventa «⭐ Recensione
  lasciata» con le stelle e il commento.
- ⚠️ «Scegli da 1 a 5 stelle»; «Commento troppo lungo (max 200
  caratteri)»; il commento con parole vietate viene rifiutato; «Hai già
  lasciato la recensione…»; se l'altro non ha un profilo: «Questa persona
  non ha un profilo su Barattolo: non c'è un posto dove lasciarle una
  recensione.» e resta solo «⭐ Vota chi ha scambiato con te» → foglio «⭐
  Com'è andata?» («È il voto degli scambi P2P, e non ha niente a che
  vedere con le stelle del tuo negozio su Barattolo.») → «Mando il voto…»
  → «Grazie ⭐».

- ✈️ **Il promemoria, un giorno dopo** (dal 10 ott 2026). Se a 24 ore
  dalla chiusura — scambio concluso, o disputa chiusa da un moderatore —
  la recensione non c'è, arriva UNA volta, col bottone «**⚡ Apri lo
  scambio**»: «⭐ **Com'è andata con <nome>?** Ieri avete chiuso uno
  scambio e non hai ancora lasciato la recensione: la trovi nella pagina
  dello scambio. *È definitiva, e aiuta chi scambierà dopo di te.*»
  (senza un nome da mostrare: «Com'è andata con chi ha scambiato con
  te?»). Non arriva a chi l'ha già lasciata, a chi non ha un posto dove
  lasciarla (l'altra persona non è su Barattolo), né a chi ha spento gli
  avvisi P2P.

### La stellina e lo scudo Staff

- **La stellina** è la media delle recensioni di chi ha pubblicato, la
  stessa del mercatino: sulla card del libro «★ 4,9 · 👤 24», nel dettaglio
  «Chi ha pubblicato quest'ordine» con «media» e «recensioni». La stella
  si riempie per quanto vale la media. Nella card P2P della home sta
  all'angolo del volto (per il lettore di schermo: «Valutazione 4,9 su
  5»). Senza recensioni, niente stella.
- **Gli scambi completati** (dal 10 ott 2026) stanno accanto alle
  stelline, da uno in su, e dal 13 ott 2026 con le stesse parole in
  ogni posto («✅ 1 scambio P2P completato» al singolare): sulla card
  del libro, dal 12 nov 2026, senza «completati» e con la faccia a
  sinistra, «★ 4,9 · 👤 24 · ✅ 12 scambi P2P» (chi non ha ancora
  recensioni ma ha già scambiato mostra solo «✅ 3 scambi P2P», al
  singolare «✅ 1 scambio P2P»), nel dettaglio sotto le tre colonne «✅ **12** scambi
  P2P completati», nella card dell'altra persona e nel negozio «✅ 12
  scambi P2P completati» (lì accanto alle vendite concluse), nella
  scheda Profilo la stessa frase su una riga sua, sotto vendite e
  acquisti. Prima del 10 ott quel numero lo vedeva solo l'interessato,
  nel suo profilo di scambio.
- **Lo scudo Staff**: il bollino «Staff» (sui volti nelle card, nella card
  dell'altra persona nella pagina dello scambio). **Ha la precedenza**: chi
  è staff porta lo scudo e non la stellina. Toccandolo: «**Staff di
  Barattolo**» «Fa parte dello staff di Barattolo: solo chi ha questo
  bollino è un moderatore.» — «Ho capito».
- Dalla presa in poi le due parti si vedono: nome, foto, stelline,
  livello, «<N> giorni qui», e i tondi per scriversi su Telegram o Nostr
  (solo dove esistono). Dal 10 ott 2026, in coda alla riga, «⚠️ 2 non
  completati» se l'altra persona ne ha almeno due negli ultimi 90
  giorni: lo stesso marchio sta nel suo negozio, accanto ai feedback
  («· ⚠️ 2 non completati»). Le stelline restano quelle di sempre: il
  contatore è una cosa a parte. Negli stessi posti, dal 10 ott 2026,
  «⚖️ 1 disputa persa» se un moderatore gliel'ha segnata negli ultimi
  90 giorni (§10).

### La ✕ in «I miei scambi»

- 📱 «I miei scambi» raggruppa: «Tocca a te», «In corso», «Nel libro»,
  «Conclusi», «Annullati» (con «👉 tocca a te» sulle righe che aspettano
  te). Le righe chiuse si raccontano al passato: «Hai ricevuto … inviando
  …», «Annullato».
- La **✕** compare solo sulle righe **chiuse** (concluse, annullate,
  prese rifiutate) e su quelle «Nessuna risposta» passati 7 giorni (prima:
  «Resta qui ancora <n> giorni: fino ad allora l'ordine può essere ancora
  vivo nel libro, e la sua chiave serve a riprenderlo. Poi lo potrai
  togliere.»).
- 🧑 Tocca la ✕. 📱 «**Togliere questo scambio?**» — «La riga e la sua
  chiave se ne vanno da tutti i tuoi dispositivi, e non tornano. Lo scambio
  è chiuso, quindi non c'è più niente da fare.» (se manca la recensione:
  «Su questo scambio puoi ancora dare il voto: togliendolo lo perdi.») —
  «Togli» → «Scambio tolto». Dal 7 ott 2026 sparisce anche dagli altri
  dispositivi.
- ⚠️ «Non riesco a toglierlo adesso: controlla la connessione e riprova»;
  «Lo scambio risulta ancora in corso: lo potrai togliere quando sarà
  chiuso»; «Questo scambio è ancora aperto»; «Ancora <n> giorni: l'ordine
  può essere ancora vivo».

---

## 12. I soldi: commissione, sconto Pionieri, premio, limiti

### La commissione

- La decide il **coordinatore** e l'app la legge viva. Oggi **3% in
  tutto, 1,5% per parte**: metà la paga chi compra (riceve un po' meno
  sats), metà chi vende (blocca un po' più sats). «Non si paga a parte: è
  già dentro i sats che passano di mano — chi vende ne blocca un po' di
  più, chi compra ne riceve un po' di meno.» Pubblicare o prendere non
  costa niente: «Oltre a questa, Barattolo non ti chiede **nient'altro**:
  pubblicare un ordine o prenderlo non costa niente.»
- Si calcola **dopo** il premio: «Il premio si applica **prima** della
  commissione: prima si calcola il controvalore col premio, poi la
  commissione morde su quello.»
- 📱 Il banner in cima al libro (un'immagine: «Fee P2P: 2% barrato, in
  beta 1,5% per parte, in beta 1% per pionieri o livello 5»). Toccato,
  foglio «**Le commissioni del P2P**»: «Durante la beta la fee P2P è del
  **3%** in tutto, cioè **1,5%** per chi compra e **1,5%** per chi vende.
  Finita la beta sarà del **4%** in tutto (2% per parte). Pionieri e
  livello 5 hanno sempre uno **sconto dello 0,5%** sulla propria parte.»
  (+ «**Tu sei fra questi.**» a chi ce l'ha) e «Ho capito».
- Il banner è disegnato con quelle tre cifre (listino 4%, beta 3%,
  sconto 0,5): se una delle tre cifre vive è diversa, **il banner non si
  vede**, finché non si ridisegna. Il foglio, che le legge vive, resta.
- Nel conto: «Fee P2P **1,5%**» col cartellino «beta», oppure «🌱
  Pioniere» / «Lv. 5» a chi ha lo sconto, o «sconto non verificato» se il
  coordinatore non l'ha applicato.

### Lo sconto Pionieri

- **Uno sconto solo**: Pionieri (la coorte è congelata a 101) **oppure**
  livello 5 («Maestro del banco»): 0,5 punti in meno sulla propria metà →
  **1% per parte**. Pioniere e livello 5 insieme non si sommano.
- Lo applica il coordinatore (chiede al server se quella chiave ha lo
  sconto); l'app lo mostra nel conto, nel finale del tour («Sei un
  Pioniere!» / «Sei al livello 5!»), nel foglio Pubblica («…e tu hai uno
  sconto dello 0,5%, quindi paghi l'1% di fee») e nel foglio delle
  commissioni.

### Il premio

- Chi pubblica a prezzo di mercato sceglie un premio da **−20% a +20%**, a
  numeri interi (Barattozon pure, anche a prezzo fisso).
- Sulla card: «<N>% più conveniente» / «<N>% meno conveniente» per chi
  guarda, «al prezzo di mercato» a zero; dal 10% «⚡ Ottimo affare», oltre
  il 15% «⚡⚡ Super affare».
- Nel conto di chi prende, anche nel dettaglio dello scambio già preso
  (17 nov 2026): «Premio richiesto dall'utente» / «Premio offerto
  dall'utente» / «Sconto offerto dall'utente» / «Sconto richiesto
  dall'utente» (premio o sconto dal segno, offerto se conviene a chi
  guarda), poi «Subtotale». Nel conto di chi ha pubblicato: «Premio che
  hai richiesto» / «Premio che hai offerto» / «Sconto che hai offerto» /
  «Sconto che hai richiesto». Sugli ordini a
  sats fissi: «Premio scelto: …» · «Al prezzo di adesso: …» (dopo la
  presa: «della presa»).
- In «Info P2P»: «Sopra il mercato si chiama **premio** e conviene a chi
  vende; sotto si chiama **sconto** e conviene a chi compra.»

### I limiti d'importo

| Limite | Valore | Messaggio |
|---|---|---|
| Massimo del coordinatore | 1 300 000 sats per ordine (dal 5 dic 2026; prima 500 000) | «Troppi: il massimo è 1 300 000 sats»; nel foglio «Al momento si accettano ordini fino a 1 300 000 sats» |
| Minimo del coordinatore | quello che dichiara | «Troppo pochi: il minimo è <x> sats» |
| Tetto in euro di Barattolo, ordini Lightning (`P2P_MAX_EURO`) | spento nel codice, 500 € nel config del VPS (dal 5 dic 2026; prima 250 €) | se acceso: «Troppi: il massimo è <x> €» e «Fase beta: max <x> €» |
| Tetto in euro di Barattolo, ordini on-chain (`P2P_ONCHAIN_MAX_EURO`) | 999 € per ordine (dal 16 nov 2026) | nel foglio «Pubblica», come sopra |
| Contanti di persona | 1000 € per scambio (nel config del VPS; 250 € nel codice), ma mai più del tetto della rete: 500 € in Lightning, 999 € on-chain | «In contanti di persona il massimo è 1000 € per scambio: sopra, si divide in più ordini» |
| Barattozon, minimo | 25 € | «Un PayCode Barattozon vale almeno 25 €: sotto non si pubblica» |
| Barattozon, massimo | 999 € (Amazon) | «Amazon accetta il pagamento in contanti fino a 999 € per ordine» |
| Cifre | euro interi; solo Barattozon coi centesimi | il campo non accetta la virgola |

---

## 13. La chat dello scambio (12 ott 2026)

Dentro ogni scambio **preso** c'è una chat fra le due parti, nella pagina
dello scambio, sotto il profilo dell'altra persona. C'è **dalla presa**
fino a quando chi vende libera i sats (o lo scambio si annulla); con una
disputa aperta resta finché la disputa non è chiusa. Poi sparisce per
tutti e due.

- **Dov'è**: pagina dello scambio → riquadro «💬 **Chat con <nome>**»
  (senza un nome: «Chat con l'altra persona»).
- **Il richiamo in cima** (dal 12 ott 2026, notte): in cima alla pagina
  dello scambio, a destra, il bottone «💬 **Chat** ↓». Un tocco (o un clic)
  porta giù alla chat. Con messaggi dell'altra persona non ancora letti
  porta il numero in un tondo rosso («💬 **Chat** ② ↓») e il bordo rosso;
  arrivati alla chat — dal richiamo o scorrendo — il numero se ne va. C'è
  dalla presa alla fine, dove c'è la chat; uguale su telefono, PC, Mini
  App e sito.
- **In cima, sempre**: «🛡️ Barattolo non ti scrive mai qui. Non uscire
  dallo scambio per pagare. Non mandare codici o chiavi.»
- **In fondo, sempre**: «🔒 Cifrata fra voi due: Barattolo la trasporta e
  non la legge, e a fine scambio la cancella. Un moderatore la legge
  solo se una di voi due apre una disputa.»
- **Appena preso l'ordine**, finché l'altra persona non ha aperto lo
  scambio: «Si apre appena <nome> apre lo scambio.» (il campo per scrivere
  non c'è ancora). Non serve riaprire la pagina né scorrere: appena
  l'altra persona ha la pagina dello scambio davanti, il campo compare da
  solo, in pochi secondi (dal 12 ott 2026, notte).
- **Per scrivere**: campo «Scrivi un messaggio…», contatore «0/500»,
  bottone «**Invia**». Solo testo, 500 caratteri. Vuoto: «Scrivi qualcosa,
  prima». Due invii troppo vicini: «Un momento: un messaggio alla volta».
  Troppi in un minuto: «Non è partito: Stai scrivendo troppo in fretta:
  aspetta un momento».
- **Foto e PDF** (dal 16 ott 2026): accanto a «Invia» il bottone «📎»
  (si sceglie una foto jpg/png/webp — il webp parte come jpeg — o un PDF). Le foto partono ridisegnate
  (lato lungo 1600 px, senza posizione né dati della fotocamera; «Preparo
  la foto…»), il PDF fino a 20 MB e ripulito dei dati nascosti (autore,
  titolo, programma, date; dal 16 ott 2026), tutto cifrato dal telefono.
  Se un PDF non si ripulisce (rotto, con password):
  «Questo PDF non si ripulisce» / «Non riesco a togliere i dati nascosti del PDF (autore,
  programma, date). Lo mandi lo stesso, così com'è?» / «Mandalo così» o
  «Annulla». Nel
  messaggio un riquadro «📷 Foto · 340 KB» con «**Vedi**» o «📄 PDF · 5
  KB» con «**Apri**»: si apre il foglio «📎 Il file della chat» con la
  foto, o le pagine del PDF (al massimo 10: «Le altre N pagine non si
  mostrano qui.») e «Chiudi». I no: «Non è partito: si possono mandare
  solo foto (jpg, png, webp) e PDF», «Non è partito: il PDF è troppo grande: al
  massimo 20 MB», «In questo scambio hai già mandato 10 file», «Non è
  partito: in questo scambio hai già mandato quasi 40 MB di file»; aprendo:
  «Non si apre: il file non è quello che il messaggio dice: non lo
  apro», «Non si apre: Questo file non c'è più», «Questo PDF non si apre
  qui.». Su un telefono che non sa cifrare il 📎 non c'è: «Da questo
  telefono si mandano solo messaggi: per foto e PDF serve un browser più
  recente.». Il moderatore, in disputa, apre i file dalla sua card come
  i messaggi.
- **I messaggi**: «Tu · 14:32» e «<nome> · 14:33». Senza messaggi: «Ancora
  nessun messaggio.»
- **I link non si aprono**: dal 16 ott 2026 si vedono come testo, grigi
  e in corsivo (non più sottolineati in rosso), con sotto «**📋 Copia
  link**» («Link copiato 📋»). Sotto un messaggio dell'altra persona che
  ne porta uno: «⚠️ C'è un link: non aprirlo per pagare o per
  «verificare» qualcosa.»
- **L'unico link che si apre è il PDF del PayCode di Amazon** (dal 16
  ott 2026): al suo posto una scheda «📄 PDF del PayCode di Amazon ·
  39,99 € · scade dom 18 ott 14:32» con «**Apri il PDF**» (prima la
  domanda «Stai aprendo un sito esterno» / «Il PDF del PayCode si apre
  sul sito di Amazon, fuori da Barattolo.» / «Apri il PDF» o «Annulla»),
  «**📋 Copia link**» e, se il codice a barre del link è buono, «**📊
  Codice per il tabacchino**» (lo stesso tutto schermo del riquadro).
  Niente riga rossa sotto la scheda. Se il PayCode del PDF non è quello
  dello scambio: «⚠️ È del PayCode 212-802-988, non di quello dello
  scambio (479-868-518).» e niente codice. Sotto uno che chiede di
  spostarsi (Telegram, WhatsApp, «scrivimi», «in privato»…): «⚠️ Ti chiede
  di spostarti altrove: fuori dallo scambio Barattolo non può aiutarti.»
- ✈️ **L'avviso all'altra persona**, se non sta guardando la chat: «💬 **Hai
  un nuovo messaggio nello scambio #<prime quattro cifre>.** Aprilo per
  leggerlo: è cifrato fra voi due, e di qui il testo non passa.» col
  bottone «⚡ Apri lo scambio». Uno per ogni volta che c'è da leggere, non
  uno per messaggio. Ad app aperta su un'altra pagina: «💬 Nuovo messaggio
  nello scambio».
- **Da un altro telefono, da un altro browser, dalla Mini App** (o se la
  memoria del browser si svuota): la chat c'è, con tutti i messaggi. Non
  compare nessuna scritta: si legge e si scrive come prima (dal 12 ott
  2026, notte). È così anche dal bottone «⚡ Apri lo scambio» dell'avviso
  Telegram, che apre la Mini App.
- **Solo per una chat aperta altrove prima di quella data**: «Questa chat
  è aperta su un altro dispositivo o browser. Riaprila da lì e torna anche
  qui; se la continui qui, i messaggi di prima qui non si vedono.» →
  «**Continua la chat qui**». All'altra persona compare: «🔑 <nome> ha
  ripreso la chat da un altro dispositivo: i messaggi di prima lì non li
  vede.» Se restano messaggi illeggibili: «N messaggi di prima non si
  possono leggere da questo dispositivo.»
- **Se l'altra persona non è di Barattolo** (scambia da un'altra app, o
  non si è fatta riconoscere): «💬 Con questa persona la chat non c'è: non
  sta scambiando da Barattolo, o non si è fatta riconoscere.»
- **Da un dispositivo che lo scambio lo può solo guardare**: «💬 Per
  scrivere all'altra persona apri lo scambio dal dispositivo da cui l'hai
  fatto.»
- **In disputa**: chi tocca «Apri una disputa» legge, prima di confermare,
  «Se la apri, i moderatori potranno leggere la chat di questo scambio.»
  (§10). Il moderatore che prende la disputa trova, nella sua card, «💬 **La
  chat fra le due parti**» — «La leggi perché chi ha aperto la disputa ti ha
  dato la chiave. Qui non si scrive: alle parti rispondi nei due riquadri
  qui sopra. A disputa chiusa si cancella.» — con «↻ Rileggi la chat». Se la
  chiave non è ancora arrivata: «Ci sono N messaggi, ma la chiave per
  leggerli non è ancora arrivata: la consegna il telefono di chi ha aperto
  la disputa, appena riapre lo scambio.»
- **Il recapito per gli euro resta dov'era** («🤝 I vostri recapiti», §3 e
  §5): la chat serve a parlarsi, non sostituisce quel riquadro.
- **Il pallino dei messaggi non letti**: in «I miei scambi» la card dello
  scambio porta «● **Nuovo messaggio nella chat**», sotto lo stato, e il
  pallino si accende sulla voce «I miei scambi» del menu (e sul tasto «P2P»
  del mercatino: è lo stesso pallino di «tocca a te»). Ad app aperta arriva
  entro mezzo minuto, e si spegne aprendo lo scambio. Dove lo scambio si può
  solo guardare («Le chiavi di questo scambio non sono in questo browser…»)
  non si accende.
- **Nel profilo dell'altra persona**, dove si leggeva «per parlarvi restano
  i recapiti qui sotto, cifrati fra voi due», ora si legge «per parlarvi
  **c'è la chat qui sotto.**» — nella nota «Non ha lasciato nessun canale
  pubblico: …» e nelle frasi di chi non ha ancora un volto. Con chi scambia
  da un'altra app la chat non c'è, e resta la frase dei recapiti.

## Notato strada facendo — chiuso il 7 ott 2026

I tredici punti trovati scrivendo questa guida. Undici sono stati
corretti nel cantiere «I testi del P2P che confondevano» (testi approvati
da Andrea), due restano come sono per sua decisione. I testi nuovi sono
già nelle sezioni qui sopra.

1. ✅ **«Annulli lo scambio?» prima della garanzia.** Ora: «Lo scambio si
   annulla subito, senza bisogno del sì dell'altra persona, e nessuno
   perde niente: se i sats erano già bloccati, tornano a chi li ha
   bloccati.» (§8). Coi sats in garanzia resta la frase dell'accordo.
2. ✅ **«Nessun timer» contro la garanzia che scade.** Verificato sul
   sorgente della 0.19.0 che gira; «Info P2P» ora dice «Coi sats in
   garanzia avete circa quattro giorni…» (§9). Resta aperto un altro
   pezzo: la disputa che il coordinatore apre da solo a ~92 ore non
   avvisa nessuno (cantiere «avviso garanzia lunga»).
3. ✅ **L'ordine dei primi due passi.** «Info P2P» ora dice che il primo
   passo tocca a chi ha preso, nei due versi (§9), e il passo 5 non dice
   più «all'inizio».
4. ✅ **Il «contatto» della disputa.** Ora: «Se qui sopra c'è il suo
   profilo coi bottoni per scrivergli, provate prima a sentirvi.» (§10).
   Dal 13 ott 2026 il foglio è più corto e quella frase non c'è più:
   senza chat dice «…prova prima a sentire l'altra persona.» (§10).
5. ✅ **Il PayCode alla presa.** Ora: «…appena l'ordine è tuo, e paghi
   solo quando la pagina dice «Sats in garanzia».» (§7), anche nel passo
   4 della lista di Barattozon in «Info P2P».
6. ✅ **«…o i sats tornano indietro».** Ora: «…se il PayCode scade prima,
   lo scambio va annullato e non ricevi i sats.» (§7b).
7. ✅ **Il banner della fee fisso.** Si nasconde se una qualsiasi delle tre
   cifre vive (fee, listino, sconto) non è quella disegnata (§12).
8. ✅ **Cambiare il recapito dopo il pagato.** La riga del foglio ora dice
   «…cambialo solo se chi compra non ha ancora pagato.» (§3). L'avviso a
   chi compra l'ha rifatto l'altra sessione; nessun blocco del cambio.
9. ✅ **SEPA Instant.** Il recapito si compone «Bonifico SEPA Instant /
   …» quando il metodo è Instant (§5).
10. ✅ **Dopo «Ho inviato gli euro» non si annulla più.** I tre «pagato»
    ora finiscono con «Da qui non potrai più annullare: se qualcosa va
    storto, resta la disputa.» (§2b, §6, §7b).
11. ➖ **La ✕ rossa di Barattozon aspetta 0,7 secondi.** Nessuna modifica
    (decisione di Andrea): nel video si scrive la cifra tutta di fila.
12. ✅ **«Dove vuoi i sats?».** Ora: «Indica il tuo indirizzo Lightning, o
    incolla una fattura: …» (§2b).
13. ➖ **Le leve del 10 ottobre.** Nessuna modifica (decisione di Andrea):
    prima di girare si guarda il pannello «⚙️ Stato delle leve».
