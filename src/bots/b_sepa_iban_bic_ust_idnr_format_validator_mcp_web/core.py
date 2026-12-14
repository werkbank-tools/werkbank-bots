"""core.solve for iban-bic-ustid: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def ibanv(i):
    kind = i["kind"]; value = i["value"]
    if kind not in ("iban", "bic", "ust_idnr"):
        raise ValueError("kind must be iban, bic or ust_idnr")
    if not isinstance(value, str):
        raise ValueError("value must be text")
    v = re.sub(r"\s", "", value).upper()
    if kind == "iban":
        lens = {"AT": 20, "BE": 16, "CH": 21, "DE": 22, "DK": 18, "ES": 24, "FI": 18, "FR": 27, "GB": 22, "IE": 22, "IT": 27,
                "LU": 20, "NL": 18, "NO": 15, "PL": 28, "PT": 25, "SE": 24}
        if not re.fullmatch(r"[A-Z0-9]+", v):
            reason = "bad_characters"
        elif v[:2] not in lens:
            reason = "unknown_country"
        elif len(v) != lens[v[:2]]:
            reason = "bad_length"
        elif int("".join(str(int(ch, 36)) for ch in v[4:] + v[:4])) % 97 != 1:
            reason = "bad_checksum"
        else:
            reason = "ok"
    elif kind == "bic":
        reason = "ok" if re.fullmatch(r"[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?", v) else "bad_format"
    else:
        if not v.startswith("DE"):
            reason = "unsupported_country"
        elif not re.fullmatch(r"DE[0-9]{9}", v):
            reason = "bad_format"
        else:
            product = 10
            for ch in v[2:10]:
                s = (int(ch) + product) % 10
                if s == 0:
                    s = 10
                product = (2 * s) % 11
            check = 11 - product
            if check == 10:
                check = 0
            reason = "ok" if check == int(v[10]) else "bad_checksum"
    return {"valid": "yes" if reason == "ok" else "no", "normalized": v, "reason": reason}

INPUT_SPEC = {"kind": {"kind": "choice", "choices": ["iban", "bic", "ust_idnr"]}, "value": {"kind": "text"}}
NOTE = "USt-IdNr-Prüfziffer nach ISO 7064 MOD 11,10 (Verfahren nicht im Gesetz veröffentlicht). Nur Formatprüfung (Prüfziffer), keine Bestätigung, dass Konto oder USt-IdNr existiert (dafür BZSt eVatR bzw. Bank). Keine Rechtsberatung."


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
    result = dict(ibanv(dict(data)))
    result["note"] = NOTE
    return result
