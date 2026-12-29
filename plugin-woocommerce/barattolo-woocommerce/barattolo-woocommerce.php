<?php
/**
 * Plugin Name: Barattolo per WooCommerce
 * Plugin URI: https://barattolo.store
 * Description: I tuoi clienti pagano in euro con $₿aratto e tu ricevi sats. Se il tuo negozio vende anche su Barattolo, può copiare qui gli ordini.
 * Version: 1.1.6
 * Author: Barattolo
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * WC requires at least: 7.0
 * Requires Plugins: woocommerce
 * License: GPLv2 or later
 * Text Domain: barattolo-woocommerce
 *
 * COME FUNZIONA (14 dic 2026). Barattolo manda a questo sito un messaggio
 * FIRMATO con la chiave che trovi nel tuo Profilo di Barattolo. Il plugin
 * controlla la firma, crea l'ordine (una volta sola per ogni ordine di
 * Barattolo) e risponde col numero. Non legge e non manda nient'altro.
 */

if (!defined('ABSPATH')) {
    exit;
}

define('BARATTOLO_WOO_VERSIONE', '1.1.6');
define('BARATTOLO_WOO_OPZIONE', 'barattolo_woo_chiave');
// quanto può essere vecchio un messaggio (in secondi): uno copiato e
// rimandato dopo non passa
define('BARATTOLO_WOO_FINESTRA', 300);
define('BARATTOLO_WOO_META', '_barattolo_ordine');
// LA CASSA (dalla 1.1.0): il pagamento in euro con $₿aratto di un ordine
// di questo sito, e dove sta Barattolo
define('BARATTOLO_WOO_PAGAMENTO', '_barattolo_pagamento');
define('BARATTOLO_WOO_METODO', 'barattolo_sbaratto');
define('BARATTOLO_WOO_URL', 'https://barattolo.store');
// il nome per chi compra: fra «$» e «₿» c'è un segno invisibile (U+2060)
// che non lascia andare a capo in mezzo alla parola, sul telefono
define('BARATTOLO_NOME', '$' . "\u{2060}" . '₿aratto');

/**
 * PURA: la firma che Barattolo mette nel messaggio, rifatta qui.
 * HMAC-SHA256 di "<tempo>.<corpo>" con la chiave.
 */
function barattolo_firma($chiave, $tempo, $corpo) {
    return hash_hmac('sha256', ((string) intval($tempo)) . '.' . $corpo, $chiave);
}

/**
 * PURA: il messaggio è buono? Firma giusta, tempo dentro la finestra.
 * Torna '' se va bene, altrimenti il motivo.
 */
function barattolo_firma_giusta($chiave, $tempo, $firma, $corpo, $adesso) {
    if (!is_string($chiave) || strpos($chiave, 'brt_') !== 0) {
        return 'chiave mancante: incollala in WooCommerce → Barattolo';
    }
    if (!ctype_digit((string) $tempo) || abs($adesso - intval($tempo)) > BARATTOLO_WOO_FINESTRA) {
        return 'messaggio scaduto';
    }
    $attesa = barattolo_firma($chiave, $tempo, $corpo);
    if (!is_string($firma) || !hash_equals($attesa, strtolower($firma))) {
        return 'firma sbagliata: la chiave non è quella del Profilo di Barattolo';
    }
    return '';
}

// il plugin usa solo gli oggetti ordine di WooCommerce: va bene anche con
// le tabelle nuove degli ordini (HPOS), e lo dice, se no WooCommerce lo
// segna come «non compatibile»
add_action('before_woocommerce_init', function () {
    if (class_exists('\\Automattic\\WooCommerce\\Utilities\\FeaturesUtil')) {
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility('custom_order_tables', __FILE__, true);
    }
});

add_action('rest_api_init', function () {
    register_rest_route('barattolo/v1', '/evento', array(
        'methods' => 'POST',
        // la porta è aperta a tutti apposta: chi bussa lo decide la FIRMA,
        // non un login di WordPress (Barattolo non ne ha uno qui)
        'permission_callback' => '__return_true',
        'callback' => 'barattolo_woo_evento',
    ));
});

function barattolo_woo_risposta($dati, $stato = 200) {
    return new WP_REST_Response($dati, $stato);
}

