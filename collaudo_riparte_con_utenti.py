# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL SERVER CHE RIPARTE (27 dic 2026, #120).

Ogni altro collaudo accende il server su un database VUOTO, una volta sola.
Ma `init_db()` gira all'import, a meta' di server.py, e sul database di chi
c'e' gia' fa due passate, le coorti e i distintivi: quel che chiamano deve
essere nato PRIMA di quella riga. Con «Compra senza account» (#117) le due
passate chiamavano `e_ospite`, definita 900 righe piu' sotto: su un database
con anche un solo utente il server non ripartiva (NameError), e nessun
collaudo lo vedeva.

Qui il server parte davvero tre volte, ogni volta in un processo nuovo e
sullo stesso database usa-e-getta (`collaudo_accesso_di_casa.avvio`):

  · nasce, e ci entrano un utente con la coorte ancora vuota, uno con la
    coorte gia' scritta e un ospite, il piu' vecchio di tutti;
  · riparte: le passate girano, e l'ospite resta senza posto e senza
    distintivi anche se la sua posizione li varrebbe;
  · riparte ancora, e non cambia piu' niente.

USO:  python collaudo_riparte_con_utenti.py
"""
import json
import os
import subprocess
import sys
import tempfile

import collaudo_accesso_di_casa as casa
from collaudo_accesso_di_casa import prova

OSPITE = -777


def figlio(fase, db):
    """Un avvio vero: l'import di server, con le sue passate, in questo processo."""
    SRV = casa.avvio(db)
    con = SRV.db()
    if fase == "nasce":
        for tg_id, nome, registrato, coorte, ospite in (
                (111, "Compratore", 1000, "", 0),
                (222, "Venditore", 2000, "pioniere", 0),
                (OSPITE, "Ospite", 500, "", 1)):
            con.execute("INSERT INTO utenti(tg_id, nome, registrato, coorte, ospite) "
                        "VALUES(?,?,?,?,?)", (tg_id, nome, registrato, coorte, ospite))
        con.commit()
    stato = {str(r["tg_id"]): [r["coorte"], con.execute(
        "SELECT COUNT(*) FROM badge_utente WHERE tg_id=?", (r["tg_id"],)).fetchone()[0]]
        for r in con.execute("SELECT tg_id, coorte FROM utenti ORDER BY tg_id")}
    con.close()
    print("STATO " + json.dumps(stato))
    return 0


def avvia(fase, db):
    """Lancia un avvio in un processo nuovo: (codice d'uscita, stato, ultima riga d'errore)."""
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--figlio", fase, db],
                       capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    stato = [json.loads(x[6:]) for x in r.stdout.splitlines() if x.startswith("STATO ")]
    errore = (r.stderr.strip().splitlines() or [""])[-1] if r.returncode else ""
    return r.returncode, (stato[-1] if stato else None), errore


def main():
    print("=" * 58 + "\n  IL SERVER RIPARTE su un database con utenti\n" + "=" * 58)
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-riparte-"), "usa-e-getta.db")
    o = str(OSPITE)
    prova("il server nasce su un database vuoto, e ci entrano due utenti e un ospite",
          (0, {o: ["", 0], "111": ["", 0], "222": ["pioniere", 0]}, ""), avvia("nasce", db))
    esito, stato, errore = avvia("riparte", db)
    prova("RIPARTE sullo stesso database (le passate dell'avvio trovano i loro nomi)",
          (0, ""), (esito, errore))
    stato = stato or {}
    prova("...la passata ha dato il suo posto a chi non l'aveva (la fila dei pionieri e' chiusa: "
          "dei primi giorni), e il distintivo a chi pioniere lo era gia'",
          (["primi_giorni", False], ["pioniere", True]),
          tuple([c, n > 0] for c, n in (stato.get("111", ["", 0]), stato.get("222", ["", 0]))))
    prova("...e l'ospite, che per data sarebbe il primo di tutti, non ha posto ne' distintivi",
          ["", 0], stato.get(o))
    prova("riparte una seconda volta, e non cambia piu' niente", (0, stato, ""), avvia("riparte", db))
    print(f"\n  {casa.PASSATE} passate, {casa.FALLITE} fallite")
    return 1 if casa.FALLITE else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--figlio"]:
        sys.exit(figlio(sys.argv[2], sys.argv[3]))
    sys.exit(main())
