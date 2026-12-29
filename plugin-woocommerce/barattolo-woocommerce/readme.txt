=== Barattolo per WooCommerce ===
Requires at least: 6.0
Tested up to: 7.2
Requires PHP: 7.4
Stable tag: 1.2.1
License: GPLv2 or later

I tuoi clienti pagano in euro con $₿aratto e tu ricevi sats. Se il tuo negozio vende anche su Barattolo, può copiare qui gli ordini.

== Installazione ==

1. In WordPress: Plugin → Aggiungi nuovo → Carica plugin, scegli barattolo-woocommerce.zip e attivalo.
2. In WooCommerce → Barattolo incolla la chiave che trovi su Barattolo (Profilo → Carica prodotti → WooCommerce) e salva.
3. Su Barattolo tocca «Prova il collegamento».

== Come funziona ==

$₿aratto alla cassa: il cliente sceglie «Paga in euro con $₿aratto», vede subito quanto paga, manda gli euro a chi vende bitcoin su Barattolo e resta sul tuo sito. Tu ricevi i sats nel tuo salvadanaio di Barattolo. Il metodo compare solo quando qualcuno vende abbastanza sats per tutto l'ordine: fin dove si arriva adesso lo leggi su Barattolo, nel riquadro del tuo negozio.

«Continua su Barattolo» (dalla 1.2.1): dopo «Ho pagato con …» il cliente può portare l'ordine nel suo account Barattolo, o farne nascere uno al momento. È facoltativo: chi non lo tocca resta sul tuo sito, col numero d'ordine di sempre. Lo stesso numero si legge anche su Barattolo, per l'assistenza. Tu vedi solo se l'ordine è in un account, mai di chi è.

Gli ordini di Barattolo sul tuo sito, se il tuo negozio li copia: Barattolo manda a questo sito un messaggio firmato con la tua chiave ogni volta che un tuo articolo collegato viene pagato. Il plugin crea l'ordine (una volta sola) con nome ed email di chi compra: sugli articoli digitali Barattolo glieli chiede da solo alla cassa. Il digitale nasce «completato», così il negozio manda la sua email (e FooEvents il biglietto); senza un'email valida, e per la merce, nasce «in lavorazione». Un rimborso su Barattolo segna l'ordine «rimborsato».
I soldi restano nel deposito di garanzia di Barattolo: l'ordine qui serve al magazzino, alle email e ai biglietti.

== Aggiornamenti ==

Dalla 1.2.0 le versioni nuove compaiono in Plugin, come per gli altri plugin: basta un tocco su «Aggiorna ora», e la chiave resta. Il sito chiede a barattolo.store solo qual è l'ultima versione, senza dire chi è. Ogni versione è firmata: se la firma o lo zip non tornano, non si installa niente. Gli aggiornamenti arrivano anche se l'anno del plugin è scaduto.

== Changelog ==

= 1.2.1 =
* «Continua su Barattolo»: dopo «Ho pagato con …» il cliente può portare l'ordine nel suo account Barattolo. È facoltativo.

= 1.2.0 =
* Il plugin si aggiorna da WordPress, senza caricare lo zip a mano.
* $₿aratto si può scegliere solo per un ordine in euro, anche sui siti con più valute.
