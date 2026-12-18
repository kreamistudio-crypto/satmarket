# -*- coding: utf-8 -*-
"""
IL COLLAUDO DEL LUCCHETTO DELL'IMPORT (18 dic 2026, il fermo delle 17:45
UTC).

Dal campo: con la Spagna accesa l'import legge un annuncio col prezzo
«A convenir» («da trattare»). `float()` va in errore A META' di
`importa_venditore`, quando la connessione ha gia' scritto (le colonne,
il venditore, le lapidi) e il commit sta solo in fondo. Dal server
l'import gira in asyncio.to_thread: l'eccezione teneva viva la
connessione in un ciclo di riferimenti, CON LA SCRITTURA APERTA, fino al
passaggio del gc. Per quattro minuti ogni scrittura del server ha
aspettato 15 s e poi «database is locked», il loop era fermo, e la
sentinella ha riavviato.

QUI GIRA L'IMPORT VERO, col calco di `collaudo_turtle`: config finto
PRIMA dell'import del server, relay di cartone, nessuna foto scaricata.
Le domande:
  · un prezzo che non e' un numero (o non e' finito) salta SOLO il suo
    annuncio: l'import finisce, e l'annuncio buono accanto nasce;
  · un errore a meta' import, chiamato come lo chiama il server
    (asyncio.to_thread, eccezione presa e stampata), non lascia il
    database chiuso a chiave: subito dopo si scrive;
  · ...e non lascia mezze scritture: il venditore scritto prima
    dell'errore non resta nel database (errore PRIMA del vaglio);
  · il vaglio del server (che aspetta la moderazione sul loop fino a
    120 s) lavora a database libero: l'import ha gia' chiuso le sue
    scritture.

NESSUNA RETE.

USO:  python collaudo_import_lucchetto.py
"""

import asyncio
import os
import sqlite3
import sys
import tempfile
import time
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = IMP = None

VENDITORE = 7340077
CHIAVE = "d7" * 32
NPUB = ""


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def avvio():
    global SRV, IMP, NPUB
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo "
                         "script deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-lucchetto-"),
                      "usa-e-getta.db")
    cfg = types.ModuleType("config")
    for nome, val in (("BOT_TOKEN", "0:collaudo"),
                      ("ANTHROPIC_API_KEY", "INCOLLA_QUI"),
                      ("LNBITS_URL", "http://127.0.0.1:1"),
                      ("LNBITS_INVOICE_KEY", "INCOLLA_QUI"),
                      ("LNBITS_ADMIN_KEY", "INCOLLA_QUI"),
                      ("ADMIN_IDS", [999]), ("MODALITA_COLLAUDO", True),
                      ("COMMISSIONE_PERCENTO", 0), ("ORE_CONFERMA", 72),
                      ("GIORNI_AUTO_SBLOCCO", 10),
                      ("MODELLO_RICERCA", "claude-haiku-4-5-20251001"),
                      ("DB", db)):
        setattr(cfg, nome, val)
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    import importa_nostr
    SRV, IMP = server, importa_nostr
    NPUB = server.hex_to_npub(CHIAVE)
    IMP.RELAYS = ["wss://finto"]
    IMP.DB = db


def evento(d, prezzo, valuta="SAT"):
    tags = [["d", d], ["title", f"Annuncio {d}"], ["price", prezzo, valuta],
            ["location", "Madrid"], ["image", f"https://foto.test/{d}.jpg"]]
    return {"id": (d.encode().hex() * 64)[:64], "pubkey": CHIAVE,
            "kind": 30402, "created_at": int(time.time()),
            "content": f"Descrizione di {d}.", "tags": tags}


def importa(eventi, vaglio=None):
    IMP.interroga = lambda relay, hexkey: list(eventi)
    return IMP.importa_venditore(NPUB, VENDITORE, db=SRV.DB,
                                 cambio={"EUR": 60_000.0, "USD": 65_000.0},
                                 scarica=lambda url: None, vaglio=vaglio)


def pulisci():
    con = SRV.db()
    con.execute("DELETE FROM annunci WHERE contatto_nostr=?", (NPUB,))
    con.execute("DELETE FROM utenti WHERE tg_id=?", (VENDITORE,))
    con.commit()
    con.close()


def titoli():
    con = SRV.db()
    r = sorted(x[0] for x in con.execute(
        "SELECT titolo FROM annunci WHERE contatto_nostr=?", (NPUB,)))
    con.close()
    return r


def prezzi():
    con = SRV.db()
    r = sorted(tuple(x) for x in con.execute(
        "SELECT titolo, prezzo_sats FROM annunci WHERE contatto_nostr=?",
        (NPUB,)))
    con.close()
    return r


