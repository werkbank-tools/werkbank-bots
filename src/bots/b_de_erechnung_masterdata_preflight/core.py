"""core.solve for erechnung-pflicht: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def erech(i):
    d = datetime.date.fromisoformat(i["supply_date"]); t = D(str(i["prior_year_turnover"])); r = i["recipient"]
    recv = "yes" if (r == "domestic_business" and d >= datetime.date(2025, 1, 1)) else "no"
    if r != "domestic_business":
        req, why = "no", "not_domestic_b2b"
    elif d < datetime.date(2025, 1, 1):
        req, why = "no", "before_2025"
    elif d <= datetime.date(2026, 12, 31):
        req, why = "no", "transition_until_2026"
    elif d <= datetime.date(2027, 12, 31):
        if t <= 800000:
            req, why = "no", "transition_2027_turnover_max_800000"
        elif i["edi"] == "yes":
            req, why = "no", "transition_2027_edi"
        else:
            req, why = "yes", "mandatory_2027_turnover_over_800000"
    else:
        req, why = "yes", "mandatory_from_2028"
    return {"e_invoice_required": req, "reason": why, "must_be_able_to_receive": recv}

INPUT_SPEC = {"supply_date": {"kind": "date"}, "prior_year_turnover": {"kind": "number", "min": 0.0}, "recipient": {"kind": "choice", "choices": ["domestic_business", "consumer", "foreign_business"]}, "edi": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Ausnahmen: Kleinbetragsrechnungen bis 250 € und Fahrausweise (§ 33, § 34 UStDV) sowie steuerfreie Umsätze nach § 4 Nr. 8 bis 29 UStG. Format: EN 16931 (XRechnung/ZUGFeRD). Keine Steuerberatung."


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
    result = dict(erech(dict(data)))
    result["note"] = NOTE
    return result
