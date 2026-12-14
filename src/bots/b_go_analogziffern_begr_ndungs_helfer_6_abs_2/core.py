"""core.solve for goae-analog: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def goanalog(i):
    desc = str(i["service_description"]).strip(); nr = str(i["analog_nr"]).strip(); name = str(i["analog_name"]).strip()
    if not desc or not nr or not name:
        raise ValueError("service_description, analog_nr and analog_name must not be empty")
    pts = int(i["points"]); f = D(str(i["factor"])); t = i["service_type"]
    lim = {"personal": (D("2.3"), D("3.5")), "technical": (D("1.8"), D("2.5")), "lab": (D("1.15"), D("1.3"))}[t]
    if f < 1:
        raise ValueError("factor must be at least 1.0")
    fee = q2(D(pts) * D("0.0582873") * f)
    line = desc + ", entsprechend Nr. " + nr + " GOÄ (" + name + "), " + str(f).replace(".", ",") + "fach: " + str(fee).replace(".", ",") + " €"
    return {"fee": float(fee), "invoice_line": line, "justification_required": "yes" if f > lim[0] else "no", "agreement_required": "yes" if f > lim[1] else "no"}

INPUT_SPEC = {"service_description": {"kind": "text"}, "analog_nr": {"kind": "text"}, "analog_name": {"kind": "text"}, "points": {"kind": "int", "min": 0.0}, "factor": {"kind": "number", "min": 1.0}, "service_type": {"kind": "choice", "choices": ["personal", "technical", "lab"]}}
NOTE = "Die Wahl der gleichwertigen Leistung (Art, Kosten, Zeitaufwand) bleibt ärztliche Entscheidung; dieses Tool formuliert nur die Rechnungszeile. Keine Rechtsberatung."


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
    result = dict(goanalog(dict(data)))
    result["note"] = NOTE
    return result
