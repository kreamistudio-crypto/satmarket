/* ═══ PORTA SU BARATTOLO (17 dic 2026, cantiere estensione-store) ═══
   Andrea: «creare connettori per vinted, subito.it e i principali store
   per importare i vari articoli»; poi, alla card del 17 dic, «Estensione
   nel browser dell'utente» (e non un lettore sul server).

   Gira SOLO sulle pagine di un annuncio di www.vinted.it e www.subito.it.
   Sulla pagina del TUO annuncio compare in basso a destra «🫙 Porta su
   Barattolo» con la riga «Solo i tuoi annunci: foto e testi devono essere
   tuoi.». Il tocco legge dalla pagina che hai gia' davanti titolo,
   descrizione, prezzo e l'indirizzo delle foto (al piu' 5), e li da' al
   ponte: il ponte scarica le foto nel TUO browser, apre barattolo.store e
   le consegna a quella scheda sola. Barattolo compila «Vendi» e aspetta
   il tuo «Pubblica»: niente parte da solo.

   LE REGOLE DI QUESTO FILE (il perche' in docs/CANTIERI.md, «Porta su
   Barattolo: l'estensione per Vinted e Subito»):
   - NESSUN SERVER DI BARATTOLO CHIAMA VINTED O SUBITO: la pagina la
     legge il browser di chi l'ha aperta, col suo accesso. Questo file
     non ha rete: le foto le scarica il ponte, solo dagli host delle foto.
   - SU VINTED IL TASTO C'E' SOLO SUL TUO ANNUNCIO: si vede dal link
     «Modifica» dell'annuncio, o dal tuo profilo nella testata uguale a
     quello di chi vende. Su Subito la pagina non lo dice (non e' ancora
     stato visto da dentro): il tasto c'e' sugli annunci, con la riga
     che chiede di portare solo i propri.
   - NON SI INVENTA NIENTE: quel che non si trova non parte, e lo scrive
     chi pubblica. Barattolo rigiudica tutto (`datiAnnuncioDaEstensione`
     in miniapp.html).
   ⚠️ LE PAGINE VISTE (17 dic 2026): un annuncio Vinted da fuori (dati
   nel JSON-LD Product, foto in `img[data-testid="item-photo-N--img"]`).
   NON visti: un annuncio Vinted dal suo proprietario, e nessun annuncio
   Subito (risponde 403 ai server): le strade di Subito sono quelle
   comuni (JSON-LD, og:, la pagina). Si confermano con Andrea.

   Le funzioni PURE in cima (niente DOM) le prova prove.py in node,
   ritagliandole da qui; il DOM sta tutto in fondo, sotto «IL TASTO». */

const STORE_PORTA = {
  vinted: {nome: 'Vinted', host: 'www.vinted.it'},
  subito: {nome: 'Subito', host: 'www.subito.it'},
};
const FOTO_MAX_PORTA = 5;
const TITOLO_MAX_PORTA = 120;
const DESC_MAX_PORTA = 5000;

/* PURA: lo store e il numero dell'annuncio dall'indirizzo, o null.
   Vinted: /items/<numero>-<parole>. Subito: /<categoria>/<parole>-<numero>.htm */
function annuncioDaIndirizzo(href){
  let u;
  try { u = new URL(String(href || '')); } catch(e) { return null; }
  if (u.protocol !== 'https:') return null;
  if (u.hostname === STORE_PORTA.vinted.host) {
    const m = /^\/items\/(\d{3,15})(?:-[^/]*)?\/?$/.exec(u.pathname);
    return m ? {store: 'vinted', id: m[1], link: 'https://' + u.hostname + u.pathname} : null;
  }
  if (u.hostname === STORE_PORTA.subito.host) {
    const m = /^\/[a-z0-9-]+\/[a-z0-9-]+-(\d{5,15})\.htm$/.exec(u.pathname);
    return m ? {store: 'subito', id: m[1], link: 'https://' + u.hostname + u.pathname} : null;
  }
  return null;
}

/* PURA: un testo pulito, a una riga o a capo, tagliato al massimo */
/* PURA: le entita' HTML che Subito lascia nel JSON-LD («24&quot; da
   ragazza», visto dal vivo 17 dic 2026): si traducono in caratteri.
   &amp; per ultimo, cosi' «&amp;quot;» resta «&quot;» come scritto. */
