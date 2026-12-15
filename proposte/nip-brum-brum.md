# NIP-XX (proposta): spedizioni a salti su Nostr — «₿rum ₿rum»

`draft` `optional` — Barattolo, 13 dic 2026. I numeri dei kind sono
PROVVISORI (quelli che usa Barattolo finche' il NIP non ha i suoi).

## L'idea

Un pacco viaggia da chi vende a chi compra come un pagamento Lightning:
a SALTI. Ogni salto e' di un driver che ha dichiarato una tratta che fa
gia' (Verona → Bologna, il martedi'), o di un punto fisso dove il pacco
si posa. Ogni passaggio di mano ha DUE firme (chi lascia, chi prende);
alla fine chi compra ritira firmando una sfida con la sua chiave. Il
pacco porta un'etichetta col codice del protocollo, non di un corriere.

| Lightning | Spedizione |
|---|---|
| Nodo | Driver (auto, scooter, a piedi) o punto fisso (hub) |
| Canale annunciato (gossip) | Evento «La mia tratta» |
| Cipolla | Un foglietto cifrato per salto: solo il prima e il dopo |
| HTLC: il nodo mette in gioco la sua liquidita' | Il driver mette una CAUZIONE pari al valore del pacco |
| Preimmagine | La firma di chi prende il pacco |
| Fee del canale (scelta dal nodo) | Il minimo al km del driver, scritto nella sua tratta |
| Instradamento entro le fee | La strada si sceglie solo fra driver che ci stanno nel prezzo della spedizione |

## Gli eventi

### 1. La mia tratta — kind 30770 (sostituibile, pubblico, del driver)

```
{"kind": 30770, "pubkey": <driver>, "content": "",
 "tags": [["d", "Verona (VR)>Bologna (BO)"],
          ["da", "Verona (VR)"], ["a", "Bologna (BO)"],
          ["cent_km", "3"]]}
```
`cent_km` e' il minimo del driver in centesimi di euro al km: la sua
«fee», pubblica come quella di un canale Lightning.
Il driver puo' aggiungere un FISSO A PACCO, `["fisso_cent", "200"]`
(centesimi di euro, a passi di 50, al piu' 2000): il suo minimo per un
salto e' `fisso_cent + km × cent_km`, come la base fee piu' la fee
proporzionale di un canale Lightning. Assente = 0. Vale anche per il
viaggio a date fisse qui sotto.
Giorni, misure e cauzione massima possono stare in altri tag
(`["giorni","lun,gio"]`, `["misura","medio"]`, `["cauzione_max","200000"]`).

**Il viaggio a date fisse** (14 dic 2026) e' lo stesso kind, per chi non
fa sempre la stessa strada ma ogni tanto un viaggio lungo in certi giorni:

```
{"kind": 30770, "pubkey": <driver>, "content": "",
 "tags": [["d", "viaggio-<16 esadecimali a caso>"],
          ["tappa", "Trento (TN)", "2026-12-20"],
          ["tappa", "Bologna (BO)", "2026-12-21"],
          ["tappa", "Roma (RM)", "2026-12-22"],
          ["cent_km", "3"], ["expiration", "<mezzanotte del giorno dopo l'ultima tappa>"]]}
```
Da 2 a 15 tappe, in ordine, coi giorni di calendario (Europe/Rome) che non
scendono. Il viaggio vale per OGNI coppia di tappe in ordine (Trento →
Roma senza passaggi a meta'), e un ritiro datato entra in una strada solo
il giorno stesso o dopo l'ultima consegna datata prima di lui; il primo
ritiro non viene dopo il giorno entro cui chi vende deve spedire. La
scadenza NIP-40 lo toglie dai relay da sola.

### 2. Etichetta — kind 30771 (sostituibile, di chi coordina la strada)

```
{"kind": 30771, "content": "",
 "tags": [["d", sha256("brum:" + CODICE)], ["salti", "3"],
          ["impronta", sha256(pubkey_di_chi_compra + ":" + sale)]]}
```
Sul pacco: il CODICE in chiaro (`BRUM-XXXX-XXXX`, alfabeto senza 0/O/1/I,
scrivibile a mano) e il suo QR. Negli eventi solo la sua impronta. Chi
compra c'e' solo come impronta salata della sua chiave: niente npub,
niente nomi, niente indirizzi.

### 3. Foglietto del salto — kind 7772, dentro un NIP-59 (gift wrap)

Un rumor NIP-17 cifrato NIP-44 per la chiave del driver: «salto N del
pacco <impronta>: prendi a <comune>, lascia a <comune>». Il driver vede
solo il suo foglietto; l'incarto NIP-59 nasconde anche a chi e' diretto.

### 4. Passaggio di mano — kind 7770, DUE eventi (uno per parte)

Chi lascia:
```
{"kind": 7770, "pubkey": <chi lascia>,
 "tags": [["brum", sha256("brum:" + CODICE)], ["t", "consegna"], ["n", "<salto di chi prende>"]]}
```
Chi prende (dopo aver letto, di persona, un codice di 6 segni dal
telefono di chi lascia):
```
{"kind": 7770, "pubkey": <chi prende>,
 "tags": [["brum", sha256("brum:" + CODICE)], ["t", "presa"], ["n", "<il suo salto>"]]}
```
Le due firme insieme chiudono il salto di chi lascia: gli si paga la
sua parte e gli torna la cauzione.

### 5. Ritiro — kind 7771 (di chi compra)

Chi ha il pacco all'ultimo salto (il driver sotto casa o il punto)
mostra una SFIDA di 6 segni, valida pochi minuti. Chi compra la firma:
```
{"kind": 7771, "pubkey": <chi compra>,
 "tags": [["brum", sha256("brum:" + CODICE)], ["sfida", "ABC234"]]}
```
Chi controlla verifica che sha256(pubkey + ":" + sale) sia l'impronta
dell'etichetta. E' il GESTO DI CHI COMPRA a dire «consegnato».

### 6. Cerco chi lo porta — kind 30772 (sostituibile, di chi coordina)

La richiesta pubblica di un pacco, anche sui relay di tutti, SOLO se chi
spedisce la chiede:
```
{"kind": 30772, "pubkey": <chi coordina>,
 "tags": [["d", sha256("brum-richiesta:" + CODICE)[:32]], ["t", "brum"],
          ["da", "Trento (TN)"], ["verso", "provincia di Napoli (NA)"],
          ["misura", "medio"], ["ricompensa", "5000", "sats"],
          ["cauzione_max", "100000", "sats"], ["stato", "aperta"],
          ["km", "650"], ["categoria", "Libri"], ["entro", <giorno>],
          ["expiration", <unix>]],
 "content": "📦 Cerco chi porta un pacco medio da … alla provincia di …"}
```
Quel che NON c'e' e' voluto: il comune d'arrivo (solo la provincia), i
km esatti (sono fino al centro della provincia, a fasce di 50), la
cauzione esatta (una fascia «fino a»), la foto e il link all'annuncio
(da li' si risale a chi vende: il link lo legge solo chi accetta un
salto), l'ora (`entro` e' un giorno). Il `d` NON e' l'impronta
dell'etichetta. Lo stato (aperta, trovata, in_viaggio, consegnata,
chiusa) si aggiorna sullo stesso evento, che scade sempre (NIP-40).

