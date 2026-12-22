"""LA PAGINA DI FIRMA DELLA RISERVA (10 dic 2026, cantiere riserva-offline).

Alan e Andrea: «la riserva non deve proprio essere incollata su
barattolo». Le dodici parole delle due riserve del salvadanaio on-chain (il
2 di 4) nascono e firmano in un file che sta sul computer di chi le tiene,
e che non arriva mai dal VPS: `firma-riserva.html`. Questo script lo
scrive, cucendo insieme:
- la libreria bitcoin del telefono (`vendor/btc.bundle.js`), intera;
- il NUCLEO del telefono, copiato da `miniapp.html` cosi' com'e' (il
  checksum del descrittore, le reti, il conto, la verifica di una riga, il
  2 di 4, `sdOcFirmaPsbt` e `sdOcPerRiserva`): lo stesso codice che la
  prova doppia gira contro il server, non una copia riscritta;
- la pagina: crea le parole (e da' la riga pubblica da incollare nel
  pannello), firma una richiesta (e da' il PSBT firmato da incollare).

Senza rete per costruzione: la Content-Security-Policy della pagina
(`default-src 'none'`) vieta al browser ogni collegamento, e il file non
contiene nessuna `fetch`. Il file scritto sta nel repo, e
`prove_firma_riserva` controlla che sia quello che questo script scrive
oggi (come `assistente/conoscenza.md`).

Uso: python genera_firma_riserva.py
"""
import hashlib
import os

QUI = os.path.dirname(os.path.abspath(__file__))
USCITA = os.path.join(QUI, "firma-riserva.html")

# i due pezzi del telefono, fra questi segni (gli stessi della prova doppia)
PEZZI = (("/* ============ IL CHECKSUM DEL DESCRITTORE", "/* L'attesa PICCOLA"),
         ("const SD_OC_RETE_TETTO = ",
          "/* Le parole di QUESTO utente che firmano `f`"))

CSP = ("default-src 'none'; script-src 'unsafe-inline'; "
       "style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'")

