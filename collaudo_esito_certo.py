# -*- coding: utf-8 -*-
"""
L'ESITO CERTO DEI PAGAMENTI: I RITIRI DAL SALVADANAIO E I PRIMI SATS
(23 dic 2026, cantiere esito-certo).

Due portafogli dello stesso LNbits e dello stesso nodo, «salvadanaio» e
«cashback», credevano al solo LNbits: un suo «failed» o un suo errore HTTP
rendeva SUBITO il saldo, e il ritiro dopo pagava una seconda volta anche se
il nodo il primo l'aveva saldato. Qui LNbits e LND sono di cartone e possono
NON essere d'accordo, che e' tutto il punto:

  1. il doppio pagamento: LNbits dice no (failed, 502), il nodo ha pagato;
  2. il pagamento ancora per strada, e quello mai partito;
  3. LND muto: niente si rende, si ricontrolla, i moderatori lo sanno, e
     quando LND torna la riga si chiude da sola;
  4. LND non configurato: decide LNbits, come ieri;
  5. la stessa fattura in due ritiri: esce una volta, si scala una volta;
  6. i primi sats dopo un 502, e la riga che restava «in viaggio» per sempre;
  7. l'avviso ai moderatori «Pagamento in uscita FALLITO … i sats non sono
     usciti»: parte solo quando e' vero, per ordini e ritiri.

IL CONTO CHE VALE PER TUTTI: saldo + sats usciti dal nodo = sats versati.

NON TOCCA NIENTE DI VERO: config di cartone, database usa-e-getta, nessuna
rete, nessuna chiave.

USO:  python collaudo_esito_certo.py
"""
import asyncio
import sys

import collaudo_lnbits_muto as banco
from collaudo_altra_cassaforte import Orologio, hash_di
from prove import bolt11_finta

prova = banco.prova
VERSATI = 200_000
S = None
ORA = Orologio()
LNBITS = {}          # hash → stato, quel che LNbits ha scritto
LND = {}             # hash → stato, quel che il nodo sa
USCITI = []          # (hash, sats) dei pagamenti saldati DAL NODO
CIFRE = {}           # hash → sats
RETE = {}            # hash → msat di commissioni di rete che LNbits riporta
CHIESTE = [0]        # quante volte si e' chiesto a LNbits lo stato di un hash
# come finisce la prossima POST che paga: (codice HTTP, stato che LNbits
# scrive o None, stato che LND conosce o None)
SCENA = {"post": (201, "success", "SUCCEEDED"), "lnd": "vivo", "lnbits": "vivo"}
TUTTO_BENE = (201, "success", "SUCCEEDED")
NUMERO = [0]


class Httpx:
    class AsyncClient:
        def __init__(self, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, **kw):
            corpo = kw.get("json") or {}
            if "decode" in url:
                h = hash_di(corpo.get("data", ""))
                return banco._Risposta(200, {"amount_msat": CIFRE[h] * 1000,
                                             "payment_hash": h})
            h = hash_di(corpo.get("bolt11", ""))
            if h in LNBITS:                       # l'eco: una riga per hash
                return banco._Risposta(201, {"status": LNBITS[h]})
            if LND.get(h) in ("SUCCEEDED", "IN_FLIGHT"):
                # LND non paga due volte lo stesso hash
                LNBITS[h] = "failed"
                return banco._Risposta(201, {"status": "failed"})
            codice, scritto, nodo = SCENA["post"]
            if scritto:
                LNBITS[h] = scritto
            if nodo:
                LND[h] = nodo
            if nodo == "SUCCEEDED":
                USCITI.append((h, CIFRE[h]))
            if codice >= 300:
                return banco._Risposta(codice, {"detail": "guasto"})
            return banco._Risposta(codice, {"payment_hash": h, "status": scritto})

        async def get(self, url, **kw):
            if url.endswith("/api/v1/wallet"):
                return banco._Risposta(200, {"balance": 100_000_000_000})
            CHIESTE[0] += 1
            if SCENA["lnbits"] == "muto":
                return banco._Risposta(502, {})
            h = url.rsplit("/", 1)[-1]
            if h not in LNBITS:
                return banco._Risposta(404, {})
            # come LNbits 1.6.1: `details.fee` in msat col segno meno. A
            # pagamento riuscito e' la commissione vera; prima, o se e'
            # fallito, e' la riserva — una cifra che non e' un costo
            rete = RETE.get(h, 0)
            return banco._Risposta(200, {
                "status": LNBITS[h], "paid": LNBITS[h] == "success",
                "details": {"status": LNBITS[h],
                            "fee": -rete if isinstance(rete, int) else rete}})


