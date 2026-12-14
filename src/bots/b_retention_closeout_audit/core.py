"""core.solve for k-ca-retention: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def retention(i):
    price = D(str(i["contract_price"])); held = D(str(i["retention_withheld"])); disp = D(str(i["disputed_amount"]))
    if price <= 0 or held < 0 or disp < 0:
        raise ValueError("amounts must be non-negative and contract_price above 0")
    comp = datetime.date.fromisoformat(str(i["completion_date"])); asof = datetime.date.fromisoformat(str(i["as_of_date"]))
    if asof < comp:
        raise ValueError("as_of_date is before completion_date")
    cap = q2(price * 5 / 100)
    applies = i["substantially_complex"] == "no"
    excess = q2(max(held - cap, D(0))) if applies else D("0.00")
    due = comp + datetime.timedelta(days=60)
    late = max(0, (asof - due).days)
    hold = q2(min(held, disp * D("1.5")))
    improper = q2(held - hold) if late > 0 else D("0.00")
    return {"retention_cap": float(cap), "cap_applies": "yes" if applies else "no", "excess_withheld": float(excess), "release_due": due.isoformat(),
            "days_late": late, "dispute_hold_max": float(hold), "improperly_withheld": float(improper), "penalty_per_month": float(q2(improper * 2 / 100))}

INPUT_SPEC = {"contract_price": {"kind": "number", "min_excl": 0.0}, "retention_withheld": {"kind": "number", "min": 0.0}, "disputed_amount": {"kind": "number", "min": 0.0}, "completion_date": {"kind": "date"}, "as_of_date": {"kind": "date"}, "substantially_complex": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "California public works only."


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
    result = dict(retention(dict(data)))
    result["note"] = NOTE
    return result
