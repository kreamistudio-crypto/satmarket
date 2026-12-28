/* Barattolo per WooCommerce: «Paga in euro con $₿aratto» nella cassa a
   blocchi. Niente campi: la cifra di adesso sta accanto al titolo (arriva col
   carrello), i recapiti si vedono dopo l'ordine. */
(function () {
  var registro = window.wc && window.wc.wcBlocksRegistry;
  var elemento = window.wp && window.wp.element;
  var dati = (window.wc && window.wc.wcSettings && window.wc.wcSettings.getSetting)
    ? window.wc.wcSettings.getSetting('barattolo_sbaratto_data', {}) : {};
  if (!registro || !elemento) { return; }
  var titolo = dati.titolo || 'Paga in euro con $\u2060₿aratto';
  var usaCassa = function () {
    if (!window.wp.data || !window.wp.data.useSelect) { return {}; }
    return window.wp.data.useSelect(function (scegli) {
      var carrello = scegli('wc/store/cart');
      var d = carrello && carrello.getCartData ? carrello.getCartData() : null;
      return (d && d.extensions && d.extensions.barattolo) || null;
    }, []) || {};
  };
  var testo = function () { return elemento.createElement('p', null, usaCassa().descrizione || dati.descrizione || ''); };
  var etichetta = function () {
    var prezzo = usaCassa().prezzo;
    return elemento.createElement('span', null, titolo, ' ',
      prezzo ? elemento.createElement('strong', { style: { whiteSpace: 'nowrap' } }, prezzo) : null);
  };
  registro.registerPaymentMethod({
    name: 'barattolo_sbaratto',
    label: elemento.createElement(etichetta),
    ariaLabel: titolo,
    content: elemento.createElement(testo),
    edit: elemento.createElement(testo),
    canMakePayment: function () { return true; },
    supports: { features: ['products'] }
  });
})();
