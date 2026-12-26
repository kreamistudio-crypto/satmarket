# -*- coding: utf-8 -*-
"""
IL FILO COL BOT DI SIMPLEX (26 dic 2026, issue #104; Andrea: «possiamo fare
un piccolo bot simplex solo per le notifiche»).

SimpleX e' un'app di messaggi cifrati senza numero di telefono e senza nome
utente: serve a chi entra da Tor, dove gli avvisi del browser non esistono. Il
bot e' il programma ufficiale `simplex-chat` (deploy/simplex/), acceso sulla
STESSA macchina con `-p <porta>`: si comanda in JSON su un websocket, un
comando «/…» con un `corrId` e la sua risposta con lo stesso `corrId`; gli
eventi («si e' collegato qualcuno») arrivano senza.

QUI C'E' SOLO IL TRASPORTO: niente database, niente testi, nessuna rotta.
Quel che si decide sta in server.py, «GLI AVVISI SU SIMPLEX».

QUATTRO FATTI LETTI NEL SORGENTE DEL PROGRAMMA (7.1, apps/simplex-chat/
Server.hs), e che spiegano la forma di questo file:
- la porta NON ha password: e' sicura solo perche' ascolta su 127.0.0.1.
  L'indirizzo e' scritto qui dentro e non si configura;
- gli eventi stanno in UNA coda, e li prende chi e' collegato: due server
  sullo stesso bot se li ruberebbero a vicenda. Un bot, un Barattolo — per
  questo la porta di serie e' 0 (nessun bot) e la scrive l'installazione;
- la coda e' corta (1): chi non legge ferma il bot. Il filo legge sempre;
- il programma stampa ogni comando sul suo stdout, TESTO DEGLI AVVISI
  compreso: la unit di systemd lo butta via (StandardOutput=null).

IL SOCKET E' DEL SUO FILO E DI NESSUN ALTRO: lo apre, lo legge, ci scrive e
lo chiude lui (regola ferrea: mai chiudere un socket da un thread che non e'
il suo). Dal ciclo del server i comandi arrivano in una coda, e risposte ed
eventi tornano con `call_soon_threadsafe`.
"""
import asyncio
import base64
import json
import os
import queue
import threading

try:
    from websocket import create_connection, WebSocketTimeoutException
except ImportError:                     # senza websocket-client niente bot
    create_connection = None

    class WebSocketTimeoutException(Exception):
        pass

ASCOLTO_S = 0.4          # ogni quanto il filo guarda se c'e' da scrivere
RIPOSO_MIN_S = 5         # fra una caduta e il tentativo dopo...
RIPOSO_MAX_S = 60        # ...al piu'
CODA_MAX = 500           # comandi in attesa: oltre, si rifiuta il nuovo


class SimplexGiu(Exception):
    """Il bot non c'e', o non ha risposto in tempo."""


class SimplexErrore(Exception):
    """Il bot ha risposto con un errore al comando."""


# ---- i comandi: PURE, la forma e' quella di bots/api/COMMANDS.md ----

def comando_manda(contatto: int, testo: str) -> str:
    return (f"/_send @{int(contatto)} json " + json.dumps(
        [{"msgContent": {"type": "text", "text": str(testo)},
          "mentions": {}}], ensure_ascii=False))


def comando_via_contatto(contatto: int) -> str:
    return f"/_delete @{int(contatto)} full"


def comando_via_invito(conn: int) -> str:
    return f"/_delete :{int(conn)} full"


# Le cose che un bot di soli avvisi non deve ricevere. LE CHIAMATE le ha
# segnalate l'utente che ha proposto il bot («ogni tanto lo mandano in
# tilt»): col no il programma le rifiuta prima di aprirle (Subscriber.hs,
# `xCallInv` -> `featureRejected`).
RIFIUTATE = ("calls", "files", "voice")


# L'immagine del profilo: un logo suo, col barattolo ufficiale (Andrea, 26 dic
# 2026: «fammi un logo dedicato a questo bot»), 192 px.
# La forma e' una sola, «data:image/jpg» (jpeg il programma lo scarta), e sopra
# i 12.500 caratteri rifiuta il profilo INTERO, chiamate comprese.
FOTO_MAX = 12500


