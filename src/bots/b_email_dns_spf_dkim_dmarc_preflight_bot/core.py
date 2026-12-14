"""core.solve for email-dns-preflight: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def dnspre(i):
    spf = i["spf_record"]; dm = i["dmarc_record"]
    if not isinstance(spf, str) or not isinstance(dm, str):
        raise ValueError("spf_record and dmarc_record must be text")
    parts = spf.strip().split()
    valid = bool(parts) and parts[0].lower() == "v=spf1"
    look = 0; allq = "none"
    for t in parts[1:]:
        tl = t.lower(); q = tl[0] if tl[:1] in ("+", "-", "~", "?") else "+"; m = tl[1:] if tl[:1] in ("+", "-", "~", "?") else tl
        name = re.split(r"[:=/]", m, 1)[0]
        if name in ("include", "a", "mx", "ptr", "exists", "redirect"):
            look += 1
        if name == "all":
            allq = q + "all"
    tags = [x.strip() for x in dm.split(";") if x.strip()]
    dvalid = bool(tags) and tags[0] == "v=DMARC1"
    pol = "missing"
    for x in tags[1:]:
        if x.lower().startswith("p="):
            v = x[2:].strip().lower()
            pol = v if v in ("none", "quarantine", "reject") else "invalid"
    return {"spf_valid": "yes" if valid else "no", "spf_lookups": look, "spf_within_limit": "yes" if (valid and look <= 10) else "no", "spf_all": allq,
            "dmarc_valid": "yes" if (dvalid and pol in ("none", "quarantine", "reject")) else "no", "dmarc_policy": pol, "dmarc_enforced": "yes" if (dvalid and pol in ("quarantine", "reject")) else "no"}

INPUT_SPEC = {"spf_record": {"kind": "text"}, "dmarc_record": {"kind": "text"}}
NOTE = "Offline-Prüfung des Record-Texts: verschachtelte include-Ziele werden nicht aufgelöst (echte Lookup-Zahl kann höher sein); DKIM-Schlüssel und MX nicht geprüft. Keine Rechtsberatung."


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
    result = dict(dnspre(dict(data)))
    result["note"] = NOTE
    return result
