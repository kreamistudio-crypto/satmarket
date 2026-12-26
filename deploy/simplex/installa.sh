#!/bin/bash
# IL BOT DI SIMPLEX, INSTALLATO O AGGIORNATO (26 dic 2026, issue #104;
# procedura: docs/PRODUZIONE.md, «IL BOT DI SIMPLEX»).
#
#   sudo bash deploy/simplex/installa.sh [versione]
#
# Si lancia dalla cartella di Barattolo della macchina giusta (il collaudo
# o il VPS: il config e' quello accanto al codice). Fa, in quest'ordine:
#   1. scarica il programma ufficiale della versione scritta qui sotto;
#   2. ne controlla la firma: la chiave di chi pubblica SimpleX deve avere
#      l'impronta scritta qui, e il programma l'impronta firmata da lei. Se
#      qualcosa non torna si ferma PRIMA di installare;
#   3. lo mette in /opt/simplex-bot, con un utente suo che non puo' leggere
#      niente di Barattolo, e lo accende (simplex-bot.service);
#   4. scrive SIMPLEX_PORTA nel config, dopo una copia di riserva. Barattolo
#      NON lo riavvia: il comando lo dice alla fine.
# Rilanciarlo non rompe niente: il profilo del bot e i collegamenti stanno in
# /var/lib/simplex-bot e non si toccano. Per aggiornare si passa la versione.
set -euo pipefail

# SimpleX firma solo le versioni stabili, e giorni dopo averle pubblicate:
# qui sta l'ultima che la firma ce l'ha gia' (la 7.1.10 no, il 26 dic 2026).
# Mai sotto la v7.1.4: prima mancano le cure del loro audit di sicurezza.
VERSIONE="${1:-v7.1.5}"
# la chiave di build@simplex.chat (docs/REPRODUCE.md del loro progetto; la
# stessa sta su keys.openpgp.org, keyserver.ubuntu.com e simplexchat.eth)
IMPRONTA="BBDF7BDAD1548B16836AF5B9D53BDFD153C366BA"
PORTA=5225
NOME="simplex-chat-ubuntu-22_04-x86_64"
RELEASE="https://github.com/simplex-chat/simplex-chat/releases/download/$VERSIONE"
QUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$(cd "$QUI/../.." && pwd)"
CONFIG="$APP/config.py"
DOVE=/opt/simplex-bot
UNITA=/etc/systemd/system/simplex-bot.service

