<?php
/**
 * Plugin Name: Barattolo per WooCommerce
 * Plugin URI: https://barattolo.store
 * Description: Quando un tuo articolo viene venduto su Barattolo, l'ordine nasce da solo anche qui (e FooEvents, se c'è, manda il biglietto).
 * Version: 1.0.1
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

define('BARATTOLO_WOO_VERSIONE', '1.0.1');
define('BARATTOLO_WOO_OPZIONE', 'barattolo_woo_chiave');
// quanto può essere vecchio un messaggio (in secondi): uno copiato e
// rimandato dopo non passa
define('BARATTOLO_WOO_FINESTRA', 300);
define('BARATTOLO_WOO_META', '_barattolo_ordine');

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
