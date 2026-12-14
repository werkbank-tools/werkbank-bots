"""core.solve for us-mileage-2026: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def mileage(i):
    r = {"business": (D("0.725"), D("0.76")), "charity": (D("0.14"), D("0.14")), "medical": (D("0.205"), D("0.235"))}[i["purpose"]]
    h1 = q2(D(str(i["miles_jan_jun"])) * r[0]); h2 = q2(D(str(i["miles_jul_dec"])) * r[1])
    return {"rate_jan_jun_cents": float(r[0] * 100), "rate_jul_dec_cents": float(r[1] * 100), "deduction_jan_jun": float(h1), "deduction_jul_dec": float(h2), "total_deduction": float(h1 + h2)}

INPUT_SPEC = {"purpose": {"kind": "choice", "choices": ["business", "charity", "medical"]}, "miles_jan_jun": {"kind": "number", "min": 0.0}, "miles_jul_dec": {"kind": "number", "min": 0.0}}
NOTE = "Tax year 2026 only. Moving (military only) uses the medical rate. Keep a contemporaneous mileage log. Not tax advice."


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
    result = dict(mileage(dict(data)))
    result["note"] = NOTE
    return result
