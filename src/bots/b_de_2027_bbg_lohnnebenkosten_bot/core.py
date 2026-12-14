"""core.solve for k-bbg-2027: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def bbg27(i):
    g = D(str(i["monthly_gross"]))
    if g < 0:
        raise ValueError("monthly_gross must be >= 0")
    kv = min(g, D("6375")); rvcap = D("10900") if i["knappschaft"] == "yes" else D("8850")
    rng = "minijob" if g <= D("633") else ("midijob" if g <= D("2000") else "regular")
    return {"kv_pv_base": float(q2(kv)), "rv_base": float(q2(min(g, rvcap))), "av_base": float(q2(min(g, D("8850")))),
            "above_kv_bbg": "yes" if g > D("6375") else "no", "above_rv_bbg": "yes" if g > rvcap else "no",
            "annual_vs_jaeg": "above" if g * 12 > D("84150") else "at_or_below", "range": rng}

INPUT_SPEC = {"monthly_gross": {"kind": "number", "min": 0.0}, "knappschaft": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Bases and thresholds only; rates are out of scope."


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
    result = dict(bbg27(dict(data)))
    result["note"] = NOTE
    return result
