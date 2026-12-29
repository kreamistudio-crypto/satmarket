<?php
// GLI AGGIORNAMENTI, SU UN WORDPRESS DI CARTONE (29 dic 2026, #145): il
// plugin VERO chiede la versione e scarica lo zip; qui le due risposte le
// da' il banco. Lo usa `prove_woo_aggiorna` in prove.py; NON va nello zip.
// Uso: php finto-aggiorna.php <plugin.php>, e su stdin {"versione": testo
// della risposta o null, "zip": base64 o null}.
define('ABSPATH', '/');
$GLOBALS['filtri'] = array(); $GLOBALS['richieste'] = array();
function add_action($n, $f) {}
function add_filter($n, $f) { $GLOBALS['filtri'][$n] = $f; }
function apply_filters($n, $v) { return $v; }
function plugin_basename($f) { return 'barattolo-woocommerce/barattolo-woocommerce.php'; }
function get_option($k, $d = '') { return 'brt_segreta'; }
function esc_html($t) { return htmlspecialchars((string) $t); }
class WP_Error { public $codice; function __construct($c, $t) { $this->codice = $c; } }
function is_wp_error($x) { return $x instanceof WP_Error; }
function wp_tempnam($n) { return $GLOBALS['provvisorio'] = tempnam(sys_get_temp_dir(), 'brt'); }
function wp_remote_retrieve_response_code($r) { return 200; }
function wp_remote_retrieve_body($r) { return $r['body']; }
function wp_remote_get($u, $a) {
  $GLOBALS['richieste'][] = array($u, $a);
  $c = $GLOBALS['caso'];
  if (strpos($u, '.json')) return $c['versione'] === null ? new WP_Error('muto', '') : array('body' => $c['versione']);
  if ($c['zip'] === null) return new WP_Error('muto', '');
  file_put_contents($a['filename'], base64_decode($c['zip']));
  return array('body' => '');
}
$caso = json_decode(stream_get_contents(STDIN), true);
require $argv[1];
$nostro = 'barattolo-woocommerce/barattolo-woocommerce.php';
$f = $GLOBALS['filtri'];
$annuncio = $f['update_plugins_barattolo.store'](false, array(), $nostro);
$richieste = $GLOBALS['richieste'];
$scheda = $f['plugins_api'](false, 'plugin_information', (object) array('slug' => 'barattolo-woocommerce'));
$file = $f['upgrader_pre_download'](false, 'https://x/altro.zip', null, array('plugin' => $nostro));
echo json_encode(array(
  'annuncio' => $annuncio, 'richieste' => $richieste,
  'scheda' => is_wp_error($scheda) ? $scheda->codice : $scheda->sections['changelog'],
  'esito' => is_wp_error($file) ? $file->codice : hash_file('sha256', $file),
  'resta_un_file' => is_wp_error($file) && isset($GLOBALS['provvisorio']) && file_exists($GLOBALS['provvisorio']),
  // un altro plugin passa il suo zip: si controlla lo stesso; e gli
  // aggiornamenti degli altri non si toccano
  'sostituito' => is_wp_error($s = $f['upgrader_pre_download']('/tmp/suo.zip', 'x', null, array('plugin' => $nostro))) ? $s->codice : ($s === '/tmp/suo.zip' ? 'il suo' : 'il nostro'),
  'altri' => array($f['upgrader_pre_download'](false, 'https://x/altro.zip', null, array('plugin' => 'altro/altro.php')),
                   $f['update_plugins_barattolo.store'](false, array(), 'altro/altro.php'))));