### 7. Lo porto io — kind 7773 (del driver)

```
{"kind": 7773, "pubkey": <driver>,
 "tags": [["a", "30772:<chi coordina>:<d>"], ["da", "Trento (TN)"],
          ["fino", "Roma (RM)" | "arrivo"], ["cent_km", "3"]]}
```
Chi coordina la prende come una tratta che vale solo per quel pacco e
ricalcola la strada; `fino` = «arrivo» vuol dire fino a destinazione,
che il driver scopre quando riceve la proposta del salto.

## Le regole del gioco

- **Ognuno la sua fee, poi parti per km.** Ogni driver scrive il suo
  minimo al km (`cent_km`, di serie 3 centesimi). La strada si sceglie
  solo fra le tratte i cui minimi, sommati, stanno nel prezzo della
  spedizione — come Lightning sceglie i nodi entro la fee massima — e
  fra queste la piu' corta. Ognuno prende prima il suo minimo, e quel
  che avanza si divide in proporzione ai km (arrotondato in giu', il
  resto all'ultimo: la somma e' il prezzo, al sat). Se nessuna strada ci
  sta, la spedizione e' troppo bassa e si usa un corriere.
- **Pagati al passaggio, non alla fine.** A differenza di un HTLC unico,
  ogni driver e' pagato quando il prossimo firma «presa»: chi ha fatto
  bene la sua tratta non aspetta i giorni degli altri, e nessuna hold
  invoice resta ferma per giorni nei canali.
- **Cauzione = valore.** Chi ha il pacco ha in gioco quanto vale. Se il
  pacco sparisce nelle sue mani (tratta scaduta + grazia), la cauzione
  ripaga chi ha spedito.
- **Strada che si ripara.** Un driver che dice no o non risponde esce
  dalla strada; si cerca un ponte dal salto prima al salto dopo (chi ha
  gia' confermato resta), o una strada nuova.
- **Punti fissi.** Un punto (negozio, bar, locker di quartiere) e' un
  salto senza km: firma come un driver, e fa da hub dove i flussi si
  incontrano.

## Limiti dichiarati (implementazione di Barattolo, 13 dic 2026)

- Le chiavi sono quelle degli account (14 dic 2026): chi entra con Nostr
  firma col suo profilo; chi entra da Telegram con una chiave che
  Barattolo ricava dal suo account (come il profilo P2P), quindi
  Barattolo saprebbe rifarla.
- Chi coordina (Barattolo) calcola la strada e tiene cauzioni e parti in
  un deposito custodial: VEDE la strada intera. La cipolla vale fra i
  partecipanti, non verso il coordinatore.
- Gli eventi vanno solo al relay del coordinatore finche' il NIP non e'
  pubblico, tranne la richiesta 30772 (dal 14 dic 2026 anche ai relay
  pubblici degli annunci).
- Le distanze sono in linea d'aria fra comuni; i tempi sono per tratta
  (di serie 72 ore + 48 di grazia).
