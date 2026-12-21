# Come si lavora in ogni sessione

Testo intero, coi perché, spostato da CLAUDE.md il 21 dic 2026 (#42). Il riassunto che rientra in ogni sessione sta in `AGENTS.md`: chi cambia una regola cambia tutt'e due.

- SOLO QUELLO CHE CHIEDE (regola di Andrea): si consegna esattamente la
  cosa chiesta, con le sue prove. Quel che si nota strada facendo va in
  fondo alla risposta come elenco, una riga per voce, e lì si ferma
  finché non arriva un sì. Unica eccezione: riparare una regressione
  introdotta da me facendo la cosa chiesta.
- LAVORO DIRETTO: niente Workflow né fan-out di subagenti per un
  cantiere normale, anche con «ultracode» acceso. Un fan-out si PROPONE
  in una riga e si aspetta il sì.
- PRIMA DI APRIRE UN CANTIERE: `git fetch`, `gh pr list --state open` e
  `git ls-remote --heads origin` — Alan lavora per PR e altre sessioni
  pushano: lo stesso argomento può essere già in revisione.
- IL WORKTREE È LA CARTELLA DI LAVORO, sempre. Andrea tiene più sessioni
  aperte sulla stessa working copy, quindi lì dentro compaiono modifiche
  altrui che non si toccano e non si committano. Si lavora in
  `git worktree add -b cantiere/<n>-<nome> .claude/worktrees/<nome> origin/develop`
  e si fa TUTTO là: edit, prove, commit, push. Se le prove vogliono
  `config.py`, la copia nel worktree si cancella prima del commit (è un
  segreto in una cartella in più). Mai `git add -A`, mai `git commit -a`,
  mai un `git stash` nudo (la pila è condivisa).
- IL COMMIT SI FIRMA, e la punta si controlla PRIMA del push: il VPS tira
  solo una punta firmata, e una CI verde non lo dice. `git commit` firma
  da solo (config globale); `git commit-tree` è plumbing e firma SOLO
  con `-S`. Prima di ogni push:
  `git cat-file commit HEAD | grep -c '^gpgsig'` deve dire 1.
- IL PUSH È MIO SU `develop`, LA PROMOZIONE SU `main` È SUA (20 ott
  2026). A cantiere CHIUSO (committato, verbale scritto) si pusha su
  `develop` SENZA chiedere e mai con force, SENZA SUITE NÉ COLLAUDI (27
  nov 2026, regola di Andrea): il collaudo sulla vm-2050 lo mette su da
  solo e le prove le fa la CI alla promozione. `main` riceve solo la PROMOZIONE, col
  sì di Andrea e la sua frase intera: rebase su main, rifirma con
  `andrea-firma-barattolo`, un push solo, CI fino al verde (`gh run
  watch --exit-status`; con la coda un «cancelled» non è rosso), poi
  `develop` rimesso uguale a main con `--force-with-lease`: l'unico
  force ammesso, solo su develop, solo da chi promuove. Un «non pushare
  ancora» di Andrea vince finché non lo scioglie. Ramo corso nel
  frattempo: rebase, push; il rapporto NOMINA i commit non miei.
- OGNI PROMOZIONE PASSA DALLA REVISIONE AUTONOMA (2 dic 2026): prima del
  «ok push», un revisore Opus a mente fresca sul lotto, come da `REVIEW.md`.
- LE PROVE SI FANNO SOLO ALLA PROMOZIONE (27 nov 2026): la CI a pezzi
  (~6 min) gira suite e collaudi interi sul push a main; un rosso si
  fixa DOPO, con un commit nuovo. In cantiere al più le sezioni toccate.
- IL VPS È FUORI DAL MIO PERIMETRO: niente ssh, niente query, nemmeno in
  sola lettura. I comandi li scrivo, li esegue Andrea e incolla il
  risultato. Il deploy è suo. Lo stesso vale per il nodo Mostro e per il
  relay. La VM di collaudo no: un gesto alla volta, col suo ok (`docs/COLLAUDO.md`).
  Quel che resta da fare là si scrive in `docs/DA-FARE-ANDREA.md`, coi
  comandi pronti: la sessione di Andrea lo legge per prima (21 ott 2026).
- MAI RELAY VERI IN COLLAUDO E NEI GIRI DAL VIVO, mai eventi pubblicati:
  il server si ferma da solo (`lettura_simulata`, solo loopback), il
  BROWSER no — nel config del giro `MOSTRO_RELAY` e `MOSTRO_RELAY_SPECCHIO`
  vanno al relay morto (`ws://127.0.0.1:9`) e la nsec a `INCOLLA_QUI`.
  Unica eccezione, il P2P della VM di collaudo: le righe della produzione,
  relay.barattolo.store compreso; annunci, post e DM restano nel recinto.
  Mai copiare il `config.py` locale (ha una nsec di prova). Un collaudo
  nuovo: prima nella gabbia (`python collaudi_ci.py collaudo_x`), poi una
  riga in `ci/collaudi.txt` e in `ci/compila.txt`, MAI nel workflow.
- PULIZIA A FINE GIRO, dopo il push verde: si esce dal worktree,
  `git worktree remove --force <il mio>`, `git worktree prune`, e via i
  rami dei cantieri già su origin/develop (`git branch --merged origin/develop
  --list "cantiere/*"` + `-d`). Un worktree altrui con modifiche non
  committate si LASCIA e si dice perché.
- COSA NON SI TOCCA: `config.py`, `*.db`, `foto/`, chiavi, token (regola
  ferrea 1); gli header anti-cache di `/` e `/miniapp.html`; il ref
  `pronto` (spostarlo è un gesto di deploy: si chiede ad Andrea); il
  numero `TETTO_CLAUDE_MD` in `prove.py` se non cambiano davvero le
  regole. Dopo ogni ritocco a CLAUDE.md o AGENTS.md: `wc -l CLAUDE.md AGENTS.md` sotto il
  tetto, o la CI è rossa e il deploy non parte.