function barattolo_woo_evento($richiesta) {
    $corpo = $richiesta->get_body();
    $errore = barattolo_firma_giusta(
        get_option(BARATTOLO_WOO_OPZIONE, ''),
        $richiesta->get_header('x_barattolo_tempo'),
        $richiesta->get_header('x_barattolo_firma'),
        $corpo,
        time()
    );
    if ($errore !== '') {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => $errore), 403);
    }
    $dati = json_decode($corpo, true);
    if (!is_array($dati)) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'messaggio illeggibile'), 400);
    }
    if (!function_exists('wc_create_order')) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'WooCommerce non è attivo'), 503);
    }
    $evento = isset($dati['evento']) ? $dati['evento'] : '';
    if ($evento === 'prova') {
        return barattolo_woo_risposta(array('ok' => true, 'negozio' => get_bloginfo('name'),
                                            'versione' => BARATTOLO_WOO_VERSIONE));
    }
    if ($evento === 'pagato' || $evento === 'annullato') {
        return barattolo_cassa_evento($dati, $evento);
    }
    $numero_barattolo = isset($dati['barattolo_ordine']) ? intval($dati['barattolo_ordine']) : 0;
    if ($numero_barattolo <= 0) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'ordine di Barattolo mancante'), 400);
    }
    $esistente = barattolo_woo_trova($numero_barattolo);
    if ($evento === 'rimborso') {
        if (!$esistente) {
            // niente da chiudere: per Barattolo va bene così
            return barattolo_woo_risposta(array('ok' => true, 'numero' => ''));
        }
        if ($esistente->get_status() !== 'refunded') {
            if (function_exists('wc_increase_stock_levels')) {
                wc_increase_stock_levels($esistente);
            }
            $esistente->update_status('refunded', 'Rimborsato su Barattolo.');
        }
        return barattolo_woo_risposta(array('ok' => true, 'numero' => $esistente->get_order_number()));
    }
    if ($evento !== 'ordine') {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'evento sconosciuto'), 400);
    }
    // LO STESSO ORDINE NON NASCE DUE VOLTE: un messaggio ripetuto torna
    // il numero di quello già nato
    if ($esistente) {
        return barattolo_woo_risposta(array('ok' => true, 'numero' => $esistente->get_order_number(),
                                            'email' => barattolo_woo_email_usata($esistente)));
    }
    return barattolo_woo_crea($dati, $numero_barattolo);
}

/**
 * L'email l'abbiamo usata davvero? Solo se è valida E l'ordine è
 * «completato» (è lì che parte l'email del negozio, e il biglietto di
 * FooEvents). Barattolo segna consegnato solo con questo sì.
 */
function barattolo_woo_email_usata($ordine) {
    return is_email($ordine->get_billing_email()) && $ordine->get_status() === 'completed';
}

function barattolo_woo_trova($numero_barattolo) {
    $valore = (string) $numero_barattolo;
    // il filtro si scrive in tutti e due i modi, perché le versioni di
    // WooCommerce (tabelle nuove HPOS o vecchie) non leggono le stesse voci
    $trovati = wc_get_orders(array(
        'limit' => 5,
        'meta_key' => BARATTOLO_WOO_META,
        'meta_value' => $valore,
        'meta_query' => array(array('key' => BARATTOLO_WOO_META, 'value' => $valore)),
        'status' => 'any',
    ));
    // E SI RICONTROLLA: se una versione ignorasse il filtro, qui arriverebbe
    // l'ultimo ordine del negozio, e un rimborso chiuderebbe quello sbagliato
    foreach ((array) $trovati as $o) {
        if ((string) $o->get_meta(BARATTOLO_WOO_META) === $valore) {
            return $o;
        }
    }
    return null;
}

function barattolo_woo_crea($dati, $numero_barattolo) {
    $righe = isset($dati['righe']) && is_array($dati['righe']) ? $dati['righe'] : array();
    if (!$righe) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'nessun articolo'), 400);
    }
    // prima si controllano TUTTE le righe: un ordine a metà non nasce
    $prodotti = array();
    $tutto_digitale = true;
    foreach ($righe as $r) {
        $id = !empty($r['variante']) ? intval($r['variante']) : intval(isset($r['prodotto']) ? $r['prodotto'] : 0);
        $prodotto = $id > 0 ? wc_get_product($id) : null;
        if (!$prodotto) {
            return barattolo_woo_risposta(array('ok' => false,
                'errore' => 'il prodotto ' . $id . ' non c\'è più sul negozio'), 409);
        }
        $prodotti[] = array($prodotto, max(1, intval(isset($r['pezzi']) ? $r['pezzi'] : 1)));
        if (empty($r['digitale'])) {
            $tutto_digitale = false;
        }
    }
    $ordine = wc_create_order(array('created_via' => 'barattolo'));
    if (is_wp_error($ordine)) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => $ordine->get_error_message()), 500);
    }
    foreach ($prodotti as $p) {
        $ordine->add_product($p[0], $p[1]);
    }
    $cliente = isset($dati['cliente']) && is_array($dati['cliente']) ? $dati['cliente'] : array();
    $email = isset($cliente['email']) ? sanitize_email($cliente['email']) : '';
    $email_buona = $email && is_email($email);
    $ordine->set_billing_first_name(sanitize_text_field(isset($cliente['nome']) ? $cliente['nome'] : ''));
    $ordine->set_billing_last_name(sanitize_text_field(isset($cliente['cognome']) ? $cliente['cognome'] : ''));
    if ($email_buona) {
        $ordine->set_billing_email($email);
    }
    $ordine->set_payment_method('barattolo');
    $ordine->set_payment_method_title('Barattolo');
    $ordine->update_meta_data(BARATTOLO_WOO_META, (string) $numero_barattolo);
    $ordine->calculate_totals();
    $ordine->save();
    // nella nota solo il numero di Barattolo: le risposte di chi compra
    // non arrivano qui (solo nome ed email, nei campi dell'ordine)
    $nota = 'Pagato su Barattolo, ordine #' . $numero_barattolo . '.';
    if ($tutto_digitale && !$email_buona) {
        $nota .= "\nManca un'email valida: manda tu l'acquisto a chi ha comprato, dall'ordine su Barattolo.";
    }
    $ordine->add_order_note($nota);
    // il digitale è già pagato e consegnabile: «completato» fa partire
    // l'email del negozio (e il biglietto di FooEvents). La merce aspetta
    // chi la spedisce: «in lavorazione», e così anche il digitale senza
    // un'email a cui mandarlo. Tutti e due scalano il magazzino.
    $ordine->update_status($tutto_digitale && $email_buona ? 'completed' : 'processing');
    return barattolo_woo_risposta(array('ok' => true, 'numero' => $ordine->get_order_number(),
                                        'email' => barattolo_woo_email_usata($ordine)));
}