async def lnd_finto(h):
    if SCENA["lnd"] != "vivo":
        return S.LND_SPENTO if SCENA["lnd"] == "spento" else S.LND_MUTO
    return LND.get(h, S.LND_ASSENTE)


def sql(q, *v):
    con = S.db()
    try:
        r = [tuple(x) for x in con.execute(q, v).fetchall()]
        con.commit()
        return r
    finally:
        con.close()


def fattura(sats):
    NUMERO[0] += 1
    b = bolt11_finta(sats, 86_400, int(ORA.time()), phash=NUMERO[0])
    CIFRE[hash_di(b)] = sats
    return b


def salda(h):
    """Il nodo salda ADESSO un pagamento che era per strada."""
    LND[h] = "SUCCEEDED"
    USCITI.append((h, CIFRE[h]))


def scena(post=TUTTO_BENE, lnd="vivo", lnbits="vivo"):
    SCENA.update(post=post, lnd=lnd, lnbits=lnbits)


def persona(tg):
    """Una persona nuova con VERSATI sats nel salvadanaio."""
    sql("INSERT OR IGNORE INTO utenti(tg_id, nome) VALUES(?,?)", tg, f"U{tg}")
    con = S.db()
    S._tabelle_salvadanaio(con)
    S._salvadanaio_movimento(con, tg, VERSATI, "versamento", f"v:{tg}")
    con.commit()
    con.close()
    USCITI.clear()
    banco.AVVISI.clear()
    banco.DETTO.clear()
    scena()
    return tg


def saldo(tg):
    con = S.db()
    try:
        return S.salvadanaio_saldo(con, tg)
    finally:
        con.close()


def conto(tg):
    """Quanto manca (o avanza) al portafoglio: zero = i conti tornano."""
    return saldo(tg) + sum(s for _, s in USCITI) - VERSATI


def ritira(tg, bolt):
    from fastapi import HTTPException
    banco.come(tg)
    try:
        return banco.chiama(S.salvadanaio_ritira, None, corpo={"invoice": bolt})["stato"]
    except HTTPException as e:
        return e.status_code


def giro(avanti=0):
    ORA.avanti += avanti
    asyncio.run(S._salvadanaio_ritiri_incerti())


def ritiri(tg):
    return [r[0] for r in sql(
        "SELECT stato FROM salvadanaio_ritiri WHERE tg_id=? ORDER BY id", tg)]


