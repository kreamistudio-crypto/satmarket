/* ═══ IL PONTE DI BARATTOZON (20 nov 2026, cantiere bz-integrata) ═══
   Andrea: «vorrei che si integrasse proprio in barattolo, quindi nella
   stessa sessione del browser, se si è loggati si è in quell'account
   [...] automaticamente deve inserire il paycode in barattozon, deve
   solamente chiedere la commissione e così si crea l'ordine».

   Il ponte e' lo sfondo dell'estensione. Per Barattozon fa due cose (la
   terza, «Porta su Barattolo», sta sotto):
   1. L'INTENTO: chi tocca «Compra con Barattozon» su un prodotto o nel
      carrello lo dice qui; alla cassa amazon.js chiede «e' un acquisto
      Barattozon?» e solo allora sceglie i contanti da solo (un acquisto
      qualunque su Amazon resta com'e'). Vale tre ore.
   2. L'ORDINE: dalla pagina del PayCode arrivano i dati (PayCode,
      importo, scadenza, codice a barre, premio dalla commissione); il
      ponte apre UNA scheda nuova su barattolo.store e li tiene per
      QUELLA scheda e basta (il suo id), al piu' mezz'ora. Li' barattolo.js
      li chiede, il ponte li consegna una volta e li cancella.
   PERCHE' UN PONTE E NON PIU' IL LINK COI DATI: un link lo puo' scrivere
   chiunque, e Barattolo un ordine da solo non deve pubblicarlo per un
   link arrivato da fuori (un PayCode altrui farebbe vendere i tuoi
   sats). Un dato consegnato dal ponte alla scheda che il ponte stesso
   ha aperto viene per forza da un tocco su «Crea l'ordine» qui.
   NIENTE CHIAVI, E RETE SOLO PER LE FOTO DI «PORTA SU BARATTOLO» (17 dic
   2026, sotto): per Barattozon il ponte non parla con nessun server e
   non sa chi sei; l'ordine lo firma Barattolo nella scheda, con la
   chiave del tuo dispositivo, nella sessione dove sei gia' entrato.
   La memoria e' `storage.session`: sparisce chiudendo il browser. */

const API = (typeof browser !== 'undefined' && browser.runtime) ? browser : chrome;
const BARATTOLO_BZ = 'https://barattolo.store/p2p#barattozon-estensione';
const INTENTO_S = 3 * 3600;     // l'acquisto Barattozon vale tre ore
const ORDINE_S = 30 * 60;       // i dati aspettano la scheda mezz'ora
const CAMPI = ['pc', 'importo', 'scade', 'barre', 'premio'];

function adesso(){ return Math.floor(Date.now() / 1000); }

/* PURA: tiene solo i campi noti, come testo corto. Il giudice vero e'
   la dogana di Barattolo (`datiBzDaFrammentoP2P`), che li rigiudica */
function pulisci(d){
  const o = {};
  for (const k of CAMPI) {
    const v = d && d[k] != null ? String(d[k]).slice(0, 60) : '';
    if (v) o[k] = v;
  }
  return o;
}

/* ═══ PORTA SU BARATTOLO (17 dic 2026, cantiere estensione-store) ═══
   Il terzo lavoro del ponte: l'annuncio letto da store.js sulla pagina
   Vinted o Subito. Il ponte (1) lo accetta SOLO da una scheda di
   www.vinted.it o www.subito.it, (2) scarica le foto nel browser di chi
   ha toccato, SOLO dagli host delle foto di quello store (Vinted:
   *.vinted.net; Subito: *.sbito.it), senza cookie, al piu' 5 e al piu'
   2 MB l'una, e (3) apre UNA scheda su barattolo.store e gliele tiene
   per mezz'ora, come l'ordine di Barattozon. E' l'UNICA rete
   dell'estensione (`scaricaFotoPorta`), e il permesso per quegli host
   sta nel manifest: nessun server di Barattolo chiama Vinted o Subito. */
const BARATTOLO_PORTA = 'https://barattolo.store/#porta-estensione';
const PORTA_S = 30 * 60;
const FOTO_PORTA_MAX = 5;
const FOTO_PORTA_BYTE = 2 * 1024 * 1024;
const PAGINE_PORTA = {vinted: 'www.vinted.it', subito: 'www.subito.it'};
const HOST_FOTO_PORTA = {vinted: /(^|\.)vinted\.net$/, subito: /(^|\.)sbito\.it$/};

/* PURA: l'annuncio coi soli campi noti, o null (la dogana vera e'
   `datiAnnuncioDaEstensione` in Barattolo, che li rigiudica) */
function pulisciPorta(d, daPagina){
  if (!d || !PAGINE_PORTA[d.store]) return null;
  let pagina, link;
  try { pagina = new URL(String(daPagina || '')); link = new URL(String(d.link || '')); } catch(e) { return null; }
  if (pagina.hostname !== PAGINE_PORTA[d.store] || link.hostname !== PAGINE_PORTA[d.store]
      || link.protocol !== 'https:') return null;
  const titolo = String(d.titolo || '').slice(0, 120);
  if (!titolo) return null;
  const foto = [];
  for (const f of Array.isArray(d.foto) ? d.foto : []) {
    let u;
    try { u = new URL(String(f)); } catch(e) { continue; }
    if (u.protocol === 'https:' && HOST_FOTO_PORTA[d.store].test(u.hostname)) foto.push(u.href);
    if (foto.length >= FOTO_PORTA_MAX) break;
  }
  const prezzo = Number(d.prezzo);
  return {store: d.store, link: link.origin + link.pathname, titolo,
          descrizione: String(d.descrizione || '').slice(0, 5000),
          prezzo: prezzo > 0 && prezzo < 1e7 ? prezzo : 0, foto};
}

