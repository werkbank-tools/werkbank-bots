"""core.solve for bfsg-scope: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def bfsg(i):
    emp = int(i["employees"]); tu = D(str(i["annual_turnover"])); bs = D(str(i["balance_sheet_total"])); off = i["offers"]
    micro = emp < 10 and (tu <= 2000000 or bs <= 2000000)
    cov = i["covered_by_bfsg_list"] == "yes"
    prod = cov and off in ("products", "both")
    serv = cov and off in ("services", "both") and not micro
    return {"microenterprise": "yes" if micro else "no", "products_in_scope": "yes" if prod else "no", "services_in_scope": "yes" if serv else "no"}

INPUT_SPEC = {"offers": {"kind": "choice", "choices": ["products", "services", "both"]}, "employees": {"kind": "int", "min": 0.0}, "annual_turnover": {"kind": "number", "min": 0.0}, "balance_sheet_total": {"kind": "number", "min": 0.0}, "covered_by_bfsg_list": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Ob ein Produkt oder eine Dienstleistung unter § 1 BFSG fällt (z. B. E-Commerce, Bankdienstleistungen, E-Books), bitte anhand des Gesetzes prüfen. Keine Rechtsberatung."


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
    result = dict(bfsg(dict(data)))
    result["note"] = NOTE
    return result