// LA PAGINA DELLA CHIAVE, in WooCommerce → Barattolo
add_action('admin_menu', function () {
    add_submenu_page('woocommerce', 'Barattolo', 'Barattolo', 'manage_woocommerce',
                     'barattolo-woo', 'barattolo_woo_pagina');
});

// (1.1.5) «Impostazioni» nella riga del plugin, per primo come fanno tutti
add_filter('plugin_action_links_' . plugin_basename(__FILE__), function ($link) {
    if (current_user_can('manage_woocommerce')) {
        array_unshift($link, '<a href="' . esc_url(admin_url('admin.php?page=barattolo-woo')) . '">Impostazioni</a>');
    }
    return $link;
});

/**
 * PURA: la chiave come si salva (solo le lettere che una chiave ha).
 */
function barattolo_woo_pulisci_chiave($v) {
    return preg_replace('/[^A-Za-z0-9_\-]/', '', (string) $v);
}

// IL SALVATAGGIO DELLA CHIAVE passa da admin-post e non da options.php:
// options.php vuole «manage_options», che il gestore del negozio
// (Shop manager) non ha. Qui basta chi gestisce WooCommerce, col nonce.
add_action('admin_post_barattolo_woo_chiave', function () {
    if (!current_user_can('manage_woocommerce')) {
        wp_die('Non puoi cambiare questa impostazione.', 403);
    }
    check_admin_referer('barattolo_woo_chiave');
    $v = isset($_POST['barattolo_chiave']) ? wp_unslash($_POST['barattolo_chiave']) : '';
    update_option(BARATTOLO_WOO_OPZIONE, barattolo_woo_pulisci_chiave($v), false);
    wp_safe_redirect(admin_url('admin.php?page=barattolo-woo&salvata=1'));
    exit;
});

function barattolo_woo_pagina() {
    if (!current_user_can('manage_woocommerce')) {
        return;
    }
    $chiave = get_option(BARATTOLO_WOO_OPZIONE, '');
    ?>
    <div class="wrap">
      <h1>Barattolo</h1>
      <p>Incolla qui la chiave che trovi su Barattolo: Profilo → Carica prodotti → WooCommerce.
         Poi, su Barattolo, tocca «Prova il collegamento».</p>
      <?php if (!empty($_GET['salvata'])) : ?>
        <div class="notice notice-success"><p>Chiave salvata.</p></div>
      <?php endif; ?>
      <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
        <input type="hidden" name="action" value="barattolo_woo_chiave">
        <?php wp_nonce_field('barattolo_woo_chiave'); ?>
        <input type="password" name="barattolo_chiave"
               value="<?php echo esc_attr($chiave); ?>" class="regular-text" autocomplete="off"
               placeholder="brt_…">
        <?php submit_button('Salva la chiave'); ?>
      </form>
    </div>
    <?php
}

// ====================================================================
// LA CASSA: «Paga in euro con $₿aratto» (dalla 1.1.0, 14 dic 2026).
// Il cliente resta su questo sito: vede qui a chi mandare gli euro, tocca
// «Ho pagato con …», e quando chi vende i sats conferma, Barattolo
// manda «pagato» e l'ordine va avanti da solo. Le cifre e i recapiti li
// decide sempre Barattolo; questo sito li mostra e basta.
// ====================================================================

/**
 * PURA: l'impronta della chiave (come Barattolo la trova senza riceverla).
 */
function barattolo_impronta($chiave) {
    return substr(hash('sha256', (string) $chiave), 0, 24);
}

/**
 * PURA (1.1.3): la cifra da mandare come si legge: «53», «5,65».
 */
function barattolo_euro($v) {
    $v = round(floatval($v), 2);
    return $v == floor($v) ? (string) intval($v) : number_format($v, 2, ',', '');
}

/**
 * PURA (1.1.5): la cifra accanto al metodo, scritta come il totale del
 * sito: «13,00 €». '' se non si sa.
 */
function barattolo_prezzo($v) {
    $v = round(floatval($v), 2);
    return $v > 0 ? number_format($v, 2, ',', '.') . "\u{00A0}€" : '';
}

/**
 * PURA (1.1.5): la riga sotto il metodo. Il cambio si muove, e la cifra
 * si fissa con l'ordine: per questo «confermata».
 */
