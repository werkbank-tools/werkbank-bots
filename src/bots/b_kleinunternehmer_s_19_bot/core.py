"""core.solve for kleinunternehmer: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import re
import datetime
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def klein(i):
    pr = D(str(i["prior_year_revenue"])); cu = D(str(i["current_year_revenue"]))
    if pr > 25000: ok, reason = False, "prior_year_over_25000"
    elif cu > 100000: ok, reason = False, "current_year_over_100000"
    else: ok, reason = True, "within_limits"
    return {"eligible": "yes" if ok else "no", "status": "kleinunternehmer" if ok else "regelbesteuerung", "reason": reason,
            "headroom_current_year": float(max(D(0), q2(D(100000) - cu)))}

INPUT_SPEC = {"prior_year_revenue": {"kind": "number", "min": 0.0}, "current_year_revenue": {"kind": "number", "min": 0.0}}
NOTE = "Grenzen nach § 19 UStG: 25.000 € Vorjahr, 100.000 € laufendes Jahr. Keine Steuerberatung; bitte Steuerberater fragen."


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
    result = dict(klein(dict(data)))
    result["note"] = NOTE
    return result
