"""core.solve for price-diff: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _amt(s, fmt):
    s = s.strip().replace("€", "").replace("$", "").replace("EUR", "").replace("USD", "").replace(" ", "").replace("\u00a0", "")
    if fmt == "de":
        ok = re.fullmatch(r"-?([0-9]{1,3}(\.[0-9]{3})+|[0-9]+)(,[0-9]{1,2})?", s)
        s = s.replace(".", "").replace(",", ".") if ok else s
    else:
        ok = re.fullmatch(r"-?([0-9]{1,3}(,[0-9]{3})+|[0-9]+)(\.[0-9]{1,2})?", s)
        s = s.replace(",", "") if ok else s
    return D(s) if ok else None


def price_diff(i):
    o = _amt(i["old_price"], i["number_format"]); n = _amt(i["new_price"], i["number_format"])
    if o is None or n is None:
        raise ValueError("could not read old_price or new_price in the chosen number_format")
    if o <= 0:
        raise ValueError("old_price must be above 0")
    pct = (n - o) / o * 100
    return {"old": float(o), "new": float(n), "change": float(q2(n - o)), "change_pct": float(q2(pct)),
            "direction": "up" if n > o else ("down" if n < o else "same"), "alert": "yes" if abs(pct) >= D(str(i["alert_threshold_pct"])) else "no"}

INPUT_SPEC = {"old_price": {"kind": "text"}, "new_price": {"kind": "text"}, "number_format": {"kind": "choice", "choices": ["de", "us"]}, "alert_threshold_pct": {"kind": "number", "min": 0.0}}
NOTE = "Compares two prices you already have. Fetching and cleaning the page is a separate, supervised browser step. Arithmetic only."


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
    result = dict(price_diff(dict(data)))
    result["note"] = NOTE
    return result
