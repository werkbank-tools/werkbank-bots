"""Werkbank Twin-Door adapter for audited-excel-compiler (worker runtime)."""
import hashlib, json
BOT_ID = 'audited-excel-compiler'
SELFTEST = {"input": {"preset": "startup_unit_economics", "audit_only": True}, "expected": {}} if '{"preset": "startup_unit_economics", "audit_only": true}' != "null" else None
def run_tool(payload):
    if not isinstance(payload, dict):
        return {"schema_version": "1.0.0", "ok": False, "bot_id": BOT_ID, "result": {}, "errors": ["Input payload must be a JSON object."]}
    try:
        from compiler import compile_xlsx as _fn
        res = _fn(dict(payload))
        ok = not (isinstance(res, dict) and res.get("ok") is False)
        errs = [] if ok else [str(res.get("error", "failed"))]
    except BaseException as exc:
        res, ok, errs = {}, False, [type(exc).__name__ + ": " + str(exc)[:200]]
    ph = hashlib.sha256(json.dumps({"bot_id": BOT_ID, "input": payload, "result": res}, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()
    return {"schema_version": "1.0.0", "ok": ok, "bot_id": BOT_ID, "result": res, "proof_hash": ph, "errors": errs}
