"""core.solve for minijob-cost: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def minijob(i):
    mw = {"2026": D("13.90"), "2027": D("14.60")}[str(i["year"])]
    limit = (mw * 130 / 3).to_integral_value(rounding=ROUND_CEILING)
    w = D(str(i["monthly_wage"]))
    keys = ["employer_kv", "employer_rv", "flat_tax", "u1", "u2", "insolvency", "employer_total", "employee_rv", "total_cost"]
    if w > limit:
        out = {k: 0.0 for k in keys}
        out.update({"limit": float(limit), "status": "over_limit"})
        return out
    kv_rate = D("17.5") if str(i["year"]) == "2027" else D(13)  # commercial Minijob KV flat rate: 13 % until 2026, 17.5 % from 2027-01-01 (Minijob-Zentrale, 25.11.2026)
    kv = q2(w * kv_rate / 100) if i["health_insurance"] == "gkv" else D(0)
    rv = q2(w * 15 / 100); tax = q2(w * 2 / 100)
    u1 = q2(w * D("0.8") / 100) if i["u1_applies"] == "yes" else D(0)
    u2 = q2(w * D("0.22") / 100); ins = q2(w * D("0.15") / 100)
    emp = kv + rv + tax + u1 + u2 + ins
    erv = q2(w * D("3.6") / 100) if i["rv_exempt"] == "no" else D(0)
    return {"limit": float(limit), "status": "minijob", "employer_kv": float(kv), "employer_rv": float(rv), "flat_tax": float(tax), "u1": float(u1),
            "u2": float(u2), "insolvency": float(ins), "employer_total": float(emp), "employee_rv": float(erv), "total_cost": float(w + emp)}

INPUT_SPEC = {"year": {"kind": "choice", "choices": ["2026", "2027"]}, "monthly_wage": {"kind": "number", "min": 0.0}, "health_insurance": {"kind": "choice", "choices": ["gkv", "pkv"]}, "rv_exempt": {"kind": "choice", "choices": ["yes", "no"]}, "u1_applies": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Gewerblicher Minijob. Krankenversicherungs-Pauschale: 13 % bis 2026, 17,5 % ab 01.01.2027 (Minijob-Zentrale, 25.11.2026). Umlagesätze U1/U2/Insolvenzgeld Stand 2026 (Minijob-Zentrale), für 2027 bitte prüfen; Unfallversicherung kommt hinzu. Gelegentliches unvorhersehbares Überschreiten: § 8 Abs. 1b SGB IV. Pauschsteuer 2 % ist optional. Keine Steuer- oder Rechtsberatung."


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
    result = dict(minijob(dict(data)))
    result["note"] = NOTE
    return result
