"""core.solve for girocode-epc: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def giro(i):
    name = i["name"]; iban = i["iban"]; bic = i["bic"]; rem = i["remittance"]
    for v in (name, iban, bic, rem):
        if not isinstance(v, str):
            raise ValueError("name, iban, bic and remittance must be text")
    amt = D(str(i["amount"]))
    ib = re.sub(r"\s", "", iban).upper(); bc = re.sub(r"\s", "", bic).upper()
    def iban_ok(v):
        return bool(re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}", v)) and int("".join(str(int(ch, 36)) for ch in v[4:] + v[:4])) % 97 == 1
    if not name.strip() or len(name) > 70:
        reason = "name_invalid"
    elif not iban_ok(ib):
        reason = "iban_invalid"
    elif bc and not re.fullmatch(r"[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?", bc):
        reason = "bic_invalid"
    elif amt < D("0.01") or amt > D("999999999.99"):
        reason = "amount_out_of_range"
    elif len(rem) > 140:
        reason = "remittance_too_long"
    else:
        reason = "ok"
    payload = "\n".join(["BCD", "002", "1", "SCT", bc, name, ib, "EUR" + str(q2(amt)), "", "", rem]) if reason == "ok" else ""
    if payload and len(payload.encode("utf-8")) > 331:
        reason, payload = "payload_too_long", ""
    return {"valid": "yes" if reason == "ok" else "no", "reason": reason, "payload": payload}

INPUT_SPEC = {"name": {"kind": "text"}, "iban": {"kind": "text"}, "bic": {"kind": "text"}, "amount": {"kind": "number"}, "remittance": {"kind": "text"}}
NOTE = "Nur Inhalts-/Formatprüfung des GiroCode-Textes; Druckgröße und Ruhezone (mind. 4 Module) bitte im Layout prüfen. Keine Rechtsberatung."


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
    result = dict(giro(dict(data)))
    result["note"] = NOTE
    return result
