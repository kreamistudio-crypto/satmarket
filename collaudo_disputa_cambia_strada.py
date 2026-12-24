# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELLA DISPUTA CHE CAMBIA STRADA (14 nov 2026, cantiere
audit-dispute, dal primo audit di sicurezza).

IL CASO: un moderatore decide una disputa, il pagamento non riesce
subito, e lui ci ripensa — e' una strada VOLUTA (vedi «Una disputa
decisa resta in mano al moderatore»). Ma la prima decisione lasciava
sulla riga il suo timbro, e i giri dell'orologio seguono il timbro, non
lo stato. Due strade portavano i sats alla persona sbagliata:
  1. «al venditore» che non paga, poi «reso»: il giro pagava chi vende
     mentre chi compra rispediva l'oggetto;
  2. un rimborso rimasto a meta', poi «al venditore» con la fattura di
     chi vende scaduta: il giro rimborsava chi aveva perso.

`prove.py` (`prove_disputa_cambia_strada`) lo prova coi pezzi estratti;
qui gira la STORIA sul SERVER VERO, con un database usa-e-getta e il
nodo di cartone del banco di casa: la rotta del moderatore, le due
uscite, il giro dei sospesi e il reso fino in fondo sono quelli veri.

Le domande a cui risponde:
  1. dopo «al venditore» fallito e poi «reso», il giro non paga
     nessuno, e il reso arriva in fondo: rimborsato chi compra, UNA
     uscita sola, e fa il deposito;
  2. lo stesso a nodo muto (il timbro nasce dalla 'dispute');
  3. con un pagamento in volo il «reso» e' un 409 e nessuno sente
     parlare di restituzione;
  4. rimborso a meta', poi «al venditore» con la fattura scaduta: il
     giro paga CHI VENDE, mai chi ha perso;
  5. (24 dic 2026) decisione e pagamento nello STESSO istante, da ogni
     strada: ne passa uno solo, e l'altro lo sa. Senza decisioni
     in mezzo il pagamento, e il nuovo tentativo dopo un errore, vanno
     come sempre.

NON TOCCA NIENTE DI VERO: il modulo `config` viene sostituito PRIMA
dell'import di server (lo fa `avvio()` del banco). Nessuna rete,
nessuna chiave.

