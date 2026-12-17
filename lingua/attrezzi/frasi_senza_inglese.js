/* LE FRASI SENZA INGLESE (16 dic 2026, cantiere inglese-in-pari, Andrea:
   «ogni volta che facciamo qualcosa di nuovo in italiano l'app dovrebbe
   aggiornarsi in automatico anche in inglese»).

   IL BUCO CHE L'HA FATTO NASCERE: dal 17 nov al 16 dic la pagina ha
   preso ~2.800 frasi nuove e il dizionario `lingua/en.js` quasi
   nessuna. La sentinella di `prove_lingua_inglese` guardava una
   direzione sola (una CHIAVE che nella pagina non c'e' piu'); la
   direzione opposta — una FRASE della pagina che nel dizionario non
   c'e' — non la guardava nessuno, e con la leva spenta non si vedeva.

   COSA FA: legge `miniapp.html` come la legge il browser — i blocchi
   <script> col parser vero (acorn, copia intera in `acorn.js` qui
   accanto: una regex sul JS si perde alla prima regex letterale) e il
   markup fuori dagli script — e raccoglie i testi che possono finire
   nel DOM: testi fra i tag, gli attributi visibili (placeholder, title,
   aria-label, alt), le stringhe e i template del JS. Le concatenazioni
   `'Hai ' + n + ' annunci'` diventano UNA frase con `{}` al posto del
   pezzo che cambia, come i template: e' la forma che il dizionario
   vuole. Poi chiede al TRADUTTORE VERO della pagina (ritagliato da
   `miniapp.html`, non riscritto) di tradurre ognuna, e tiene quelle
   che dopo la traduzione sono ANCORA italiane (una frase intera o un
   pezzo di paragrafo: il traduttore rende frase per frase, e una
   frase nota non basta a coprire le altre).

   COSA NON VEDE (e lo sa): i testi che arrivano dal server (distintivi,
   caselle della stradina, errori), le frasi di una parola sola che il
   dizionario non ha mai visto (un nome nuovo, «Prestolo»), i testi
   costruiti con .join() o con funzioni. Quelli li trova il giro dal
   vivo con `?lingua=en`.

   USO:  node lingua/attrezzi/frasi_senza_inglese.js [miniapp.html] [lingua/en.js]
   L'ultima riga e' un JSON: {candidate, coperte, mancano: [{t, riga}]}.
   `prove_lingua_inglese` la confronta con `lingua/restano-italiane.txt`
   (le frasi che restano italiane DI PROPOSITO): una frase nuova senza
   inglese e' rossa. */
'use strict';
const fs = require('fs');
const path = require('path');
const acorn = require(path.join(__dirname, 'acorn.js'));

const radice = path.join(__dirname, '..', '..');
const filePagina = process.argv[2] || path.join(radice, 'miniapp.html');
const fileEn = process.argv[3] || path.join(radice, 'lingua', 'en.js');
const src = fs.readFileSync(filePagina, 'utf8').replace(/\r\n/g, '\n');
const BUCO = '\u0001';
const BUCHI = new RegExp(BUCO, 'g');

// le entita' che il browser scioglie (il DOM ha il carattere, la chiave pure)
const ENTITA = {nbsp: ' ', amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", middot: '·', hellip: '…',
  rarr: '→', larr: '←', times: '×', mdash: '—', ndash: '–', euro: '€', laquo: '«', raquo: '»',
  bull: '•', rsquo: '’', lsquo: '‘', check: '✓', thinsp: ' ', ensp: ' ', emsp: ' ', deg: '°'};
// le vocali accentate (&agrave; &Egrave; ...): maiuscola e minuscola contano
for (const [v, g, c] of [['a', 'à', 'á'], ['e', 'è', 'é'], ['i', 'ì', 'í'], ['o', 'ò', 'ó'], ['u', 'ù', 'ú']]) {
  ENTITA[v + 'grave'] = g; ENTITA[v + 'acute'] = c;
  ENTITA[v.toUpperCase() + 'grave'] = g.toUpperCase(); ENTITA[v.toUpperCase() + 'acute'] = c.toUpperCase();
}
const sciogli = s => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) =>
  e[0] === '#' ? String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : +e.slice(1))
               : (ENTITA[e] ?? ENTITA[e.toLowerCase()] ?? m));

const righe = [];
{ let r = 1; for (let i = 0; i < src.length; i++) { righe.push(r); if (src[i] === '\n') r++; } }
const rigaDi = pos => righe[pos] || 0;

