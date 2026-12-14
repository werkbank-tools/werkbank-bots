"""core.solve for table-checksum: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _amt(s, fmt):
    s = s.strip().replace("€", "").replace("$", "").replace("EUR", "").replace("USD", "").replace(" ", "").replace("\u00a0", "")
    if fmt == "de":
        ok = re.fullmatch(r"-?([0-9]{1,3}(\.[0-9]{3})+|[0-9]+)(,[0-9]{1,2})?", s)
        s = s.replace(".", "").replace(",", ".") if ok else s
    else:
        ok = re.fullmatch(r"-?([0-9]{1,3}(,[0-9]{3})+|[0-9]+)(\.[0-9]{1,2})?", s)
        s = s.replace(",", "") if ok else s
    return D(s) if ok else None


def table_checksum(i):
    lines = [l for l in i["rows_text"].splitlines() if l.strip()]
    good = bad = 0
    total = D(0)
    for l in lines:
        if ";" not in l:
            bad += 1
            continue
        desc, amt = l.rsplit(";", 1)
        a = _amt(amt, i["number_format"])
        if a is None or not desc.strip():
            bad += 1
            continue
        good += 1
        total += a
    diff = q2(total - D(str(i["stated_total"])))
    match = bad == 0 and good > 0 and diff == 0
    return {"row_count": good, "bad_rows": bad, "computed_total": float(q2(total)), "difference": float(diff), "totals_match": "yes" if match else "no"}

INPUT_SPEC = {"rows_text": {"kind": "text"}, "stated_total": {"kind": "number"}, "number_format": {"kind": "choice", "choices": ["de", "us"]}}
NOTE = "Checks rows after text extraction (pdftotext or the gateway). Arithmetic only, no legal rule involved."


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
    result = dict(table_checksum(dict(data)))
    result["note"] = NOTE
    return result