USO:  python collaudo_disputa_cambia_strada.py
"""

import asyncio
import time

import collaudo_lnbits_muto as banco
import collaudo_rimborso_meno_spese as casa
from prove import bolt11_finta

prova = banco.prova
SRV = None


def tre(oid):
    o = casa.ordine(oid)
    return (o["stato"], o["payout_stato"] or "", o["payout_verso"] or "")


def scena_reso_dopo_venditore(aid):
    print("\n── 1. «AL VENDITORE» NON PAGA, POI «RESO» ──")
    oid = casa.disputa(aid)
    casa.ESITO["venditore"] = "failed"
    casa.decidi(oid, "venditore")
    prova("al venditore, e il nodo non consegna: deciso, aspetta il giro",
          ("confirmed", "da_riprovare", "venditore"), tre(oid))
    banco.DETTO.clear()
    r = casa.decidi(oid, "reso")
    prova("il moderatore ci ripensa: «reso»", "return_pending",
          r.get("stato"))
    prova("...e il timbro di prima se ne va con la decisione di prima",
          ("return_pending", "", ""), tre(oid))
    casa.ESITO.clear()
    casa.CHIESTE.clear()
    casa.giro_sospesi()
    prova("il giro dell'orologio non paga NESSUNO a reso deciso",
          ([], "return_pending"), (casa.uscite(), tre(oid)[0]))
    # ...e il reso arriva in fondo, per la strada di sempre
    banco.come(111)
    banco.chiama(SRV.reso_spedito, oid, None, "", "",
                 corpo={"corriere": "BRT", "tracking": "RESO001"})
    banco.come(222)
    banco.chiama(SRV.reso_ricevuto, oid, "", "")
    prova("il reso arriva in fondo: rimborsato chi compra, UNA uscita, "
          "ed e' il deposito",
          ("refunded", [("compratore", casa.TOTALE)]),
          (tre(oid)[0], casa.uscite()))
    prova("...e a chi vende nessuno ha mai detto «a tuo favore» dopo il "
          "reso", False, "a tuo favore" in casa.detti_a(222))


def scena_reso_a_nodo_muto(aid):
    print("\n── 2. NODO MUTO, POI «RESO» ──")
    oid = casa.disputa(aid)
    banco.NODO["codice"] = 520
    casa.decidi(oid, "venditore")
    prova("al venditore a nodo muto: sospeso, la disputa resta aperta",
          ("dispute", "da_riprovare", "venditore"), tre(oid))
    casa.decidi(oid, "reso")
    banco.NODO["codice"] = 200
    casa.CHIESTE.clear()
    casa.giro_sospesi()
    prova("...poi «reso»: a nodo tornato il giro non paga nessuno",
          ([], ("return_pending", "", "")), (casa.uscite(), tre(oid)))


def scena_reso_in_volo(aid):
    print("\n── 3. UN PAGAMENTO IN VOLO: IL RESO ASPETTA ──")
    oid = casa.disputa(aid)
    casa.ESITO["venditore"] = "pending"
    casa.decidi(oid, "venditore")
    prova("al venditore, e il pagamento resta in volo",
          ("dispute", "in_volo", "venditore"), tre(oid))
    banco.DETTO.clear()
    casa.alza("«reso» adesso e' un 409, con le sue parole",
              lambda: casa.decidi(oid, "reso"), 409, "non sappiamo ancora")
    prova("...la riga non si muove", ("dispute", "in_volo", "venditore"),
          tre(oid))
    prova("...e nessuno ha sentito parlare di restituzione", False,
          "restituzione" in casa.detti_a(111)
          or "reso" in casa.detti_a(222).lower())
    casa.ESITO.clear()


def scena_verso_di_ieri(aid):
    print("\n── 4. RIMBORSO A META', POI «AL VENDITORE» CON LA FATTURA "
          "SCADUTA ──")
    oid = casa.disputa(aid)
    casa.ESITO["compratore"] = "failed"
    casa.decidi(oid, "rimborso")
    prova("rimborso deciso, e il nodo non consegna: aspetta il giro",
          ("refund", "da_riprovare", "compratore"), tre(oid))
    # chi vende ha in colonna una fattura di quattro giorni fa: non si
    # tenta nemmeno, quindi nessuno prende la mano e riscrive il verso
    scaduta = bolt11_finta(casa.TOTALE, 3600, int(time.time()) - 4 * 86400,
                           phash=909)
    casa.db_esegui("UPDATE ordini SET invoice_venditore=? WHERE id=?",
                   scaduta, oid)
    casa.ESITO.clear()
    casa.CHIESTE.clear()
    casa.decidi(oid, "venditore")
    prova("il moderatore ci ripensa: «al venditore», la scaduta non si "
          "tenta, e il timbro dice VENDITORE",
          ([], ("confirmed", "da_riprovare", "venditore")),
          (casa.uscite(), tre(oid)))
    casa.giro_sospesi()
    chi = sorted({c for c, _ in casa.uscite()})
    prova("il giro paga CHI VENDE, dal suo address: mai chi ha perso",
          (["venditore"], "released"), (chi, tre(oid)[0]))
    prova("...ed e' UNA uscita sola", 1, len(casa.uscite()))


def _in_mezzo(nome, gesto):
    """Alla PRIMA chiamata di SRV.<nome>, prima che risponda, succede
    `gesto`: e' il moderatore che decide mentre un pagamento cammina."""
    vera = getattr(SRV, nome)
    fatto = []

    async def con_gesto(*a, **k):
        if not fatto:
            fatto.append(1)
            await gesto()
        return await vera(*a, **k)
    setattr(SRV, nome, con_gesto)
    return lambda: setattr(SRV, nome, vera)


async def _decide(oid, esito):
    """La rotta vera del moderatore, dentro un giro gia' in corso."""
    chi, corpo = SRV.verifica_utente, SRV.leggi_json

    async def leggi(_req):
        return {"esito": esito}
    banco.come(999, admin=True)
    SRV.leggi_json = leggi
    try:
        return await SRV.risolvi_disputa(oid, None, "", "")
    except SRV.HTTPException as e:
        return e.status_code
    finally:
        SRV.verifica_utente, SRV.leggi_json = chi, corpo


def _da_riprovare(aid, esito):
    """Una disputa decisa, col pagamento non riuscito: aspetta il giro."""
    oid = casa.disputa(aid)
    chi = "venditore" if esito == "venditore" else "compratore"
    casa.ESITO[chi] = "failed"
    casa.decidi(oid, esito)
    casa.ESITO.clear()
    return oid


def _pulisci():
    casa.db_esegui("UPDATE ordini SET payout_stato='' WHERE "
                   "payout_stato='da_riprovare'")
    casa.CHIESTE.clear()
    banco.DETTO.clear()


