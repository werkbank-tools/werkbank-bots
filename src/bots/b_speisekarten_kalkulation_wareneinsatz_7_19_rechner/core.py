"""core.solve for speisekarte: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def speise(i):
    c = D(str(i["ingredient_cost"])); p = D(str(i["target_cost_pct"])); t = i["item_type"]
    if t not in ("food", "drink"):
        raise ValueError("item_type must be food or drink")
    if p <= 0 or p > 100:
        raise ValueError("target_cost_pct must be above 0 and at most 100")
    rate = 7 if t == "food" else 19
    net = q2(c * 100 / p); vat = q2(net * rate / 100)
    return {"net_price": float(net), "vat_rate": float(rate), "vat": float(vat), "gross_price": float(net + vat)}

INPUT_SPEC = {"ingredient_cost": {"kind": "number", "min": 0.0}, "target_cost_pct": {"kind": "number", "min_excl": 0.0, "max": 100.0}, "item_type": {"kind": "choice", "choices": ["food", "drink"]}}
NOTE = "Speisen 7 %, Getränke 19 % USt. Kalkulationshilfe, keine Steuerberatung."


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
    result = dict(speise(dict(data)))
    result["note"] = NOTE
    return result