function barattolo_cassa_testo($prezzo) {
    if ($prezzo === '') {
        return 'Paghi in euro con bonifico istantaneo, Satispay o Revolut. Dopo l\'ordine vedi qui la cifra esatta e a chi mandarla.';
    }
    return 'Paghi ' . $prezzo . ' in tutto, con bonifico istantaneo, Satispay o Revolut. Dopo l\'ordine vedi la cifra confermata e a chi mandarla.';
}

/**
 * PURA (1.1.6): a chi mandare gli euro, un dato per riga. Il recapito
 * arriva come lo scrive l'app: il nome del metodo da solo sulla prima
 * riga (se la prima riga e' altro, un intestatario, si legge) e sotto «Etichetta: valore», oppure tutto su una riga («Satispay:
 * 333…»). Torna array(nome, righe): il nome del metodo si legge una volta
 * sola, e ogni riga e' array(etichetta o '', valore).
 */
function barattolo_recapito($metodo, $dove) {
    $nome = ucfirst(trim((string) $metodo));
    $righe = array();
    $testi = array_values(array_filter(array_map('trim', explode("\n", (string) $dove)), 'strlen'));
    foreach ($testi as $i => $t) {
        if (preg_match('/^([^:]{1,60}):\s+(\S.*)$/u', $t, $m)) {
            $righe[] = array(strcasecmp(trim($m[1]), $nome) === 0 ? '' : trim($m[1]), trim($m[2]));
        } elseif ($i > 0 || count($testi) === 1 || !preg_match('/^(bonifico|sepa|satispay|revolut)\b/i', $t)) {
            $righe[] = array('', $t);
        }
    }
    return array($nome, $righe);
}

/**
 * PURA (1.1.6): il valore da incollare nella banca e quello da leggere.
 * Un IBAN si copia senza spazi e si legge a gruppi di quattro.
 */
function barattolo_da_copiare($valore) {
    $nudo = preg_replace('/\s+/', '', $valore);
    if (preg_match('/^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$/i', $nudo)) {
        return array(strtoupper($nudo), trim(chunk_split(strtoupper($nudo), 4, ' ')));
    }
    return array(preg_match('/^\+?[0-9 ]+$/', $valore) ? $nudo : $valore, $valore);
}

/**
 * Le righe di «a chi mandarli», per la pagina (col tasto «Copia») e per
 * l'email (senza: li' un tasto non funziona).
 */
function barattolo_recapiti_html($metodi, $tasti) {
    $html = '';
    foreach ((array) $metodi as $m) {
        list($nome, $righe) = barattolo_recapito($m['metodo'], $m['dove']);
        $html .= '<li style="margin:0 0 12px"><strong>' . esc_html($nome) . '</strong>';
        foreach ($righe as $r) {
            list($copia, $vista) = barattolo_da_copiare($r[1]);
            $html .= '<br>' . ($r[0] === '' ? '' : esc_html($r[0]) . ': ')
                . '<span style="overflow-wrap:anywhere;word-break:break-word">' . esc_html($tasti ? $vista : $copia) . '</span>';
            if ($tasti) {
                $html .= ' <button type="button" data-copia="' . esc_attr($copia) . '" style="display:inline-block;width:auto;'
                    . 'margin:2px 0 2px 6px;padding:4px 10px;font-size:14px;line-height:1.4;text-transform:none;letter-spacing:0;'
                    . 'color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px;cursor:pointer">📋 Copia</button>';
            }
        }
        $html .= '</li>';
    }
    return $html;
}

/**
 * Un messaggio firmato a Barattolo. Torna array(stato_http, dati).
 */
function barattolo_chiama($dati, $attesa = 20) {
    $chiave = get_option(BARATTOLO_WOO_OPZIONE, '');
    if (!is_string($chiave) || strpos($chiave, 'brt_') !== 0) {
        return array(0, array('detail' => 'chiave mancante'));
    }
    $corpo = wp_json_encode($dati);
    $tempo = time();
    $base = apply_filters('barattolo_woo_url', BARATTOLO_WOO_URL);
    $r = wp_remote_post(rtrim($base, '/') . '/api/woo/cassa', array(
        'timeout' => $attesa,
        'redirection' => 0,
        'headers' => array(
            'Content-Type' => 'application/json',
            'X-Barattolo-Chiave' => barattolo_impronta($chiave),
            'X-Barattolo-Tempo' => (string) $tempo,
            'X-Barattolo-Firma' => barattolo_firma($chiave, $tempo, $corpo),
        ),
        'body' => $corpo,
    ));
    if (is_wp_error($r)) {
        return array(0, array('detail' => $r->get_error_message()));
    }
    $letto = json_decode(wp_remote_retrieve_body($r), true);
    return array(intval(wp_remote_retrieve_response_code($r)), is_array($letto) ? $letto : array());
}

/**
 * «pagato» e «annullato» da Barattolo, per un ordine di QUESTO sito pagato
 * con la cassa: il numero del pagamento deve essere quello salvato
 * sull'ordine, se no non si tocca niente.
 */
