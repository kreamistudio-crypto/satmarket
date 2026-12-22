# Barattolo 🫙⚡ — istruzioni per ogni agente

Mini App Telegram: mercatino tipo Subito.it con pagamenti SOLO in satoshi
ed escrow Lightning custodial (LNbits), più un P2P sul nodo Mostro.
Proprietario: Andrea (principiante: un comando alla volta, metafore semplici).
Collaboratore: Alan (25% ricavi netti, accordo scritto). Lingua: italiano.

## Il ciclo: Issue → Isolate → Execute → Verify → Integrate → Feed back

1. **Issue.** Niente lavoro senza una issue su GitHub (template `task` o
   `bug`): intento, contesto, perimetro, criteri `AC-n`, piano di prova.
   Prima: `git fetch`, `gh pr list --state open`, `git ls-remote --heads
   origin` — lo stesso argomento può essere già in revisione.
2. **Isolate.** Un ramo per issue, un worktree, mai la working copy
   condivisa: `git worktree add -b cantiere/<n>-<nome>
   .claude/worktrees/<nome> origin/develop`. Lì edit, prove, commit, push.
   Mai `git add -A`, `git commit -a`, `git stash` nudo.
3. **Execute.** SOLO QUELLO CHE CHIEDE (regola di Andrea): quel che si nota
   strada facendo va in fondo alla risposta e sulla issue, una riga per
   voce, e aspetta un sì. Unica eccezione: una regressione mia. Le
   decisioni prese si scrivono sulla issue («Execution record»). Diff
   piccoli, stile esistente (nomi e commenti in italiano), niente
   refactoring non chiesti. TAPPO SA TUTTO (Andrea, 22 dic 2026): ogni
   cosa che un utente vede (funzione, testo, flusso, prezzo, limite,
   sezione) entra NELLO STESSO cantiere in `assistente/sapere.md`, poi
   `python3 assistente/conoscenza.py` e i due file nel commit; come e
   quando no: `docs/knowledge/tappo.md`.
4. **Verify.** Ogni AC ha la sua prova: comando + risultato in una riga.
   In cantiere al più le sezioni toccate (sotto, «Le prove»):
   LE PROVE SI FANNO SOLO ALLA PROMOZIONE (27 nov 2026), la CI su main.
