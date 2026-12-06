"""Gemeinsame Hilfen der Golden-Tests: Fall -> argv, Aufruf von elterngeld_cli.cli.main in-process."""
import io, json, contextlib

ERWERB = {"JA_NICHT_SELBST_MIT_SOZI": "mit-sozi", "JA_NICHT_SELBST_OHNE_SOZI": "ohne-sozi",
          "JA_NICHT_SELBST_MINI": "minijob", "NEIN": "nein"}
ART = {"BASIS_ELTERNGELD": "basis", "ELTERNGELD_PLUS": "plus", "PARTNERSCHAFTS_BONUS": "bonus"}


def ranges(planung):
    """['B','B','P',...] -> 'basis:1-2,plus:3-3' (nur belegte Monate)."""
    teile, start, cur = [], None, None
    for i, a in enumerate(list(planung) + ["KEIN_BEZUG"], start=1):
        if a != cur:
            if cur not in (None, "KEIN_BEZUG"):
                teile.append(f"{ART[cur]}:{start}-{i-1}")
            cur, start = a, i
    return ",".join(teile)


def basis_argv(c):
    stkl = c.get("stkl", "I")
    argv = []
    if c.get("brutto"):
        argv.append(repr(float(c["brutto"])))
    argv += ["--geburt", c["geburt"], "--erwerb", ERWERB[c["et_vor"]]]
    if stkl == "IVMitFaktor":
        argv += ["--steuerklasse", "IV", "--faktor", repr(float(c.get("splitting", 1)))]
    else:
        argv += ["--steuerklasse", stkl]
    if c.get("kirchensteuer"):
        argv.append("--kirchensteuer")
    if c.get("kfb"):
        argv += ["--kinderfreibetrag", repr(float(c["kfb"]))]
    if c.get("kasse") == "NICHT_GESETZLICH_PFLICHTVERSICHERT":
        argv.append("--keine-gkv")
    if c.get("rente") == "KEINE_GESETZLICHE_RENTEN_VERSICHERUNG":
        argv.append("--keine-grv")
    return argv


def berechne_argv(c):
    argv = ["berechne"] + basis_argv(c)
    plan = ranges(c["planung"])
    if plan:
        argv += ["--plan", plan]
    if c.get("nach"):
        argv += ["--teilzeit", ",".join(f"{n['von']}-{n['bis']}:{n['brutto']}" for n in c["nach"])]
    if c.get("kinder", 1) != 1:
        argv += ["--kinder", str(c["kinder"])]
    if c.get("geschwister"):
        argv += ["--geschwister", ",".join(g["geburtstag"] + (":behindert" if g.get("behindert") else "") for g in c["geschwister"])]
    ml = c.get("mutterschaft", "MUTTERSCHAFTS_LEISTUNG_NEIN")
    if ml != "MUTTERSCHAFTS_LEISTUNG_NEIN":
        argv += ["--mutterschaft", "8" if "8_WOCHEN" in ml else "12"]
    return argv + ["--json"]


def aufruf(argv, capsys):
    from elterngeld_cli.cli import main
    rc = main(argv)
    out = capsys.readouterr().out
    return rc, out
