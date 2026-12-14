"""core.solve for k-foia-ifg-deadline: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; ii = c // 4; k = c % 4; L = (32 + 2 * e + 2 * ii - h - k) % 7
    m = (a + 11 * h + 22 * L) // 451
    return datetime.date(y, (h + L - 7 * m + 114) // 31, ((h + L - 7 * m + 114) % 31) + 1)


def _de_hol(y):
    e = _easter(y)
    fixed = [datetime.date(y, 1, 1), datetime.date(y, 5, 1), datetime.date(y, 10, 3), datetime.date(y, 12, 25), datetime.date(y, 12, 26)]
    return set(fixed + [e + datetime.timedelta(days=x) for x in (-2, 1, 39, 50)])


def _us_hol():
    return {"2026-01-01", "2026-01-19", "2026-02-16", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-10-12",
            "2026-11-11", "2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-05-31", "2027-06-18",
            "2027-07-05", "2027-09-06", "2027-10-11", "2027-11-11", "2027-11-25", "2027-12-24"}


def foia(i):
    r = datetime.date.fromisoformat(str(i["received_date"]))
    if r.year not in (2026, 2027):
        raise ValueError("received_date must be in 2026 or 2027 (holiday tables are loaded for those years)")
    code = str(i.get("exemption_code") or "none").strip().lower()
    for ch in "() .":
        code = code.replace(ch, "")
    code = code.replace("\u00a7", "s")
    if i["regime"] == "us_foia":
        hol = _us_hol()
        need = 20 + (10 if i["unusual_circumstances"] == "yes" else 0)
        d = r
        n = 0
        while n < need:
            d += datetime.timedelta(days=1)
            if d.weekday() < 5 and d.isoformat() not in hol:
                n += 1
        if d.year > 2027:
            raise ValueError("deadline falls past the loaded 2027 federal holiday table")
        valid = ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b7a", "b7b", "b7c", "b7d", "b7e", "b7f", "b8", "b9"]
        ex = "n/a" if code == "none" else ("yes" if code in valid else "no")
        return {"deadline": d.isoformat(), "working_days": need, "exemption_valid": ex, "rule": "5 U.S.C. 552(a)(6)(A)(i)/(B)"}
    y, m = (r.year + 1, 1) if r.month == 12 else (r.year, r.month + 1)
    d = datetime.date(y, m, min(r.day, calendar.monthrange(y, m)[1]))
    while d.weekday() >= 5 or d in _de_hol(d.year):
        d += datetime.timedelta(days=1)
    ex = "n/a" if code == "none" else ("yes" if code in ("s3", "s4", "s5", "s6") else "no")
    return {"deadline": d.isoformat(), "working_days": 0, "exemption_valid": ex, "rule": "IFG 7(5) one month + VwVfG 31(3) / BGB 188"}

INPUT_SPEC = {"regime": {"kind": "choice", "choices": ["us_foia", "de_ifg"]}, "received_date": {"kind": "date"}, "unusual_circumstances": {"kind": "choice", "choices": ["yes", "no"]}, "exemption_code": {"kind": "text"}}
NOTE = "Deadline counts exclude the day of receipt."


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
    result = dict(foia(dict(data)))
    result["note"] = NOTE
    return result
