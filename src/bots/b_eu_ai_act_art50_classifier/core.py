"""core.solve for eu-ai-act-art50: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def ai50(i):
    t = i["system_type"]
    placed = datetime.date.fromisoformat(i["placed_on_market"]); chk = datetime.date.fromisoformat(i["check_date"])
    start = datetime.date(2026, 8, 2)
    table = {"chatbot": ("provider", "Art. 50(1)", "inform_users_they_interact_with_ai"),
             "content_generator": ("provider", "Art. 50(2)", "machine_readable_marking_of_outputs"),
             "emotion_or_biometric": ("deployer", "Art. 50(3)", "inform_exposed_persons"),
             "deepfake": ("deployer", "Art. 50(4)", "disclose_deepfake"),
             "public_interest_text": ("deployer", "Art. 50(4)", "disclose_ai_generated_text"),
             "other": ("none", "", "none")}
    if t not in table:
        raise ValueError("unknown system_type")
    role, art, obl = table[t]
    if t == "public_interest_text" and i["human_editorial_review"] == "yes":
        role, art, obl = "deployer", "Art. 50(4)", "none_human_review_and_editorial_responsibility"
    if obl.startswith("none"):
        return {"role": role, "article": art, "obligation": obl, "applies_from": "", "applies_now": "no"}
    frm = datetime.date(2026, 12, 2) if (t == "content_generator" and placed < start) else start
    return {"role": role, "article": art, "obligation": obl, "applies_from": frm.isoformat(), "applies_now": "yes" if chk >= frm else "no"}

INPUT_SPEC = {"system_type": {"kind": "choice", "choices": ["chatbot", "content_generator", "emotion_or_biometric", "deepfake", "public_interest_text", "other"]}, "placed_on_market": {"kind": "date"}, "check_date": {"kind": "date"}, "human_editorial_review": {"kind": "choice", "choices": ["yes", "no"]}}
NOTE = "Nur Art. 50 (Transparenz). Verbote (Art. 5) und Hochrisiko (Anhang III) sind nicht abgedeckt. Ausnahmen für Strafverfolgung und offensichtliche Fälle bitte prüfen. Keine Rechtsberatung."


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
    result = dict(ai50(dict(data)))
    result["note"] = NOTE
    return result