basta() { echo "❌ $*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || basta "serve sudo"
[[ "$VERSIONE" =~ ^v[0-9]+(\.[0-9]+)+$ ]] || basta "la versione si scrive come v7.1.5"
[ "$(uname -m)" = x86_64 ] || basta "questo programma e' per macchine x86_64, qui c'e' $(uname -m)"
[ -f "$CONFIG" ] || basta "non trovo $CONFIG: lancia lo script dalla cartella di Barattolo"
if ! systemctl is-active -q simplex-bot && ss -ltnH "sport = :$PORTA" | grep -q .; then
  basta "la porta $PORTA e' gia' di un altro programma"
fi

servono=()
for coppia in gpg:gnupg curl:curl; do
  command -v "${coppia%%:*}" > /dev/null || servono+=("${coppia##*:}")
done
ldconfig -p | grep -q 'libgmp\.so\.10' || servono+=(libgmp10)
if [ "${#servono[@]}" -gt 0 ]; then
  echo "📦 Installo: ${servono[*]}"
  apt-get update -qq
  apt-get install -y -qq "${servono[@]}" > /dev/null
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export GNUPGHOME="$TMP/gpg"
mkdir -m 700 "$GNUPGHOME"

echo "⬇️  Scarico SimpleX $VERSIONE"
for f in _sha256sums.asc _sha256sums; do
  curl -fsSL --retry 3 -o "$TMP/$f" "$RELEASE/$f" \
    || basta "non trovo la firma della $VERSIONE: SimpleX la mette online giorni dopo. Non installo niente; prova una versione prima, mai sotto la v7.1.4"
done
curl -fsSL --retry 3 -o "$TMP/$NOME" "$RELEASE/$NOME" || basta "non riesco a scaricare $RELEASE/$NOME"

echo "🔏 Controllo la firma"
for u in "https://keys.openpgp.org/vks/v1/by-fingerprint/$IMPRONTA" \
         "https://keyserver.ubuntu.com/pks/lookup?op=get&options=mr&search=0x$IMPRONTA"; do
  curl -fsSL --max-time 30 "$u" 2> /dev/null | gpg --batch -q --import 2> /dev/null || true
  gpg --batch --list-keys "$IMPRONTA" > /dev/null 2>&1 && break
done
gpg --batch --list-keys "$IMPRONTA" > /dev/null 2>&1 || basta "non trovo la chiave di SimpleX sui due server delle chiavi"
# VALIDSIG: l'ultimo campo e' l'impronta della chiave PRINCIPALE, anche
# quando firma una sua sottochiave. Una firma buona di un'altra chiave no.
gpg --batch --status-fd 1 --verify "$TMP/_sha256sums.asc" "$TMP/_sha256sums" 2> /dev/null \
  | awk -v i="$IMPRONTA" '$2=="VALIDSIG" && $NF==i {buona=1} END {exit !buona}' \
  || basta "la firma non e' quella di SimpleX: non installo niente"
ATTESA="$(awk -v n="$NOME" '{f=$2; sub(/^.*\//, "", f); sub(/^\*/, "", f)} f==n {print $1; exit}' "$TMP/_sha256sums")"
[ -n "$ATTESA" ] || basta "nella lista firmata non c'e' $NOME"
[ "$(sha256sum "$TMP/$NOME" | cut -d' ' -f1)" = "$ATTESA" ] || basta "il programma scaricato non e' quello firmato: non installo niente"
echo "   firma e impronta giuste"
if ldd "$TMP/$NOME" 2>&1 | grep 'not found'; then
  basta "a questa macchina mancano le librerie qui sopra"
fi

id -u simplexbot > /dev/null 2>&1 \
  || useradd --system --home-dir /var/lib/simplex-bot --shell /usr/sbin/nologin simplexbot
mkdir -p "$DOVE"
install -m 755 "$TMP/$NOME" "$DOVE/simplex-chat.nuovo"
mv -f "$DOVE/simplex-chat.nuovo" "$DOVE/simplex-chat"
install -m 644 "$QUI/simplex-bot.service" "$UNITA"
systemctl daemon-reload
systemctl enable -q simplex-bot
systemctl restart simplex-bot

echo "⏳ Aspetto che il bot risponda"
su=""
for _ in $(seq 60); do
  if ss -ltnH "sport = :$PORTA" | grep -q .; then su=1; break; fi
  sleep 1
done
[ -n "$su" ] || basta "il bot non parte: guarda  journalctl -u simplex-bot -n 30 --no-pager"

if grep -q '^SIMPLEX_PORTA' "$CONFIG"; then
  echo "ℹ️  Nel config c'e' gia': $(grep -n '^SIMPLEX_PORTA' "$CONFIG")"
else
  cp -p "$CONFIG" "$CONFIG.prima-simplex-$(date +%Y%m%d-%H%M%S)"
  printf '\nSIMPLEX_PORTA = %s\n' "$PORTA" | tee -a "$CONFIG" > /dev/null
  echo "📝 Scritta nel config: $(grep -n '^SIMPLEX_PORTA' "$CONFIG")"
fi

SERVIZIO=barattolo
[ "$APP" = /srv/collaudo/barattolo ] && SERVIZIO=barattolo-collaudo
echo "✅ Il bot e' acceso ($VERSIONE). Per farlo vedere a Barattolo:"
echo "   sudo systemctl restart $SERVIZIO"