function barattolo_cassa_evento($dati, $evento) {
    $ordine = function_exists('wc_get_order') && isset($dati['woo_ordine'])
        ? wc_get_order(intval($dati['woo_ordine'])) : null;
    $pagamento = isset($dati['pagamento']) ? (string) intval($dati['pagamento']) : '';
    if (!$ordine || $pagamento === '' || (string) $ordine->get_meta(BARATTOLO_WOO_PAGAMENTO) !== $pagamento) {
        return barattolo_woo_risposta(array('ok' => false, 'errore' => 'ordine non trovato'), 404);
    }
    $nota = isset($dati['nota']) ? sanitize_text_field($dati['nota']) : '';
    if ($evento === 'pagato') {
        if (!$ordine->is_paid()) {
            $ordine->add_order_note($nota);
            // fa partire tutto quello che parte a ordine pagato (email,
            // magazzino, FooEvents)
            $ordine->payment_complete('barattolo-' . $pagamento);
        }
    } elseif (!$ordine->is_paid() && $ordine->get_status() !== 'cancelled') {
        $ordine->update_status('cancelled', $nota);
    }
    // (1.1.1) i recapiti di chi vende i sats non restano sull'ordine
    // annullato: riaperto, non li mostra piu' (ne' la pagina ne' l'email).
    // (1.1.6) nemmeno su quello pagato: la pagina ricaricata li mostrava
    // per un attimo, come se si dovesse pagare di nuovo
    $d = json_decode((string) $ordine->get_meta('_barattolo_cassa'), true);
    if (is_array($d)) {
        $d['metodi'] = array();
        $d['stato'] = $ordine->is_paid() ? 'garanzia' : 'annullato';
        $ordine->update_meta_data('_barattolo_cassa', wp_json_encode($d));
        $ordine->save();
    }
    return barattolo_woo_risposta(array('ok' => true, 'numero' => $ordine->get_order_number()));
}

add_action('plugins_loaded', function () {
    if (!class_exists('WC_Payment_Gateway')) {
        return;
    }

    class Barattolo_Cassa extends WC_Payment_Gateway {
        public function __construct() {
            $this->id = BARATTOLO_WOO_METODO;
            $this->method_title = 'Paga in euro con $₿aratto';
            $this->method_description = 'Il cliente paga in euro (bonifico istantaneo, Satispay, Revolut) a chi vende bitcoin su Barattolo, senza uscire da questo sito. Tu ricevi i sats nel tuo salvadanaio di Barattolo.';
            $this->has_fields = false;
            $this->init_form_fields();
            $this->init_settings();
            $this->enabled = $this->get_option('enabled', 'yes');
            $this->title = 'Paga in euro con ' . BARATTOLO_NOME;
            $this->description = barattolo_cassa_testo('');
        }

        // (1.1.5) QUANTO SI PAGA, PRIMA DI SCEGLIERE: la cifra sta dove gli
        // altri metodi hanno il logo, accanto al titolo. Non nel titolo:
        // quello WooCommerce lo scrive sull'ordine e nelle email
        public function get_icon() {
            $prezzo = barattolo_cassa_prezzo();
            return parent::get_icon() . ($prezzo === '' ? ''
                : '<strong class="barattolo-prezzo" style="white-space:nowrap">' . esc_html($prezzo) . '</strong>');
        }

        public function get_description() {
            return barattolo_cassa_testo(barattolo_cassa_prezzo());
        }

        public function init_form_fields() {
            $this->form_fields = array(
                'enabled' => array(
                    'title' => 'Attiva',
                    'type' => 'checkbox',
                    'label' => 'Mostra «Paga in euro con $₿aratto» nella cassa',
                    'default' => 'yes',
                ),
            );
        }

        public function is_available() {
            if ($this->enabled !== 'yes' || get_woocommerce_currency() !== 'EUR') {
                return false;
            }
            return barattolo_cassa_preventivo() !== null;
        }

        public function process_payment($order_id) {
            $ordine = wc_get_order($order_id);
            list($stato, $d) = barattolo_chiama(array(
                'azione' => 'crea',
                'woo_ordine' => (string) $ordine->get_id(),
                'totale' => (string) $ordine->get_total(),
                'cent' => true,
            ));
            if ($stato !== 200 || empty($d['ok'])) {
                $perche = isset($d['detail']) && is_string($d['detail']) ? $d['detail'] : 'Barattolo non risponde';
                wc_add_notice(BARATTOLO_NOME . ': ' . esc_html($perche) . '. Riprova o scegli un altro metodo.', 'error');
                return array('result' => 'failure');
            }
            $ordine->update_meta_data(BARATTOLO_WOO_PAGAMENTO, (string) intval($d['pagamento']));
            $ordine->update_meta_data('_barattolo_cassa', wp_json_encode($d));
            $ordine->update_status('on-hold', 'In attesa degli euro con $₿aratto.');
            wc_reduce_stock_levels($ordine->get_id());
            WC()->cart->empty_cart();
            return array('result' => 'success', 'redirect' => $this->get_return_url($ordine));
        }
    }

    add_filter('woocommerce_payment_gateways', function ($metodi) {
        $metodi[] = 'Barattolo_Cassa';
        return $metodi;
    });
}, 20);

