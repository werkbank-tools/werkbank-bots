"""core.solve for dim-weight-landed: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def dimw(i):
    L = D(str(i["length_cm"])); W = D(str(i["width_cm"])); H = D(str(i["height_cm"])); act = D(str(i["actual_kg"])); div = D(str(i["divisor"]))
    if div not in (D(5000), D(6000)):
        raise ValueError("divisor must be 5000 or 6000")
    dim = L * W * H / div
    bill = (max(act, dim) / D("0.5")).to_integral_value(rounding=ROUND_CEILING) * D("0.5")
    cif = D(str(i["goods_value"])) + D(str(i["shipping_cost"]))
    duty = q2(cif * D(str(i["duty_pct"])) / 100); ivat = q2((cif + duty) * D(str(i["import_vat_pct"])) / 100)
    return {"dim_weight_kg": float(q2(dim)), "billable_kg": float(bill), "customs_value": float(q2(cif)), "duty": float(duty), "import_vat": float(ivat), "landed_cost": float(q2(cif + duty + ivat))}

INPUT_SPEC = {"length_cm": {"kind": "number", "min": 0.0}, "width_cm": {"kind": "number", "min": 0.0}, "height_cm": {"kind": "number", "min": 0.0}, "actual_kg": {"kind": "number", "min": 0.0}, "divisor": {"kind": "number"}, "goods_value": {"kind": "number", "min": 0.0}, "shipping_cost": {"kind": "number", "min": 0.0}, "duty_pct": {"kind": "number", "min": 0.0}, "import_vat_pct": {"kind": "number", "min": 0.0}}
NOTE = "The volumetric divisor (5000 or 6000) is the carrier's tariff, not law: check your carrier. Carrier surcharges change; check the current carrier tariff. Customs rate depends on the HS code. Not customs or tax advice."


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
    result = dict(dimw(dict(data)))
    result["note"] = NOTE
    return result
