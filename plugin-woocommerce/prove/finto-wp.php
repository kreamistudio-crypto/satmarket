<?php
// UN WORDPRESS DI CARTONE (14 dic 2026, cantiere woo-plugin): il plugin
// VERO, coi messaggi che il server VERO ha firmato, senza WordPress. Lo usa
// `prove_woo_plugin` in prove.py quando sulla macchina c'e' php; NON va
// nello zip (lo zip prende solo i due file di WOO_PLUGIN_FILE).
// Uso: php finto-wp.php <plugin.php> <chiave> <prodotti,separati,da,virgola>
// e su stdin un messaggio per riga: {"tempo","firma","corpo","ignora"}.
define('ABSPATH', '/');
$GLOBALS['azioni'] = array(); $GLOBALS['rotte'] = array();
$GLOBALS['opzioni'] = array(); $GLOBALS['ordini'] = array();
$GLOBALS['scorta'] = array(); $GLOBALS['ignora_filtro'] = false;
function add_action($n, $f) { $GLOBALS['azioni'][$n][] = $f; }
function add_filter($n, $f) { $GLOBALS['filtri'][$n][] = $f; }
function plugin_basename($f) { return 'barattolo-woocommerce/' . basename($f); }
function register_rest_route($ns, $r, $a) { $GLOBALS['rotte'][$ns . $r] = $a; }
function get_option($k, $d = '') { return isset($GLOBALS['opzioni'][$k]) ? $GLOBALS['opzioni'][$k] : $d; }
function get_bloginfo($k) { return 'BitCare finto'; }
function sanitize_email($e) { return trim($e); }
function sanitize_text_field($t) { return trim(strip_tags((string) $t)); }
function is_email($e) { return filter_var($e, FILTER_VALIDATE_EMAIL) !== false; }
function is_wp_error($x) { return false; }
function wp_json_encode($d) { return json_encode($d); }
class WP_REST_Response { public $data; public $status;
  function __construct($d, $s = 200) { $this->data = $d; $this->status = $s; } }
class Richiesta { public $h; public $b;
  function __construct($h, $b) { $this->h = $h; $this->b = $b; }
  function get_body() { return $this->b; }
  function get_header($k) { return isset($this->h[$k]) ? $this->h[$k] : null; } }
class Prodotto { public $id; function __construct($id) { $this->id = $id; } }
function wc_get_product($id) { return in_array($id, $GLOBALS['prodotti']) ? new Prodotto($id) : null; }
class Ordine { public $id; public $stato = 'pending'; public $meta = array(); public $righe = array();
  public $note = array(); public $billing = array(); public $pagamento = ''; public $transazione = '';
  function add_product($p, $q) { $this->righe[] = array($p->id, $q); }
  function set_billing_first_name($v) { $this->billing['nome'] = $v; }
  function set_billing_last_name($v) { $this->billing['cognome'] = $v; }
  function set_billing_email($v) { $this->billing['email'] = $v; }
  function get_billing_email() { return isset($this->billing['email']) ? $this->billing['email'] : ''; }
  function set_payment_method($v) { $this->pagamento = $v; }
  function set_payment_method_title($v) {}
  function update_meta_data($k, $v) { $this->meta[$k] = $v; }
  function get_meta($k) { return isset($this->meta[$k]) ? $this->meta[$k] : ''; }
  function calculate_totals() {} function save() {}
  function add_order_note($n) { $this->note[] = $n; }
  function update_status($s, $n = '') { $this->stato = $s;
    if ($s === 'completed' || $s === 'processing') foreach ($this->righe as $r) @$GLOBALS['scorta'][$r[0]] -= $r[1]; }
  function get_status() { return $this->stato; }
  function get_order_number() { return (string) $this->id; }
  // la cassa (tappa 2): pagato o no, e il «pagato» di WooCommerce
  function is_paid() { return in_array($this->stato, array('processing', 'completed'), true); }
  function payment_complete($t = '') { $this->stato = 'processing'; $this->transazione = $t; } }
class_alias('Ordine', 'WC_Order');      // (1.2.0) il plugin guarda che l'ordine sia vero
function wc_get_order($id) { return isset($GLOBALS['ordini'][$id]) ? $GLOBALS['ordini'][$id] : false; }
function wc_create_order($a) { $o = new Ordine(); $o->id = 1000 + count($GLOBALS['ordini']) + 1;
  $GLOBALS['ordini'][$o->id] = $o; return $o; }
function wc_get_orders($q) {
  $tutti = array_reverse(array_values($GLOBALS['ordini']));
  if ($GLOBALS['ignora_filtro']) return array_slice($tutti, 0, $q['limit']);
  return array_values(array_filter($tutti, function ($o) use ($q) {
    return $o->get_meta($q['meta_key']) === $q['meta_value']; })); }
function wc_increase_stock_levels($o) { foreach ($o->righe as $r) @$GLOBALS['scorta'][$r[0]] += $r[1]; }

require $argv[1];
foreach ($GLOBALS['azioni']['rest_api_init'] as $f) $f();
$rotta = $GLOBALS['rotte']['barattolo/v1/evento'];
$GLOBALS['opzioni']['barattolo_woo_chiave'] = $argv[2];
$GLOBALS['prodotti'] = array_map('intval', explode(',', $argv[3]));
$esiti = array();
while (($riga = fgets(STDIN)) !== false) {
  $m = json_decode($riga, true);
  if (!empty($m['prepara'])) {
    // un ordine gia' nato sul sito (la cassa: «in attesa» col pagamento)
    $o = new Ordine(); $o->id = intval($m['prepara']['id']); $o->stato = 'on-hold';
    $o->meta = $m['prepara']['meta']; $GLOBALS['ordini'][$o->id] = $o; continue;
  }
  $GLOBALS['ignora_filtro'] = !empty($m['ignora']);
  $r = call_user_func($rotta['callback'], new Richiesta(
    array('x_barattolo_tempo' => (string) $m['tempo'], 'x_barattolo_firma' => $m['firma']), $m['corpo']));
  $esiti[] = array('stato' => $r->status, 'dati' => $r->data);
}
$uscita = array();
foreach ($GLOBALS["ordini"] as $o) $uscita[] = array('id' => $o->id, 'stato' => $o->stato,
  'meta' => $o->meta, 'righe' => $o->righe, 'billing' => $o->billing, 'note' => $o->note, 'pagamento' => $o->pagamento, 'transazione' => $o->transazione);
echo json_encode(array('esiti' => $esiti, 'ordini' => $uscita, 'scorta' => $GLOBALS['scorta'],
  'permesso' => $rotta['permission_callback'], 'metodo' => $rotta['methods']));
