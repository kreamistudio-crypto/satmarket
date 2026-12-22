#!/bin/bash
# pulizia.sh — IL DISCO DEL COLLAUDO NON SI RIEMPIE PIU' DA SOLO (22 dic
# 2026, cantiere collaudo-disco, sì di Andrea; procedura: docs/COLLAUDO.md
# §11).
#
# Il caso che l'ha fatto nascere: il 21 dic il disco della VM (62 GB) era
# pieno al 100%. Il seguace non scaricava piu' develop (fermo dal 16 dic)
# e il server non riusciva a scrivere il timbro del termometro delle
# sottocategorie: 144 avvisi uguali in un giorno, uno ogni dieci minuti.
# Due i colpevoli: la catena signet di RGB (31 GB, cancellata a mano quel
# giorno) e il .git del clone, 15,7 GB di oggetti SCIOLTI mai compattati.
#
# PERCHE' git non si compattava da solo: il fetch del seguace lancia la
# manutenzione automatica STACCATA, in sottofondo, e un servizio oneshot
# di systemd a fine giro uccide tutto quel che resta nel suo gruppo. La
# compattazione partiva ogni minuto e moriva ogni minuto, lasciando un
# tmp_pack in piu' (2.435 in tutto). Per questo il seguace adesso la
# spegne (`-c gc.auto=0 -c maintenance.auto=false` sul fetch) e la fa
# QUESTO script, in primo piano, coi suoi tetti, una volta al giorno.
#
# Gira ogni ora dal timer `barattolo-collaudo-pulizia`, da root, da una
# COPIA in /usr/local/sbin/collaudo-pulizia (come il seguace: una versione
# nuova si posa a mano). A ogni giro:
#   1. guarda il disco: sopra DISCO_SOGLIA per cento una riga al bot di
#      prova, UNA al giorno (il timbro in $STATO/disco_avvisato);
#   2. una volta al giorno (il timbro in $STATO/compattato): toglie i
#      lucchetti di git piu' vecchi di un'ora — un git vero non ne tiene
#      uno cosi' a lungo, e uno rimasto da un giro ucciso ferma il gc —
#      e compatta il repo. Se il gc non riesce, una riga al bot.
# Il gc tiene la scadenza di serie (due settimane) per gli oggetti non
# raggiungibili: cosi' non toglie niente a un fetch del seguace che sta
# scrivendo nello stesso momento.
#
# Le variabili COLLAUDO_* servono SOLO alle prove di prove.py, che fanno
# girare questo script su un repo finto. Sulla VM non si impostano mai.
set -uo pipefail

DIR="${COLLAUDO_DIR:-/srv/collaudo/barattolo}"
STATO="${COLLAUDO_STATO:-/srv/collaudo/stato}"
SEGRETI="${COLLAUDO_SEGRETI:-/etc/barattolo-collaudo}"
DISCO_SOGLIA="${COLLAUDO_DISCO_SOGLIA:-80}"
# git lo fa girare l'utente del collaudo: il repo e' suo
if [ -n "${COLLAUDO_COME+x}" ]; then
  read -r -a COME <<< "$COLLAUDO_COME"
else
  COME=(runuser -u collaudo --)
fi

dillo() { echo "🧹 collaudo: $*"; }
avvisa() {
  # la stessa del seguace: il token MAI sulla riga di comando
  local t="$SEGRETI/bot_token" c="$SEGRETI/avvisi_chat"
  [ -r "$t" ] && [ -s "$c" ] || return 0
  printf 'url = "https://api.telegram.org/bot%s/sendMessage"\n' "$(tr -d '\r\n' < "$t")" \
    | curl -s -m 10 -K - --data-urlencode "chat_id=$(head -1 "$c" | tr -d '\r')" \
           --data-urlencode "text=$1" > /dev/null || true
}
git_() { "${COME[@]}" git -C "$DIR" "$@"; }

mkdir -p "$STATO"
OGGI="$(date -u +%Y-%m-%d)"

# --- 1. il disco ------------------------------------------------------
USO="$(df -P "$DIR" | awk 'NR==2 {gsub("%", "", $5); print $5}')"
LIBERI="$(df -Ph "$DIR" | awk 'NR==2 {print $4}')"
if [ -n "$USO" ] && [ "$USO" -ge "$DISCO_SOGLIA" ]; then
  if [ "$(cat "$STATO/disco_avvisato" 2> /dev/null)" != "$OGGI" ]; then
    echo "$OGGI" > "$STATO/disco_avvisato"
    dillo "disco al ${USO}% (liberi ${LIBERI}): avviso mandato"
    avvisa "💾 Collaudo: il disco della VM è al ${USO}% (liberi ${LIBERI}). Chi occupa: sudo du -xh --max-depth=2 /srv /var /home | sort -h | tail -15"
  else
    dillo "disco al ${USO}% (liberi ${LIBERI}): avviso gia' mandato oggi"
  fi
fi

# --- 2. la compattazione, una volta al giorno -------------------------
[ "$(cat "$STATO/compattato" 2> /dev/null)" = "$OGGI" ] && exit 0
# il timbro PRIMA del gc: un gc che fallisce non si riprova ogni ora (e
# non manda ventiquattro avvisi), si riprova domani
echo "$OGGI" > "$STATO/compattato"
find "$DIR/.git" -name '*.lock' -type f -mmin +60 -print -delete 2> /dev/null \
  | while read -r l; do dillo "tolto il lucchetto vecchio ${l#"$DIR"/}"; done
if git_ -c pack.threads=1 -c gc.autoDetach=false gc --quiet; then
  dillo "repo compattato (liberi ${LIBERI} prima del gc)"
else
  esito=$?
  dillo "il gc non e' riuscito (codice $esito): riprovo domani"
  avvisa "🧹 Collaudo: la compattazione di git non è riuscita (codice $esito). Riprovo domani; intanto: sudo -u collaudo git -C $DIR count-objects -vH"
  exit 1
fi
exit 0
