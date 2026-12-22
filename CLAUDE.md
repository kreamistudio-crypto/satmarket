@AGENTS.md

# Note solo per Claude

- Questo file e `AGENTS.md` rientrano INTERI a ogni sessione e a ogni
  /compact: hanno un tetto provato insieme (`TETTO_CLAUDE_MD` in
  prove.py, `wc -l CLAUDE.md AGENTS.md`). Si toccano SOLO se cambia una
  REGOLA, come commit separato; la voce del cantiere va in `docs/CANTIERI.md`.
- LAVORO DIRETTO: niente Workflow né fan-out di subagenti per un cantiere
  normale, anche con «ultracode» acceso. Un fan-out si PROPONE in una riga
  e si aspetta il sì.
- La revisione autonoma prima di ogni promozione (2 dic 2026) è un agente
  nuovo, strumento Agent, modello **Opus**, a mente fresca: gli si danno il
  diff, `REVIEW.md`, `AGENTS.md` e questo file, mai la propria opinione.
- `git commit` firma da solo (config globale).
