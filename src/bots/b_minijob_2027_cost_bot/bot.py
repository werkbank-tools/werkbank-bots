#!/usr/bin/env python3
"""Werkbank Twin-Door cartridge: #2 Minijob 2027 Cost Bot.
Frame from the Helm cartridge library (cartridge-lib-1); the domain logic is core.solve() (domain pack: minijob-cost)."""
import argparse
import hashlib
import json
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCHEMA_VERSION = "1.0.0"
BOT_ID = 'minijob-2027-cost-bot'
SELFTEST = json.loads('{"input": {"year": 2026, "monthly_wage": 603, "health_insurance": "gkv", "rv_exempt": "no", "u1_applies": "yes"}, "expected": {"limit": 603.0, "status": "minijob", "employer_kv": 78.39, "employer_rv": 90.45, "flat_tax": 12.06, "u1": 4.82, "u2": 1.33, "insolvency": 0.9, "employer_total": 187.95, "employee_rv": 21.71, "total_cost": 790.95}}')


def _clean(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return v


def proof_hash(payload, result):
    canonical = json.dumps({"schema_version": SCHEMA_VERSION, "bot_id": BOT_ID, "input": payload, "result": result},
                           sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _out(payload, ok, result, errors):
    return {"schema_version": SCHEMA_VERSION, "ok": ok, "bot_id": BOT_ID, "result": result,
            "proof_hash": proof_hash(payload, result), "errors": errors}


def run_tool(payload):
    if not isinstance(payload, dict):
        return _out({"raw": repr(payload)[:200]}, False, {}, ["Input payload must be a JSON object."])
    try:
        import core
        res = core.solve(dict(payload))
        if not isinstance(res, dict):
            raise ValueError("core.solve must return a JSON object")
        return _out(payload, True, _clean(res), [])
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        msg = str(exc) or type(exc).__name__
        if isinstance(exc, KeyError):
            msg = "Missing field: " + str(exc).strip(chr(39) + chr(34))
        return _out(payload, False, {}, [msg])
    except BaseException as exc:  # never a traceback (Twin-Door contract)
        return _out(payload, False, {}, ["Unexpected error: " + type(exc).__name__ + ": " + str(exc)[:200]])


def main(argv=None):
    ap = argparse.ArgumentParser(description='#2 Minijob 2027 Cost Bot')
    ap.add_argument("--json", dest="json_input", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        out = run_tool(SELFTEST["input"])
        want = SELFTEST["expected"]
        good = out["ok"] and all((abs(float(out["result"].get(k, "nan")) - float(v)) < 0.005) if isinstance(v, (int, float))
                                 else str(out["result"].get(k)).lower() == str(v).lower() for k, v in want.items())
        out["selftest"] = "pass" if good else "fail"
        print(json.dumps(out, ensure_ascii=False, sort_keys=True))
        return 0 if good else 1
    raw = ""
    try:
        raw = a.json_input if a.json_input is not None else ("" if sys.stdin.isatty() else sys.stdin.read())
        payload = json.loads(raw) if str(raw).strip() else {}
    except Exception as exc:
        print(json.dumps(_out({"raw": str(raw)[:200]}, False, {}, ["Invalid JSON input: " + str(exc)[:120]]), ensure_ascii=False, sort_keys=True))
        return 0
    print(json.dumps(run_tool(payload), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
