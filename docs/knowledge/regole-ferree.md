# Regole ferree

Testo intero, coi perché, spostato da CLAUDE.md il 21 dic 2026 (#42). Il riassunto che rientra in ogni sessione sta in `AGENTS.md`: chi cambia una regola cambia tutt'e due.

1. MAI committare `config.py`, `*.db`, `foto/`, chiavi, token, npub private.
   Se una chiave viene esposta ovunque (chat, log, commit): va RUOTATA.
2. MAI nsec (chiave privata Nostr) degli utenti SUL SERVER.
   Decisione permanente: mai custodia di segreti altrui sul server, mai
   firme che richiedano di consegnare chiavi al server. La scala di quel
   che è APPROVATO — badge npub auto-dichiarato, verifica con nota
   pubblica, login con firma di sfida, wallet NWC solo-nel-browser, DM
   NIP-17, sessione bunker NIP-46 conservata, nsec conservata SOLO nel
   browser dell'utente (ott 2026) — col perché di ognuna e quel che
   è stato RESPINTO (il secret NWC salvato sul server, anche cifrato)
   sta in `docs/ARCHITETTURA.md`, alla voce «LA SCALA NOSTR APPROVATA».
3. Il server pubblico non monta MAI StaticFiles su una directory
   (config e .git diventerebbero pubblici — falla già successa e
   chiusa): ogni file servito ha la sua rotta esplicita, e i nomi che
   arrivano dal client passano da una whitelist. Non c'è più NESSUN
   mount: anche `/foto/*` è una rotta con la sua whitelist di FORME
   (`NOME_FOTO`). L'elenco completo sta in `docs/ARCHITETTURA.md`, alla
   voce «LE ROTTE PUBBLICHE». Una sentinella di `prove.py` fallisce se
   in server.py ricompare `app.mount(` o l'import di StaticFiles, e una
   seconda conta le rotte-pagina contro l'elenco di `prove_anteprime`.
4. Stati ordine: creato | locked | shipped | delivered | confirmed |
   released | dispute | return_pending | return_shipped | refund |
   refunded | annullato. Non inventarne di nuovi senza aggiornare
   frontend (STATES, stepper cassaforte) e notifiche.
5. Solo l'ACQUIRENTE può segnare "consegnato" (anti-frode venditore).
   Dall'ago 2026 A MANO non la scrive più NESSUNO (il bottone «È
   arrivato» è stato tolto perché puniva chi lo premeva). LA REGOLA
   RESTA: il giorno del tracking verificato quella data la scriverà il
   corriere, cioè un fatto, mai la parte che ci rimette; sul digitale
   la scrive la rivelazione del codice, gesto del compratore. Il
   venditore è protetto dall'auto-sblocco a 10 giorni (oggi disarmato:
   al suo posto il promemoria) e dal sollecito (max 1 ogni 24h).
6. Testare sempre in locale (MODALITA_COLLAUDO=True, tre identità finte:
   Compratore 111, Venditore 222, Admin 999) prima del deploy.
   In collaudo e nei giri dal vivo mai relay veri (vedi sopra).
   In produzione MODALITA_COLLAUDO deve restare False.
7. Stile del codice esistente: commenti e nomi in italiano, tono caldo,
   niente refactoring di massa non richiesti, diff piccoli e verificabili.
8. A fine cantiere, PRIMA del commit finale: la voce del cantiere —
   cosa si è deciso, i perché, le strade scartate, cosa è stato provato
   e cosa resta da guardare — va in fondo a `docs/CANTIERI.md`.
   L'architettura va in `docs/ARCHITETTURA.md`, le procedure di
   produzione in `docs/PRODUZIONE.md`, il nodo in `docs/NODO-MOSTRO.md`.
   Se l'utente vede o usa qualcosa di nuovo, anche una voce in fondo a
   `NOVITA.md` (il post) e il ritocco di `assistente/sapere.md` (Tappo),
   NELLO STESSO cantiere (22 dic 2026, #48: come e quando no in
   `tappo.md`, qui accanto): una leva nuova senza posto in
   `LEVE_NEL_LIBRO` (prove.py) è CI rossa.
   AGENTS.md/CLAUDE.md si toccano SOLO se è cambiata una REGOLA di qui: rientra
   intero a ogni sessione e a ogni /compact, e ha un tetto provato
   (`TETTO_CLAUDE_MD` in prove.py). Proponilo come commit separato,
   senza aspettare che Andrea lo chieda. Ritocchi minori (testi,
   tarature, fix) non lo richiedono.
9. Lessico dell'escrow (lug 2026): nei testi per gli utenti si dice
   sempre «deposito di garanzia» — «(escrow)» solo nella prima
   spiegazione lunga di ogni contesto; azione = «🔒 Compra in
   sicurezza»; MAI «assicurato». «Escrow» resta solo dove il pubblico è
   bitcoiner: memo della invoice LNbits e testi verso Nostr (footer
   NIP-99, presenta_release). Il barattolo 🫙 è dei preferiti, mai
   metafora dell'escrow. La scheda «Affari» si chiama «Ordini» (testi
   utente sempre «Ordini», id interni invariati).
10. Una commissione del mercatino non va MAI al venditore: al più al compratore,
    visibile prima di pagare (15 ott). Eccezione: il PayJoin che sceglie lui (13 dic).