def main():
    global S
    print("=" * 58 + "\n  L'ESITO CERTO DEI PAGAMENTI\n" + "=" * 58)
    banco.avvio()
    S = banco.SRV
    S.httpx, S.time, S._chiedi_lnd = Httpx, ORA, lnd_finto
    S.SECONDI_FRA_ATTESE = 0
    for nome, valore in {"LNBITS_NODO_URL": "http://nodo.finto",
                         "LNBITS_NODO_INVOICE_KEY": "lettura-nodo",
                         "LNBITS_NODO_ADMIN_KEY": "paga-nodo",
                         "LNBITS_SALVADANAIO_ADMIN_KEY": "paga-salvadanaio",
                         "LNBITS_CASHBACK_ADMIN_KEY": "paga-cashback",
                         "SALVADANAIO_RITIRI_AL_GIORNO": 0}.items():
        setattr(S, nome, valore)
    # il canarino: un hash che LND conosce, o un «assente» non si crede
    LND["ca" * 32] = "SUCCEEDED"
    S.timbro_scrivi(S.TIMBRO_CANARINO, "ca" * 32)

    print("\n[i tre portafogli stanno sullo stesso LNbits, e quindi sullo stesso nodo]")
    prova("nodo, salvadanaio e cashback: un indirizzo solo", {"http://nodo.finto"},
          {S._chiavi_cassaforte(n).LNBITS_URL for n in ("nodo", "salvadanaio", "cashback")})

    print("\n[LNbits dice no, il nodo ha pagato: mai due volte]")
    for tg, titolo, post in (
            (501, "«failed»", (201, "failed", "SUCCEEDED")),
            (502, "un 502 senza traccia", (502, None, "SUCCEEDED")),
            (503, "un 520 con la riga «failed»", (520, "failed", "SUCCEEDED"))):
        persona(tg)
        scena(post)
        primo = ritira(tg, fattura(150_000))
        scena()
        secondo = ritira(tg, fattura(150_000))
        giro(1000)
        prova(f"{titolo}: il ritiro e' uscito, il secondo non ha saldo",
              ("uscito", 409, 50_000, 0), (primo, secondo, saldo(tg), conto(tg)))

    print("\n[il nodo dice di no anche lui: il saldo torna subito, una volta]")
    persona(504)
    scena((201, "failed", "FAILED"))
    prova("fallito davvero", ("fallito", VERSATI, 0),
          (ritira(504, fattura(150_000)), saldo(504), conto(504)))
    giro(1000)
    scena()
    prova("...e il ritiro dopo, con una fattura nuova, esce", ("uscito", 50_000, 0),
          (ritira(504, fattura(150_000)), saldo(504), conto(504)))

    print("\n[ancora per strada, o mai partito: si aspetta]")
    persona(505)
    scena((201, "failed", "IN_FLIGHT"))
    b = fattura(150_000)
    prova("LNbits dice «failed», il nodo lo tiene in volo: i sats restano scalati",
          ("incerto", 50_000, 409),
          (ritira(505, b), saldo(505), ritira(505, fattura(150_000))))
    giro(300)
    prova("...al giro e' ancora in volo", ["incerto"], ritiri(505))
    salda(hash_di(b))
    giro(300)
    prova("...arriva: chiuso, e chi l'ha chiesto lo sa", (["uscito"], 0, True),
          (ritiri(505), conto(505), "arrivato" in banco.DETTO[-1][1]))
    persona(506)
    scena((502, None, None))
    b = fattura(150_000)
    prova("502 e nessuno l'ha visto: nel primo quarto d'ora non si rende",
          ("incerto", 50_000), (ritira(506, b), saldo(506)))
    giro(300)
    prova("...dopo cinque minuti nemmeno", (["incerto"], 50_000), (ritiri(506), saldo(506)))
    giro(700)
    prova("...dopo un quarto d'ora non e' mai partito: il saldo torna",
          (["fallito"], VERSATI, 0), (ritiri(506), saldo(506), conto(506)))
    giro(100)
    prova("...una volta sola", VERSATI, saldo(506))
    scena()
    prova("...e la STESSA fattura si puo' riusare", ("uscito", 0),
          (ritira(506, b), conto(506)))

    print("\n[LND muto: niente si rende, si ricontrolla, i moderatori lo sanno]")
    persona(507)
    scena((201, "failed", "SUCCEEDED"), lnd="muto")
    prova("LNbits dice «failed» e LND tace: i sats restano scalati", ("incerto", 50_000),
          (ritira(507, fattura(150_000)), saldo(507)))
    banco.AVVISI.clear()
    giro(1000)
    prova("...prima di mezz'ora nessun avviso", (["incerto"], 0), (ritiri(507), len(banco.AVVISI)))
    giro(1000)
    giro(1000)
    prova("...dopo mezz'ora i moderatori lo sanno, una volta, e non si rende niente",
          (["incerto"], 1, 50_000), (ritiri(507), len(banco.AVVISI), saldo(507)))
    SCENA["lnd"] = "vivo"
    giro(100_000)
    prova("...LND torna, anche il giorno dopo: si chiude da solo, e giusto",
          (["uscito"], 50_000, 0), (ritiri(507), saldo(507), conto(507)))
    persona(508)
    scena((201, "failed", "FAILED"), lnd="muto")
    ritira(508, fattura(150_000))
    SCENA["lnd"] = "vivo"
    giro(200)
    prova("...e se era fallito davvero il saldo torna", (["fallito"], VERSATI),
          (ritiri(508), saldo(508)))

    print("\n[senza il macaroon di lettura decide LNbits, come ieri]")
    persona(509)
    scena((201, "failed", None), lnd="spento")
    prova("«failed» di LNbits: il saldo torna subito", ("fallito", VERSATI),
          (ritira(509, fattura(150_000)), saldo(509)))
    scena((502, None, None), lnd="spento")
    prova("un 502 invece aspetta il quarto d'ora", ("incerto", 50_000),
          (ritira(509, fattura(150_000)), saldo(509)))
    giro(1000)
    prova("...e poi torna", (["fallito", "fallito"], VERSATI), (ritiri(509), saldo(509)))

    print("\n[la stessa fattura due volte: esce una volta, si scala una volta]")
    persona(510)
    b = fattura(50_000)
    prova("gia' pagata: il secondo ritiro non parte e il saldo resta",
          ("uscito", "fallito", 150_000, 0),
          (ritira(510, b), ritira(510, b), saldo(510), conto(510)))
    scena((502, None, "IN_FLIGHT"))
    b = fattura(50_000)
    prova("ancora in viaggio: idem", ("incerto", "fallito", 100_000),
          (ritira(510, b), ritira(510, b), saldo(510)))
    salda(hash_di(b))
    giro(300)
    prova("...arriva: scalata una volta sola", (100_000, 0), (saldo(510), conto(510)))

    primi_sats()
    avviso_fallito()
    ritiri_cari()
    print("\n" + "=" * 58)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 58)
    return 1 if banco.FALLITE else 0


