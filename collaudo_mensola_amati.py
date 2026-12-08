"""I PIU' AMATI NEI POSTI LIBERI DELLA MENSOLA (8 dic 2026, cantiere
mensola-amati).

Andrea: «dato che adesso le promozioni non le abbiamo ancora
sponsorizzate [...] ha senso mettere sulla mensola i prodotti che
attualmente hanno più like», e alla proposta «Sì, okay, perfetto». Le
regole approvate: i promossi a pagamento SEMPRE davanti, i piu' amati
solo nei posti liberi; fuori 18+, esauriti e negozi in ferie; al
massimo un annuncio per venditore.

Qui il SERVER VERO gira su un database usa-e-getta e si guarda la busta
di prima pagina (`in_evidenza`): chi entra, chi resta fuori, in che
ordine, quanti, cosa non esce (l'id del venditore), e la leva spenta.
Le sentinelle sul sorgente e sul client sono in `prove_mensola_amati`.

    python collaudo_mensola_amati.py
"""
import asyncio
import os
import sys
import tempfile
import time

os.environ["PYTHONIOENCODING"] = "utf-8"

# --- il config di cartone, PRIMA dell'import del server -------------
_tmp = tempfile.mkdtemp(prefix="collaudo_mensola_amati_")
_conf = os.path.join(_tmp, "config.py")
_DB = os.path.join(_tmp, "collaudo.db").replace("\\", "/")
_RIGHE = [
    "DB = r'" + _DB + "'",
    "BOT_TOKEN = 'finto'",
    "ANTHROPIC_API_KEY = ''",
    "LNBITS_URL = 'http://127.0.0.1:1'",
    "LNBITS_INVOICE_KEY = 'INCOLLA_QUI'",
    "LNBITS_ADMIN_KEY = 'INCOLLA_QUI'",
    "ADMIN_IDS = [999]",
    "MODALITA_COLLAUDO = True",
    "COMMISSIONE_PERCENTO = 0",
    "ORE_CONFERMA = 72",
    "GIORNI_AUTO_SBLOCCO = 10",
    "MODELLO_RICERCA = 'claude-haiku-4-5-20251001'",
    "MOSTRO_RELAY = 'ws://127.0.0.1:9'",
    "MOSTRO_RELAY_SPECCHIO = 'ws://127.0.0.1:9'",
    # quattro posti: un pagato e tre amati riempiono la fila, e il quarto
    # amato in coda deve restare fuori
    "PROMO_EVIDENZA_POSTI = 4",
]
with open(_conf, "w", encoding="utf-8") as f:
    f.write(chr(10).join(_RIGHE) + chr(10))
sys.path.insert(0, _tmp)

import server  # noqa: E402

VERDI = [0]
ROSSE = [0]


def prova(che, atteso, avuto):
    ok = atteso == avuto
    VERDI[0] += ok
    ROSSE[0] += not ok
    print(("  OK   " if ok else "  ROTTO ") + che)
    if not ok:
        print(f"       atteso: {atteso!r}")
        print(f"       avuto:  {avuto!r}")


def scrivi(sql, par=()):
    con = server.db()
    con.execute(sql, par)
    con.commit()
    con.close()


def utente(tg_id):
    scrivi("INSERT OR REPLACE INTO utenti(tg_id, nome, negozio, xp, "
           "vendite_ok, acquisti_ok, registrato) VALUES(?,?,?,0,0,0,1)",
           (tg_id, f"Bottega {tg_id}", f"n{tg_id:03d}"))


def annuncio(tg, titolo, creato):
    con = server.db()
    cur = con.execute(
        "INSERT INTO annunci(venditore_id,titolo,descrizione,prezzo_sats,"
        "categoria,zona,stato,creato,consegna,quantita,valuta,condizione)"
        " VALUES(?,?,'una cosa',50000,'Altro','Pavia (PV)','attivo',?,"
        "'spedizione',1,'sats','nuovo')", (tg, titolo, creato))
    con.commit()
    con.close()
    return cur.lastrowid


def barattoli(annuncio_id, quanti, quando):
    """`quanti` persone finte (dal 5000 in su) mettono l'annuncio nel
    barattolo all'ora `quando`"""
    for k in range(quanti):
        scrivi("INSERT INTO preferiti(tg_id, annuncio_id, creato) "
               "VALUES(?,?,?)", (5000 + k, annuncio_id, quando))


def busta():
    server.verifica_utente = lambda h="", s="": {"id": 0}
    server.utente_se_autenticato = lambda h="", s="": None
    return asyncio.run(server.lista_annunci(limit=24))


def fila():
    return [(a["id"], a.get("piu_amato") is True)
            for a in busta().get("in_evidenza", [])]


