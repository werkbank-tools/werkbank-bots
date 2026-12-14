"""core.solve for loudness-gain: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def loudness_gain(i):
    target = {"podcast": D("-16"), "broadcast": D("-23"), "streaming": D("-14")}[i["target"]]
    m = D(str(i["measured_lufs"])); tp = D(str(i["measured_true_peak_dbtp"]))
    if m > 0:
        raise ValueError("measured_lufs must be 0 or below")
    gain = q2(target - m); peak = q2(tp + gain)
    return {"target_lufs": float(target), "gain_db": float(gain), "predicted_true_peak_dbtp": float(peak), "max_true_peak_dbtp": -1.0, "limiter_needed": "yes" if peak > -1 else "no"}

INPUT_SPEC = {"measured_lufs": {"kind": "number"}, "measured_true_peak_dbtp": {"kind": "number"}, "target": {"kind": "choice", "choices": ["podcast", "broadcast", "streaming"]}}
NOTE = "Plans the gain from a loudness measurement (for example ffmpeg's ebur128 or loudnorm analysis). Running ffmpeg on the file is a separate, supervised step."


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
    result = dict(loudness_gain(dict(data)))
    result["note"] = NOTE
    return result
