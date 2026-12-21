# Produzione (il VPS)

Testo intero, coi perché, spostato da CLAUDE.md il 21 dic 2026 (#42). Il riassunto che rientra in ogni sessione sta in `AGENTS.md`: chi cambia una regola cambia tutt'e due.

- VPS Hetzner Helsinki `46.62.162.103`, Ubuntu 26.04, servizio systemd
  `barattolo` (uvicorn su 127.0.0.1:8080 dietro Caddy con HTTPS), che
  gira da `barattolo`, MAI da root.
- Dominio: https://barattolo.store — Bot: @ilbarattolobot (BotFather URL
  con `?v=2`, innocuo). Header anti-cache già attivi su `/` e
  `/miniapp.html`: non rimuoverli.
- IL CONFIG DEL VPS VINCE SUL DEFAULT DEL CODICE: una riga esplicita là
  (es. `MAX_PREFERITI = 20`, mentre il codice dice 10) tiene in vita il
  valore vecchio finché non si cambia o cancella a mano, e riavvia. Si
  guarda PRIMA del deploy, in sola lettura: `grep -n "MAX_PREFERITI"
  /srv/barattolo/config.py`. Le leve nuove (`P2P_ATTIVO`, `MOSTRO_NPUB`...)
  si AGGIUNGONO al config del VPS: non compaiono da sole.
- DEPLOY AUTOMATICO: commit+push su main, e basta; entro un minuto è
  online se la CI è verde. Config e database NON viaggiano mai. IL VPS
  TIRA (`deploy.sh` ogni minuto) e dal 21 set 2026 tira un commit SOLO
  se sta su main, va in avanti, ha la CI verde (token di SOLA LETTURA)
  e la punta FIRMATA da una chiave scritta sul VPS; sennò «⛔ Deploy
  rifiutato». IL FRENO: un commit bocciato dal rollback si timbra in
  `.deploy-bocciato` e non si riprova da solo — si spinge un commit
  nuovo, o `./deploy.sh --forza` a mano guardando. Dopo un commit che
  tocca `.github/workflows/` il ref `pronto` può restare indietro: si
  guarda (`git ls-remote origin refs/heads/pronto refs/heads/main`), non
  si dà per scontato. La catena intera, `/api/salute`, il backup
  pre-deploy, le procedure (leve del P2P, import Nostr, anello,
  `/setdomain`, dipendenze pip): PRODUZIONE.
- IL BACKUP ESCE PRIMA DI OGNI DEPLOY (19 ott 2026, regola di Andrea):
  `deploy.sh` manda su Telegram l'archivio cifrato di `backup-fuori.sh`
  prima del `git reset`, e il giornaliero parte alle 04:30; entrambi
  dicono subito in chat un database non sano. Un cantiere che toglie,
  salta o indebolisce uno dei due non si pusha (`prove_backup_prima_del_deploy`).
- MAI CHIUDERE UN SOCKET O UN FILE DA UN THREAD CHE NON È IL SUO: il
  numero liberato va al database e ci si scrive dentro (successo due
  volte, 18-19 ott 2026: Cantieri, «Il saluto TLS nel database»).
- Webhook del bot: `TELEGRAM_WEBHOOK_SEGRETO` nel config del server e al
  riavvio si registra da solo (riga «🔔 Webhook Telegram» nel journal).
  ATTENZIONE: mai avviare MODALITA_COLLAUDO=False col BOT_TOKEN vero
  fuori dal VPS — ruberebbe il webhook (e quindi i /start) alla
  produzione.