def main():
    server.init_db()
    print("\n=== I PIU' AMATI SULLA MENSOLA ===\n")
    t = int(time.time())
    for tg in range(1, 12):
        utente(tg)
    pagato = annuncio(1, "Lampada promossa", t - 86400)
    stesso_del_pagato = annuncio(1, "Abat-jour amatissima", t - 86400)
    a1 = annuncio(2, "Sedia amata", t - 7200)
    a1_bis = annuncio(2, "Tavolo amato", t - 7200)
    a2 = annuncio(3, "Quadro amato", t - 7200)
    uno_solo = annuncio(4, "Vaso con un barattolo", t - 7200)
    adulti = annuncio(5, "Oggetto per adulti", t - 7200)
    vino = annuncio(6, "Vino rosso Barolo 2015", t - 7200)
    esaurito = annuncio(7, "Radio esaurita", t - 7200)
    in_ferie = annuncio(8, "Bici del negozio in ferie", t - 7200)
    a3 = annuncio(9, "Libro amato", t - 7200)
    a4 = annuncio(10, "Disco amato, ma arriva tardi", t - 7200)

    scrivi("UPDATE annunci SET evidenza_fino=?, frase_mensola=? WHERE id=?",
           (t + 5 * 86400, "Luce calda in sats", pagato))
    barattoli(stesso_del_pagato, 9, t - 50)
    barattoli(a1, 7, t - 300)
    barattoli(a1_bis, 6, t - 200)
    barattoli(a2, 5, t - 300)
    barattoli(uno_solo, 1, t - 10)
    barattoli(adulti, 8, t - 300)
    barattoli(vino, 8, t - 300)
    barattoli(esaurito, 8, t - 300)
    barattoli(in_ferie, 8, t - 300)
    barattoli(a3, 3, t - 100)          # a pari 🫙 col quarto, ma piu' recente
    barattoli(a4, 3, t - 900)
    scrivi("UPDATE annunci SET adulti=1 WHERE id=?", (adulti,))
    scrivi("UPDATE annunci SET stato='venduto', quantita=0 WHERE id=?",
           (esaurito,))
    scrivi("UPDATE utenti SET ferie_fino=? WHERE tg_id=8", (t + 10 * 86400,))

    b = busta()
    prova("il pagato davanti, poi i piu' amati in ordine di 🫙, fino ai "
          "quattro posti", [(pagato, False), (a1, True), (a2, True), (a3, True)],
          fila())
    righe = {a["id"]: a for a in b.get("in_evidenza", [])}
    prova("...l'id del venditore non esce, ne' dal pagato ne' dagli amati",
          [], [i for i, a in righe.items() if "_venditore_mensola" in a])
    prova("...il conteggio dei 🫙 c'e', per il barattolino della card",
          (7, 5, 3), tuple(righe.get(i, {}).get("barattoli") for i in (a1, a2, a3)))
    prova("...e anche un amato ha la sua frase (mai vuota)", True,
          all((righe.get(i, {}).get("frase_mensola") or "").strip()
              for i in (a1, a2, a3)))
    ids = [i for i, _ in fila()]
    prova("chi e' gia' sulla mensola pagando non rientra con un amato", False,
          stesso_del_pagato in ids)
    prova("uno per venditore: il secondo amato dello stesso resta fuori",
          False, a1_bis in ids)
    prova("con un barattolo solo non si entra", False, uno_solo in ids)
    prova("fuori i 18+: per adulti e «solo maggiorenni»", (False, False),
          (adulti in ids, vino in ids))
    prova("fuori gli esauriti e i negozi in ferie", (False, False),
          (esaurito in ids, in_ferie in ids))
    prova("a pari 🫙 vince il piu' recente nel barattolo; il quarto non ha "
          "posto", (True, False), (a3 in ids, a4 in ids))

    # la griglia: un amato non si toglie dalla vetrina
    prova("gli amati restano anche fra gli annunci della vetrina", True,
          {a1, a2, a3} <= {a["id"] for a in b.get("annunci", [])})

    # i posti: chi paga prende il posto di un amato, mai il contrario
    altro_pagato = annuncio(11, "Orologio promosso", t - 3600)
    scrivi("UPDATE annunci SET evidenza_fino=? WHERE id=?",
           (t + 3 * 86400, altro_pagato))
    f = fila()
    prova("un secondo pagato entra e l'ultimo amato esce",
          ({pagato, altro_pagato}, [a1, a2]),
          ({i for i, am in f if not am}, [i for i, am in f if am]))
    prova("...i pagati sempre davanti agli amati", [False, False, True, True],
          [am for _, am in f])
    prova("i posti a pagamento contano solo i pagati (il prezzo non si "
          "muove per gli amati)", 2,
          server.posti_evidenza(server.db(), t)[0])
    server.PROMO_EVIDENZA_POSTI = 2
    prova("fila piena di pagati: nessun amato", [False, False],
          [am for _, am in fila()])
    server.PROMO_EVIDENZA_POSTI = 4

    # la leva
    server.MENSOLA_PIU_AMATI = False
    prova("leva spenta: la mensola dei soli pagati", [False, False],
          [am for _, am in fila()])
    server.MENSOLA_PIU_AMATI = True
    scrivi("UPDATE annunci SET evidenza_fino=0 WHERE id IN (?,?)",
           (pagato, altro_pagato))
    f = fila()
    prova("nessun pagato: la mensola tutta di amati (anche chi prima era "
          "fuori perche' il venditore pagava)", True,
          bool(f) and all(am for _, am in f) and stesso_del_pagato == f[0][0])

    print(f"\n=== {VERDI[0]} verdi, {ROSSE[0]} rotte ===")
    return 1 if ROSSE[0] else 0


if __name__ == "__main__":
    sys.exit(main())
