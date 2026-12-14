"""core.solve for k-robots-rfc9309: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import re
import calendar
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _rmatch(pat, path):
    rx = ""
    for k, ch in enumerate(pat):
        if ch == "*":
            rx += ".*"
        elif ch == "$" and k == len(pat) - 1:
            rx += "\\Z"
        else:
            rx += re.escape(ch)
    return re.match(rx, path) is not None


def robots(i):
    st = i["fetch_status"]
    path = str(i["path"])
    tok = str(i["user_agent"]).strip().lower()
    if st not in ("ok", "unavailable_4xx", "unreachable_5xx"):
        raise ValueError("fetch_status must be ok, unavailable_4xx or unreachable_5xx")
    if not path.startswith("/"):
        raise ValueError("path must start with /")
    if not tok:
        raise ValueError("user_agent is empty")
    if path == "/robots.txt":
        return {"allowed": "yes", "matched_rule": "implicit: /robots.txt is always allowed", "group": "none"}
    if st == "unavailable_4xx":
        return {"allowed": "yes", "matched_rule": "none: robots.txt unavailable (4xx), crawler may access (RFC 9309 2.3.1.3)", "group": "none"}
    if st == "unreachable_5xx":
        return {"allowed": "no", "matched_rule": "none: robots.txt unreachable (5xx), complete disallow (RFC 9309 2.3.1.4)", "group": "none"}
    groups = []
    cur = None
    last_ua = False
    for raw in str(i["robots_txt"]).splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().lower()
        v = v.strip()
        if k == "user-agent":
            if not last_ua:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
            cur["agents"].append(v.lower())
            last_ua = True
        elif k in ("allow", "disallow"):
            last_ua = False
            if cur is not None and v:
                cur["rules"].append((k, v))
    mine = [g for g in groups if tok in g["agents"]]
    grp = tok
    if not mine:
        mine = [g for g in groups if "*" in g["agents"]]
        grp = "*"
    if not mine:
        return {"allowed": "yes", "matched_rule": "none", "group": "none"}
    best = None
    for g in mine:
        for k, v in g["rules"]:
            if _rmatch(v, path):
                n = len(v.encode("utf-8"))
                if best is None or n > best[0] or (n == best[0] and k == "allow" and best[1] == "disallow"):
                    best = (n, k, v)
    if best is None:
        return {"allowed": "yes", "matched_rule": "none", "group": grp}
    return {"allowed": "yes" if best[1] == "allow" else "no", "matched_rule": best[1] + ": " + best[2], "group": grp}

INPUT_SPEC = {"robots_txt": {"kind": "text"}, "user_agent": {"kind": "text"}, "path": {"kind": "text"}, "fetch_status": {"kind": "choice", "choices": ["ok", "unavailable_4xx", "unreachable_5xx"]}}
NOTE = "Verdict follows RFC 9309 exactly; vendor extensions are out of scope."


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
    result = dict(robots(dict(data)))
    result["note"] = NOTE
    return result
