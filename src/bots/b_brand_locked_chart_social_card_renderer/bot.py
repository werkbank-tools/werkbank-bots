#!/usr/bin/env python3
"""Werkbank Twin-Door cartridge: #38 Brand-Locked Chart & Social Card Renderer (JSON -> PNG/SVG/PDF).
Frame from the Helm cartridge library (cartridge-lib-1); the domain logic is core.solve() (domain pack: social-card-svg)."""
import argparse
import hashlib
import json
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SCHEMA_VERSION = "1.0.0"
BOT_ID = 'brand_locked_chart_social_card_renderer'
SELFTEST = json.loads('{"input": {"title": "Umsatz Q4", "value": "€ 1,2 Mio", "foreground": "#E8C66A", "background": "#0B1533", "format": "og"}, "expected": {"width": 1200, "height": 630, "contrast_ratio": 10.88, "render": "yes", "reason": "ok", "svg": "<svg xmlns=\\"http://www.w3.org/2000/svg\\" width=\\"1200\\" height=\\"630\\" viewBox=\\"0 0 1200 630\\"><rect width=\\"1200\\" height=\\"630\\" fill=\\"#0B1533\\"/><text x=\\"80\\" y=\\"252\\" font-family=\\"Inter, Arial, sans-serif\\" font-size=\\"63\\" font-weight=\\"700\\" fill=\\"#E8C66A\\">Umsatz Q4</text><text x=\\"80\\" y=\\"441\\" font-family=\\"Inter, Arial, sans-serif\\" font-size=\\"126\\" font-weight=\\"800\\" fill=\\"#E8C66A\\">€ 1,2 Mio</text></svg>", "svg_sha256": "aa646ca59061ca15521e75808f5983f82e82f80d08b4486a9e3aa17804df05b1"}}')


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
    ap = argparse.ArgumentParser(description='#38 Brand-Locked Chart & Social Card Renderer (JSON -> PNG/SVG/PDF)')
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