# ── i primi sats di $₿aratto (#55) ─────────────────────────────────────

def nasce(tg):
    ora = int(ORA.time())
    sql("INSERT OR IGNORE INTO utenti(tg_id, nome) VALUES(?,?)", tg, f"U{tg}")
    sql("INSERT INTO cashback_sbaratto(tg_id, ordine_id, acquisto_sats, sats, "
        "stato, creato, scade) VALUES(?,?,100000,1000,'da_prendere',?,?)",
        tg, tg, ora, ora + 30 * 86_400)
    USCITI.clear()
    banco.AVVISI.clear()
    banco.DETTO.clear()
    scena()


def prendi(tg, bolt=None):
    from fastapi import HTTPException
    banco.come(tg)
    try:
        return banco.chiama(S.cashback_prendi, None,
                            corpo={"invoice": bolt or fattura(1000)})["stato"]
    except HTTPException as e:
        return e.status_code


def giro_cb(avanti=0):
    ORA.avanti += avanti
    asyncio.run(S._cashback_incerti(int(ORA.time())))


def suo(tg):
    return sql("SELECT stato FROM cashback_sbaratto WHERE tg_id=?", tg)[0][0]


def primi_sats():
    con = S.db()
    S._tabella_cashback(con)
    con.commit()
    con.close()
    print("\n[i primi sats dopo un errore di LNbits]")
    nasce(601)
    scena((502, None, None))
    prova("502 senza traccia: in viaggio, non si richiede", ("incerto", 409),
          (prendi(601), prendi(601)))
    giro_cb(300)
    prova("...dopo cinque minuti ancora", "incerto", suo(601))
    giro_cb(700)
    prova("...dopo un quarto d'ora torna da prendere, e lo si dice",
          ("da_prendere", 1), (suo(601), len(banco.DETTO)))
    scena()
    prova("...e il secondo tentativo arriva, uno solo", ("preso", 1),
          (prendi(601), len(USCITI)))
    nasce(602)
    scena((201, "failed", "SUCCEEDED"))
    primo = prendi(602)
    scena()
    prova("LNbits dice «failed», il nodo ha pagato: preso, e mai due volte",
          ("preso", 409, 1), (primo, prendi(602), len(USCITI)))
    nasce(603)
    scena((201, "failed", "FAILED"))
    prova("fallito davvero: torna subito da prendere", "da_prendere", prendi(603))

    print("\n[la riga che restava «in viaggio» per sempre]")
    # La riga com'e' OGGI sul database: il primo tentativo ha preso un
    # errore ed e' tornato da prendere; il secondo, entro il quarto d'ora,
    # si e' fermato sull'hash del primo. `payout_ultimo` e' del PRIMO,
    # `chiesto_il` del secondo.
    for tg, nodo, atteso in ((604, None, "da_prendere"), (605, "SUCCEEDED", "preso")):
        nasce(tg)
        b = fattura(1000)
        h, ora = hash_di(b), int(ORA.time())
        if nodo:
            salda(h)
        sql("UPDATE cashback_sbaratto SET stato='incerto', payout_hash=?, "
            "payout_stato='da_riprovare', payout_ultimo=?, chiesto_il=? WHERE tg_id=?",
            h, ora, ora + 300, tg)
        giro_cb(1300)
        prova(f"il giro la guarda e la chiude: {atteso}", atteso, suo(tg))
    nasce(606)
    b = fattura(1000)
    h, ora = hash_di(b), int(ORA.time())
    sql("UPDATE cashback_sbaratto SET stato='incerto', payout_hash=?, "
        "payout_stato='da_riprovare', payout_ultimo=?, chiesto_il=? WHERE tg_id=606",
        h, ora, ora + 300)
    SCENA["lnd"] = "muto"
    giro_cb(2000)
    giro_cb(100)
    prova("...e con LND muto i moderatori lo sanno, una volta", ("incerto", 1),
          (suo(606), len(banco.AVVISI)))
    SCENA["lnd"] = "vivo"
    giro_cb(100)
    prova("...LND torna: si chiude", "da_prendere", suo(606))
    # il contrario: una richiesta appena fatta, con l'hash del tentativo di
    # prima ancora in colonna, il giro NON la tocca (sta per pagare)
    nasce(607)
    ora = int(ORA.time())
    sql("UPDATE cashback_sbaratto SET stato='in_corso', payout_hash=?, "
        "payout_stato='da_riprovare', payout_ultimo=?, chiesto_il=? WHERE tg_id=607",
        hash_di(fattura(1000)), ora - 2000, ora)
    giro_cb()
    prova("una richiesta appena partita non si chiude con l'hash di prima",
          "in_corso", suo(607))


