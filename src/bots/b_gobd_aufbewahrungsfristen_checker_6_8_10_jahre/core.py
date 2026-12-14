"""core.solve for gobd-aufbewahrung: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def gobd(i):
    years = {"buchungsbeleg": 8, "handelsbrief": 6, "buch_jahresabschluss": 10}
    t = i["document_type"]
    if t not in years:
        raise ValueError("document_type must be buchungsbeleg, handelsbrief or buch_jahresabschluss")
    d = datetime.date.fromisoformat(i["document_date"]); c = datetime.date.fromisoformat(i["check_date"])
    if c < d:
        raise ValueError("check_date is before document_date")
    end = datetime.date(d.year + years[t], 12, 31)
    return {"years": years[t], "retention_end": end.isoformat(), "may_destroy": "yes" if c > end else "no"}

INPUT_SPEC = {"document_type": {"kind": "choice", "choices": ["buchungsbeleg", "handelsbrief", "buch_jahresabschluss"]}, "document_date": {"kind": "date"}, "check_date": {"kind": "date"}}
NOTE = "Fristbeginn: Ende des Kalenderjahres. Die Frist läuft nicht ab, solange die Unterlagen für eine noch offene Steuerfestsetzung von Bedeutung sind (§ 147 Abs. 3 Satz 5 AO). Banken/Versicherer: Sonderregeln. Keine Steuerberatung."


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validate(data):
    if not isinstance(data, dict):
        raise ValueError("Input must be a JSON object.")
    for key, sp in INPUT_SPEC.items():
        if key not in data:
            raise ValueError("Missing field: " + key)
        v = data[key]
        k = sp["kind"]
        if k == "choice":
            if isinstance(v, bool) or str(v) not in sp["choices"]:
                raise ValueError(key + " must be one of: " + ", ".join(sp["choices"]))
        elif k == "date":
            if not isinstance(v, str):
                raise ValueError(key + " must be a date YYYY-MM-DD")
            try:
                datetime.date.fromisoformat(v)
            except ValueError:
                raise ValueError(key + " is not a valid date YYYY-MM-DD")
        elif k == "time":
            if not isinstance(v, str) or not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", v):
                raise ValueError(key + " must be a time HH:MM")
        elif k == "text":
            if not isinstance(v, str):
                raise ValueError(key + " must be text")
        else:
            if not _num(v) or (k == "int" and float(v) != int(v)):
                raise ValueError(key + " must be " + ("a whole number" if k == "int" else "a number"))
            if v != v or v in (float("inf"), float("-inf")):
                raise ValueError(key + " must be a finite number")
            if "min" in sp and v < sp["min"]:
                raise ValueError(key + " must be at least " + str(sp["min"]))
            if "min_excl" in sp and v <= sp["min_excl"]:
                raise ValueError(key + " must be above " + str(sp["min_excl"]))
            if "max" in sp and v > sp["max"]:
                raise ValueError(key + " must be at most " + str(sp["max"]))
    for key, sp in INPUT_SPEC.items():
        if sp.get("after") and data[key] < data[sp["after"]]:
            raise ValueError(key + " must be on or after " + sp["after"])


def solve(data):
    _validate(data)
    result = dict(gobd(dict(data)))
    result["note"] = NOTE
    return result