PAGINA = r"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="__CSP__">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>Barattolo · Firma della riserva</title>
<style>
  body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#111;color:#eee;
       max-width:640px;margin:0 auto;padding:18px;line-height:1.45}
  h1{font-size:22px;margin:4px 0 10px}
  h2{font-size:18px;margin:26px 0 8px}
  .sub{color:#bbb;font-size:14px}
  textarea,select{width:100%;box-sizing:border-box;background:#1c1c1c;color:#eee;border:1px solid #333;
       border-radius:10px;padding:10px;font:14px/1.4 ui-monospace,Menlo,Consolas,monospace;margin:6px 0}
  button{background:#f7931a;color:#111;border:0;border-radius:10px;padding:10px 16px;font-weight:700;
       font-size:15px;cursor:pointer;margin:6px 0}
  button.ghost{background:#2a2a2a;color:#eee}
  .parole{font:15px/1.9 ui-monospace,Menlo,Consolas,monospace;background:#1c1c1c;border-radius:10px;padding:10px 14px}
  .esito{background:#1c1c1c;border-radius:10px;padding:10px;margin:8px 0;word-break:break-all;font-size:14px}
  .male{color:#ff8a80}
</style>
</head>
<body>
<h1>🐷 Barattolo · Firma della riserva</h1>
<div class="sub">Questa pagina sta sul tuo computer e non parla con internet: le 12 parole della riserva restano qui. In Barattolo incolli solo la chiave pubblica e le firme.</div>
<div class="sub" style="margin-top:6px">Rete: <select id="rete" style="width:auto"><option value="mainnet">Bitcoin</option><option value="signet">Signet (prova)</option><option value="testnet4">Testnet4 (prova)</option></select></div>

<h2>1 Crea la tua riserva</h2>
<button onclick="creaParole()">Crea le 12 parole</button>
<div id="nuove" hidden>
  <div class="sub">Scrivile su carta, nell'ordine. Niente foto.</div>
  <div class="parole" id="nuoveParole"></div>
</div>
<div class="sub" style="margin-top:8px">Riscrivile qui dal foglio:</div>
<textarea id="riscritte" rows="3" autocomplete="off" spellcheck="false"></textarea>
<button class="ghost" onclick="mostraRiga()">Avanti</button>
<div id="riga" hidden>
  <div class="sub">Incolla questa riga in Barattolo (Pannello → 🐷 Riserve del salvadanaio on-chain, o 🏦 Cassa comune):</div>
  <div class="esito" id="rigaTesto"></div>
  <button class="ghost" onclick="copia('rigaTesto')">Copia</button>
</div>

<h2>2 Firma un pagamento</h2>
<div class="sub">Incolla la richiesta copiata da Barattolo:</div>
<textarea id="richiesta" rows="4" autocomplete="off" spellcheck="false" oninput="richiestaCambiata()"></textarea>
<button class="ghost" onclick="controlla()">Controlla</button>
<div id="controllo" hidden>
  <div class="sub">Stai per firmare questo. Confronta la cifra e l'indirizzo con quelli che vedi nel pannello di Barattolo: se non tornano, non firmare.</div>
  <div class="esito" id="riepilogoPrima"></div>
  <div class="sub">Le 12 parole della tua riserva:</div>
  <textarea id="parole" rows="3" autocomplete="off" spellcheck="false"></textarea>
  <button onclick="firma()">Sì, firma</button>
</div>
<div id="firmata" hidden>
  <div class="esito" id="riepilogo"></div>
  <div class="sub">Firma pronta: copiala e incollala in Barattolo.</div>
  <div class="esito" id="firmaTesto"></div>
  <button class="ghost" onclick="copia('firmaTesto')">Copia</button>
</div>
<div class="esito male" id="errore" hidden></div>

<script>
__BUNDLE__
</script>
<script>
"use strict";
const caricaBitcoin = () => Promise.resolve(BarattoloBTC);
let onchainSrv = {rete: 'mainnet'};
const ONCHAIN_POLVERE = 546;
/* ==== IL NUCLEO DEL TELEFONO (copiato da miniapp.html, __IMPRONTA__) ==== */
__NUCLEO__
/* ==== FINE DEL NUCLEO ==== */

/* ---- LA PAGINA ---- */
/* (22 dic 2026, prova 47) solo le lettere: la pagina mostra le parole
   numerate («1. …»), e chi le ricopiava coi numeri, con le virgole o con
   un carattere nascosto si sentiva dire che erano sbagliate */
function parolePulite(t){
  return String(t || '').normalize('NFKD').toLowerCase()
    .replace(/[\u00ad\u200b-\u200d\u2060\ufeff]/g, '')
    .replace(/[^a-z]+/g, ' ').trim();
}
/* parole giuste, o il perche': quante sono, quale POSTO non e' nella lista
   (mai la parola: l'errore si fotografa), o l'ordine */
function paroleControlla(B, p){
  if (B.validateMnemonic(p, B.wordlist)) return;
  const tutte = p ? p.split(' ') : [];
  if (tutte.length !== 12) throw new Error('servono 12 parole, qui ce ne sono ' + tutte.length);
  const male = tutte.map((w, i) => B.wordlist.includes(w) ? 0 : i + 1).filter(Boolean);
  throw new Error(male.length
    ? 'non esiste la parola numero ' + male.join(', ') + ': ricontrolla il foglio'
    : 'le parole non sono giuste: ce n\'è una sbagliata o fuori posto, ricontrolla il foglio');
}
/* le parole → la riga pubblica da incollare nel pannello */
async function riservaRiga(parole, rete){
  const B = await caricaBitcoin();
  onchainSrv = {rete};
  const p = parolePulite(parole);
  paroleControlla(B, p);
  const madre = B.HDKey.fromMasterSeed(B.mnemonicToSeedSync(p, ''), onchainRete().versioni);
  const impronta = (Number(madre.fingerprint) >>> 0).toString(16).padStart(8, '0');
  return 'riserva:' + impronta + ':' + madre.derive(onchainRete().strada).publicExtendedKey;
}
/* LA CASSA COMUNE (10 dic 2026, cantiere cassa-comune): un 2 di 3 di
   tre fogli (i due firmatari e la cassaforte), ogni indirizzo col numero
   n di tutte e tre le chiavi. Le righe viste da UN foglio (`quale`: il
   suo posto), cosi' il controllo di sempre vale anche qui. */
function cassaPerFoglio(f, quale){
  const vista = r => r ? Object.assign({}, r, {ruolo: quale, mio_numero: Number(r.numero)}) : r;
  return Object.assign({}, f, {
    ingressi: (f.ingressi || []).map(m => Object.assign({}, m, {riga: vista(m.riga)})),
    resto: f.resto ? Object.assign({}, f.resto, {riga: vista(f.resto.riga)}) : f.resto,
  });
}
/* la richiesta del pannello, letta: la richiesta di Barattolo, su una
   rete che si conosce. Alza col perche'. */
function riservaRichiesta(richiesta){
  let r;
  try { r = JSON.parse(String(richiesta || '').trim()); } catch(e) { r = null; }
  if (!r || (r.barattolo !== 'firma-riserva' && r.barattolo !== 'firma-cassa')
      || !r.f || !r.f.psbt)
    throw new Error('non è una richiesta di firma di Barattolo: ricopiala intera');
  if (!ONCHAIN_RETI[r.rete]) throw new Error('la rete della richiesta non si conosce');
  return r;
}
/* COSA SI STA PER FIRMARE, PRIMA DELLE PAROLE (10 dic 2026 sera, audit
   M3): la cifra, l'INDIRIZZO dove vanno i sats, la commissione e la rete.
   Prima il riepilogo usciva solo dopo la firma, e senza l'indirizzo: chi
   firmava non poteva confrontarlo col pannello. La firma stessa
   (`sdOcFirmaPsbt`) rifiuta un PSBT che non paga queste uscite: quel che
   si legge qui e' quel che la firma paga. */
function riservaRiepilogo(r){
  const uscite = r.f.uscite || [];
  if (r.barattolo === 'firma-cassa') {
    const u = uscite[0] || {};
    return 'Uscita dalla cassa comune: ' + Number(u.sats) + ' sats a '
      + String(u.indirizzo || '?') + ', ' + Number(r.f.rete) + ' di rete';
  }
  const di = cosa => uscite.filter(u => u.cosa === cosa);
  const somma = cosa => di(cosa).reduce((t, u) => t + Number(u.sats), 0);
  const dove = cosa => di(cosa).map(u => String(u.indirizzo || '?')).join(', ');
  if (di('ritiro').length)
    return 'Ritiro dal salvadanaio: ' + somma('ritiro') + ' sats a ' + dove('ritiro')
      + ', ' + Number(r.f.rete) + ' di rete';
  return 'Ordine #' + Number(r.f.oc_ordine || 0) + ': ' + somma('deposito')
    + ' sats al deposito' + (dove('deposito') ? ' (' + dove('deposito') + ')' : '')
    + ', ' + somma('commissione') + ' di commissione, ' + Number(r.f.rete) + ' di rete';
}
/* la richiesta del pannello + le parole → {psbt, riepilogo}: prova la
   prima riserva e poi la seconda (le parole dicono qual e'); per la cassa
   comune, i tre posti */
async function riservaFirma(richiesta, parole){
  const r = riservaRichiesta(richiesta);
  onchainSrv = {rete: r.rete};
  const p = parolePulite(parole);
  const B = await caricaBitcoin();
  paroleControlla(B, p);
  let ultimo = null;
  const riepilogo = riservaRiepilogo(r);
  if (r.barattolo === 'firma-cassa') {
    for (const quale of ['compratore', 'venditore', 'barattolo']) {
      try {
        const psbt = await sdOcFirmaPsbt(p, cassaPerFoglio(r.f, quale), null);
        return {psbt, riepilogo};
      } catch(e) { ultimo = e; }
    }
    throw ultimo || new Error('non firmato');
  }
  for (const quale of ['venditore', 'riserva2']) {
    try {
      const psbt = await sdOcFirmaPsbt(p, sdOcPerRiserva(r.f, quale), null);
      return {psbt, riepilogo};
    } catch(e) { ultimo = e; }
  }
  throw ultimo || new Error('non firmato');
}
function mostra(id, si){ document.getElementById(id).hidden = !si; }
function errore(e){
  const x = document.getElementById('errore');
  x.textContent = '⚠️ ' + (e && e.message || e || 'errore');
  x.hidden = !e;
}
let nuove = '';
async function creaParole(){
  errore(null);
  const B = await caricaBitcoin();
  nuove = B.generateMnemonic(B.wordlist, 128);
  document.getElementById('nuoveParole').innerHTML = nuove.split(' ')
    .map((w, i) => (i + 1) + '. ' + w).join('<br>');
  mostra('nuove', true);
  mostra('riga', false);
}
async function mostraRiga(){
  errore(null);
  const scritte = parolePulite(document.getElementById('riscritte').value);
  if (nuove && scritte !== nuove) { errore('le parole riscritte non sono uguali: ricontrolla il foglio'); return; }
  try {
    document.getElementById('rigaTesto').textContent =
      await riservaRiga(scritte, document.getElementById('rete').value);
    document.getElementById('riscritte').value = '';
    document.getElementById('nuoveParole').textContent = '';
    nuove = '';
    mostra('nuove', false);
    mostra('riga', true);
  } catch(e) { errore(e); }
}
/* il passo del controllo: la richiesta letta, il riepilogo mostrato, e
   SOLO ALLORA le parole e il tasto «Sì, firma» */
function richiestaCambiata(){
  mostra('controllo', false);
  mostra('firmata', false);
}
function controlla(){
  errore(null);
  mostra('firmata', false);
  try {
    document.getElementById('riepilogoPrima').textContent =
      riservaRiepilogo(riservaRichiesta(document.getElementById('richiesta').value));
    mostra('controllo', true);
  } catch(e) { mostra('controllo', false); errore(e); }
}
async function firma(){
  errore(null);
  mostra('firmata', false);
  try {
    const x = await riservaFirma(document.getElementById('richiesta').value,
                                 document.getElementById('parole').value);
    document.getElementById('parole').value = '';
    document.getElementById('riepilogo').textContent = x.riepilogo;
    document.getElementById('firmaTesto').textContent = x.psbt;
    mostra('firmata', true);
  } catch(e) { errore(e); }
}
function copia(id){
  const t = document.getElementById(id).textContent;
  if (navigator.clipboard) navigator.clipboard.writeText(t).catch(() => {});
}
</script>
</body>
</html>
"""


def nucleo(mini: str) -> str:
    """I pezzi del telefono, presi da `miniapp.html` cosi' come sono."""
    fuori = []
    for da, a in PEZZI:
        i = mini.index(da)
        fuori.append(mini[i:mini.index(a, i)])
    return "\n".join(fuori)


def genera() -> str:
    with open(os.path.join(QUI, "miniapp.html"), encoding="utf-8") as f:
        mini = f.read()
    with open(os.path.join(QUI, "vendor", "btc.bundle.js"), encoding="utf-8") as f:
        bundle = f.read()
    n = nucleo(mini)
    impronta = hashlib.sha256((bundle + n).encode("utf-8")).hexdigest()[:16]
    return (PAGINA.replace("__CSP__", CSP)
            .replace("__IMPRONTA__", impronta)
            .replace("__BUNDLE__", bundle.replace("</script", "<\\/script"))
            .replace("__NUCLEO__", n))


if __name__ == "__main__":
    testo = genera()
    with open(USCITA, "w", encoding="utf-8", newline="\n") as f:
        f.write(testo)
    print(f"✅ firma-riserva.html scritto ({len(testo)} caratteri, sha256 "
          f"{hashlib.sha256(testo.encode('utf-8')).hexdigest()})")
