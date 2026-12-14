"""core.solve for bgb-fristen: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def frist(i):
    def easter(y):
        a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30; k = c % 4; l = (32 + 2 * e + 2 * (c // 4) - h - k) % 7; m = (a + 11 * h + 22 * l) // 451
        return datetime.date(y, (h + l - 7 * m + 114) // 31, ((h + l - 7 * m + 114) % 31) + 1)
    def holidays(y):
        e = easter(y); td = datetime.timedelta
        return {datetime.date(y, 1, 1), e - td(days=2), e + td(days=1), e + td(days=39), e + td(days=50), datetime.date(y, 5, 1), datetime.date(y, 10, 3), datetime.date(y, 12, 25), datetime.date(y, 12, 26)}
    s = datetime.date.fromisoformat(i["event_date"]); n = int(i["amount"]); u = i["unit"]
    if u == "days":
        end = s + datetime.timedelta(days=n)
    elif u == "weeks":
        end = s + datetime.timedelta(days=7 * n)
    else:
        mi = s.month - 1 + n; y = s.year + mi // 12; mo = mi % 12 + 1
        last = (datetime.date(y + (mo // 12), mo % 12 + 1, 1) - datetime.timedelta(days=1)).day
        end = datetime.date(y, mo, min(s.day, last))
    raw = end; reason = "none"
    while end.weekday() >= 5 or end in holidays(end.year):
        if reason == "none":
            reason = "saturday" if end.weekday() == 5 else ("sunday" if end.weekday() == 6 else "holiday")
        end = end + datetime.timedelta(days=1)
    return {"raw_end": raw.isoformat(), "deadline": end.isoformat(), "shifted": "yes" if end != raw else "no", "reason": reason}

INPUT_SPEC = {"event_date": {"kind": "date"}, "unit": {"kind": "choice", "choices": ["days", "weeks", "months"]}, "amount": {"kind": "int", "min": 1.0}}
NOTE = "Nur die 9 bundeseinheitlichen Feiertage; Landesfeiertage (z. B. Reformationstag, Allerheiligen, Fronleichnam) am Erklärungs-/Leistungsort bitte zusätzlich prüfen. § 193 gilt nicht für jede Frist (z. B. Kündigungsfristen). Keine Rechtsberatung."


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
    result = dict(frist(dict(data)))
    result["note"] = NOTE
    return result
