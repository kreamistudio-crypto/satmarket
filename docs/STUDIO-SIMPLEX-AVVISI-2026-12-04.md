# Studio: gli avvisi su SimpleX (4 dicembre 2026)

**FATTO il 26 dic 2026 (issue #104):** Architettura, «GLI AVVISI SU
SIMPLEX»; il perché in Cantieri, «Gli avvisi su SimpleX».

Solo lo studio: nessuna riga di codice, il VPS, il nodo e il relay non
toccati. Letto su `origin/develop` (`d4f60da`): nessun cantiere ha mai
trattato SimpleX. Fonte per il bot: la documentazione ufficiale
(`simplex-chat/bots/README.md` e `bots/api/COMMANDS.md`, ramo `stable`),
letta il 4 dic 2026. Niente è stato provato dal vivo.

**La domanda (l'idea di un utente, portata da Andrea).** Chi entra da
Tor Browser con una chiave Nostr non vede gli avvisi se non tiene la
pagina aperta: le notifiche sul telefono lì non arrivano, e collegare
Telegram oggi UNISCE i due account e mostra nome e @username. L'utente
propone: Barattolo gli dà un link SimpleX di un bot, lui lo apre col suo
profilo SimpleX, e da lì riceve gli avvisi.

**La risposta corta.** Si può fare, ed è la strada più privata che
abbiamo a disposizione: SimpleX non ha numero di telefono né nome
utente, e i messaggi del bot sono cifrati da un capo all'altro (quelli
del bot Telegram no). Il codice è poco. Il costo vero è un PROGRAMMA
NUOVO da tenere vivo sul VPS, col suo database da mettere nel backup.
Per questo l'ordine consigliato è: prima «Avvisi su Telegram, in
privato» (nessun programma nuovo), costruito con una tabella che sa già
cosa sia un secondo canale; poi SimpleX, prima sulla VM di collaudo.

## 1. Cos'è SimpleX, in tre righe

Un'app di messaggi (Android, iPhone, PC) dove nessuno ha un
identificativo: niente numero, niente nome utente, niente chiave
pubblica fissa. Due persone si collegano con un link o un QR, e quel
collegamento vale solo fra loro due. I messaggi passano da server di
passaggio che non sanno chi parla con chi.

## 2. Com'è fatto un bot

Un bot è un utente normale, mosso da un programma. Il programma
ufficiale si chiama `simplex-chat` (riga di comando): si avvia con
`simplex-chat -p 5225` e apre una porta SOLO sulla macchina stessa. Chi
lo comanda gli parla lì in JSON: manda comandi («crea un invito»,
«manda questo messaggio a questo contatto») e riceve eventi («si è
collegato qualcuno», «è arrivato un messaggio»). Dalla 6.4.3 un profilo
può dichiararsi bot e mostrare un menu di comandi.

Tre fatti che contano per noi:
- quella porta NON ha password: è sicura solo perché ascolta in casa.
  Il server di Barattolo e il bot devono stare sulla stessa macchina;
- il bot ha un database suo (le sue chiavi e i suoi contatti). Se si
  perde, tutti devono ricollegarsi;
- i messaggi restano in coda sui server di passaggio se il telefono è
  spento, e arrivano quando si riaccende.

## 3. Come si collegherebbe un account di Barattolo

Due strade, scelta la prima.

A. UN INVITO PER PERSONA (scelta). Nel cassetto 🔔 Avvisi un tasto: il
   server chiede al bot un invito monouso (`/_connect`) e lo mostra come
   link e come QR. L'utente lo apre con SimpleX, anche da un altro
   telefono inquadrando il QR dallo schermo di Tor Browser. Quando il
   contatto nasce, il server sa già di quale account è: l'invito l'ha
   chiesto lui per quell'account. Nessun codice da scrivere.
B. Un indirizzo unico del bot e un codice da scrivergli. Scartata: un
   passo in più, e un indirizzo pubblico attira chiunque.

Poi `notifica()` ha una strada in più: se l'account ha un contatto
SimpleX, l'avviso parte anche lì, in sottofondo e senza mai fermare chi
chiama (come Telegram, il DM Nostr e le notifiche sul telefono).

SCOLLEGARE E RICOLLEGARE. «Scollega» cancella il contatto dal bot e la
riga dal database. Chi cambia profilo Nostr chiede un invito nuovo dal
profilo nuovo: nessun legame resta fra i due.

## 4. La privacy, detta onestamente

- Le persone con cui si scambia non vedono niente: il collegamento non
  compare nel profilo.
- Il server di Barattolo sa solo che «questo account ha un contatto
  SimpleX», e il contatto è un numero interno del bot: non c'è un nome,
  un numero o un indirizzo da cui risalire alla persona. Con Telegram
  invece il server conosce l'id Telegram.
- I server di passaggio di SimpleX vedono traffico cifrato, non chi
  siamo né cosa scriviamo.
- Regola ferrea 2: nessun segreto dell'utente sul server. L'invito è
  monouso e non apre niente.

## 5. Cosa costa

IL CODICE (medio): la strada nuova in `notifica()`, le tre rotte
(chiedi invito, stato, scollega), il filo col bot dentro il ciclo del
server (un solo collegamento, mai chiuso da un altro thread), il
riquadro nel cassetto Avvisi, un bot di cartone per i collaudi, la leva
`SIMPLEX_ATTIVO` che resta inerte finché il bot non c'è, i documenti e
il libro di Tappo.

LA MACCHINA (il costo vero, tutto col via di Andrea):
- installare `simplex-chat` sul VPS, da un rilascio ufficiale con la
  firma controllata, sotto un utente suo e mai da root;
- un servizio systemd che lo tiene acceso e lo riavvia;
- il suo database DENTRO il backup che esce prima di ogni deploy;
- una riga in `/api/salute` o nella ronda: se il bot è giù gli avvisi
  SimpleX tacciono in silenzio, e va saputo;
- gli aggiornamenti del programma, a mano, ogni tanto.

DA MISURARE sulla VM di collaudo prima di decidere: memoria e disco che
occupa, quanto ci mette un avviso ad arrivare, cosa succede a un
riavvio, se conviene farlo uscire da Tor.

## 6. I rischi

- Un programma in più in produzione è una cosa in più che si può
  rompere. Per questo resta fuori dal flusso: se non risponde, l'avviso
  parte sulle altre strade e l'ordine non se ne accorge.
- Pubblico piccolo: SimpleX lo usa chi tiene molto alla privacy, cioè
  proprio chi entra da Tor con Nostr. Per tutti gli altri restano il
  bot Telegram e le notifiche sul telefono.
- Il database del bot perso = tutti da ricollegare. Si cura col backup.

## 7. L'ordine consigliato

1. «Avvisi su Telegram, in privato»: un codice monouso scritto al bot
   di Barattolo, nessuna unione di account. Zero programmi nuovi. La
   tabella nasce già col campo «che canale è».
2. SimpleX sulla VM di collaudo, a leva accesa solo lì: si misura e si
   prova con l'utente che l'ha proposto.
3. Solo dopo, SimpleX sul VPS, coi comandi scritti in
   `docs/DA-FARE-ANDREA.md`.

## 8. Cosa resta da decidere (Andrea)

- Sì o no al passo 1 e al passo 2.
- Se gli avvisi su questi canali privati portano i dettagli dell'ordine
  o solo «hai un avviso su Barattolo» (su SimpleX i dettagli sono
  cifrati; su Telegram no).