/**
 * Il preventivo di Barattolo per il carrello (un minuto di memoria): se
 * nessuno vende sats per questa cifra, il metodo non compare.
 */
function barattolo_cassa_preventivo() {
    if (!function_exists('WC') || !WC()->cart) {
        return null;
    }
    $totale = (string) WC()->cart->get_total('edit');
    $chiave = 'barattolo_prev_' . md5($totale);
    $d = get_transient($chiave);
    if ($d === false) {
        // (1.1.1) la cassa non aspetta Barattolo piu' di 4 secondi: se non
        // risponde, il metodo per un minuto non compare
        list($stato, $d) = barattolo_chiama(array('azione' => 'preventivo', 'totale' => $totale, 'cent' => true), 4);
        if ($stato !== 200) {
            $d = array();
        }
        set_transient($chiave, $d, 60);
    }
    return !empty($d['disponibile']) ? $d : null;
}

/**
 * La cifra di adesso per il carrello, scritta; '' se non c'e'.
 */
function barattolo_cassa_prezzo() {
    $d = barattolo_cassa_preventivo();
    return $d && isset($d['euro']) ? barattolo_prezzo($d['euro']) : '';
}

/**
 * PURA (1.1.6): che cosa mostra la pagina appena si apre, prima che
 * Barattolo risponda. L'ordine pagato non chiede mai di pagare.
 */
function barattolo_prima_vista($stato, $pagato) {
    $viste = array('inviato' => 'inviato', 'disputa' => 'disputa', 'garanzia' => 'garanzia',
        'problema' => 'problema', 'rilasciato' => 'fatto', 'annullato' => 'annullato');
    if ($pagato && !in_array($stato, array('garanzia', 'problema', 'rilasciato'), true)) {
        return 'garanzia';
    }
    return isset($viste[$stato]) ? $viste[$stato] : 'attesa';
}

/**
 * Il riquadro per chi compra: nella pagina «Grazie» e in quella
 * dell'ordine. Gli euro, i recapiti e i tasti; lo stato si rilegge da
 * solo ogni 15 secondi.
 */