def scena_giro_e_reso(aid):
    print("\n── 5. IL GIRO PAGA UN ORDINE, IL MODERATORE DECIDE IL "
          "SUCCESSIVO ──")
    for esito, chi, chiuso in (("venditore", "venditore", "released"),
                               ("rimborso", "compratore", "refunded")):
        _pulisci()
        a, b = _da_riprovare(aid, esito), _da_riprovare(aid, esito)
        casa.CHIESTE.clear()
        rimetti = _in_mezzo("paga_venditore", lambda: _decide(b, "reso"))
        try:
            casa.giro_sospesi()
        finally:
            rimetti()
        prova(f"«{esito}» da riprovare: il primo si paga",
              chiuso, tre(a)[0])
        prova("...il secondo, deciso «reso» intanto, NON si paga",
              ([(chi, casa.TOTALE if chi == "compratore" else
                 SRV.netto_ordine(casa.ordine(a)))],
               ("return_pending", "", "")), (casa.uscite(), tre(b)))
        casa.giro_sospesi()
        prova("...nemmeno al giro dopo", (1, "return_pending"),
              (len(casa.uscite()), tre(b)[0]))


def scena_timbro_nuovo(aid):
    print("\n── 6. LA DECISIONE NUOVA HA IL SUO TIMBRO, E RESTA ──")
    _pulisci()
    a, b = _da_riprovare(aid, "rimborso"), _da_riprovare(aid, "rimborso")
    casa.CHIESTE.clear()

    async def ci_ripensa():
        banco.NODO["codice"] = 520      # il nodo tace solo adesso
        try:
            await _decide(b, "venditore")
        finally:
            banco.NODO["codice"] = 200
    rimetti = _in_mezzo("paga_venditore", ci_ripensa)
    try:
        casa.giro_sospesi()
    finally:
        rimetti()
    prova("rimborso da riprovare, poi «al venditore» a nodo muto: il giro "
          "non rimborsa chi ha perso, e il timbro nuovo resta",
          (["compratore"], ("da_riprovare", "venditore")),
          ([c for c, _ in casa.uscite()], tre(b)[1:]))
    casa.giro_sospesi()
    prova("...e il giro dopo paga chi vende", (["compratore", "venditore"],
          "released"), ([c for c, _ in casa.uscite()], tre(b)[0]))


def _senza_metodo(aid, esito):
    """Decisa, ma chi deve ricevere non ha un modo: tocca a lui."""
    chi = 222 if esito == "venditore" else 111
    casa.db_esegui("UPDATE utenti SET ln_address='' WHERE tg_id=?", chi)
    oid = casa.disputa(aid)
    casa.decidi(oid, esito)
    casa.CHIESTE.clear()
    return oid


def _coi_metodi():
    casa.db_esegui("UPDATE utenti SET ln_address=? WHERE tg_id=222",
                   casa.A_VENDE)
    casa.db_esegui("UPDATE utenti SET ln_address=? WHERE tg_id=111",
                   casa.A_COMPRA)


def _incolla(oid, chi):
    o = casa.ordine(oid)
    sats = SRV.netto_ordine(o) if chi == 222 else SRV.importo_rimborso(o)
    b = casa.fattura("venditore" if chi == 222 else "compratore", sats)
    banco.come(chi)
    try:
        return banco.chiama(SRV.deposita_invoice, oid, None, "", "",
                            corpo={"invoice": b}).get("stato")
    except SRV.HTTPException as e:
        return e.status_code


def scena_fattura_e_reso(aid):
    print("\n── 7. LA FATTURA INCOLLATA MENTRE IL MODERATORE DECIDE ──")
    for esito, chi, chiuso in (("venditore", 222, "released"),
                               ("rimborso", 111, "refunded")):
        _pulisci()
        oid = _senza_metodo(aid, esito)
        rimetti = _in_mezzo("importo_invoice", lambda: _decide(oid, "reso"))
        try:
            r = _incolla(oid, chi)
        finally:
            rimetti()
        prova(f"«{esito}», fattura incollata e «reso» insieme: 409, nessun "
              "pagamento, vale il reso",
              (409, [], ("return_pending", "", "")),
              (r, casa.uscite(), tre(oid)))
        oid = _senza_metodo(aid, esito)
        prova("...senza decisioni in mezzo la fattura si paga come sempre",
              (chiuso, 1), (_incolla(oid, chi), len(casa.uscite())))
        _coi_metodi()


