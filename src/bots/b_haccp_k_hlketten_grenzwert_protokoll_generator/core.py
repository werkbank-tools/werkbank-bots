"""core.solve for haccp-kuehlkette: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def haccp(i):
    lim = {"hackfleisch": D(2), "fleisch": D(7), "gefluegel": D(4), "innereien": D(3), "tiefkuehlware": D(-18)}
    p = i["product"]
    if p not in lim:
        raise ValueError("unknown product")
    t = i["measured_temp_c"]
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        raise ValueError("measured_temp_c must be a number")
    t = D(str(t))
    return {"limit_c": float(lim[p]), "status": "ok" if t <= lim[p] else "violation", "deviation_c": float(q2(max(D(0), t - lim[p])))}

INPUT_SPEC = {"product": {"kind": "choice", "choices": ["hackfleisch", "fleisch", "gefluegel", "innereien", "tiefkuehlware"]}, "measured_temp_c": {"kind": "number"}}
NOTE = "Tiefkühlware: kurzfristig bis -15 °C beim Versand/Vertrieb zulässig (TLMV § 2 Abs. 4); frischer Fisch nicht abgedeckt. Bei Abweichung: Ware sperren, Ursache und Maßnahme im HACCP-Protokoll dokumentieren. Betriebliche Grenzwerte können strenger sein. Keine Rechtsberatung."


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
    result = dict(haccp(dict(data)))
    result["note"] = NOTE
    return result