function barattolo_cassa_riquadro($ordine) {
    if (!$ordine || $ordine->get_payment_method() !== BARATTOLO_WOO_METODO) {
        return;
    }
    $d = json_decode((string) $ordine->get_meta('_barattolo_cassa'), true);
    if (!is_array($d)) {
        return;
    }
    $ajax = admin_url('admin-ajax.php');
    $prima = barattolo_prima_vista(isset($d['stato']) ? $d['stato'] : '', $ordine->is_paid());
    $cela = function ($vista) use ($prima) {
        return $vista === $prima ? '' : ' hidden';
    };
    ?>
    <section class="barattolo-cassa" id="barattolo-cassa"
             data-ordine="<?php echo esc_attr($ordine->get_id()); ?>"
             data-chiave="<?php echo esc_attr($ordine->get_order_key()); ?>"
             data-ajax="<?php echo esc_url($ajax); ?>"
             style="border:2px solid #f7931a;border-radius:12px;padding:16px;margin:16px 0">
      <h2 style="margin-top:0">Paga in euro con <?php echo esc_html(BARATTOLO_NOME); ?></h2>
      <?php if (!empty($d['metodi'])) : ?>
      <div data-vista="attesa"<?php echo $cela('attesa'); ?>>
        <p>Manda <strong><?php echo esc_html(barattolo_euro($d['euro'])); ?> €</strong> con uno di questi metodi,
           con causale «<strong><?php echo esc_html($d['causale']); ?></strong>»:</p>
        <ul style="list-style:none;margin:0 0 16px;padding:0"><?php echo barattolo_recapiti_html($d['metodi'], true); ?></ul>
        <p>Hai un'ora. Poi tocca qui sotto come hai pagato.</p>
        <?php foreach ((array) $d['metodi'] as $m) : ?>
        <button type="button" class="button" style="display:block;width:100%;margin:0 0 10px" data-azione="inviato" data-metodo="<?php echo esc_attr($m['metodo']); ?>">Ho pagato con <?php echo esc_html(str_replace('bonifico istantaneo', 'bonifico', $m['metodo'])); ?></button>
        <?php endforeach; ?>
      </div>
      <?php endif; ?>
      <div data-vista="inviato"<?php echo $cela('inviato'); ?>><p>⏳ Aspettiamo che chi vende confermi gli euro. Puoi chiudere la pagina: ti arriva un'email quando l'ordine è pagato.</p></div>
      <div data-vista="garanzia"<?php echo $cela('garanzia'); ?>>
        <p>✅ Pagato. Se qualcosa non va, dillo qui.</p>
        <button type="button" class="button" data-azione="problema">C'è un problema</button>
      </div>
      <div data-vista="problema"<?php echo $cela('problema'); ?>><p>🛟 Ci pensano i moderatori di Barattolo insieme al negozio.</p></div>
      <div data-vista="fatto"<?php echo $cela('fatto'); ?>><p>✅ Pagato con <?php echo esc_html(BARATTOLO_NOME); ?>. Grazie!</p></div>
      <div data-vista="annullato"<?php echo $cela('annullato'); ?>><p>Il pagamento con <?php echo esc_html(BARATTOLO_NOME); ?> è scaduto e l'ordine è annullato.</p>
        <p>Se avevi già mandato gli euro, scrivi a @ilbarattolobot su Telegram col numero dell'ordine (<?php echo esc_html($ordine->get_order_number()); ?>): ci pensano i moderatori.</p></div>
      <div data-vista="disputa"<?php echo $cela('disputa'); ?>><p>🛟 Chi vende non vede ancora gli euro: ci pensano i moderatori di Barattolo.</p></div>
      <p data-errore hidden>Non riesco a parlare con Barattolo: riprova fra poco.</p>
    </section>
    <script>
    (function () {
      var box = document.getElementById('barattolo-cassa');
      if (!box) { return; }
      var viste = {attesa: 'attesa', inviato: 'inviato', disputa: 'disputa', garanzia: 'garanzia',
                   problema: 'problema', rilasciato: 'fatto', annullato: 'annullato'};
      var errore = box.querySelector('[data-errore]');
      function mostra(stato) {
        var v = viste[stato] || 'attesa';
        box.querySelectorAll('[data-vista]').forEach(function (el) { el.hidden = el.getAttribute('data-vista') !== v; });
      }
      function chiedi(azione, metodo) {
        var corpo = new URLSearchParams({action: 'barattolo_cassa', azione: azione,
          ordine: box.dataset.ordine, chiave: box.dataset.chiave, metodo: metodo || ''});
        return fetch(box.dataset.ajax, {method: 'POST', body: corpo, credentials: 'same-origin'})
          .then(function (r) { return r.json(); })
          // (1.1.2) una risposta buona spegne anche l'errore di prima
          .then(function (d) { if (d && d.stato) { mostra(d.stato); errore.hidden = true; } return d; })
          .catch(function () {});
      }
      box.querySelectorAll('[data-azione]').forEach(function (b) {
        b.addEventListener('click', function () {
          b.disabled = true;
          errore.hidden = true;
          // (1.1.1) se Barattolo non risponde il tasto torna, e si dice
          chiedi(b.dataset.azione, b.dataset.metodo).then(function (d) {
            if (!d || !d.stato) { b.disabled = false; errore.hidden = false; }
          });
        });
      });
      // (1.1.6) «Copia»: dove il telefono non lo permette il dato resta
      // selezionato, e si copia col dito
      box.querySelectorAll('[data-copia]').forEach(function (b) {
        b.addEventListener('click', function () {
          var scritta = b.textContent;
          function fatto() {
            b.textContent = '✓ Copiato';
            setTimeout(function () { b.textContent = scritta; }, 2000);
          }
          function aMano() {
            var c = document.createElement('textarea');
            c.value = b.dataset.copia;
            c.style.cssText = 'position:fixed;opacity:0';
            document.body.appendChild(c);
            c.select();
            var ok = false;
            try { ok = document.execCommand('copy'); } catch (e) {}
            c.remove();
            if (ok) { fatto(); } else { getSelection().selectAllChildren(b.previousElementSibling); }
          }
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(b.dataset.copia).then(fatto, aMano);
          } else { aMano(); }
        });
      });
      chiedi('stato');
      setInterval(function () { chiedi('stato'); }, 15000);
    })();
    </script>
    <?php
}

add_action('woocommerce_thankyou_' . BARATTOLO_WOO_METODO, function ($order_id) {
    barattolo_cassa_riquadro(wc_get_order($order_id));
});
add_action('woocommerce_view_order', function ($order_id) {
    barattolo_cassa_riquadro(wc_get_order($order_id));
}, 5);

/**
 * I tasti del riquadro, anche per chi non ha un account sul sito: vale la
 * chiave dell'ordine (quella del link «Grazie» e dell'email).
 */
function barattolo_cassa_ajax() {
    $ordine = wc_get_order(isset($_POST['ordine']) ? absint($_POST['ordine']) : 0);
    $chiave = isset($_POST['chiave']) ? sanitize_text_field(wp_unslash($_POST['chiave'])) : '';
    $azione = isset($_POST['azione']) ? sanitize_key(wp_unslash($_POST['azione'])) : '';
    if (!$ordine || !hash_equals($ordine->get_order_key(), $chiave)
        || $ordine->get_payment_method() !== BARATTOLO_WOO_METODO
        || !in_array($azione, array('stato', 'inviato', 'problema'), true)) {
        wp_send_json(array('ok' => false), 403);
    }
    // (1.1.6) con che metodo ha pagato: chi vende sa dove guardare
    $metodo = isset($_POST['metodo']) ? sanitize_text_field(wp_unslash($_POST['metodo'])) : '';
    list($stato, $d) = barattolo_chiama(array('azione' => $azione, 'woo_ordine' => (string) $ordine->get_id(),
        'metodo' => substr($metodo, 0, 60)));
    // (1.1.6) lo stato resta sull'ordine: ricaricata, la pagina riparte da li'
    $salvato = json_decode((string) $ordine->get_meta('_barattolo_cassa'), true);
    if ($stato === 200 && is_array($salvato) && !empty($d['stato'])
        && (!isset($salvato['stato']) || $salvato['stato'] !== $d['stato'])) {
        $salvato['stato'] = $d['stato'];
        $salvato['metodi'] = isset($d['metodi']) ? $d['metodi'] : array();
        $ordine->update_meta_data('_barattolo_cassa', wp_json_encode($salvato));
        $ordine->save_meta_data();
    }
    wp_send_json($stato === 200 ? $d : array('ok' => false), $stato === 200 ? 200 : 502);
}
add_action('wp_ajax_barattolo_cassa', 'barattolo_cassa_ajax');
add_action('wp_ajax_nopriv_barattolo_cassa', 'barattolo_cassa_ajax');

