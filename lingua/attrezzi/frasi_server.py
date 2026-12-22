"""Le frasi italiane che il SERVER scrive alle persone (16 dic 2026,
cantiere inglese-bot). Il gemello di `frasi_senza_inglese.js`, che fa
lo stesso conto sulla pagina.

    python lingua/attrezzi/frasi_server.py server.py lingua/en.js

Legge `server.py` con `ast` (mai eseguito) e raccoglie le stringhe che
finiscono a una persona, divise in ZONE:
- `errore`: dentro un `HTTPException(...)` (il messaggio che l'app
  mostra in un riquadro);
- `bot`: dentro una chiamata che manda (`notifica`, `notifica_ordine`,
  `bot_api`, ...);
- `bot_fn`: nella stessa funzione di una di quelle chiamate (il testo
  si compone prima in una variabile, e poi parte);
- `bot_aiuto`: in una funzione che una di quelle funzioni chiama per
  nome (`riga_tappo_testo`, `_msg_fattura_nuova`: il pezzo di testo lo
  scrive un aiutante);
- `altro`: il resto (pannello, Tappo, testi che l'app riceve come dati):
  la tappa 2, non ancora sorvegliata.
Ogni stringa si taglia come la taglia il traduttore all'uscita
(`traduci_messaggio_en`: fra un tag HTML e l'altro, riga per riga); i
pezzi di f-string diventano `{}`. Poi ogni pezzo si prova col
traduttore VERO del server (`traduci_en`, preso da server.py e messo a
girare qui da solo), una volta coi buchi a «7» e una a «Mario»: chi non
torna in nessuno dei due casi e' una frase SENZA INGLESE.

Stampa un JSON: {"conta": {zona: n}, "mancano": [[frase, zona, riga]]}
con le sole zone sorvegliate (`--tutte` per tutte). `prove.py`
(`prove_bot_inglese`) confronta `mancano` con
`lingua/restano-italiane-server.txt`.
"""
import ast
import collections
import html
import json
import os
import re
import sys

BUCO = "\u0001"
SORVEGLIATE = ("errore", "bot", "bot_fn", "bot_aiuto")
# parole che dicono «questa e' una frase italiana» (almeno una, e almeno
# due parole in tutto)
ITALIANE = set(
    "il lo gli di del dello della dei degli delle dal dallo dalla dai "
    "dagli dalle nel nello nella nei negli nelle sul sullo sulla sui "
    "sugli sulle con per tra fra al allo alla ai agli alle e è non che "
    "chi cosa quando perché se si ti mi ci vi ne ho hai ha abbiamo avete "
    "hanno sono sei siamo siete era più già ancora anche tutti tutto tuo "
    "tua tuoi tue suo sua suoi sue questo questa questi queste quello "
    "quella ogni nessun nessuno niente qui adesso poi dopo prima oppure "
    "ma una uno un la le i o da "
    # i verbi dei bottoni («🫙 Apri Barattolo», «💬 Chiedi a Tappo»): due
    # parole sole, nessuna delle piccole qui sopra
    "apri chiedi vedi guarda tocca scrivi paga compra vendi annulla "
    "conferma sfoglia scegli entra torna rispondi segna ritira".split())
# chiamate il cui testo non arriva a nessuno (o arriva ai moderatori
# come gruppo: restano in italiano)
SALTA = re.compile(
    r"^(print|log\w*|logger\.\w+|logging\.\w+|notifica_admin|_?avvisa_admin\w*"
    r"|_al_gruppo_admin|con\.execute|\w+\.execute|executescript|re\.\w+|_?sql\w*"
    r"|open|getattr|setattr|hasattr|os\.\w+|json\.\w+|isinstance"
    r"|\w+\.startswith|\w+\.endswith|\w+\.replace|\w+\.split|\w+\.get"
    r"|\w+\.encode|\w+\.strip|_diario\w*|diario\w*)$")
MANDA = re.compile(
    r"^(notifica|notifica_ordine|bot_api|scrivi|_comando_sconosciuto"
    r"|_bnb_avvisa|_brum_manda|_manda_telegram|modifica|chiedi|rispondi\w*"
    r"|manda_dm_nostr|_poi_chat_mercatino)$")


def nome(f):
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        b = nome(f.value)
        return (b + "." if b else "") + f.attr
    return ""


