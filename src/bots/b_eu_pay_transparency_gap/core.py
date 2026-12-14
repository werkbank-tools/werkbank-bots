"""core.solve for eu-pay-gap: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def paygap(i):
    m = D(str(i["mean_pay_men"])); w = D(str(i["mean_pay_women"])); j = i["gap_justified"]
    if m <= 0:
        raise ValueError("mean_pay_men must be above 0")
    if j not in ("yes", "no"):
        raise ValueError("gap_justified must be yes or no")
    g = q2((m - w) / m * 100)
    joint = abs(g) >= 5 and j == "no"
    direction = "men_higher" if g > 0 else ("women_higher" if g < 0 else "equal")
    return {"gap_pct": float(g), "direction": direction, "joint_pay_assessment": "yes" if joint else "no"}

INPUT_SPEC = {"mean_pay_men": {"kind": "number", "min_excl": 0.0}, "mean_pay_women": {"kind": "number", "min": 0.0}, "gap_justified": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Joint pay assessment also needs: not remedied within 6 months, per category of workers. Member-state transposition due 7 June 2026. Not legal advice."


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
    result = dict(paygap(dict(data)))
    result["note"] = NOTE
    return result
