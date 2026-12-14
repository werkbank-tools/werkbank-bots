"""core.solve for k-baunvo-davis-bacon: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def baunvo_db(i):
    lot = D(str(i["lot_area_m2"]))
    if lot <= 0:
        raise ValueError("lot_area_m2 must be above 0")
    main = D(str(i["main_footprint_m2"])); anc = D(str(i["ancillary_footprint_m2"])); gf = D(str(i["floor_area_m2"]))
    gmax = D(str(i["grz_max"])); fmax = D(str(i["gfz_max"]))
    if gmax <= 0 or fmax <= 0:
        raise ValueError("grz_max and gfz_max must be above 0")
    r3 = lambda x: float(D(x).quantize(D("0.001"), rounding=ROUND_HALF_UP))
    cap = max(gmax, min(gmax * D("1.5"), D("0.8")))
    basic = D(str(i["basic_rate"])); fringe = D(str(i["fringe_rate"])); h = D(str(i["hours_week"]))
    reg = q2(basic * min(h, D(40))); ot = q2(basic * D("1.5") * max(h - D(40), D(0))); fr = q2(fringe * h)
    return {"grz": r3(main / lot), "grz_ok": "yes" if main <= gmax * lot else "no",
            "grz_total": r3((main + anc) / lot), "grz_total_cap": r3(cap), "grz_total_ok": "yes" if main + anc <= cap * lot else "no",
            "gfz": r3(gf / lot), "gfz_ok": "yes" if gf <= fmax * lot else "no",
            "regular_pay": float(reg), "overtime_pay": float(ot), "fringe_pay": float(fr), "total_pay": float(reg + ot + fr)}

INPUT_SPEC = {"lot_area_m2": {"kind": "number", "min_excl": 0.0}, "main_footprint_m2": {"kind": "number", "min": 0.0}, "ancillary_footprint_m2": {"kind": "number", "min": 0.0}, "floor_area_m2": {"kind": "number", "min": 0.0}, "grz_max": {"kind": "number", "min_excl": 0.0}, "gfz_max": {"kind": "number", "min_excl": 0.0}, "basic_rate": {"kind": "number", "min": 0.0}, "fringe_rate": {"kind": "number", "min": 0.0}, "hours_week": {"kind": "number", "min": 0.0}}
NOTE = "Statutory defaults only; plan-specific settings override."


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
    result = dict(baunvo_db(dict(data)))
    result["note"] = NOTE
    return result
