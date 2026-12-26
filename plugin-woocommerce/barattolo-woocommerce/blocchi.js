/* Barattolo per WooCommerce: «Paga in euro con $₿aratto» nella cassa a
   blocchi. Niente campi: la cifra e i recapiti si vedono dopo l'ordine. */
(function () {
  var registro = window.wc && window.wc.wcBlocksRegistry;
  var elemento = window.wp && window.wp.element;
  var dati = (window.wc && window.wc.wcSettings && window.wc.wcSettings.getSetting)
    ? window.wc.wcSettings.getSetting('barattolo_sbaratto_data', {}) : {};
  if (!registro || !elemento) { return; }
  var testo = function () { return elemento.createElement('p', null, dati.descrizione || ''); };
  registro.registerPaymentMethod({
    name: 'barattolo_sbaratto',
    label: elemento.createElement('span', null, dati.titolo || 'Paga in euro con $\u2060₿aratto'),
    ariaLabel: dati.titolo || 'Paga in euro con $\u2060₿aratto',
    content: elemento.createElement(testo),
    edit: elemento.createElement(testo),
    canMakePayment: function () { return true; },
    supports: { features: ['products'] }
  });
})();