const trovate = new Map();   // testo -> riga
function metti(testo, riga) {
  testo = sciogli(testo).replace(/\s+/g, ' ').trim();
  if (testo && !trovate.has(testo)) trovate.set(testo, riga);
}
const ATTR_VISIBILI = /\b(placeholder|title|aria-label|alt)\s*=\s*(["'])([^"']*?)(\2|$)/g;
/* un pezzo di HTML (anche con i buchi): i testi fra i tag e gli attributi
   visibili. Un pezzo che comincia DENTRO un tag (` class="x">Ciao`) o
   finisce dentro un tag (`Ciao <b class="`) perde la parte del tag. */
function html(s, riga) {
  const haTag = /[<>]/.test(s);
  if (!haTag && /(^|\s)[\w-]+=["']/.test(s)) {           // solo l'interno di un tag
    for (const m of s.matchAll(ATTR_VISIBILI)) metti(m[3], riga);
    return;
  }
  if (!haTag) { metti(s, riga); return; }
  for (const m of s.matchAll(ATTR_VISIBILI)) metti(m[3], riga);
  let t = s;
  const primoChiuso = t.indexOf('>'), primoAperto = t.indexOf('<');
  if (primoChiuso >= 0 && (primoAperto < 0 || primoChiuso < primoAperto)) t = t.slice(primoChiuso + 1);
  const ultimoAperto = t.lastIndexOf('<'), ultimoChiuso = t.lastIndexOf('>');
  if (ultimoAperto > ultimoChiuso) t = t.slice(0, ultimoAperto);
  for (const p of t.split(/<[^<>]*>/)) metti(p, riga);
}

// i blocchi <script> col loro posto, il resto della pagina senza script, stili e commenti
const blocchi = [];
let resto = src.replace(/<script(\s[^>]*)?>([\s\S]*?)<\/script>/g, (m, attr, corpo, off) => {
  if (!attr || !/\bsrc=/.test(attr)) blocchi.push({corpo, off: off + m.indexOf('>') + 1});
  return ' '.repeat(m.length);
});
resto = resto.replace(/<style[\s\S]*?<\/style>|<!--[\s\S]*?-->/g, m => m.replace(/[^\n]/g, ' '));
for (const m of resto.matchAll(/>([^<>]+)</g)) metti(m[1], rigaDi(m.index));
for (const m of resto.matchAll(/<[a-z][^<>]*>/gi)) for (const a of m[0].matchAll(ATTR_VISIBILI)) metti(a[3], rigaDi(m.index));

// le chiamate le cui stringhe non sono testo per chi legge
const NON_TESTO = /^(console\.\w+|diarioP2P|diario|parcheggiaMazzoAltruiP2P|(\w+\.)*(querySelector|querySelectorAll|getElementById|getElementsByClassName|createElement|closest|matches|getAttribute|setAttribute|removeAttribute|hasAttribute|toggleAttribute|addEventListener|removeEventListener|startsWith|endsWith|includes|indexOf|lastIndexOf|split|replace|replaceAll|match|matchAll|test|search|getItem|setItem|removeItem|postMessage|dispatchEvent|toLocaleString|toLocaleDateString|toLocaleTimeString|padStart|padEnd|setProperty|getPropertyValue|add|remove|toggle|contains|insertAdjacentHTML|join|apiGet|apiPost|fetch|open|importScripts|has|get|delete)|fetch|RegExp|Error|TypeError|Event|CustomEvent|URL|URLSearchParams|el|$)$/;
const nome = n => !n ? '' : n.type === 'Identifier' ? n.name
  : n.type === 'MemberExpression' ? nome(n.object) + '.' + (n.property.name || '?') : '?';
const testoCatena = (n, usati) => {
  if (n.type === 'BinaryExpression' && n.operator === '+') return testoCatena(n.left, usati) + testoCatena(n.right, usati);
  if (n.type === 'Literal' && typeof n.value === 'string') { usati.add(n); return n.value; }
  if (n.type === 'TemplateLiteral') { usati.add(n); return n.quasis.map(q => q.value.cooked ?? q.value.raw).join(BUCO); }
  return BUCO;
};
const haStringa = n => n.type === 'BinaryExpression' && n.operator === '+'
  ? haStringa(n.left) || haStringa(n.right)
  : (n.type === 'Literal' && typeof n.value === 'string') || n.type === 'TemplateLiteral';

let errori = 0;
for (const b of blocchi) {
  let ast;
  try { ast = acorn.parse(b.corpo, {ecmaVersion: 'latest', sourceType: 'script', allowReturnOutsideFunction: true}); }
  catch (e) { errori++; console.error('non si legge il <script> della riga', rigaDi(b.off), e.message); continue; }
  const usati = new Set();
  (function giro(n, padre, chiave) {
    const riga = rigaDi(b.off + n.start);
    let fuori = false;   // una stringa che non e' testo per chi legge
    if (padre) {
      if ((padre.type === 'Property' || padre.type === 'PropertyDefinition' || padre.type === 'MethodDefinition') && chiave === 'key') fuori = true;
      if (padre.type === 'MemberExpression' && chiave === 'property') fuori = true;
      if (padre.type === 'BinaryExpression' && /^(===|!==|==|!=|in|<|>|<=|>=)$/.test(padre.operator)) fuori = true;
      if (padre.type === 'SwitchCase' && chiave === 'test') fuori = true;
      if ((padre.type === 'CallExpression' || padre.type === 'NewExpression') && chiave === 'arguments' && NON_TESTO.test(nome(padre.callee))) fuori = true;
      if (padre.type === 'TaggedTemplateExpression') fuori = true;
    }
    if (!usati.has(n) && !fuori) {
      if (n.type === 'BinaryExpression' && n.operator === '+' && !(padre && padre.type === 'BinaryExpression' && padre.operator === '+') && haStringa(n)) {
        html(testoCatena(n, usati), riga);
      } else if (n.type === 'Literal' && typeof n.value === 'string') {
        html(n.value, riga);
      } else if (n.type === 'TemplateLiteral') {
        html(n.quasis.map(q => q.value.cooked ?? q.value.raw).join(BUCO), riga);
      }
    }
    for (const k of Object.keys(n)) {
      if (k === 'start' || k === 'end') continue;
      const v = n[k];
      if (Array.isArray(v)) { for (const x of v) if (x && typeof x.type === 'string') giro(x, n, k); }
      else if (v && typeof v.type === 'string') giro(v, n, k);
    }
  })(ast, null, null);
}

// il dizionario
globalThis.self = globalThis;
(0, eval)(fs.readFileSync(fileEn, 'utf8').replace(/if \(typeof registraTraduzioni === 'function'\)[^\n]*/, ''));
const diz = globalThis.BARATTOLO_LINGUE.en;
// le parole italiane che il dizionario conosce (per le frasi da una o due parole)
const vocab = new Set(), vocabEn = new Set();
for (const [k, v] of Object.entries(diz)) {
  for (const w of k.toLowerCase().match(/[a-zà-ÿ']+/g) || []) vocab.add(w);
  for (const w of v.toLowerCase().match(/[a-zà-ÿ']+/g) || []) vocabEn.add(w);
}
const SOLO_IT = w => vocab.has(w) && !vocabEn.has(w);

/* SEMBRA ITALIANO: una parola che l'inglese non ha (gli articoli, le
   preposizioni articolate, i verbi piu' comuni) in una frase di due
   parole o piu', o un accento, o una o due parole che il dizionario
   conosce come italiane. Il codice, il CSS, gli indirizzi no. */
const ITALIANE = new Set(('il lo gli di del dello della dei degli delle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle con per tra fra al allo alla ai agli alle e è non che chi cosa quando perché se si ti mi ci vi ne ho hai ha abbiamo avete hanno sono sei siamo siete era più già ancora anche tutti tutto tuo tua tuoi tue suo sua suoi sue questo questa questi queste quello quella ogni nessun nessuno niente qui adesso poi dopo prima oppure ma una uno un la le i o da').split(' '));
const FORTI = new Set(('il lo gli di del dello della dei degli delle dal dalla dai dalle nel nella nei nelle sul sulla sui con tra fra allo alla agli alle è non che chi cosa quando perché si ti mi ci ho hai abbiamo avete hanno sono sei siamo siete più già ancora anche tutti tutto tuo tua tuoi tue suo sua suoi sue questo questa questi queste quello quella ogni nessun nessuno niente qui adesso poi dopo oppure una uno').split(' '));
function codice(t) {
  const s = t.trim();
  return /^(https?:|mailto:|tg:|lightning:|bitcoin:|nostr:|\/[\w\/.?=&%-]*$|#[\w-]+$|\.[\w-]|\[data-|[\w.+-]+@[\w-]+\.)/.test(s)
    || /^[a-z0-9]+([_-][a-z0-9]+)+$/i.test(s) || /^[a-z]+[A-Z]\w*$/.test(s) || /^[A-Z0-9_]+$/.test(s)
    || /^0x[0-9a-f]{8,}$/i.test(s) || /^[0-9a-f]{6,}$/.test(s) || /^[\w-]+\.(js|mjs|css|png|jpe?g|svg|webp|gif|json|html|txt|csv|zip)$/.test(s)
    || /[{};]\s*$|^\s*[.#]?[\w-]+\s*\{|:\s*(-?\d+(\.\d+)?(px|em|rem|%|s|ms)\b|rgba?\(|var\(--|#[0-9a-f]{3,8}\b)/i.test(s)
    || /=>|\bfunction\s*\(|\breturn\b|\bconst\s|\blet\s|&&|\|\||\(\)\s*[;{]|^\s*[\w.]+\(.*\)\s*;?\s*$/.test(s);
}
function italiano(t, forte) {
  const s = t.replace(BUCHI, ' ');
  if (!/[A-Za-zÀ-ÿ]{2}/.test(s) || codice(s)) return false;
  // «non-contacts», «non-custodial»: il «non-» col trattino e' inglese
  const parole = s.toLowerCase().replace(/\bnon-/g, ' ').match(/[a-zà-ÿ]+/g) || [];
  if (!parole.length) return false;
  const lista = forte ? FORTI : ITALIANE;
  if (parole.length >= 2 && parole.some(w => lista.has(w))) return true;
  /* nella resa inglese la «é» finale e' di parole prese in prestito
     (café, cliché): l'accento che dice italiano li' e' solo grave */
  if ((forte ? /[a-z][àèìòù](\s|$|[.,!?:;)])/i : /[a-z][àèéìòù](\s|$|[.,!?:;)])/i).test(s)) return true;
  if (!forte && parole.length <= 3 && /^[^a-zà-ÿ]*[A-ZÀ-Ý]/.test(s) && parole.every(w => vocab.has(w)) && parole.some(SOLO_IT)) return true;
  return false;
}

// il traduttore vero, ritagliato dalla pagina
const da = src.indexOf("let LINGUA = (typeof linguaApp === 'function')");
const a = src.indexOf('function diChi(nome){');
if (da < 0 || a < da) throw new Error('il traduttore non si trova in miniapp.html');
globalThis.linguaApp = () => 'en';
(0, eval)(src.slice(da, a) + '\n;globalThis.__trad = {traduci, caricaDizionario, arma(){ traduttoreArmato = true; }, radice: T_RADICE_DESINENZA};');
__trad.caricaDizionario(diz); __trad.arma();

/* RESTA ITALIANA: la resa del traduttore (o la frase, se non la sa) ha
   ancora una frase italiana dentro — guardata frase per frase, con le
   sole parole che l'inglese non ha */
const restaItaliana = r => r.split(/[.!?;…]+\s+|\n/).some(p => italiano(p, true));
const mancano = [];
let candidate = 0;
for (const [t, riga] of trovate) {
  if (!/[A-Za-zÀ-ÿ]{2}/.test(t.replace(BUCHI, '')) || !italiano(t, false)) continue;
  candidate++;
  /* (17 dic 2026, cantiere lingue-desinenze) un buco attaccato a una
     radice («articol{}») e' una desinenza e prende solo lettere: lo si
     riempie con «i», gli altri col «3» di sempre */
  const prova = t.split(BUCO).map((p, i, tutti) => p + (i < tutti.length - 1
    ? (__trad.radice.test((/[A-Za-zÀ-ÿ]+$/.exec(p) || [''])[0]) ? 'i' : '3') : '')).join('');
  const r = __trad.traduci(prova);
  let coperta = r != null && !restaItaliana(r);
  if (!coperta && r == null && !italiano(prova, true)) coperta = false;
  if (!coperta && t.includes(BUCO)) {
    /* un template a pezzi: il buco puo' essere un tag (`${'<b>'+x+'</b>'}`)
       e allora nel DOM i pezzi sono nodi a se'. Coperto se ogni pezzo
       italiano ha la sua voce. */
    const pezzi = t.split(BUCO).map(p => p.replace(/\s+/g, ' ').trim()).filter(p => italiano(p, false));
    coperta = pezzi.length > 0 && pezzi.every(p => { const q = __trad.traduci(p); return q != null && !restaItaliana(q); });
  }
  if (!coperta) mancano.push({t: t.replace(BUCHI, '{}'), riga});
}
console.log(JSON.stringify({errori, candidate, coperte: candidate - mancano.length, mancano}));
