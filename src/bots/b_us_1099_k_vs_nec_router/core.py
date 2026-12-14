"""core.solve for us-1099-router: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def r1099(i):
    meth = i["payment_method"]; a = D(str(i["amount_paid"])); tx = int(i["transactions"]); corp = i["payee_is_corporation"]; serv = i["for_services"]
    if meth not in ("card_or_app", "direct") or corp not in ("yes", "no") or serv not in ("yes", "no"):
        raise ValueError("payment_method card_or_app|direct; payee_is_corporation and for_services yes|no")
    if meth == "card_or_app":
        form = "1099-K" if (a > 20000 and tx > 200) else "none"
        return {"form": form, "payer_files": "no", "threshold": 20000.0}
    form = "1099-NEC" if (corp == "no" and serv == "yes" and a >= 2000) else "none"
    return {"form": form, "payer_files": "yes" if form != "none" else "no", "threshold": 2000.0}

INPUT_SPEC = {"payment_method": {"kind": "choice", "choices": ["card_or_app", "direct"]}, "amount_paid": {"kind": "number", "min": 0.0}, "transactions": {"kind": "int", "min": 0.0}, "payee_is_corporation": {"kind": "choice", "choices": ["yes", "no"]}, "for_services": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Thresholds for payments made in 2026 (One Big Beautiful Bill Act, Pub. L. 119-21); the $2,000 amount is inflation-indexed after 2026. Attorneys are reported even if incorporated. Not tax advice."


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
    result = dict(r1099(dict(data)))
    result["note"] = NOTE
    return result
