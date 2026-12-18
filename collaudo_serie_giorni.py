# -*- coding: utf-8 -*-
"""
IL COLLAUDO DELLA SERIE DEI GIORNI 🔥 (17 nov 2026, cantiere
serie-giorni).

Nel Profilo ognuno vede quanti giorni DI FILA ha aperto Barattolo, e il
suo record. Non da' XP ne' premi; gli altri la vedono solo nella
classifica dei giorni di fila (punto 8), mai sul profilo pubblico. Qui il
server VERO, per HTTP con la TestClient e l'identita' di collaudo
nell'header, e un orologio finto che il collaudo sposta:
  1) la migrazione: un database di ieri, senza la tabella, si apre e la
     prima apertura conta 1;
  2) /api/me timbra una volta al giorno: la seconda apertura non e'
     «nuova», il giorno dopo si sale, un giorno saltato riparte da 1 col
     record che resta;
  3) il giorno e' quello ITALIANO: mezz'ora dopo la mezzanotte di Roma
     conta gia', anche se a Greenwich e' ancora ieri;
  4) la rotta del ritorno in primo piano (`POST /api/me/serie`): lo
     stesso giudice, e non si lascia dire il giorno dal client;
  5) e' SOLO di chi la fa: il negozio pubblico non la porta, e la serie
     di uno non tocca quella di un altro;
  6) la fusione di due account (la funzione vera, `esegui_fusione`) e la
     cancellazione dell'account (`esegui_cancellazione`);
  7) a leva spenta: niente chiave, niente timbro, la rotta risponde 404;
  8) LA CLASSIFICA (17 nov sera, cantiere serie-classifica): `GET
     /api/serie/classifica` vuole l'identita', mette in fila le serie
     VIVE dal secondo giorno, non timbra, non manda id, e chi accende
     «Non mostrarmi in classifica» (la rotta vera) ne esce subito.
     8b) (18 dic 2026, streak-moderatori) al moderatore le righe portano
     l'id; la scheda `GET /api/admin/utenti/{id}/scheda` e' solo sua; il
     segno ⚠️ si propone anche senza un blocco P2P e lo conferma un
     SECONDO moderatore. 8c) il ban: 403 «Account sospeso» da subito,
     i suoi ordini aperti messi in disputa dai moderatori,
     annunci fuori vetrina e di nuovo dentro col ban tolto.

NON TOCCA NIENTE DI VERO: il `config` finto si installa PRIMA
dell'import di server, il database e' usa-e-getta, nessuna rete.

USO:  python collaudo_serie_giorni.py
"""

import calendar
import os
import sqlite3
import sys
import tempfile
import types

QUI = os.path.dirname(os.path.abspath(__file__))
PASSATE = FALLITE = 0
SRV = None
OROLOGIO = [0]      # l'istante (epoch UTC) che il timbro crede sia adesso
TIMBRI = []         # ogni chiamata al timbro vero: (tg_id, istante)

ANNA, BRUNO, CARLA = 111, 222, 333
NOSTR = -4242       # un account entrato con Nostr, da fondere in CARLA


def prova(nome, atteso, avuto):
    global PASSATE, FALLITE
    if atteso == avuto:
        PASSATE += 1
        print(f"  ✓ {nome}")
    else:
        FALLITE += 1
        print(f"  ✗ {nome}\n      atteso: {atteso!r}"
              f"\n      avuto:  {avuto!r}")


def alle(giorno, ora=12, minuti=0, mese=11):
    """Sposta l'orologio a un istante UTC del 2026."""
    OROLOGIO[0] = calendar.timegm((2026, mese, giorno, ora, minuti, 0))