// nell'email «in attesa» le istruzioni, e in quelle dopo il link per
// dire che qualcosa non va (1.1.1: «ricevuto» non c'e' piu')
add_action('woocommerce_email_after_order_table', function ($ordine, $per_admin) {
    if ($per_admin || !$ordine || $ordine->get_payment_method() !== BARATTOLO_WOO_METODO) {
        return;
    }
    $d = json_decode((string) $ordine->get_meta('_barattolo_cassa'), true);
    if ($ordine->has_status('on-hold') && is_array($d) && !empty($d['metodi'])) {
        echo '<p>Manda <strong>' . esc_html(barattolo_euro($d['euro'])) . ' €</strong> con causale «'
            . esc_html($d['causale']) . '»:</p><ul>' . barattolo_recapiti_html($d['metodi'], false) . '</ul>';
        // (1.1.2) l'ora di scadenza, nell'ora del sito
        if (!empty($d['scade'])) {
            echo '<p>Hai tempo fino alle <strong>'
                . esc_html(function_exists('wp_date') ? wp_date('H:i', intval($d['scade'])) : date('H:i', intval($d['scade'])))
                . '</strong>: dopo, l\'ordine si annulla da solo.</p>';
        }
        echo '<p>Poi tocca «Ho pagato con …» qui: <a href="'
            . esc_url($ordine->get_checkout_order_received_url()) . '">il tuo ordine</a>.</p>';
    } elseif ($ordine->is_paid()) {
        echo '<p>Se qualcosa non va, dillo qui: <a href="'
            . esc_url($ordine->get_checkout_order_received_url()) . '">il tuo ordine</a>.</p>';
    }
}, 10, 2);

// LA CASSA A BLOCCHI (la cassa nuova di WooCommerce): il metodo si
// registra anche lì, con lo stesso titolo e la stessa descrizione
add_action('woocommerce_blocks_loaded', function () {
    if (!class_exists('Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType')) {
        return;
    }

    class Barattolo_Cassa_Blocchi extends Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType {
        protected $name = BARATTOLO_WOO_METODO;

        public function initialize() {
            $this->settings = get_option('woocommerce_' . BARATTOLO_WOO_METODO . '_settings', array());
        }

        public function is_active() {
            $metodi = WC()->payment_gateways() ? WC()->payment_gateways()->payment_gateways() : array();
            return isset($metodi[BARATTOLO_WOO_METODO]) && $metodi[BARATTOLO_WOO_METODO]->is_available();
        }

        public function get_payment_method_script_handles() {
            wp_register_script('barattolo-cassa-blocchi', plugins_url('blocchi.js', __FILE__),
                array('wc-blocks-registry', 'wp-element', 'wp-data'), BARATTOLO_WOO_VERSIONE, true);
            return array('barattolo-cassa-blocchi');
        }

        public function get_payment_method_data() {
            return array(
                'titolo' => 'Paga in euro con ' . BARATTOLO_NOME,
                'descrizione' => barattolo_cassa_testo(''),
            );
        }
    }

    // (1.1.5) la cifra viaggia col carrello: cambia il totale (un codice
    // sconto, la spedizione) e la cassa riceve quella nuova. Il preventivo
    // a ogni carrello lo chiede gia' WooCommerce, per l'elenco dei metodi
    if (function_exists('woocommerce_store_api_register_endpoint_data')) {
        woocommerce_store_api_register_endpoint_data(array(
            'endpoint' => 'cart',
            'namespace' => 'barattolo',
            'data_callback' => function () {
                $metodi = WC()->payment_gateways() ? WC()->payment_gateways()->payment_gateways() : array();
                $si = isset($metodi[BARATTOLO_WOO_METODO]) && $metodi[BARATTOLO_WOO_METODO]->is_available();
                $prezzo = $si ? barattolo_cassa_prezzo() : '';
                return array('prezzo' => $prezzo, 'descrizione' => barattolo_cassa_testo($prezzo));
            },
            'schema_callback' => function () {
                $testo = array('type' => 'string', 'context' => array('view', 'edit'), 'readonly' => true);
                return array('prezzo' => $testo + array('description' => 'Quanto si paga con $₿aratto'),
                             'descrizione' => $testo + array('description' => 'La riga sotto il metodo'));
            },
            'schema_type' => ARRAY_A,
        ));
    }

    add_action('woocommerce_blocks_payment_method_type_registration', function ($registro) {
        $registro->register(new Barattolo_Cassa_Blocchi());
    });
});
