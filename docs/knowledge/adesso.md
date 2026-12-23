# Adesso: lo stato del progetto e il backlog

Testo intero, coi perché, spostato da CLAUDE.md il 21 dic 2026 (#42). Il riassunto che rientra in ogni sessione sta in `AGENTS.md`: chi cambia una regola cambia tutt'e due.

Stato al 12 ott 2026 (parola di Andrea); i TETTI, l'on-chain e lo Swap
sono al 23 dic 2026 (#70):
- P2P PUBBLICO DAL 10 OTT 2026 (lancio fatto): `P2P_IN_VETRINA` sta nel
  config del VPS, nel codice è False (PRODUZIONE, «LE CARD P2P IN VETRINA»).
- I PIONIERI sono congelati a 101. La cassaforte del mercatino è «nodo»
  (LNbits self-hosted col LND del nodo: Cantieri, «Il doppio wallet»).
- Il nodo gira Mostro 0.20.2 (`-bar12` dal 19 nov, quattordici patch): la cauzione solo a chi
  prende con «Contanti» o «Contante per posta»; `P2P_CAUZIONE_SUL_METODO` ACCESA sul VPS.
- TETTI. Mercatino: nessun prezzo massimo (`TETTO_SATS_ANNUNCIO` spenta).
  P2P in beta, un tetto PER RETE: Lightning 500 € per ordine
  (`P2P_MAX_EURO = 500` sul VPS dal 5 dic, prima 250; 0 nel codice),
  on-chain 999 € (`P2P_ONCHAIN_MAX_EURO`, di serie). Contanti di persona
  1000 € (`P2P_CONTANTI_MAX_EURO` sul VPS; 250 nel codice), ma vale anche
  il tetto della rete: in pratica 500 in Lightning e 999 on-chain. Valori
  VIVI: pannello «⚙️ Stato delle leve» e `/api/assistente/numeri`.
- P2P ON-CHAIN aperto a tutti dal 16 nov 2026.
- SWAP aperto a tutti dall'11 nov 2026, nelle due direzioni: da 25.000 a
  1.000.000 sats a swap (da bitcoin a Lightning almeno 50.000 ricevuti, il
  minimo del servizio), al massimo 5 al giorno a persona, nessuna
  commissione di Barattolo.

Backlog concordato: commissione minima fissa; a lancio fatto, il tracking
verificato via API corrieri (con la MAPPA dei punti), l'escrow on-chain
2-di-3, il parere legale MiCA prima di crescere. Da riprendere (ago 2026,
segnati da Andrea, non ancora decisi): il luogo del ritiro a mano
salvato e richiamato a ogni annuncio; «I miei annunci» più fruibile; i
privilegi dei pionieri (la coorte esiste, non dà ancora niente); il
locker di riserva (un secondo punto se il primo non va).
