"""Werkbank Twin-Door adapter for e-rechnung-2027-validator (worker runtime)."""
import hashlib, json
BOT_ID = 'e-rechnung-2027-validator'
SELFTEST = {"input": {"revenue": 900000}, "expected": {}} if '{"revenue": 900000}' != "null" else None
def run_tool(payload):
    if not isinstance(payload, dict):
        return {"schema_version": "1.0.0", "ok": False, "bot_id": BOT_ID, "result": {}, "errors": ["Input payload must be a JSON object."]}
    try:
        from validator import process_request as _fn
        res = _fn(dict(payload))
        ok = not (isinstance(res, dict) and res.get("ok") is False)
        errs = [] if ok else [str(res.get("error", "failed"))]
    except BaseException as exc:
        res, ok, errs = {}, False, [type(exc).__name__ + ": " + str(exc)[:200]]
    ph = hashlib.sha256(json.dumps({"bot_id": BOT_ID, "input": payload, "result": res}, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()
    return {"schema_version": "1.0.0", "ok": ok, "bot_id": BOT_ID, "result": res, "proof_hash": ph, "errors": errs}