5. **Integrate.** Commit FIRMATI, messaggio «Area: cosa cambia (#n)».
   Prima del push `git cat-file commit HEAD | grep -c '^gpgsig'` = 1 (il
   VPS tira solo punte firmate; `git commit-tree` firma solo con `-S`). A
   cantiere chiuso si pusha su `develop` senza chiedere e mai con force,
   SENZA SUITE NÉ COLLAUDI (27 nov 2026); chi lavora per PR la apre verso
   `develop` col template (Closes #n, AC → prova). Ramo corso nel
   frattempo: rebase, push, e il rapporto nomina i commit non miei.
6. **Feed back.** Sulla issue: AC → prova, e quel che resta. La voce del
   cantiere (decisioni, perché, strade scartate, provato, da guardare) in
   fondo a `docs/CANTIERI.md`; architettura in `docs/ARCHITETTURA.md`,
   procedure in `docs/PRODUZIONE.md`, nodo in `docs/NODO-MOSTRO.md`; una
   scelta che vincola il futuro in `docs/decisions/`, una convenzione nata
   da una issue in `docs/knowledge/`. Se l'utente vede qualcosa di nuovo:
   voce in `NOVITA.md` e il sapere di Tappo (sopra, Execute; una leva nuova
   senza posto in `LEVE_NEL_LIBRO` di prove.py è CI rossa). Poi pulizia:
   `git worktree remove --force <il mio>`, `git worktree prune`, via i
   `cantiere/*` già in develop (un worktree altrui sporco si lascia).

## Serve un umano (si chiede, non si fa)

- La PROMOZIONE su `main` è di Andrea, col suo sì e la frase intera: passa
  dalla revisione autonoma (`REVIEW.md`), rebase, rifirma, CI verde, poi
  develop rimesso uguale a main (unico force ammesso, solo suo). Un «non
  pushare ancora» vince finché non lo scioglie. Il ref `pronto` non si sposta.
- IL VPS È FUORI DAL PERIMETRO: niente ssh né query, nemmeno in lettura;
  idem nodo Mostro e relay. I comandi si scrivono, li esegue Andrea; il
  deploy è suo; quel che resta da fare là va in `docs/DA-FARE-ANDREA.md`.
  La VM di collaudo no: un gesto alla volta, col suo ok (`docs/COLLAUDO.md`).
- Soldi veri, escrow, chiavi, sats reali; cancellare dati; ogni `*.db`.
- MAI committare `config.py`, `*.db`, `foto/`, chiavi, token, npub private;
  una chiave esposta ovunque va RUOTATA. Mai nsec degli utenti sul server.

## Le prove (dal più economico al più caro)

- Dipendenze: `pip install -r requirements.txt`. Senza `config.py`.
- Mirato sui file toccati: `python prove.py --dai-file=origin/develop`
  (`--mostra` dice cosa girerebbe). Solo documenti → solo le sentinelle.
- Una categoria: `python prove.py --categoria=swap` (~30 s; anche `p2p`,
  `mercatino`, `infrastruttura`, `onchain`, separate da virgola). Le sei
  sentinelle `SEMPRE` (tetto di CLAUDE.md+AGENTS.md, bussola verso docs/…)
  girano con qualunque scelta.
- Un collaudo (server vero, db usa-e-getta, rete staccata):
  `python collaudi_ci.py collaudo_x`. Uno nuovo: prima nella gabbia, poi una
  riga in `ci/collaudi.txt` e in `ci/compila.txt`, MAI nel workflow.
- Tutto (lo fa la CI su main, `.github/workflows/prove.yml`):
  `PROVE_SEVERE=1 python prove.py` e
  `python collaudi_ci.py --elenco ci/collaudi.txt`.
- A mano in locale: MODALITA_COLLAUDO=True, identità finte 111 compratore,
  222 venditore, 999 admin. Mai relay veri né eventi pubblicati: nel config
  del giro `MOSTRO_RELAY`/`_SPECCHIO` a `ws://127.0.0.1:9`, nsec a
  `INCOLLA_QUI`; mai copiare il `config.py` locale. MAI avviare
  MODALITA_COLLAUDO=False col BOT_TOKEN vero fuori dal VPS (ruba il webhook).

## Dove sta il codice

`server.py` (backend FastAPI, tutto il server) · `miniapp.html` (la Mini
App) · `admin.html` · `config_esempio.py` (le leve; il config del VPS
VINCE sul default) · `prove.py` (la suite, `CATEGORIE` in fondo) ·
`collaudo_*.py` + `collaudi_ci.py` + `ci/` · `lingua/` (en, es) ·
`assistente/` (Tappo) · `swap/` · `deploy/` (VPS, nodo, relay, backup) ·
`estensione/`, `plugin-woocommerce/` · `docs/` (sotto).

## Le regole che non si discutono (testo intero: `docs/knowledge/regole-ferree.md`)

- Il server non monta MAI StaticFiles: ogni file ha la sua rotta e i nomi
  dal client passano da una whitelist (sentinella in prove.py).
- Stati ordine: creato | locked | shipped | delivered | confirmed |
  released | dispute | return_pending | return_shipped | refund | refunded |
  annullato. Uno nuovo solo con frontend (STATES, stepper) e notifiche.
- Solo l'ACQUIRENTE (o un fatto: corriere, codice rivelato) segna consegnato.
- Testi utente: «deposito di garanzia», «🔒 Compra in sicurezza», MAI
  «assicurato»; la scheda si chiama «Ordini». Una commissione non va MAI al
  venditore (eccezione: il PayJoin che sceglie lui).
- Mai chiudere un socket o un file da un thread che non è il suo.
- Gli header anti-cache di `/` e `/miniapp.html` non si toccano.
- Il backup esce prima di ogni deploy: chi lo indebolisce non pusha.
- Nostr: solo la scala approvata (`docs/ARCHITETTURA.md`, «LA SCALA NOSTR
  APPROVATA»), mai custodia di segreti altrui sul server.

## Igiene dei token

- Si legge questo file e la issue, poi SOLO quel che serve: `grep -n` sul
  titolo della sezione e `sed -n` sull'intervallo. I documenti grandi
  (`docs/CANTIERI.md`, `docs/ARCHITETTURA.md`, `docs/PRODUZIONE.md`, ~2 MB)
  e `server.py`/`prove.py`/`miniapp.html` MAI interi. Non c'è un indice e
  non deve nascerne uno; i rimandi nel codice («vedi Architettura, "X"»)
  sono indirizzi da cercare così.
- PRIMA di toccare qualcosa, cercalo nei documenti: una decisione già presa
  ha un perché scritto, e rovesciarla senza saperlo rifà un errore pagato.
- Prove mirate, non la suite; nei rapporti la riga del totale, non il log.

## Dove sta il resto

- Testo intero delle regole: `docs/knowledge/` (documenti, sessione, produzione,
  nodo-mostro, regole-ferree, tappo, adesso = stato e backlog). Decisioni: `docs/decisions/`.
- Il perché di ogni cantiere: `docs/CANTIERI.md` (oltre 30 giorni:
  `docs/CANTIERI-ARCHIVIO-2026.md`). Il P2P per i video: `docs/GUIDA-P2P-PASSI.md`.
- Audit: `docs/AUDIT-PAGAMENTI-2026-09-19.md`,
  `docs/AUDIT-2-CLIENT-MOSTRO-2026-09-23.md`, `docs/AUDIT-3-ONCHAIN-2026-10-27.md`.
- Studi: `docs/STUDIO-BOLT-CARD-2026-09-24.md`, `docs/STUDIO-RISTORANTI-2026-09-24.md`,
  `docs/STUDIO-CONTANTI-A-MANO-2026-09-25.md`, `docs/STUDIO-MOSTRO-0190-2026-09-30.md`,
  `docs/STUDIO-HACKATHON-RGB-2026-10.md` (+ `docs/HACKATHON-SETUP.md`),
  `docs/STUDIO-LIQUIDITA-NODO-2026-10-01.md`, `docs/STUDIO-INSTRADAMENTO-NODO-2026-10-05.md`,
  `docs/STUDIO-PROFILO-PERSONALIZZATO-2026-10-06.md`, `docs/STUDIO-MERCATINI-BAZAR-2026-10-06.md`,
  `docs/STUDIO-REGALO-2026-10-06.md`, `docs/STUDIO-ISTANZA-PROVA-2026-10-08.md`,
  `docs/STUDIO-ONCHAIN-P2P-2026-10-27.md`, `docs/STUDIO-LEVE-DAL-PANNELLO-2026-10-27.md`,
  `docs/STUDIO-SIMPLEX-AVVISI-2026-12-04.md`.
- Checklist del giorno del lancio: `CHECKLIST_LANCIO.md`.