def scena_indirizzo_e_reso(aid):
    print("\n── 8. IL LIGHTNING ADDRESS SALVATO MENTRE IL MODERATORE "
          "DECIDE ──")
    for esito, chi, addr, chiuso in (
            ("venditore", 222, casa.A_VENDE, "released"),
            ("rimborso", 111, casa.A_COMPRA, "refunded")):
        _pulisci()
        a, b = _senza_metodo(aid, esito), _senza_metodo(aid, esito)
        rimetti = _in_mezzo("paga_venditore", lambda: _decide(b, "reso"))
        banco.come(chi)
        try:
            banco.chiama(SRV.salva_ln_address, None, "", "",
                         corpo={"ln_address": addr})
        finally:
            rimetti()
        prova(f"«{esito}»: il primo si paga, quello deciso «reso» no",
              (chiuso, 1, "return_pending"),
              (tre(a)[0], len(casa.uscite()), tre(b)[0]))
        _coi_metodi()


def scena_in_fila(aid):
    print("\n── 9. IN FILA SULLO STESSO ORDINE ──")
    # il pagamento e' gia' partito: il reso aspetta, e poi e' un 409
    _pulisci()
    oid = _da_riprovare(aid, "venditore")
    casa.CHIESTE.clear()
    esiti = []

    async def bussa():
        esiti.append(asyncio.ensure_future(_decide(oid, "reso")))
        await asyncio.sleep(0.05)

    async def giro():
        await SRV.riprova_pagamenti_sospesi()
        return await esiti[0]
    banco._passa_un_minuto()
    casa.db_esegui("UPDATE ordini SET payout_ultimo=0")
    rimetti = _in_mezzo("paga_venditore", bussa)
    try:
        r = asyncio.run(giro())
    finally:
        rimetti()
    prova("il pagamento e' partito prima: esce una volta, il reso e' un 409",
          (409, "released", 1), (r, tre(oid)[0], len(casa.uscite())))

    # due moderatori insieme: il primo in fila e' il reso
    for esito in ("venditore", "rimborso", "meno_spese"):
        _pulisci()
        oid = casa.disputa(aid)

        async def due():
            async with SRV._lucchetti_ordine[oid]:
                primo = asyncio.ensure_future(_decide(oid, "reso"))
                await asyncio.sleep(0.02)
                secondo = asyncio.ensure_future(_decide(oid, esito))
                await asyncio.sleep(0.02)
            return (await primo), (await secondo)
        r = asyncio.run(due())
        prova(f"«reso» e «{esito}» insieme: vale il primo, l'altro e' un 409",
              ("return_pending", 409, [], "return_pending"),
              (r[0].get("stato") if isinstance(r[0], dict) else r[0], r[1],
               casa.uscite(), tre(oid)[0]))
        prova("...e da un reso in corso si puo' ancora cambiare idea", True,
              isinstance(asyncio.run(_decide(oid, esito)), dict)
              and len(casa.uscite()) >= 1)


def scena_errore_e_ritento(aid):
    print("\n── 10. SENZA DECISIONI IN MEZZO: TUTTO COME SEMPRE ──")
    for esito, chiuso in (("venditore", "released"),
                          ("rimborso", "refunded")):
        _pulisci()
        oid = casa.disputa(aid)
        casa.decidi(oid, esito)
        prova(f"«{esito}» si paga subito, una volta", (chiuso, 1),
              (tre(oid)[0], len(casa.uscite())))
        oid = _da_riprovare(aid, esito)
        casa.CHIESTE.clear()
        casa.giro_sospesi()
        casa.giro_sospesi()
        prova("...e dopo un errore il giro lo riprende, una volta",
              (chiuso, 1), (tre(oid)[0], len(casa.uscite())))


def main():
    global SRV
    print("=" * 66)
    print("  LA DISPUTA CHE CAMBIA STRADA — il giro vero")
    print("=" * 66)
    casa.avvio()
    SRV = casa.SRV
    aid, _ = casa.semina()
    scena_reso_dopo_venditore(aid)
    scena_reso_a_nodo_muto(aid)
    scena_reso_in_volo(aid)
    scena_verso_di_ieri(aid)
    scena_giro_e_reso(aid)
    scena_timbro_nuovo(aid)
    scena_fattura_e_reso(aid)
    scena_indirizzo_e_reso(aid)
    scena_in_fila(aid)
    scena_errore_e_ritento(aid)
    print("\n" + "=" * 66)
    print(f"  {banco.PASSATE} passate, {banco.FALLITE} fallite")
    print("=" * 66)
    return 1 if banco.FALLITE else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
