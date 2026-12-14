
# Werkbank bots runtime (Cloudflare Python Worker, free plan). Stateless: inputs and outputs are never stored or logged.
import json, os, sys, importlib
from workers import Response, WorkerEntrypoint
from registry_data import REGISTRY

HERE = os.path.dirname(os.path.abspath(__file__))
BOTS = os.path.join(HERE, "bots")
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type", "Content-Type": "application/json; charset=utf-8"}

def _local_mods(d):
    return [f[:-3] for f in os.listdir(d) if f.endswith(".py") and f != "__init__.py"]

def run(slug, payload):
    info = REGISTRY.get(slug)
    if not info:
        return None
    d = os.path.join(BOTS, info["pkg"])
    mods = _local_mods(d)
    for m in mods:
        sys.modules.pop(m, None)
    sys.path.insert(0, d)
    try:
        bot = importlib.import_module("bot")
        return bot.run_tool(payload)
    finally:
        try:
            sys.path.remove(d)
        except ValueError:
            pass
        for m in mods:
            sys.modules.pop(m, None)

def selftest(slug):
    info = REGISTRY[slug]
    d = os.path.join(BOTS, info["pkg"])
    mods = _local_mods(d)
    for m in mods:
        sys.modules.pop(m, None)
    sys.path.insert(0, d)
    try:
        bot = importlib.import_module("bot")
        st = bot.SELFTEST
        if not st:
            return {"ok": True, "skipped": "no selftest"}
        out = bot.run_tool(dict(st["input"]))
        res = out.get("result", {})
        bad = [k for k, v in st.get("expected", {}).items() if res.get(k) != v]
        return {"ok": bool(out.get("ok")) and not bad, "mismatch": bad[:5], "errors": out.get("errors", [])[:2]}
    except BaseException as e:
        return {"ok": False, "errors": [type(e).__name__ + ": " + str(e)[:200]]}
    finally:
        try:
            sys.path.remove(d)
        except ValueError:
            pass
        for m in mods:
            sys.modules.pop(m, None)

def j(obj, status=200):
    return Response(json.dumps(obj, ensure_ascii=False), status=status, headers=CORS)

async def handle(request):
    url = request.url
    path = "/" + url.split("://", 1)[1].split("/", 1)[1].split("?", 1)[0] if "/" in url.split("://", 1)[1] else "/"
    if request.method == "OPTIONS":
        return Response("", status=204, headers=CORS)
    if path in ("/", "/bots"):
        return j({"service": "werkbank-bots", "bots": sorted(REGISTRY.keys()), "count": len(REGISTRY)})
    if path == "/selftest":
        res = {s: selftest(s) for s in sorted(REGISTRY)}
        return j({"passed": sum(1 for v in res.values() if v["ok"]), "total": len(res), "results": res})
    if path.startswith("/run/"):
        slug = path[5:].strip("/")
        if slug not in REGISTRY:
            return j({"ok": False, "errors": ["unknown bot"]}, 404)
        if request.method != "POST":
            return j({"ok": False, "errors": ["POST a JSON object"]}, 405)
        try:
            payload = json.loads(await request.text() or "{}")
        except Exception:
            return j({"ok": False, "errors": ["Body must be JSON."]}, 400)
        return j(run(slug, payload))
    return j({"ok": False, "errors": ["not found"]}, 404)



class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await handle(request)