# ── l'avviso «Pagamento in uscita FALLITO» ─────────────────────────────

def falliti():
    return sum("in uscita FALLITO" in a for a in banco.AVVISI)


def battito(avanti=60):
    ORA.avanti += avanti
    asyncio.run(S._avvisi_falliti_giro())
    return falliti()


def in_coda():
    return sql("SELECT COUNT(*) FROM avvisi_falliti")[0][0]


def conferma(annuncio, cassaforte="nodo"):
    """Un ordine confermato con la fattura del venditore in mano: il
    pagamento parte da qui, com'e' messa la SCENA. Torna (ordine, hash)."""
    b = fattura(50_000)
    scena_ora = dict(SCENA)
    scena()
    oid = banco.ordine_pagato(annuncio)
    sql("UPDATE ordini SET cassaforte=? WHERE id=?", cassaforte, oid)
    banco.fattura_di_ieri(oid, b)
    banco.AVVISI.clear()
    SCENA.update(scena_ora)
    banco.come(111)
    banco.chiama(S.conferma_ricezione, oid, None)
    return oid, hash_di(b)


def rimborsi():
    return sum("non riuscito</b> (pagamento #" in a for a in banco.AVVISI)


def sblocco(bolt11):
    """Lo sblocco di un banner pagato da chi non ha un Lightning address,
    con la fattura del rimborso in mano."""
    sql("INSERT OR IGNORE INTO utenti(tg_id, nome) VALUES(801,'U801')")
    sql("UPDATE utenti SET ln_address='' WHERE tg_id=801")
    sql("INSERT INTO pagamenti(tg_id, motivo, riferimento, importo_sats, "
        "stato, cassaforte, invoice_rimborso, creato) "
        "VALUES(801,'banner','',7000,'pagato','nodo',?,?)", bolt11, int(ORA.time()))
    banco.AVVISI.clear()
    return sql("SELECT MAX(id) FROM pagamenti")[0][0]


