# 0001. Le sezioni larghe anche su tablet e Telegram Desktop — Stato: accettata

22 dic 2026, issue #45 (cantiere 45 sezioni-responsive). **Contesto**: lo
schermo largo (16 ott 2026, decisione di Andrea) aveva una regola scritta
«per sempre»: NIENTE DI NUOVO arriva al telefono, al tablet, all'APK o alla
Mini App; ogni regola del blocco chiedeva il mouse e `html.fuori-telegram`.
Così le pagine delle sezioni (B&Barattolo, Li₿rattolo, ₿enzina, ₿ottega,
Gift₿ox, ₿anchetto, ₿enessere) restavano una colonna da telefono di 560 px
sul tablet (768-1366) e in Telegram Desktop, con centinaia di pixel vuoti.
**Decisione** (del proprietario, sulla issue #45): la regola diventa
«niente di nuovo al TELEFONO» — dritto, girato, nell'APK o nella Mini App.
Le pagine delle sezioni, e solo loro, stanno larghe anche sul tablet (dritto
e girato, a dito) e nella Mini App su Telegram Desktop, alla soglia di casa
di `#app` (da 768, alto più di 500 o col mouse), che un telefono non
raggiunge; sul monitor grande la loro colonna cresce (1600 da 1920, 1920 da
2400) e con lei la foto di testa. Il resto dello schermo largo resta
com'era. **Conseguenze**: `prove_schermo_largo` giudica a parte il pezzo
delle sezioni (soglia di casa, selettori `html:root`), il resto con la
regola di sempre; un'altra pagina che voglia lo stesso trattamento chiede
una decisione nuova, non si accoda da sola. Le foto di testa sul monitor
grande vengono ingrandite fin quasi al doppio (rovescia per questo caso il
«troppo allargata» del 17 dic). **Scartate**: lasciare il tablet alla
colonna da 560 (la prima stesura del cantiere, fermata dalla regola);
togliere la sentinella (la regola resta, cambia il perimetro); allargare la
Mini App sul telefono girato (resta al suo blocco «di traverso»).