def avvio():
    """Il database di IERI prima dell'import: l'anagrafe com'e' in
    produzione oggi non ha `serie_giorni`. Qui basta un file vuoto con
    una tabella qualunque: l'avvio del server deve far nascere la sua."""
    global SRV
    if "server" in sys.modules:
        raise SystemExit("⚠️  server e' gia' importato: questo script "
                         "deve installare il suo config PRIMA.")
    db = os.path.join(tempfile.mkdtemp(prefix="barattolo-serie-"),
                      "usa-e-getta.db")
    vecchio = sqlite3.connect(db)
    vecchio.execute("CREATE TABLE segnaposto(x INTEGER)")
    vecchio.commit()
    vecchio.close()
    cfg = types.ModuleType("config")
    cfg.BOT_TOKEN = "0:collaudo"
    cfg.ANTHROPIC_API_KEY = "INCOLLA_QUI"
    cfg.LNBITS_URL = "http://127.0.0.1:1"
    cfg.LNBITS_INVOICE_KEY = "INCOLLA_QUI"
    cfg.LNBITS_ADMIN_KEY = "INCOLLA_QUI"
    cfg.ADMIN_IDS = [999, 998]   # due moderatori: il segno vuole il secondo
    cfg.MODALITA_COLLAUDO = True
    cfg.COMMISSIONE_PERCENTO = 0
    cfg.PROTEZIONE_PERCENTO = 0
    cfg.ORE_CONFERMA = 72
    cfg.GIORNI_AUTO_SBLOCCO = 10
    cfg.MODELLO_RICERCA = "claude-haiku-4-5-20251001"
    cfg.DB = db
    sys.modules["config"] = cfg
    sys.path.insert(0, QUI)
    os.chdir(QUI)
    import server
    SRV = server

    async def zitto(*a, **k):
        return None

    for nome in ("notifica", "notifica_admin", "annuncio_su_nostr",
                 "premia_distintivi", "premia_xp", "aggiorna_profilo_social",
                 "premia_reputazione_nostr"):
        if hasattr(server, nome):
            setattr(server, nome, zitto)
    # L'OROLOGIO FINTO: il timbro vero, con l'istante che dice il
    # collaudo. Le due porte (/api/me e la rotta del ritorno) lo chiamano
    # per nome, quindi basta cambiare il nome nel modulo.
    vero = server.timbra_serie

    def timbro_con_orologio(con, tg_id, adesso=None):
        TIMBRI.append((tg_id, OROLOGIO[0]))
        return vero(con, tg_id, OROLOGIO[0])

    server.timbra_serie = timbro_con_orologio
    # ...e la classifica guarda lo stesso orologio
    vera = server.serie_classifica
    # (18 dic 2026, streak-moderatori) la rotta passa anche `moderatore`
    server.serie_classifica = lambda con, io, adesso=None, **k: vera(con, io, OROLOGIO[0], **k)
    return db


def chi(tg_id):
    return {"X-Tg-Init-Data": f"collaudo:{tg_id}:Utente{tg_id}"}


def riga(tg_id):
    con = SRV.db()
    r = con.execute("SELECT giorni, record, ultimo FROM serie_giorni "
                    "WHERE tg_id=?", (tg_id,)).fetchone()
    con.close()
    return tuple(r) if r else None