def coda_che_non_scrive():
    """Il testo del rimborso non si perde se la riga in coda manca."""
    import contextlib
    import io
    print("\n[la riga in coda manca: il testo del rimborso non si perde]")
    for titolo, nodo, attesi in (
            ("i sats non sono usciti: arrivano tutti e due", "FAILED", (1, 1)),
            ("il nodo ha pagato: non arriva niente", "SUCCEEDED", (0, 0))):
        pid = sblocco(fattura(7_000))
        scena((201, "failed", nodo))
        sql("CREATE TRIGGER disco BEFORE INSERT ON avvisi_falliti BEGIN "
            "SELECT RAISE(ABORT, 'disco pieno'); END")
        detto = io.StringIO()
        with contextlib.redirect_stdout(detto):
            asyncio.run(S._rimborsa_sblocco(pid, 999))
            battito()
        prova("il database non prende la riga: resta scritto nel journal, e "
              "nessuno dice che i sats non sono usciti", (True, 0, 0),
              (f"non scritto in coda per pagamenti#{pid} " in detto.getvalue(),
               falliti(), rimborsi()))
        sql("DROP TRIGGER disco")
        prova(f"...il battito dopo la scrive; {titolo}", attesi,
              (battito(), rimborsi()))
        prova("...una volta sola", (attesi, 0), ((battito(), rimborsi()), in_coda()))
    # il giro e' gia' passato quando arriva il secondo testo
    for nodo, attesi in (("FAILED", (1, 1)), ("SUCCEEDED", (0, 0))):
        banco.AVVISI.clear()
        h = hash_di(fattura(7_000))
        LNBITS[h], LND[h] = "failed", nodo
        t = {"etichetta": "una prova", "hash": h}
        S._avviso_fallito_in_coda(t, 7_000, h, "nodo")
        battito()
        asyncio.run(S._avvisa_admin_quando_certo(t, "non riuscito</b> (pagamento #0)"))
        prova(f"il giro era gia' passato (nodo {nodo}): si riverifica, e il "
              "«FALLITO» non si ripete", (attesi, 0), ((battito(), rimborsi()), in_coda()))
    # il secondo testo arriva MENTRE il giro chiede al nodo
    banco.AVVISI.clear()
    h = hash_di(fattura(7_000))
    LNBITS[h], LND[h] = "failed", "FAILED"
    t = {"etichetta": "una prova", "hash": h}
    S._avviso_fallito_in_coda(t, 7_000, h, "nodo")

    async def lento(x):
        S._chiedi_lnd = lnd_finto
        await S._avvisa_admin_quando_certo(t, "non riuscito</b> (pagamento #0)")
        return await lnd_finto(x)
    S._chiedi_lnd = lento
    prova("arriva mentre il giro chiede al nodo: parte anche lui", (1, 1, 0),
          (battito(), rimborsi(), in_coda()))
    S._chiedi_lnd = lnd_finto