function entitaPorta(s){
  return s.replace(/&(?:quot|#0*34|#x0*22);/gi, '"').replace(/&(?:apos|#0*39|#x0*27);/gi, "'")
    .replace(/&lt;/gi, '<').replace(/&gt;/gi, '>').replace(/&nbsp;/gi, ' ')
    .replace(/&#(\d{1,7});/g, (m, n) => { const c = Number(n); return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : m; })
    .replace(/&#x([0-9a-f]{1,6});/gi, (m, n) => { const c = parseInt(n, 16); return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : m; })
    .replace(/&amp;/gi, '&');
}

function testoPorta(t, max, aCapo){
  let s = entitaPorta(String(t == null ? '' : t)).replace(/\r\n?/g, '\n');
  s = aCapo ? s.replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n') : s.replace(/\s+/g, ' ');
  return s.trim().slice(0, max);
}

/* PURA: il prezzo in euro come numero con due decimali, o 0. Accetta
   5, «5», «5.00», «1.250», «1.250,50», «5,00 €». */
function prezzoPorta(v){
  if (typeof v === 'number') return v > 0 && v < 1e7 ? Math.round(v * 100) / 100 : 0;
  let t = String(v == null ? '' : v).replace(/[€\s]/g, '').replace(/^EUR/i, '');
  if (!t) return 0;
  if (/^\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?$/.test(t)) t = t.replace(/\./g, '').replace(',', '.');
  else if (/^\d+,\d{1,2}$/.test(t)) t = t.replace(',', '.');
  if (!/^\d+(?:\.\d{1,2})?$/.test(t)) return 0;
  const n = Number(t);
  return n > 0 && n < 1e7 ? Math.round(n * 100) / 100 : 0;
}

/* PURA: il primo Product fra i testi JSON-LD della pagina (anche dentro
   un elenco o un @graph), o null */
function prodottoJsonLd(testi){
  const cerca = (x) => {
    if (!x || typeof x !== 'object') return null;
    if (Array.isArray(x)) { for (const y of x) { const p = cerca(y); if (p) return p; } return null; }
    const t = x['@type'];
    if (t === 'Product' || (Array.isArray(t) && t.includes('Product'))) return x;
    return x['@graph'] ? cerca(x['@graph']) : null;
  };
  for (const s of testi || []) {
    let j = null;
    try { j = JSON.parse(String(s || '')); } catch(e) { continue; }
    const p = cerca(j);
    if (p) return p;
  }
  return null;
}

/* PURA: le foto buone, senza doppioni, al piu' FOTO_MAX_PORTA. Una foto
   e' buona se e' https e sta sull'host delle foto di quello store
   (Vinted: *.vinted.net; Subito: *.sbito.it): il ponte non scarica altro */
function fotoPorta(store, lista){
  const host = store === 'vinted' ? /(^|\.)vinted\.net$/ : store === 'subito' ? /(^|\.)sbito\.it$/ : null;
  const viste = new Set(), buone = [];
  for (const x of lista || []) {
    let u;
    try { u = new URL(String(x || '')); } catch(e) { continue; }
    if (u.protocol !== 'https:' || !host || !host.test(u.hostname)) continue;
    const chiave = u.hostname + u.pathname;
    if (viste.has(chiave)) continue;
    viste.add(chiave);
    buone.push(u.href);
    if (buone.length >= FOTO_MAX_PORTA) break;
  }
  return buone;
}

/* PURA: l'annuncio da quel che la pagina dice. `p` = {annuncio (da
   annuncioDaIndirizzo), ld (il Product), og {title, description,
   image, price, currency}, dom {titolo, descrizione, prezzo, foto[]}}.
   Prima il JSON-LD, poi og:, poi la pagina. null senza un titolo. */
function datiPorta(p){
  const a = p && p.annuncio;
  if (!a) return null;
  const ld = p.ld || {}, og = p.og || {}, dom = p.dom || {};
  const offerta = Array.isArray(ld.offers) ? ld.offers[0] || {} : ld.offers || {};
  const coda = (t) => String(t || '').replace(/\s*[|\-–]\s*(Vinted|Subito(\.it)?)\s*$/i, '');
  const titolo = testoPorta(ld.name || dom.titolo || coda(og.title), TITOLO_MAX_PORTA);
  if (!titolo) return null;
  const valuta = String(offerta.priceCurrency || og.currency || 'EUR').toUpperCase();
  const prezzo = valuta === 'EUR' ? prezzoPorta(offerta.price != null ? offerta.price : (og.price || dom.prezzo)) : 0;
  // Vinted: prima le foto della galleria (il JSON-LD ne ha una sola).
  // Subito: se c'e', SOLO il JSON-LD, che e' dell'annuncio; la pagina ha
  // anche gli annunci simili, e le loro foto non sono di chi porta. Senza
  // JSON-LD la sola galleria (vedi leggi), poi og:.
  const ldFoto = [].concat(ld.image || []);
  const immagini = a.store === 'vinted'
    ? [].concat(dom.foto || [], ldFoto, og.image || [])
    : (ldFoto.length ? ldFoto.concat(og.image || []) : [].concat(dom.foto || [], og.image || []));
  return {
    store: a.store,
    link: a.link,
    titolo,
    descrizione: testoPorta(dom.descrizione || ld.description || og.description, DESC_MAX_PORTA, true),
    prezzo,
    foto: fotoPorta(a.store, immagini.map(x => (x && typeof x === 'object') ? x.url || x.contentUrl : x)),
  };
}

/* PURA: chi sei e chi vende, dai dati che la pagina Vinted porta con se'
   (il payload di Next.js negli <script>, visto dal vivo il 17 dic 2026 sul
   proprio annuncio e su uno altrui). La testata NON ha il tuo profilo (sta
   solo nel menu a tendina) e il «Modifica» manca finche' l'annuncio e'
   «In elaborazione»: senza questo il tasto non compariva mai.
   «io» = `initialSessionData.userId` (la sessione); «venditori» = il
   `sellerId` / `seller_id` scritto accanto a QUESTO `itemId`. */
function idDaPaginaVinted(testo, id){
  if (!/^\d+$/.test(String(id || ''))) return {io: '', venditori: []};
  const t = String(testo || '').replace(/\\"/g, '"');
  const io = (/"initialSessionData"\s*:\s*\{\s*"userId"\s*:\s*"?(\d+)/.exec(t) || [])[1] || '';
  const re = new RegExp('"(?:itemId|item_id)"\\s*:\\s*"?' + id + '"?\\s*,\\s*"(?:sellerId|seller_id)"\\s*:\\s*"?(\\d+)', 'g');
  return {io, venditori: [...new Set([...t.matchAll(re)].map(m => m[1]))]};
}

/* PURA: sulla pagina Vinted l'annuncio e' TUO? `p` = {id, modifica (i
   link della pagina), testata (i numeri dei profili nella testata),
   venditore (i numeri del profilo di chi vende)} */
function eMioVinted(p){
  if (!p || !p.id) return false;
  const modifica = (p.modifica || []).some(h => new RegExp('/items/' + p.id + '/edit(?:[/?#]|$)').test(String(h || '')));
  if (modifica) return true;
  const io = new Set(p.testata || []);
  return (p.venditore || []).some(v => v && io.has(v));
}

/* ═══ IL TASTO: da qui in giu' il DOM ═══ */
(function(){
  if (typeof document === 'undefined' || typeof location === 'undefined') return;
  const API = (typeof browser !== 'undefined' && browser.runtime) ? browser : chrome;
  const ARANCIO = '#F7931A', SCURO = '#14161f';
  let ospite = null, mostrato = '', inViaggio = false;

  const tutti = (sel, radice) => [...(radice || document).querySelectorAll(sel)];
  const attr = (sel, a) => { const n = document.querySelector(sel); return n ? n.getAttribute(a) || '' : ''; };
  const numeriProfilo = (nodi) => nodi
    .map(n => /\/member\/(\d+)/.exec(n.getAttribute('href') || ''))
    .filter(Boolean).map(m => m[1]);

  function leggi(a){
    const ld = prodottoJsonLd(tutti('script[type="application/ld+json"]').map(s => s.textContent));
    const og = {
      title: attr('meta[property="og:title"]', 'content'),
      description: attr('meta[property="og:description"]', 'content'),
      image: attr('meta[property="og:image"]', 'content'),
      price: attr('meta[property="product:price:amount"]', 'content') || attr('[itemprop="price"]', 'content'),
      currency: attr('meta[property="product:price:currency"]', 'content') || attr('[itemprop="priceCurrency"]', 'content'),
    };
    const dom = {foto: []};
    if (a.store === 'vinted') {
      dom.foto = tutti('img[data-testid^="item-photo-"][data-testid$="--img"]').map(i => i.currentSrc || i.src);
    } else {
      const h1 = document.querySelector('main h1, h1');
      dom.titolo = h1 ? h1.textContent : '';
      const d = document.querySelector('[class*="description" i] p, [class*="Description"] p');
      dom.descrizione = d ? d.innerText : '';
      const pr = document.querySelector('main [class*="price" i]');
      dom.prezzo = pr ? pr.textContent : '';
      // Solo la galleria: `main img` prendeva anche gli annunci simili.
      dom.foto = tutti('[class*="gallery" i] img')
        .map(i => i.currentSrc || i.src).filter(s => /\.sbito\.it\//.test(s));
    }
    return datiPorta({annuncio: a, ld, og, dom});
  }

  let mioGia = '';   // l'ultimo link riconosciuto tuo: non si rilegge ogni giro
  function mio(a){
    if (a.store !== 'vinted') return true;   // Subito: vedi le regole in cima
    if (mioGia === a.link) return true;
    const pagina = idDaPaginaVinted(tutti('script:not([src])').map(x => x.textContent).join('\n'), a.id);
    const si = eMioVinted({
      id: a.id,
      modifica: tutti('a[href*="/edit"]').map(x => x.getAttribute('href')),
      testata: numeriProfilo(tutti('header a[href*="/member/"]')).concat(pagina.io ? [pagina.io] : []),
      venditore: numeriProfilo(tutti('[data-testid^="user-info"] a[href*="/member/"], [data-testid="profile-username"]')
        .map(n => n.closest('a') || n)).concat(pagina.venditori),
    });
    if (si) mioGia = a.link;
    return si;
  }

  function tasto(){
    const o = document.createElement('div');
    o.setAttribute('data-barattolo', 'porta');
    o.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:2147483647;max-width:300px';
    const ombra = o.attachShadow({mode: 'closed'});
    const stile = document.createElement('style');
    stile.textContent =
      'section{background:' + SCURO + ';color:#fff;border:2px solid ' + ARANCIO + ';border-radius:14px;padding:12px 14px;'
      + 'box-shadow:0 6px 24px rgba(0,0,0,.35);font:13px/1.4 system-ui,sans-serif}'
      + 'button{all:unset;box-sizing:border-box;width:100%;display:block;text-align:center;padding:10px 14px;'
      + 'border-radius:20px;background:' + ARANCIO + ';color:' + SCURO + ';font:700 15px/1.2 system-ui,sans-serif;cursor:pointer}'
      + 'button:hover{background:#ffa733}button:focus-visible{outline:3px solid #fff;outline-offset:2px}'
      + 'button[aria-disabled]{opacity:.5;cursor:progress}'
      + 'p{margin:8px 0 0;font-size:12px;opacity:.85}';
    const s = document.createElement('section');
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = '🫙 Porta su Barattolo';
    const p = document.createElement('p');
    p.textContent = 'Solo i tuoi annunci: foto e testi devono essere tuoi.';
    b.addEventListener('click', () => {
      if (inViaggio) return;
      const a = annuncioDaIndirizzo(location.href);
      const d = a && leggi(a);
      if (!d) return;
      inViaggio = true;
      b.setAttribute('aria-disabled', 'true');
      API.runtime.sendMessage({tipo: 'porta', d}).catch(() => {}).finally(() => {
        inViaggio = false;
        b.removeAttribute('aria-disabled');
      });
    });
    s.append(b, p);
    ombra.append(stile, s);
    return o;
  }

  /* Vinted e Subito sono pagine che cambiano senza ricaricare: si
     riguarda ogni secondo e mezzo se il tasto ci va */
  function guarda(){
    const a = annuncioDaIndirizzo(location.href);
    const qui = a && mio(a) ? a.link : '';
    if (qui === mostrato) return;
    mostrato = qui;
    if (!qui) { if (ospite) ospite.remove(); return; }
    if (!ospite) ospite = tasto();
    if (!ospite.isConnected) document.documentElement.append(ospite);
  }
  guarda();
  setInterval(guarda, 1500);
})();