def main():
    db = avvio()
    from fastapi.testclient import TestClient
    c = TestClient(SRV.app)
    me = lambda t: c.get("/api/me", headers=chi(t)).json()
    serie = lambda t: me(t).get("serie")
    corta = lambda s: (s["giorni"], s["record"], s["nuova"]) if s else None

    # ------------------------------------------------------------------
    print("\n[1) la migrazione: il database di ieri]")
    con = sqlite3.connect(db)
    prova("la tabella e' nata all'avvio, vuota", 0,
          con.execute("SELECT COUNT(*) FROM serie_giorni").fetchone()[0])
    con.close()
    prova("la leva e' accesa di serie (il config non la nomina)", True,
          SRV.SERIE_GIORNI_ATTIVA)

    # ------------------------------------------------------------------
    print("\n[2) /api/me timbra una volta al giorno]")
    alle(16)                         # lunedi' 16 nov 2026, mezzogiorno UTC
    me(ANNA)                         # la prima apertura crea l'utente
    s = serie(ANNA)
    prova("dopo la prima apertura: 1 giorno, record 1", (1, 1),
          (s["giorni"], s["record"]))
    prova("la busta dice il giorno italiano, che e' lunedi', e le tappe",
          ("2026-11-16", 0, [7, 30, 100, 365], True),
          (s["oggi"], s["feriale"], s["tappe"], s["oggi_contato"]))
    prova("un'altra apertura lo stesso giorno non e' nuova e non sale",
          (1, 1, False), corta(serie(ANNA)))
    prova("la riga in tabella: una, col giorno italiano", (1, 1, "2026-11-16"),
          riga(ANNA))
    alle(17)
    prova("il giorno dopo: 2 di fila, ed e' nuova UNA volta",
          [(2, 2, True), (2, 2, False)], [corta(serie(ANNA)), corta(serie(ANNA))])
    for g in (18, 19, 20):
        alle(g)
        me(ANNA)
    prova("cinque giorni di fila", (5, 5, "2026-11-20"), riga(ANNA))
    alle(23)
    prova("due giorni senza aprire: riparte da 1, IL RECORD RESTA 5",
          (1, 5, True), corta(serie(ANNA)))
    alle(24)
    prova("...e da li' si risale, sotto il record", (2, 5, True),
          corta(serie(ANNA)))

    # ------------------------------------------------------------------
    print("\n[3) il giorno e' quello italiano]")
    alle(24, 22, 59)                 # le 23:59 a Roma
    prova("alle 23:59 di Roma e' ancora martedi' 24", (2, 5, False),
          corta(serie(ANNA)))
    alle(24, 23, 30)                 # le 00:30 a Roma, ancora il 24 a Greenwich
    s = serie(ANNA)
    prova("alle 00:30 di Roma e' gia' mercoledi' 25: conta",
          (3, True, "2026-11-25", 2),
          (s["giorni"], s["nuova"], s["oggi"], s["feriale"]))
    alle(25, 22, 0)
    prova("...e per tutto il 25 italiano non conta di nuovo", (3, 5, False),
          corta(serie(ANNA)))
    # l'estate: due ore avanti. Bruno apre il 10 luglio alle 21:30 UTC
    # (le 23:30 a Roma) e poi alle 22:30 UTC (le 00:30 dell'11)
    alle(10, 21, 30, mese=7)
    me(BRUNO)
    prova("d'estate, alle 23:30 di Roma: 1", (1, 1), corta(serie(BRUNO))[:2])
    alle(10, 22, 30, mese=7)
    prova("...e un'ora dopo e' gia' l'11 luglio: 2 di fila", (2, 2, True),
          corta(serie(BRUNO)))

    # ------------------------------------------------------------------
    print("\n[4) la rotta del ritorno in primo piano]")
    alle(26)
    r = c.post("/api/me/serie", headers=chi(ANNA))
    prova("a giorno cambiato conta, con la stessa busta di /api/me",
          (200, (4, 5, True), "2026-11-26"),
          (r.status_code, corta(r.json().get("serie")),
           r.json().get("serie", {}).get("oggi")))
    prova("...bussare ancora non conta due volte", (4, 5, False),
          corta(c.post("/api/me/serie", headers=chi(ANNA)).json()["serie"]))
    r = c.post("/api/me/serie", headers=chi(ANNA),
               json={"giorni": 999, "record": 999, "oggi": "2030-01-01",
                     "adesso": 9999999999})
    prova("...e quel che dichiara il client non conta niente", (4, 5, False),
          corta(r.json()["serie"]))
    prova("senza identita' non si passa", True,
          c.post("/api/me/serie").status_code in (401, 403))
    prova("in GET la rotta non c'e' (scrive: e' una POST)", 405,
          c.get("/api/me/serie", headers=chi(ANNA)).status_code)

    # ------------------------------------------------------------------
    print("\n[5) e' solo di chi la fa]")
    prova("la serie di Anna non ha toccato quella di Bruno", (2, 2, "2026-07-11"),
          riga(BRUNO))
    con = SRV.db()
    negozio = con.execute("SELECT negozio FROM utenti WHERE tg_id=?",
                          (ANNA,)).fetchone()[0]
    con.close()
    pubblico = c.get(f"/api/negozio/{negozio}", headers=chi(BRUNO))
    prova("il negozio pubblico di Anna risponde...", 200, pubblico.status_code)
    prova("...e della serie non dice niente", False,
          "serie" in pubblico.text or "record" in pubblico.text)

    # ------------------------------------------------------------------
    print("\n[6) la fusione e la cancellazione, con le funzioni vere]")
    alle(26)
    me(CARLA)                                    # Carla: 1 giorno, oggi
    con = SRV.db()
    con.execute("INSERT INTO utenti(tg_id, nome, negozio, registrato, "
                "npub_accesso, npub) VALUES(?, 'Nostr', 'negnostr', 1, ?, ?)",
                (NOSTR, "npub1collaudo", "npub1collaudo"))
    con.execute("INSERT INTO serie_giorni VALUES(?, 8, 21, '2026-11-26')",
                (NOSTR,))
    con.commit()
    con.close()
    esito = SRV.esegui_fusione(CARLA, NOSTR)
    prova("la fusione va in porto", False, isinstance(esito, str))
    prova("resta UNA riga: la serie piu' lunga delle due e il record piu' alto",
          [(8, 21, "2026-11-26"), None], [riga(CARLA), riga(NOSTR)])
    prova("...e il Profilo di Carla la mostra", (8, 21, False),
          corta(serie(CARLA)))
    SRV.esegui_cancellazione(BRUNO)
    prova("l'account cancellato porta via la sua riga", None, riga(BRUNO))

    # ------------------------------------------------------------------
    print("\n[8) la classifica dei giorni di fila]")
    DINO = 444
    alle(26)
    timbri, righe_prima = len(TIMBRI), (riga(ANNA), riga(CARLA))
    cl = lambda t: c.get("/api/serie/classifica", headers=chi(t))
    r = cl(ANNA)
    d = r.json()
    prova("risponde a chi e' entrato: Carla (8) prima, Anna (4) seconda e "
          "segnata come «io»",
          (200, [(1, 8, False), (2, 4, True)], 2, None, False, 2),
          (r.status_code,
           [(v["posizione"], v["giorni"], v["io"]) for v in d["voci"]],
           d["totale"], d["mia"], d["nascosto"], d["minimo"]))
    prova("i campi di una riga sono cinque: l'id non esce",
          {"posizione", "nome", "avatar", "giorni", "io"}, set(d["voci"][0]))
    prova("il nome e' quello dell'anagrafe", True,
          all(isinstance(v["nome"], str) and v["nome"] for v in d["voci"]))
    prova("senza identita' non si guarda", True,
          c.get("/api/serie/classifica").status_code in (401, 403))
    # 8b) I MODERATORI (18 dic 2026, cantiere streak-moderatori): a loro
    # la classifica porta l'id, e da li' la scheda e il segno ⚠️ — dal 18
    # dic anche senza un blocco nel P2P, sempre con un SECONDO moderatore
    d = cl(999).json()
    prova("al moderatore ogni riga porta l'id, come testo",
          [str(CARLA), str(ANNA)], [v.get("id") for v in d["voci"]])
    prova("...a chi non lo e', mai", [False, False],
          ["id" in v for v in cl(ANNA).json()["voci"]])
    sc = lambda t, quale: c.get(f"/api/admin/utenti/{quale}/scheda", headers=chi(t))
    prova("la scheda e' solo dei moderatori", (403, 404),
          (sc(ANNA, CARLA).status_code, sc(999, 123456).status_code))
    r = sc(999, CARLA)
    d = r.json()
    prova("la scheda dice chi e' e i suoi giorni di fila, senza segno e "
          "senza blocchi", (200, str(CARLA), 8, 21, 0, None, 0),
          (r.status_code, d["id"], d["serie_giorni"], d["serie_record"],
           d["blocchi_p2p"], d["segno"], d["blocchi_min"]))
    segna = lambda t, azione, motivo="": c.post(
        f"/api/admin/segnalati/{CARLA}", headers=chi(t),
        json={"azione": azione, "motivo": motivo})
    r = segna(999, "proponi", "si spaccia per Alan, chiede sats in privato")
    prova("il segno si propone anche a chi nessuno ha bloccato nel P2P",
          (200, "proposto"), (r.status_code, sc(999, CARLA).json()["segno"]["stato"]))
    prova("...ma chi l'ha proposto non lo conferma", 403,
          segna(999, "conferma").status_code)
    prova("...lo conferma un altro moderatore, e la scheda lo dice",
          (200, "attivo"), (segna(998, "conferma").status_code,
                            sc(998, CARLA).json()["segno"]["stato"]))
    prova("togliendolo la scheda torna pulita", (200, None),
          (segna(999, "togli").status_code, sc(999, CARLA).json()["segno"]))
    # 8c) IL BAN (18 dic 2026, cantiere streak-ban): Carla non entra piu',
    # il suo annuncio esce dalla vetrina, nasce il segno; tolto il ban
    # rientra e l'annuncio torna
    con = SRV.db()
    lampada = con.execute("INSERT INTO annunci(venditore_id, titolo, stato, creato) "
                          "VALUES(?, 'Lampada', 'attivo', 1)", (CARLA,)).lastrowid
    # (cure della revisione) un annuncio in revisione e un'asta viva con
    # la puntata salda di Anna: il ban scioglie l'asta e la rimborsa
    in_rev = con.execute("INSERT INTO annunci(venditore_id, titolo, stato, creato) "
                         "VALUES(?, 'Sedia', 'revisione', 1)", (CARLA,)).lastrowid
    asta = con.execute("INSERT INTO annunci(venditore_id, titolo, stato, creato, "
                       "asta_base_sats, asta_scadenza) VALUES(?, 'Orologio', "
                       "'attivo', 1, 1000, 9999999999)", (CARLA,)).lastrowid
    con.execute("INSERT INTO puntate(annuncio_id, tg_id, venditore_id, offerto_sats, "
                "versato_sats, stato, creato, aggiornato) VALUES(?,?,?,1000,1000,"
                "'attiva',1,1)", (asta, ANNA, CARLA))
    con.commit()
    pagati = []

    async def _paga_finto(rid):
        pagati.append(rid)
        return {}
    paga_vero, SRV._paga_rimborso = SRV._paga_rimborso, _paga_finto
    stato_ann = lambda i=lampada: con.execute("SELECT stato FROM annunci WHERE "
                                              "id=?", (i,)).fetchone()[0]
    ban = lambda t, azione, motivo="": c.post(
        f"/api/admin/banditi/{CARLA}", headers=chi(t),
        json={"azione": azione, "motivo": motivo})
    prova("il ban e' solo dei moderatori, e lo staff non si banna", (403, 400),
          (ban(ANNA, "banna", "motivo abbastanza lungo").status_code,
           c.post("/api/admin/banditi/998", headers=chi(999),
                  json={"azione": "banna", "motivo": "motivo abbastanza lungo"}).status_code))
    r = ban(999, "banna", "si spaccia per Alan, chiede sats in privato")
    prova("il ban: 3 annunci fuori vetrina (anche quello in revisione e "
          "l'asta), segno proposto", (200, 3, "proposto", "nascosto", "nascosto"),
          (r.status_code, r.json().get("annunci"), r.json().get("segno"),
           stato_ann(), stato_ann(in_rev)))
    rmb = con.execute("SELECT id, tg_id, importo_sats, stato FROM rimborsi_asta "
                      "WHERE annuncio_id=?", (asta,)).fetchall()
    prova("...l'asta si e' sciolta: la puntata salda di Anna in «Da "
          "riscuotere» e pagata dopo il commit, l'asta azzerata",
          ([(ANNA, 1000, "da_riscuotere")], [rmb[0][0]] if rmb else None, 0, "chiusa"),
          ([(x[1], x[2], x[3]) for x in rmb], pagati,
           con.execute("SELECT asta_base_sats FROM annunci WHERE id=?", (asta,)).fetchone()[0],
           con.execute("SELECT stato FROM puntate WHERE annuncio_id=?", (asta,)).fetchone()[0]))
    SRV._paga_rimborso = paga_vero
    r = c.get("/api/me", headers=chi(CARLA))
    prova("...e da SUBITO Carla non entra: 403 con la frase del ban",
          (403, "⛔ Account sospeso dai moderatori di Barattolo"),
          (r.status_code, r.json().get("detail")))
    prova("...nemmeno nelle altre rotte, mentre gli altri entrano", (403, 200),
          (cl(CARLA).status_code, cl(ANNA).status_code))
    prova("...la scheda lo dice, e un secondo ban e' un 409",
          (True, 409), (sc(999, CARLA).json()["bandito"] is not None,
                        ban(998, "banna", "un altro motivo lungo").status_code))
    # «Ci pensano i moderatori» (scelta di Andrea, 18 dic): l'ordine
    # spedito da Carla ad Anna si mette in disputa dalla scheda
    ordine = con.execute("INSERT INTO ordini(annuncio_id, compratore_id, "
                         "venditore_id, prezzo_sats, stato, creato, aggiornato) "
                         "VALUES(?,?,?,1000,'shipped',1,1)",
                         (lampada, ANNA, CARLA)).lastrowid
    con.commit()
    d = sc(999, CARLA).json()
    prova("la scheda del bannato elenca il suo ordine spedito",
          [{"id": ordine, "stato": "shipped", "lato": "vendita"}], d["ordini_aperti"])
    disp = lambda t, o, chi_=CARLA: c.post(f"/api/admin/banditi/{chi_}/disputa",
                                          headers=chi(t), json={"ordine": o})
    prova("«Metti in disputa»: solo moderatori, solo ordini suoi, solo su "
          "chi e' bannato", (403, 400, 409),
          (disp(ANNA, ordine).status_code, disp(999, ordine + 999).status_code,
           disp(999, ordine, ANNA).status_code))
    r = disp(998, ordine)
    prova("...e l'ordine passa in disputa, decidibile dalla coda di sempre "
          "(e resta nella scheda, come «in disputa»)",
          (200, "dispute", 1, [{"id": ordine, "stato": "dispute", "lato": "vendita"}]),
          (r.status_code, *con.execute("SELECT stato, disputata FROM ordini WHERE "
                                       "id=?", (ordine,)).fetchone(),
           sc(999, CARLA).json()["ordini_aperti"]))
    prova("...una seconda volta no: non e' piu' aperto", 400,
          disp(999, ordine).status_code)
    # (seconda rilettura) i codici uno alla volta: la disputa e' sul
    # codice di turno, come quella del compratore
    cod = con.execute("INSERT INTO ordini(annuncio_id, compratore_id, venditore_id, "
                      "prezzo_sats, stato, creato, aggiornato, codici_n, "
                      "codici_aperti, codici_confermati, codice_aperto_il) "
                      "VALUES(?,?,?,3000,'delivered',1,1,3,2,1,1)",
                      (lampada, ANNA, CARLA)).lastrowid
    con.commit()
    prova("...sui codici uno alla volta la disputa e' sul codice di turno",
          (200, "dispute", 2),
          (disp(999, cod).status_code,
           *con.execute("SELECT stato, codice_disputa FROM ordini WHERE id=?",
                        (cod,)).fetchone()))
    con.execute("DELETE FROM ordini WHERE id=?", (cod,))
    con.execute("DELETE FROM ordini WHERE id=?", (ordine,))
    con.commit()
    r = ban(998, "togli")
    prova("«Togli il ban»: rientra, gli annunci tornano dov'erano (in "
          "vetrina, e in revisione chi ci stava); il segno resta",
          (200, 2, 200, "attivo", "revisione", "proposto"),
          (r.status_code, r.json().get("annunci"), cl(CARLA).status_code,
           stato_ann(), stato_ann(in_rev), sc(999, CARLA).json()["segno"]["stato"]))
    prova("...ma l'asta sciolta dal ban resta nascosta: la rimette chi vende, "
          "se vuole", "nascosto", stato_ann(asta))
    segna(999, "togli")
    con.execute("DELETE FROM annunci WHERE venditore_id=?", (CARLA,))
    con.commit()
    con.close()
    r = cl(DINO)
    prova("chi non ha ancora una serie guarda lo stesso, e guardare NON "
          "timbra: nessuna riga per lui, nessun timbro in piu', le altre ferme",
          (200, None, timbri, righe_prima, False),
          (r.status_code, riga(DINO), len(TIMBRI), (riga(ANNA), riga(CARLA)),
           any(v["io"] for v in r.json()["voci"])))
    # Carla accende «Non mostrarmi in classifica», dalla rotta vera
    r = c.post("/api/me/classifica-nascosta", headers=chi(CARLA),
               json={"nascosta": True})
    prova("Carla accende «Non mostrarmi in classifica»", (200, True),
          (r.status_code, r.json().get("nascosta")))
    d = cl(ANNA).json()
    prova("...e sparisce SUBITO: Anna sale al primo posto, in gara resta lei",
          ([(1, 4, True)], 1),
          ([(v["posizione"], v["giorni"], v["io"]) for v in d["voci"]], d["totale"]))
    d = cl(CARLA).json()
    prova("...a Carla si dice che non compare, e la sua riga non c'e'",
          (True, None, False),
          (d["nascosto"], d["mia"], any(v["io"] for v in d["voci"])))
    prova("...ma la sua serie nel Profilo resta la sua", (8, 21, False),
          corta(serie(CARLA)))
    c.post("/api/me/classifica-nascosta", headers=chi(CARLA),
           json={"nascosta": False})
    prova("spento l'interruttore, torna in testa", [(1, 8), (2, 4)],
          [(v["posizione"], v["giorni"]) for v in cl(ANNA).json()["voci"]])
    alle(27)
    prova("il giorno dopo, senza che nessuno apra, le file sono ancora in "
          "piedi (ieri vale)", 2, cl(DINO).json()["totale"])
    alle(28)
    prova("due giorni dopo non c'e' piu' nessuno: una fila finita non si "
          "mostra", ([], 0), (lambda x: (x["voci"], x["totale"]))(cl(DINO).json()))

    # ------------------------------------------------------------------
    print("\n[7) a leva spenta]")
    SRV.SERIE_GIORNI_ATTIVA = False
    alle(27)
    prima = len(TIMBRI)
    prova("/api/me non manda la chiave", None, serie(ANNA))
    prova("...e risponde lo stesso, col resto del profilo", ANNA,
          me(ANNA).get("tg_id"))
    prova("...il timbro non gira e la riga resta com'era",
          (prima, (4, 5, "2026-11-26")), (len(TIMBRI), riga(ANNA)))
    prova("la rotta del ritorno risponde 404", 404,
          c.post("/api/me/serie", headers=chi(ANNA)).status_code)
    prova("...e la classifica pure", 404,
          c.get("/api/serie/classifica", headers=chi(ANNA)).status_code)
    SRV.SERIE_GIORNI_ATTIVA = True
    alle(29)
    prova("riaccesa dopo due giorni di buio: riparte da 1, il record resta",
          (1, 5, True), corta(serie(ANNA)))

    # un errore nel contatore non costa il profilo (fail-open)
    buono = SRV.timbra_serie

    def rotto(*a, **k):
        raise RuntimeError("contatore rotto apposta")

    SRV.timbra_serie = rotto
    r = c.get("/api/me", headers=chi(ANNA))
    prova("col timbro che esplode /api/me risponde 200, senza la chiave",
          (200, None), (r.status_code, r.json().get("serie")))
    SRV.timbra_serie = buono

    print("\n" + "=" * 58)
    print(f"  {PASSATE} passate, {FALLITE} fallite")
    print("=" * 58)
    return 1 if FALLITE else 0


if __name__ == "__main__":
    sys.exit(main())
