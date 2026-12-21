# Dove sta il resto: i documenti, con cosa c'è dentro

Testo intero, spostato da CLAUDE.md il 21 dic 2026 (#42). La bussola corta che rientra in ogni sessione sta in `AGENTS.md`.

I documenti in `docs/` NON sono import: si aprono quando servono.
- `docs/ARCHITETTURA.md` — com'è fatto: le parti, le rotte pubbliche, i
  giudici unici, e il perché di ogni pezzo.
- `docs/CANTIERI.md` — perché è fatto così: un paragrafo per cantiere,
  in ordine di tempo, con le decisioni, le strade scartate e le lezioni.
  Le voci più vecchie di 30 giorni stanno in
  `docs/CANTIERI-ARCHIVIO-2026.md` (intere; in CANTIERI resta l'indice
  dei titoli).
- `docs/PRODUZIONE.md` — la macchina, la catena del deploy, le procedure.
- `docs/NODO-MOSTRO.md` — il coordinator P2P su un'ALTRA macchina:
  audit, timer, sonda, dev fee, coi perché.
- Gli audit `docs/AUDIT-PAGAMENTI-2026-09-19.md`, `docs/AUDIT-2-CLIENT-MOSTRO-2026-09-23.md`
  e `docs/AUDIT-3-ONCHAIN-2026-10-27.md` (il 2-di-3, le decisioni); gli studi
  `docs/STUDIO-BOLT-CARD-2026-09-24.md`, `docs/STUDIO-RISTORANTI-2026-09-24.md`,
  `docs/STUDIO-CONTANTI-A-MANO-2026-09-25.md`,
  `docs/STUDIO-MOSTRO-0190-2026-09-30.md` (la salita alla 0.19.0),
  `docs/STUDIO-HACKATHON-RGB-2026-10.md` (Torino; `docs/HACKATHON-SETUP.md`),
  `docs/STUDIO-LIQUIDITA-NODO-2026-10-01.md` (sweep e canale da 5M),
  `docs/STUDIO-INSTRADAMENTO-NODO-2026-10-05.md` (chi paghiamo, tariffe),
  `docs/STUDIO-PROFILO-PERSONALIZZATO-2026-10-06.md` (dal 19 ott),
  `docs/STUDIO-MERCATINI-BAZAR-2026-10-06.md` (lo stato 🎪, gli eventi),
  `docs/STUDIO-REGALO-2026-10-06.md` (il regalo a un iscritto, decisioni),
  `docs/STUDIO-ISTANZA-PROVA-2026-10-08.md` (la prova privata, il gesto),
  `docs/STUDIO-ONCHAIN-P2P-2026-10-27.md` (il 2-di-3 nel P2P),
  `docs/STUDIO-LEVE-DAL-PANNELLO-2026-10-27.md` (le leve dal pannello) e
  `docs/STUDIO-SIMPLEX-AVVISI-2026-12-04.md` (gli avvisi su SimpleX).
- `docs/GUIDA-P2P-PASSI.md` — il P2P passo per passo, per i tutorial video.

I DOCUMENTI GRANDI NON SI LEGGONO MAI INTERI: CANTIERI (2 MB),
ARCHITETTURA (2 MB) e PRODUZIONE sono da migliaia di righe, e una
lettura intera costa più di tutto il cantiere. Si cerca la SEZIONE che
serve — `grep -n "sconto carrello" docs/*.md` sul titolo o sulla parola
chiave, che ogni voce porta nella prima riga — e si legge SOLO quella
(`sed -n` sull'intervallo). Non c'è un indice e non deve nascerne uno.
I rimandi già scritti nel codice («vedi Architettura, "IL SUPPLEMENTO
PER PEZZO"») sono indirizzi da cercare così.
PRIMA di toccare qualcosa, cercalo lì: se un cantiere l'ha già deciso,
la decisione ha un perché scritto, e rovesciarla senza saperlo è il
modo in cui si rifà un errore già pagato.

