"""core.solve for reverse-charge-13b: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def rc13b(i):
    case = i["case"]; biz = i["recipient_is_business"] == "yes"
    basis = {"eu_service": "§ 13b Abs. 1 UStG", "foreign_works": "§ 13b Abs. 2 Nr. 1 UStG", "construction": "§ 13b Abs. 2 Nr. 4 UStG", "domestic_service": "none"}[case]
    if case in ("eu_service", "foreign_works"):
        rc = biz
    elif case == "construction":
        rc = biz and i["builder_certificate"] == "yes"
    else:
        rc = False
    if not rc:
        return {"reverse_charge": "no", "legal_basis": basis if case != "domestic_service" else "none", "invoice_ok": "n/a", "issue": "not_reverse_charge"}
    if i["invoice_shows_vat"] == "yes":
        issue = "vat_shown_on_reverse_charge_invoice"
    elif case != "eu_service" and i["invoice_has_wording"] == "no":
        issue = "missing_wording_steuerschuldnerschaft"
    else:
        issue = "none"
    return {"reverse_charge": "yes", "legal_basis": basis, "invoice_ok": "yes" if issue == "none" else "no", "issue": issue}

INPUT_SPEC = {"case": {"kind": "choice", "choices": ["eu_service", "foreign_works", "construction", "domestic_service"]}, "recipient_is_business": {"kind": "choice", "choices": ["yes", "no"]}, "builder_certificate": {"kind": "choice", "choices": ["yes", "no"]}, "invoice_shows_vat": {"kind": "choice", "choices": ["yes", "no"]}, "invoice_has_wording": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Prüft nur die genannten Fälle (§ 13b Abs. 1, Abs. 2 Nr. 1 und 4). Ort der Leistung (§ 3a UStG) und weitere Fälle (Gas/Strom, Schrott, Mobilfunkgeräte ...) bitte gesondert prüfen. Keine Steuerberatung."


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
    result = dict(rc13b(dict(data)))
    result["note"] = NOTE
    return result
