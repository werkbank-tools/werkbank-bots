"""core.solve for verpflegungsmehraufwand: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def reise(i):
    h = D(str(i["hours_away"])); fd = int(i["full_days"]); td = int(i["travel_days"])
    if fd == 0 and td == 0:
        allow = D(14) if h > 8 else D(0)
    else:
        allow = D(28) * fd + D(14) * td
    red = D("5.60") * int(i["breakfasts"]) + D("11.20") * (int(i["lunches"]) + int(i["dinners"]))
    ded = max(D(0), allow - red)
    return {"allowance": float(q2(allow)), "meal_reduction": float(q2(red)), "deductible": float(q2(ded))}

INPUT_SPEC = {"hours_away": {"kind": "number", "min": 0.0, "max": 24.0}, "full_days": {"kind": "int", "min": 0.0}, "travel_days": {"kind": "int", "min": 0.0}, "breakfasts": {"kind": "int", "min": 0.0}, "lunches": {"kind": "int", "min": 0.0}, "dinners": {"kind": "int", "min": 0.0}}
NOTE = "Pauschalen 2026: 28 € (24 Std.), 14 € (An-/Abreisetag, mehr als 8 Std.). Kürzung: Frühstück 5,60 €, Mittag/Abend je 11,20 €. Keine Steuerberatung."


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
    result = dict(reise(dict(data)))
    result["note"] = NOTE
    return result