def raccogli(sorgente):
    albero = ast.parse(sorgente)
    padre = {}
    for n in ast.walk(albero):
        for c in ast.iter_child_nodes(n):
            padre[c] = n

    def funzione(n):
        x = n
        while x in padre:
            x = padre[x]
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return x
        return None
    mandano = set()
    for f in ast.walk(albero):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(f):
                if isinstance(c, ast.Call) and MANDA.match(nome(c.func)) and funzione(c) is f:
                    mandano.add(f)
                    break
    # gli aiutanti: le funzioni del modulo che chi manda chiama per nome
    del_modulo = {}
    for f in albero.body:
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            del_modulo.setdefault(f.name, f)
    # (e gli aiutanti degli aiutanti, un passo solo: `tastiera_bot` chiama
    # `_riga_webapp`; piu' in giu' si finisce nel pannello delle leve).
    # A gradini interi, non in profondita': l'ordine di un set cambia da
    # un giro all'altro, e il risultato non deve cambiare con lui.
    aiutanti, gradino = set(), set(mandano)
    for _ in range(2):
        prossimo = set()
        for f in gradino:
            for c in ast.walk(f):
                if (isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                        and c.func.id in del_modulo):
                    g = del_modulo[c.func.id]
                    if g not in mandano and g not in aiutanti:
                        prossimo.add(g)
        aiutanti |= prossimo
        gradino = prossimo

    # le costanti del modulo che finiscono DENTRO una chiamata che manda
    # (o in un HTTPException): `TESTO_SFOGLIA`, il cappello della griglia
    # del bot. Solo lì: una costante letta altrove (il prompt dell'AI, la
    # pagina HTML) non arriva a una persona così com'è.
    lette = set()
    for c in ast.walk(albero):
        if isinstance(c, ast.Call) and (MANDA.match(nome(c.func)) or nome(c.func) == "HTTPException"):
            for a in c.args + [k.value for k in c.keywords]:
                for x in ast.walk(a):
                    if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load):
                        lette.add(x.id)
    costanti = set()
    for st in albero.body:
        bersagli = (st.targets if isinstance(st, ast.Assign) else
                    [st.target] if isinstance(st, ast.AnnAssign) else [])
        if any(isinstance(t, ast.Name) and t.id in lette for t in bersagli):
            costanti.update(ast.walk(st))

    def testo(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return n.value
        if isinstance(n, ast.JoinedStr):
            return "".join(v.value if isinstance(v, ast.Constant) else BUCO for v in n.values)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            a, b = testo(n.left), testo(n.right)
            return (a if a is not None else BUCO) + (b if b is not None else BUCO)
        return None

    def zona(n):
        z, x = "altro", n
        while x in padre:
            p = padre[x]
            if isinstance(p, ast.Call):
                nm = nome(p.func)
                if SALTA.match(nm):
                    return None
                if z == "altro" and nm == "HTTPException":
                    z = "errore"
                if z == "altro" and MANDA.match(nm):
                    z = "bot"
            if isinstance(p, ast.Dict) and x in p.keys:
                return None
            if isinstance(p, ast.Subscript) and x is p.slice:
                return None
            if isinstance(p, ast.Compare):
                return None
            if isinstance(p, ast.Expr) and isinstance(x, ast.Constant):
                return None       # docstring, o stringa lasciata li'
            x = p
        if z == "altro" and n in costanti:
            z = "bot_aiuto"
        if z == "altro" and funzione(n) in mandano:
            z = "bot_fn"
        if z == "altro":
            f = funzione(n)
            while f is not None and f not in aiutanti:
                f = funzione(f)
            if f is not None:
                z = "bot_aiuto"
        return z

    usate, trovate = set(), collections.OrderedDict()
    for n in ast.walk(albero):
        if n in usate:
            continue
        t = None
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            t = testo(n)
            if t is not None and t.replace(BUCO, ""):
                usate.update(ast.walk(n))
            else:
                t = None
        elif isinstance(n, (ast.Constant, ast.JoinedStr)):
            if isinstance(n, ast.JoinedStr):
                usate.update(ast.walk(n))
            t = testo(n)
        if not t:
            continue
        z = zona(n)
        if z is None:
            continue
        # un segnaposto per nome («{aperti}», riempito dopo con replace o
        # format) e' un buco come quelli delle f-string
        t = re.sub(r"\{[a-z_]+\}", BUCO, t)
        for pezzo in re.split(r"<[^>]*>|\n", t):
            pezzo = re.sub(r"\s+", " ", pezzo).strip()
            # due buchi in fila sono un buco solo; lo spazio dopo un buco resta
            pezzo = re.sub(BUCO + r"(\s*" + BUCO + ")+", BUCO, pezzo).strip()
            nudo = pezzo.replace(BUCO, " ").strip()
            if not nudo or re.fullmatch(r"[\w.:/{}" + BUCO + "-]+", pezzo):
                continue      # un nome di campo, un indirizzo
            parole = re.findall(r"[a-zà-ÿ]+", nudo.lower())
            if len(parole) < 2 or not any(w in ITALIANE for w in parole):
                continue
            if re.search(r"SELECT |INSERT |UPDATE |CREATE |WHERE |\bFROM\b|=\?| AND | OR |NOT NULL|INTEGER|\bTEXT\b|PRIMARY KEY|NOT IN", pezzo):
                continue
            if pezzo.startswith("--") or re.fullmatch(r"\w+(, \w+)+|\(('\w+',?)+\)", pezzo):
                continue      # un commento SQL, un elenco di colonne
                continue
            k = html.unescape(pezzo.replace(BUCO, "{}"))
            if k not in trovate:
                trovate[k] = (z, n.lineno)
    return trovate


def traduttore(sorgente_server, en_js):
    """`traduci_en` di server.py, a girare qui da solo sul dizionario dato
    (la lingua viene dal nome del file: `en.js`, `es.js`, `de.js`, `fr.js`)."""
    albero = ast.parse(sorgente_server)
    lingua = os.path.splitext(os.path.basename(en_js))[0]
    ns = {"os": os, "re": re, "json": json, "html": html,
          "_DIZ_SERVER": {l: {"mtime": None, "secche": {}, "forme": {}}
                          for l in ("en", "es", "de", "fr")}}
    for n in albero.body:
        if isinstance(n, ast.FunctionDef) and n.name in (
                "_carica_en_server", "traduci_en", "data_in_lingua", "_solo_data",
                "_parolina_in_lingua", "_moneta_a_euro", "_euro_a_moneta", "_traduci_moneta"):
            exec(compile(ast.Module([n], []), "server.py", "exec"), ns)
        if isinstance(n, ast.Assign) and any(
                isinstance(t, ast.Name) and (t.id.startswith(("_RX_", "_DATE_", "_PAROLINE", "_ALLE"))
                                            or t.id in ("_CONTO", "_CONTI")) for t in n.targets):
            exec(compile(ast.Module([n], []), "server.py", "exec"), ns)
    radice = os.path.dirname(os.path.dirname(os.path.abspath(en_js)))
    cartella = os.getcwd()
    os.chdir(radice)
    try:
        ns["_carica_en_server"](lingua)
    finally:
        os.chdir(cartella)
    traduci = ns["traduci_en"]
    return lambda testo, fondo=False, l=lingua: traduci(testo, fondo, lingua=l)


def coperta(traduci, k):
    """La frase ha il suo inglese: coi buchi a «7» o a «Mario»; e se
    finisce con un buco (un pezzo attaccato col `+`, spesso vuoto: la
    riga di Tappo, il codice invito), anche col buco in coda vuoto."""
    if traduci(k.replace("{}", "7")) is None and traduci(k.replace("{}", "Mario")) is None:
        return False
    # (un buco incollato a una parola, «nott{}», e' una desinenza: niente)
    if k.endswith("{}") and not k[-3:-2].isalpha():
        nuda = k[:-2].rstrip()
        if nuda and (traduci(nuda.replace("{}", "7")) is None
                     and traduci(nuda.replace("{}", "Mario")) is None):
            return False
    return True


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    sorgente = open(argv[1], encoding="utf-8").read()
    tutte = "--tutte" in argv
    traduci = traduttore(sorgente, argv[2])
    conta, mancano = collections.Counter(), []
    for k, (z, riga) in raccogli(sorgente).items():
        if not tutte and z not in SORVEGLIATE:
            continue
        conta[z] += 1
        if not coperta(traduci, k):
            mancano.append([k, z, riga])
    print(json.dumps({"conta": conta, "mancano": mancano}, ensure_ascii=False, indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