/* le foto nel browser: solo immagini, solo dagli host buoni, senza
   cookie ne' referrer; una che non viene si salta (la scrive chi pubblica) */
async function scaricaFotoPorta(store, lista){
  const fatte = [];
  for (const href of lista) {
    try {
      const u = new URL(href);
      if (u.protocol !== 'https:' || !HOST_FOTO_PORTA[store].test(u.hostname)) continue;
      const r = await fetch(u.href, {credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error'});
      const tipo = (r.headers.get('content-type') || '').split(';')[0].trim().toLowerCase();
      if (!r.ok || !/^image\/(jpeg|png|webp)$/.test(tipo)) continue;
      const b = new Uint8Array(await r.arrayBuffer());
      if (!b.length || b.length > FOTO_PORTA_BYTE) continue;
      let bin = '';
      for (let i = 0; i < b.length; i += 0x8000) bin += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
      fatte.push('data:' + tipo + ';base64,' + btoa(bin));
    } catch(e) { /* la foto non viene: si va avanti */ }
  }
  return fatte;
}

/* storage.session ha un tetto (10 MB in Chrome) e cinque foto grosse in
   base64 lo passano: se il salvataggio salta, la scheda si apriva lo
   stesso e Barattolo restava vuoto senza dire niente. Ora si salva
   PRIMA di aprire la scheda; se non ci sta si toglie una foto alla
   volta dall'ultima (le altre si aggiungono a mano in «Vendi»), e se non
   ci sta nemmeno il testo la scheda non si apre e il tasto lo sa. */
async function salvaPorta(d, scheda, t){
  for (;;) {
    try {
      await API.storage.session.set({annuncio: {scheda, t, d}});
      return true;
    } catch(e) {
      if (!d.foto.length) return false;
      d.foto = d.foto.slice(0, -1);
    }
  }
}

/* la scheda nuova chiede l'annuncio appena nasce: se arriva mentre il
   ponte scrive ancora di chi e', aspetta (non trova un vuoto) */
let portaInCorso = null;

API.runtime.onMessage.addListener((msg, chi, rispondi) => {
  const tipo = msg && msg.tipo;
  (async () => {
    if (tipo === 'intento') {
      await API.storage.session.set({intento: adesso()});
      return {ok: true};
    }
    if (tipo === 'intento?') {
      const v = await API.storage.session.get('intento');
      const t = Number(v.intento) || 0;
      return {intento: t > 0 && adesso() - t <= INTENTO_S};
    }
    if (tipo === 'crea') {
      const d = pulisci(msg.d);
      if (!d.pc) return {ok: false};
      const scheda = await API.tabs.create({url: BARATTOLO_BZ});
      await API.storage.session.set({ordine: {scheda: scheda.id, t: adesso(), d}});
      /* l'acquisto e' finito: il prossimo alla cassa riparte da capo */
      await API.storage.session.remove('intento');
      return {ok: true};
    }
    if (tipo === 'prendi') {
      const v = await API.storage.session.get('ordine');
      const o = v.ordine;
      /* SOLO la scheda che il ponte ha aperto, e solo entro mezz'ora */
      if (!o || !chi.tab || chi.tab.id !== o.scheda || adesso() - o.t > ORDINE_S) return {d: null};
      await API.storage.session.remove('ordine');
      return {d: o.d};
    }
    if (tipo === 'porta') {
      const d = pulisciPorta(msg.d, chi.url || (chi.tab && chi.tab.url));
      if (!d) return {ok: false};
      d.foto = await scaricaFotoPorta(d.store, d.foto);
      const lavoro = (async () => {
        const t = adesso();
        /* scheda 0: nessuna scheda vera ha quel numero, nessuno la prende */
        if (!(await salvaPorta(d, 0, t))) return {ok: false, errore: 'memoria'};
        const scheda = await API.tabs.create({url: BARATTOLO_PORTA});
        if (!(await salvaPorta(d, scheda.id, t))) {
          await API.storage.session.remove('annuncio');
          return {ok: false, errore: 'memoria'};
        }
        return {ok: true, foto: d.foto.length};
      })();
      portaInCorso = lavoro.catch(() => ({}));
      return await lavoro;
    }
    if (tipo === 'prendi-annuncio') {
      if (portaInCorso) await portaInCorso;
      const v = await API.storage.session.get('annuncio');
      const o = v.annuncio;
      /* SOLO la scheda che il ponte ha aperto, e solo entro mezz'ora */
      if (!o || !chi.tab || chi.tab.id !== o.scheda || adesso() - o.t > PORTA_S) return {d: null};
      await API.storage.session.remove('annuncio');
      return {d: o.d};
    }
    return {};
  })().then(rispondi, () => rispondi({}));
  return true;   // la risposta arriva dopo (sendResponse asincrono)
});
