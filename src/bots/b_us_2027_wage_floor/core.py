"""core.solve for k-us-wage-floor-2027: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def wage27(i):
    j = i["jurisdiction"]
    mw = {"ca": D("17.40"), "wa": D("17.73"), "federal_only": D("7.25")}[j]
    rate = D(str(i["hourly_rate"])); sal = D(str(i["annual_salary"]))
    if rate < 0 or sal < 0:
        raise ValueError("negative pay")
    floor = D("0.00"); chk = "n/a"
    if i["exempt_claimed"] == "yes":
        if j == "ca":
            floor = q2(mw * 2 * 2080)
            chk = "ok" if sal >= floor else "below_floor"
        else:
            chk = "not_covered"
    gov = {"ca": "California (DIR, Jan 1 2027)", "wa": "Washington (L&I, Jan 1 2027)", "federal_only": "Federal FLSA 29 U.S.C. 206"}[j]
    return {"min_wage": float(mw), "hourly_ok": "yes" if rate >= mw else "no", "exempt_salary_floor": float(floor), "salary_check": chk, "governing": gov}

INPUT_SPEC = {"jurisdiction": {"kind": "choice", "choices": ["ca", "wa", "federal_only"]}, "hourly_rate": {"kind": "number", "min": 0.0}, "exempt_claimed": {"kind": "choice", "choices": ["yes", "no"]}, "annual_salary": {"kind": "number", "min": 0.0}}
NOTE = "State-level floors only; check local ordinances."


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
    result = dict(wage27(dict(data)))
    result["note"] = NOTE
    return result
