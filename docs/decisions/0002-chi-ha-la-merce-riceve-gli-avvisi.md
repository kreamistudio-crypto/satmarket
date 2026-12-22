# 0002. Chi ha la merce in mano riceve gli avvisi, chi vende resta responsabile — Stato: accettata

22 dic 2026, issue #54. **Contesto**: il magazzino per gli altri e le cure
dei punti di ritiro esistono dal 21 dic 2026 (`docs/CANTIERI.md`, «Il
magazzino per gli altri»). Andrea ha deciso allora: compenso accordato fra
loro, chi vende risponde a chi compra, il magazzino risponde a chi vende,
ingresso su invito. Ma il promemoria «segna la spedizione» va ancora a chi
vende, che la merce non ce l'ha, e un deposito nuovo, «✅ Ricevuta» e
«✅ Restituiti» non avvisano nessuno. **Decisione** (del proprietario, 22
dic 2026: opzione A della issue): su un ordine con `custode_id` il
promemoria a spedire va al magazzino, con una copia a chi vende; ogni
passaggio di merce avvisa l'altra parte; se il magazzino non spedisce vale
la scala di sempre (promemoria, poi i moderatori) e chi vende lo sa. Responsabilità, escrow, incasso e stati dell'ordine non
cambiano; al magazzino mai il prezzo. **Conseguenze**: il sollecito arriva
a chi può agire; ogni avviso futuro sulla merce deve chiedersi chi ce l'ha;
servono testi approvati in tre lingue. Restano fuori i codici di
busta/locker e la zona del ritiro a mano. **Scartate** (per ora): accendere
subito i punti di ritiro (mancano i negozi; è il passo dopo); compenso
pagato da Barattolo, candidature aperte e mappa (rovesciano le decisioni
del 21 dic, e il compenso apre un'uscita di sats verso un terzo);
riprogettare da zero (la funzione c'è già).