def avviso_fallito():
    print("\n[l'avviso «FALLITO»: solo quando i sats non sono usciti davvero]")
    sql("DELETE FROM avvisi_falliti")
    cosa = banco.semina()[0]
    for titolo, post in (("«failed»", (201, "failed", "SUCCEEDED")),
                         ("un 502", (502, None, "SUCCEEDED"))):
        scena(post)
        oid, h = conferma(cosa)
        prova(f"{titolo} di LNbits e il nodo ha pagato: l'avviso non parte mai",
              (1, 0, 0, 0, 0),
              (sum(x == h for x, _ in USCITI), falliti(), battito(), battito(2000),
               in_coda()))
    scena((201, "failed", "FAILED"))
    oid, h = conferma(cosa)
    prova("il nodo dice di no anche lui: parte al battito dopo, una volta sola",
          (0, 1, 1, 0), (falliti(), battito(), battito(), in_coda()))
    a = banco.AVVISI[-1]
    prova("...con le parole di sempre: l'ordine, la cifra, l'hash", True,
          all(x in a for x in (f"#{oid}", "50.000 sats", "I sats <b>non sono usciti</b>",
                               h, "Ne serve una <b>nuova</b>")))
    scena((201, "failed", "IN_FLIGHT"))
    _, h = conferma(cosa)
    prova("ancora per strada: si aspetta", (0, 0, 1), (battito(), battito(2000), in_coda()))
    salda(h)
    prova("...arriva: niente avviso", (0, 0), (battito(), in_coda()))
    scena((502, None, None))
    conferma(cosa)
    prova("un 502 che nessuno ha visto: parte solo dopo il quarto d'ora",
          (0, 0, 1), (battito(), battito(600), battito(300)))
    scena((201, "failed", "FAILED"), lnd="muto")
    conferma(cosa)
    prova("LND muto: si aspetta", (0, 1), (battito(3000), in_coda()))
    SCENA["lnd"] = "vivo"
    prova("...LND torna e dice di no: parte", (1, 0), (battito(), in_coda()))
    scena((201, "failed", "FAILED"), lnd="muto")
    oid, _ = conferma(cosa)
    SCENA["lnd"] = "vivo"
    sql("UPDATE ordini SET payout_stato='uscito' WHERE id=?", oid)
    prova("intanto l'ordine risulta pagato: niente avviso", (0, 0), (battito(), in_coda()))
    scena((201, "failed", "FAILED"), lnd="muto")
    oid, _ = conferma(cosa)
    SCENA["lnd"] = "vivo"
    ORA.avanti += 60
    sql("INSERT INTO payout_tentati(tabella, riga_id, hash, quando) "
        "VALUES('ordini',?,'piu-nuovo',?)", oid, int(ORA.time()))
    prova("intanto c'e' un tentativo piu' nuovo: parla lui", (0, 0), (battito(), in_coda()))
    scena((201, "failed", None))
    conferma(cosa, "saas")
    prova("la cassaforte senza un LND da sentire: vale LNbits, come ieri", 1, battito())
    scena((201, "failed", "IN_FLIGHT"))
    conferma(cosa)
    prova("mai una risposta: dopo una settimana si lascia andare", (0, 0),
          (battito(8 * 86_400), in_coda()))

    print("\n[...e il «Rimborso … non riuscito» di uno sblocco]")
    for titolo, post, attesi in (
            ("LNbits dice no, il nodo ha pagato: nessuno dei due avvisi",
             (201, "failed", "SUCCEEDED"), ((0, 0), (0, 0))),
            ("il nodo dice di no anche lui: partono insieme, a verifica fatta",
             (201, "failed", "FAILED"), ((0, 0), (1, 1)))):
        pid = sblocco(fattura(7_000))
        scena(post)
        asyncio.run(S._rimborsa_sblocco(pid, 999))
        prima = (falliti(), rimborsi())
        battito()
        prova(titolo, attesi, (prima, (falliti(), rimborsi())))
        prova("...una volta sola", (attesi[1], 0),
              ((battito(), rimborsi()), in_coda()))
    a = banco.AVVISI[-1]
    prova("...con le parole di sempre", True,
          all(x in a for x in (f"(pagamento #{pid}, 7.000 sats)",
                               "i sats non sono usciti", "Serve una invoice")))
    pid = sblocco("")
    asyncio.run(S._rimborsa_sblocco(pid, 999))
    prova("niente e' stato tentato: non c'e' da verificare, si dice subito",
          (0, 1, 0), (falliti(), rimborsi(), in_coda()))
    pid = sblocco(fattura(7_000))
    scena((502, None, None))
    asyncio.run(S._rimborsa_sblocco(pid, 999))
    battito(300)
    prova("un 502 che nessuno ha visto: dopo il quarto d'ora", (0, 1),
          (rimborsi(), (battito(700), rimborsi())[1]))

    coda_che_non_scrive()

    print("\n[...e per i ritiri dal salvadanaio]")
    persona(701)
    scena((201, "failed", "SUCCEEDED"))
    prova("LNbits dice no, il nodo ha pagato: nessun avviso", ("uscito", 0, 0),
          (ritira(701, fattura(50_000)), battito(), battito(2000)))
    scena((201, "failed", "FAILED"))
    ritira(701, fattura(50_000))
    # il battito vero: gira anche se non c'e' nessun ordine da guardare
    S.BATTITO_PAGAMENTI_S, S._pagamenti_da_guardare = 0.01, lambda: False
    S._swap_auto_da_guardare = lambda: False

    async def poco():
        try:
            await asyncio.wait_for(S.orologio_pagamenti(), timeout=0.5)
        except asyncio.TimeoutError:
            pass
    asyncio.run(poco())
    prova("fallito davvero: lo manda l'orologio dei pagamenti, una volta", (1, 0),
          (falliti(), in_coda()))


# ── i ritiri cari: ai moderatori il costo di rete (#88) ─────────────

def caro(tg, sats, rete_sats, post=TUTTO_BENE):
    """Un ritiro di `sats` che alla rete e' costato `rete_sats`."""
    b = fattura(sats)
    RETE[hash_di(b)] = (rete_sats * 1000 if isinstance(rete_sats, int)
                        else rete_sats)
    scena(post)
    esito = ritira(tg, b)
    scena()
    return esito


