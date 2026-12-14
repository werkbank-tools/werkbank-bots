"""core.solve for eu-cra-timer: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def cra(i):
    k = i["kind"]
    if k not in ("vulnerability", "incident"):
        raise ValueError("kind must be vulnerability or incident")
    if not re.fullmatch(r"[0-2][0-9]:[0-5][0-9]", str(i["aware_time"])):
        raise ValueError("aware_time must be HH:MM")
    t0 = datetime.datetime.fromisoformat(i["aware_date"] + "T" + i["aware_time"])
    fmt = "%Y-%m-%dT%H:%M"
    final = ("within 14 days after a corrective or mitigating measure is available" if k == "vulnerability"
             else "within one month after the incident notification")
    applies = datetime.date.fromisoformat(i["aware_date"]) >= datetime.date(2026, 9, 11)
    return {"early_warning_due": (t0 + datetime.timedelta(hours=24)).strftime(fmt), "notification_due": (t0 + datetime.timedelta(hours=72)).strftime(fmt),
            "final_report": final, "reporting_obligation_applies": "yes" if applies else "no"}

INPUT_SPEC = {"aware_date": {"kind": "date"}, "aware_time": {"kind": "time"}, "kind": {"kind": "choice", "choices": ["vulnerability", "incident"]}}
NOTE = "Melden über die ENISA Single Reporting Platform und das zuständige CSIRT. Fristen laufen ab Kenntnis. Keine Rechtsberatung."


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
    result = dict(cra(dict(data)))
    result["note"] = NOTE
    return result
