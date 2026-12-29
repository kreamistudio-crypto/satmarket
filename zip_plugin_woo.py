#!/usr/bin/env python3
"""LO ZIP DEL PLUGIN WOOCOMMERCE E LA SUA FIRMA (29 dic 2026, #145).

Il plugin si aggiorna da WordPress prendendo lo zip dal nostro server, e
gira sui siti degli altri: per questo ogni versione porta una firma fatta
FUORI dal server, con la chiave che sta solo sul PC di Andrea. Il plugin la
controlla prima di aprire lo zip. Chi si prendesse il VPS (o il repository)
non puo' mandare niente ai negozi.

Lo zip nasce al momento, sul server come sul PC: deve quindi uscire uguale
BYTE PER BYTE ovunque. Niente compressione, data fissa, fine riga LF.

    python zip_plugin_woo.py firma      sul PC, a ogni versione nuova
    python zip_plugin_woo.py controlla  dice se la firma e' in pari

La procedura e il cambio di chiave: docs/PRODUZIONE.md, «LA FIRMA DEL
PLUGIN WOOCOMMERCE»."""
import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

QUI = os.path.dirname(os.path.abspath(__file__))
CARTELLA = "plugin-woocommerce"
FILE = ("barattolo-woocommerce/barattolo-woocommerce.php",
        "barattolo-woocommerce/readme.txt",
        "barattolo-woocommerce/blocchi.js")
FIRMA = "firma.json"
# lo scopo della firma: una firma di git (scopo «git») qui non vale
SCOPO = "barattolo-plugin"


def fai_zip(leggi) -> bytes:
    """PURA: lo zip, dai soli file della lista. `leggi(nome)` torna i byte."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for nome in FILE:
            voce = zipfile.ZipInfo(nome, (2026, 1, 1, 0, 0, 0))
            voce.compress_type = zipfile.ZIP_STORED
            voce.create_system = 3
            voce.external_attr = 0o644 << 16
            z.writestr(voce, leggi(nome).replace(b"\r\n", b"\n"))
    return buf.getvalue()


def leggi_disco(nome: str) -> bytes:
    with open(os.path.join(QUI, CARTELLA, *nome.split("/")), "rb") as f:
        return f.read()


def testata(leggi) -> dict:
    """PURA: quel che WordPress vuole sapere della versione, dai file."""
    php = leggi(FILE[0]).decode("utf-8")
    leggimi = leggi(FILE[1]).decode("utf-8").replace("\r\n", "\n")

    def voce(nome, testo):
        m = re.search(rf"(?m)^(?: \* )?{nome}: *(\S+)", testo)
        return m.group(1) if m else ""
    versione = voce("Version", php)
    novita = re.search(rf"(?ms)^= {re.escape(versione)} =\n(.*?)(?=^= |^== |\Z)",
                       leggimi)
    return {"versione": versione,
            "requires": voce("Requires at least", php),
            "requires_php": voce("Requires PHP", php),
            "tested": voce("Tested up to", leggimi),
            "novita": re.findall(r"(?m)^\* (.+)$", novita.group(1))
            if novita else []}


def messaggio(versione: str, sha256: str) -> bytes:
    """PURA: quel che si firma. La versione sta DENTRO: uno zip vecchio con
    un numero nuovo non passa. Lo rifa' uguale il plugin."""
    return f"barattolo-woocommerce\n{versione}\n{sha256}\n".encode()


def carta_firma(versione: str, sha256: str, firmata: bytes) -> str:
    """PURA: il testo di firma.json. L'impronta sta in due meta': 64
    esadecimali di fila sono la forma di una chiave privata, e il controllo
    dei segreti della CI ferma la promozione. `pubblicata` le ricuce."""
    return json.dumps({"versione": versione,
                       "sha256": sha256[:32] + " " + sha256[32:],
                       "firma": base64.b64encode(firmata).decode()},
                      indent=1) + "\n"


