"""core.solve for k-bgb556-deposit: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def rentclock(i):
    j = i["jurisdiction"]
    e = datetime.date.fromisoformat(str(i["period_end_or_moveout"]))
    dl = datetime.date.fromisoformat(str(i["delivered_date"]))
    bal = D(str(i["balance"]))
    if dl < e:
        raise ValueError("delivered_date is before the period end / move-out date")
    flags = "none"
    if j == "de":
        y = e.year + 1
        due = datetime.date(y, e.month, min(e.day, calendar.monthrange(y, e.month)[1]))
        on = dl <= due
        claim = "yes" if (on or bal <= 0) else "no"
        if i["includes_verwaltungskosten"] == "yes":
            flags = "verwaltungskosten_not_allocatable"
    elif j in ("ca", "ny"):
        due = e + datetime.timedelta(days=21 if j == "ca" else 14)
        on = dl <= due
        claim = "yes" if on else ("late" if j == "ca" else "no")
    else:
        raise ValueError("jurisdiction must be de, ca or ny")
    return {"deadline": due.isoformat(), "on_time": "yes" if on else "no", "may_claim_balance": claim,
            "days_late": max(0, (dl - due).days), "flags": flags}

INPUT_SPEC = {"jurisdiction": {"kind": "choice", "choices": ["de", "ca", "ny"]}, "period_end_or_moveout": {"kind": "date"}, "delivered_date": {"kind": "date"}, "balance": {"kind": "number"}, "includes_verwaltungskosten": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Deadlines are calendar-date checks; fault exceptions need a human."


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
    result = dict(rentclock(dict(data)))
    result["note"] = NOTE
    return result
