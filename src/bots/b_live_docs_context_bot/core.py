"""core.solve for semver-docs-match: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _sv(s):
    m = re.fullmatch(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", s.strip())
    if not m:
        raise ValueError("version must be MAJOR.MINOR.PATCH without a pre-release tag (got " + repr(s)[:40] + ")")
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def semver_match(i):
    v = _sv(i["installed_version"])
    r = i["docs_range"].strip()
    if r.startswith("^"):
        lo = _sv(r[1:])
        hi = (lo[0] + 1, 0, 0) if lo[0] > 0 else ((0, lo[1] + 1, 0) if lo[1] > 0 else (0, 0, lo[2] + 1))
    elif r.startswith("~"):
        lo = _sv(r[1:]); hi = (lo[0], lo[1] + 1, 0)
    elif r.startswith(">="):
        lo = _sv(r[2:]); hi = None
    else:
        lo = _sv(r); hi = (lo[0], lo[1], lo[2] + 1)
    ok = v >= lo and (hi is None or v < hi)
    f = lambda t: "%d.%d.%d" % t
    return {"satisfies": "yes" if ok else "no", "installed": f(v), "lower": f(lo), "upper_exclusive": f(hi) if hi else "none"}

INPUT_SPEC = {"installed_version": {"kind": "text"}, "docs_range": {"kind": "text"}}
NOTE = "Picks whether the docs you are about to read fit the installed package. Fetching the docs page itself is a separate, supervised browser step."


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
    result = dict(semver_match(dict(data)))
    result["note"] = NOTE
    return result