def pubblicata(leggi=leggi_disco, leggi_firma=None) -> dict:
    """La versione da annunciare ai negozi, {} se quella che sta qui non e'
    ancora firmata: allora i negozi non vedono nessun aggiornamento, e lo
    zip si scarica a mano come sempre."""
    try:
        firma = json.loads((leggi_firma or (lambda: leggi_disco(FIRMA)))())
    except (OSError, ValueError):
        return {}
    dati = testata(leggi)
    sha = hashlib.sha256(fai_zip(leggi)).hexdigest()
    if not isinstance(firma, dict) or firma.get("versione") != dati["versione"] \
            or str(firma.get("sha256")).replace(" ", "") != sha:
        return {}
    return {**dati, "sha256": sha, "firma": str(firma.get("firma") or "")}


# ---- sul PC ----

def _pezzi_ssh(b: bytes):
    while b:
        n = int.from_bytes(b[:4], "big")
        yield b[4:4 + n]
        b = b[4 + n:]


def apri_sshsig(armata: str):
    """PURA: (chiave pubblica nuda, scopo, firma nuda) da una firma di
    ssh-keygen. Solo ed25519: il plugin sa controllare quella."""
    righe = [r.strip() for r in armata.strip().splitlines()]
    b = base64.b64decode("".join(righe[1:-1]))
    if b[:6] != b"SSHSIG":
        raise ValueError("non e' una firma di ssh-keygen")
    chiave, scopo, _, hash_, firma = list(_pezzi_ssh(b[10:]))
    tipo, nuda = list(_pezzi_ssh(chiave))[:2]
    tipo_firma, firma_nuda = list(_pezzi_ssh(firma))[:2]
    if tipo != b"ssh-ed25519" or tipo_firma != b"ssh-ed25519" \
            or hash_ != b"sha512":
        raise ValueError("serve una chiave ssh-ed25519")
    return nuda, scopo.decode(), firma_nuda


def chiavi_del_plugin(php: bytes) -> list:
    m = re.search(rb"BARATTOLO_WOO_CHIAVI_FIRMA', '([^']*)'", php)
    return m.group(1).decode().split() if m else []


def _da_git(nome: str) -> bytes:
    """I file com'erano nell'ultimo commit: e' quello che andra' sul VPS."""
    return subprocess.run(["git", "show", f"HEAD:{CARTELLA}/{nome}"], cwd=QUI,
                          check=True, capture_output=True).stdout


def firma(chiave: str = "") -> int:
    if not chiave:
        chiave = subprocess.run(["git", "config", "user.signingkey"], cwd=QUI,
                                capture_output=True, text=True).stdout.strip()
    dati = testata(_da_git)
    sha = hashlib.sha256(fai_zip(_da_git)).hexdigest()
    with tempfile.TemporaryDirectory() as t:
        carta = os.path.join(t, "versione")
        with open(carta, "wb") as f:
            f.write(messaggio(dati["versione"], sha))
        try:
            subprocess.run(["ssh-keygen", "-Y", "sign", "-n", SCOPO, "-f",
                            os.path.expanduser(chiave), carta],
                           check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError) as e:
            print("⛔ ssh-keygen non ha firmato, niente e' stato scritto:",
                  (getattr(e, "stderr", "") or str(e)).strip())
            return 1
        with open(carta + ".sig", encoding="ascii") as f:
            nuda, _, firmata = apri_sshsig(f.read())
    # con chi firma il plugin della versione GIA' INSTALLATA non c'entra:
    # qui si guarda che la chiave sia una di quelle scritte nel plugin
    if base64.b64encode(nuda).decode() not in chiavi_del_plugin(_da_git(FILE[0])):
        print("⛔ Questa chiave il plugin non la conosce: i negozi "
              "rifiuterebbero l'aggiornamento. Niente e' stato scritto.")
        return 1
    with open(os.path.join(QUI, CARTELLA, FIRMA), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(carta_firma(dati["versione"], sha, firmata))
    print(f"✅ Plugin {dati['versione']} firmato: ora il commit di "
          f"{CARTELLA}/{FIRMA}")
    return 0


def controlla() -> int:
    v = pubblicata(_da_git)
    print(f"✅ La versione {v['versione']} e' firmata: i negozi la vedono"
          if v else f"🔸 La versione {testata(_da_git)['versione']} non e' "
                    "firmata: i negozi non vedono l'aggiornamento")
    return 0 if v else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["firma"]:
        sys.exit(firma(*sys.argv[2:3]))
    if sys.argv[1:] == ["controlla"]:
        sys.exit(controlla())
    print(__doc__)
    sys.exit(2)