def cari(avanti=0, riavvio=False):
    """Un giro dell'avviso: torna quanti «Ritiri cari» sono arrivati IN
    TUTTO ai moderatori da quando e' nata la persona."""
    ORA.avanti += avanti
    if riavvio:
        S._salvadanaio_rete_msat.clear()
        S._salvadanaio_rete_chiesto.clear()
    asyncio.run(S._salvadanaio_avviso_ritiri_cari())
    return sum("Ritiri cari" in a for a in banco.AVVISI)


def ritiri_cari():
    print("\n[i ritiri cari: i moderatori sanno quanto costano di rete]")
    persona(801)
    caro(801, 100_000, 100)
    prova("un ritiro che costa lo 0,1%: nessun avviso", 0, cari())
    persona(802)
    caro(802, 20_000, 200)
    prova("piccolo e caro (20.000 sats, 200 di rete): nessun avviso", 0, cari())
    persona(803)
    prova("150.000 sats con 1.500 di rete: UN avviso, e il ritiro e' uscito",
          ("uscito", 1, 50_000, 0),
          (caro(803, 150_000, 1_500), cari(), saldo(803), conto(803)))
    prova("...col testo approvato, intero", [
        "🐷 <b>Ritiri cari dal salvadanaio:</b> in 24 ore U803 (tg 803) ci è "
        "costato <b>1.500 sats</b> di commissioni di rete su 150.000 ritirati "
        "(1,0%). Di solito è meno dello 0,5%. Non è stato fermato niente. Per "
        "toglierlo: <code>/salvadanaio togli 803</code> (non versa e non vende "
        "più, i suoi sats li ritira sempre)."],
        [a for a in banco.AVVISI if "Ritiri cari" in a])
    prova("il giro dopo non lo ripete, nemmeno dopo un riavvio", (1, 1),
          (cari(60), cari(60, riavvio=True)))
    persona(804)
    caro(804, 100_000, 1_000)
    prova("il giorno dopo, un altro ritiro caro: un avviso nuovo", (1, 2),
          (cari(), (cari(25 * 3600), caro(804, 100_000, 1_000), cari())[2]))
    persona(805)
    caro(805, 60_000, 400)
    caro(805, 60_000, 400)
    prova("tre ritiri da 400 sats di rete: l'avviso al terzo", (0, 1),
          (cari(), (caro(805, 60_000, 400), cari())[1]))
    persona(806)
    caro(806, 150_000, 1_500)
    scena(lnbits="muto")
    muto = (cari(), cari(60))
    # dopo un riavvio i ritiri da chiedere sono tanti: a LNbits muta se ne
    # chiede UNO per giro, che il giro del salvadanaio non aspetta dieci volte
    prima = CHIESTE[0]
    cari(60, riavvio=True)
    una = CHIESTE[0] - prima
    scena()
    prova("LNbits non risponde: niente avviso e niente guasto; appena torna, parte",
          ((0, 0), 1), (muto, cari(60)))
    prova("...e a LNbits muta si fa una domanda sola per giro", 1, una)
    persona(807)
    prova("LNbits dice «failed» e il nodo ha pagato: il costo non si sa, si tace",
          ("uscito", 0), (caro(807, 150_000, 1_500, (201, "failed", "SUCCEEDED")),
                          cari()))
    persona(809)
    con = S.db()
    S._salvadanaio_movimento(con, 809, 200_000, "versamento", "v2:809")
    con.commit()
    con.close()
    prova("tanti sats di rete ma su un ritiro grosso (0,4%): nessun avviso", 0,
          (caro(809, 300_000, 1_200), cari())[1])
    persona(810)
    prova("LNbits risponde con una cifra che non si legge: si tace, senza guasti",
          0, (caro(810, 150_000, "boh"), cari())[1])
    persona(808)
    caro(808, 150_000, 1_500)
    S.SALVADANAIO_RITIRI_CARI_SATS = 0
    spento = cari()
    S.SALVADANAIO_RITIRI_CARI_SATS = 1000
    prova("la soglia a 0 spegne l'avviso; riaccesa, parte", (0, 1), (spento, cari()))


if __name__ == "__main__":
    sys.exit(main())
