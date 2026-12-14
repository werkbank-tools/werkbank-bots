"""core.solve for verzugszins: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import re
import datetime
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def verzug(i):
    p = D(str(i["principal"])); b = D(str(i["basiszinssatz"]))
    d0 = datetime.date.fromisoformat(i["due_date"]); d1 = datetime.date.fromisoformat(i["payment_date"])
    days = (d1 - d0).days
    rate = b + (5 if i["creditor"] == "consumer" else 9)
    interest = q2(p * rate / 100 * days / 365)
    fee = D(40) if i["creditor"] == "business" else D(0)
    return {"rate": float(rate), "days": days, "interest": float(interest), "flat_fee": float(fee), "total": float(q2(p + interest + fee))}

INPUT_SPEC = {"principal": {"kind": "number", "min": 0.0}, "due_date": {"kind": "date"}, "payment_date": {"kind": "date", "after": "due_date"}, "creditor": {"kind": "choice", "choices": ["consumer", "business"]}, "basiszinssatz": {"kind": "number"}}
NOTE = "Der Basiszinssatz ändert sich jeden 1. Januar und 1. Juli. Bitte beim Bundesbank-Basiszinssatz prüfen. Keine Rechtsberatung."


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
    result = dict(verzug(dict(data)))
    result["note"] = NOTE
    return result