def si_scrive():
    """Un'altra connessione, senza pazienza: il lucchetto e' libero?"""
    con = sqlite3.connect(SRV.DB, timeout=0)
    try:
        con.execute("BEGIN IMMEDIATE")
        con.rollback()
        return True
    except sqlite3.OperationalError as e:
        return str(e)
    finally:
        con.close()


def main():
    print("=" * 58)
    print("  IL LUCCHETTO DELL'IMPORT — il fermo del 18 dic")
    print("=" * 58)
    avvio()

    print("\n[il prezzo che non e' un numero salta solo il suo annuncio]")
    for nome, grezzo in (("A convenir", "A convenir"), ("vuoto", ""),
                         ("nan", "nan"), ("inf", "inf")):
        prova(f"importo_evento: «{nome}» non e' un prezzo", None,
              IMP.importo_evento(grezzo))
    prova("importo_evento: «21000» si'", 21000.0,
          IMP.importo_evento("21000"))
    pulisci()
    try:
        esito = importa([evento("buono", "21000"),
                         evento("trattabile", "A convenir", "EUR")])
    except Exception as e:
        esito = f"{type(e).__name__}: {e}"
    prova("l'import finisce: 1 nuovo, 1 saltato", (1, 0, 1), esito)
    prova("...e l'annuncio buono e' in vetrina", ["Annuncio buono"],
          titoli())
    prova("...e il database resta scrivibile", True, si_scrive())

    print("\n[un errore a meta' import, chiamato come fa il server]")
    pulisci()

    # L'errore nasce DOPO le prime scritture e PRIMA del vaglio (che da
    # solo chiude cio' che e' scritto): `id_riflesso` gira proprio li'
    # in mezzo, su ogni evento col suo tag d.
    vero_riflesso = IMP.id_riflesso

    def riflesso_rotto(d):
        raise RuntimeError("errore a meta' import")

    async def giro():
        IMP.id_riflesso = riflesso_rotto
        try:
            await asyncio.to_thread(importa, [evento("x", "21000")])
            return "nessun errore"
        except Exception as e:
            print(f"    (stampato come dal server: {e})")
        finally:
            IMP.id_riflesso = vero_riflesso
        await asyncio.sleep(0.05)
        return si_scrive()

    prova("subito dopo l'errore il database si scrive (prima: «database "
          "is locked» fino al gc)", True, asyncio.run(giro()))
    con = SRV.db()
    n = con.execute("SELECT COUNT(*) FROM utenti WHERE tg_id=?",
                    (VENDITORE,)).fetchone()[0]
    con.close()
    prova("...e niente mezze scritture: il venditore scritto prima "
          "dell'errore non resta", 0, n)

    print("\n[il vaglio lavora a database libero]")
    # Il vaglio vero chiede la moderazione al loop e l'aspetta fino a
    # 120 s: se l'import tiene il lucchetto, il loop resta fermo sulle
    # sue scritture. Qui il vaglio guarda, da un'altra connessione,
    # se il database si scrive MENTRE lui lavora.
    pulisci()
    visto = []

    def vaglio_che_guarda(prodotti):
        visto.append(si_scrive())
        return prodotti

    importa([evento("guardato", "21000")], vaglio_che_guarda)
    prova("durante il vaglio un'altra connessione scrive (prima: il "
          "lucchetto dell'import la fermava)", [True], visto)
    prova("...e l'annuncio entra lo stesso", ["Annuncio guardato"],
          titoli())

    print("\n[le foto si scaricano a database libero]")
    # Il download va in rete: un server foto lento non deve tenere il
    # lucchetto. Lo scaricatore guarda, da un'altra connessione, se il
    # database si scrive MENTRE scarica: alla nascita e all'aggiornamento.
    pulisci()
    durante = []

    def scarica_che_guarda(url):
        durante.append(si_scrive())
        return None                    # download fallito: resta l'URL

    def importa_guardando(eventi):
        IMP.interroga = lambda relay, hexkey: list(eventi)
        return IMP.importa_venditore(NPUB, VENDITORE, db=SRV.DB,
                                     cambio={"EUR": 60_000.0},
                                     scarica=scarica_che_guarda)

    nuovo = evento("foto", "21000")
    importa_guardando([nuovo])
    prova("alla nascita: durante il download un'altra connessione scrive",
          [True], durante)
    durante.clear()
    cambiato = evento("foto", "22000")
    cambiato["id"] = "ef" * 32
    cambiato["created_at"] = nuovo["created_at"] + 60
    cambiato["tags"] = [t if t[0] != "image" else
                        ["image", "https://foto.test/foto-2.jpg"]
                        for t in cambiato["tags"]]
    importa_guardando([cambiato])
    prova("all'aggiornamento con foto nuove: idem", [True], durante)
    prova("...e l'annuncio e' uno solo, aggiornato", [("Annuncio foto",
          22000)], prezzi())

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    raise SystemExit(main())