def foto_profilo(percorso: str = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets", "simplex-profilo.jpg")):
    """L'immagine come la vuole il comando, o None se il file manca o e'
    troppo grande: senza foto il bot funziona, col profilo rifiutato no."""
    try:
        with open(percorso, "rb") as f:
            foto = "data:image/jpg;base64," + base64.b64encode(f.read()).decode()
    except OSError:
        return None
    return foto if len(foto) <= FOTO_MAX else None


def profilo_giusto(profilo: dict, foto=None):
    """PURA: il profilo da scrivere perche' il bot rifiuti chiamate, file e
    vocali, si presenti come bot e abbia la sua `foto`; None se e' gia' a
    posto. A ogni cambio il programma lo manda anche a chi e' gia'
    collegato. Dal profilo che il programma tiene (`LocalProfile`) si
    copiano solo i campi che il comando accetta (`Profile`)."""
    pref = dict((profilo or {}).get("preferences") or {})
    if (all((pref.get(c) or {}).get("allow") == "no" for c in RIFIUTATE)
            and profilo.get("peerType") == "bot"
            and (not foto or profilo.get("image") == foto)):
        return None
    pref.update({c: {"allow": "no"} for c in RIFIUTATE})
    nuovo = {k: profilo[k] for k in ("displayName", "fullName", "shortDescr",
                                     "description", "image", "contactLink")
             if profilo.get(k) is not None}
    nuovo.setdefault("fullName", "")
    if foto:
        nuovo["image"] = foto
    nuovo.update(peerType="bot", preferences=pref)
    return nuovo


def contatto_di(contatto: dict):
    """PURA: (numero del contatto, segno del collegamento), o None. Il
    segno (`agentConnId`) e' casuale e nasce con l'invito: e' lui, e non il
    numero, a dire che quel contatto e' proprio quello."""
    try:
        return int(contatto["contactId"]), str(contatto["activeConn"]["agentConnId"])
    except (KeyError, TypeError, ValueError):
        return None


class FiloSimplex:
    """Il filo verso `simplex-chat`. `evento(dizionario)` si chiama nel
    ciclo del server: per ogni evento del bot, piu' `{"type": "_su"}` quando
    il filo si collega e `{"type": "_giu", "perche"}` quando cade."""

    def __init__(self, porta: int, evento, connetti=None):
        self.url = f"ws://127.0.0.1:{int(porta)}"
        self.evento = evento
        self.su = False
        self.perche = ""
        self._connetti = connetti or create_connection
        self._coda: queue.Queue = queue.Queue(maxsize=CODA_MAX)
        self._attese: dict = {}         # corrId -> Future (solo nel ciclo)
        self._n = 0
        self._ferma = threading.Event()
        self._ciclo = None
        self._filo = None

    # ---- dal ciclo del server ----
    def parti(self):
        self._ciclo = asyncio.get_running_loop()
        self._filo = threading.Thread(target=self._gira, daemon=True,
                                      name="simplex-bot")
        self._filo.start()

    def ferma(self):
        """Solo la bandiera: il socket lo chiude il suo filo."""
        self._ferma.set()

    async def comando(self, cmd: str, attesa: float = 20) -> dict:
        """La risposta del bot a `cmd`. SimplexGiu se non c'e' o non
        risponde entro `attesa`, SimplexErrore se risponde di no."""
        if not self.su:
            raise SimplexGiu(self.perche or "non collegato")
        self._n += 1
        corr = str(self._n)
        futuro = asyncio.get_running_loop().create_future()
        self._attese[corr] = futuro
        try:
            self._coda.put_nowait((corr, cmd))
            r = await asyncio.wait_for(futuro, attesa)
        except queue.Full:
            raise SimplexGiu("troppi comandi in attesa")
        except asyncio.TimeoutError:
            raise SimplexGiu("nessuna risposta in tempo")
        finally:
            self._attese.pop(corr, None)
        if str(r.get("type")) in ("chatCmdError", "chatError"):
            raise SimplexErrore(json.dumps(r.get("chatError"))[:300])
        return r

    # ---- nel ciclo, chiamate dal filo con call_soon_threadsafe ----
    def _arrivato(self, corr, resp):
        if corr is None:
            self.evento(resp)
            return
        f = self._attese.get(str(corr))
        if f is not None and not f.done():
            f.set_result(resp)

    def _stato(self, su: bool, perche: str = ""):
        self.su, self.perche = su, perche
        if not su:
            for f in list(self._attese.values()):
                if not f.done():
                    f.set_exception(SimplexGiu(perche))
        self.evento({"type": "_su"} if su else {"type": "_giu", "perche": perche})

    # ---- nel filo ----
    def _nel_ciclo(self, fn, *a):
        try:
            self._ciclo.call_soon_threadsafe(fn, *a)
        except RuntimeError:            # il server si sta chiudendo
            self._ferma.set()

    def _svuota(self):
        while True:
            try:
                self._coda.get_nowait()
            except queue.Empty:
                return

    def _gira(self):
        riposo = RIPOSO_MIN_S
        while not self._ferma.is_set():
            ws = None
            try:
                ws = self._connetti(self.url, timeout=5)
                ws.settimeout(ASCOLTO_S)
                self._svuota()          # i comandi di prima non valgono piu'
                self._nel_ciclo(self._stato, True)
                riposo = RIPOSO_MIN_S
                self._ascolta(ws)
            except Exception as e:
                # il NOME dell'errore e basta: mai un pezzo di messaggio
                self._nel_ciclo(self._stato, False, type(e).__name__)
            finally:
                try:
                    if ws is not None:
                        ws.close()
                except Exception:
                    pass
            self._ferma.wait(riposo)
            riposo = min(riposo * 2, RIPOSO_MAX_S)

    def _ascolta(self, ws):
        while not self._ferma.is_set():
            try:
                while True:
                    corr, cmd = self._coda.get_nowait()
                    ws.send(json.dumps({"corrId": corr, "cmd": cmd},
                                       ensure_ascii=False))
            except queue.Empty:
                pass
            try:
                grezzo = ws.recv()
            except WebSocketTimeoutException:
                continue
            if not grezzo:
                raise ConnectionError("chiuso dal bot")
            try:
                msg = json.loads(grezzo)
                resp = msg.get("resp")
            except (ValueError, AttributeError):
                continue
            if isinstance(resp, dict):
                self._nel_ciclo(self._arrivato, msg.get("corrId"), resp)
