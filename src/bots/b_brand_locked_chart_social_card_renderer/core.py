"""core.solve for social-card-svg: verified reference calculation from the Helm domain pack (2026-12-13) + input validation generated from its input contract (helm_cartridge library)."""
import datetime
import hashlib
import json
import re
from decimal import Decimal as D, ROUND_HALF_UP

def q2(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)

def _lum(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError("colour must be #RRGGBB or #RGB")
    ch = []
    for k in (0, 2, 4):
        c = int(h[k:k + 2], 16) / 255
        ch.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def social_card(i):
    title = i["title"].strip(); value = i["value"].strip()
    if not title or not value:
        raise ValueError("title and value must not be empty")
    def norm(h):
        h = h.strip().lstrip("#")
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return "#" + h.upper()
    fg, bg = norm(i["foreground"]), norm(i["background"])
    a, b = _lum(fg), _lum(bg)
    ratio = (max(a, b) + 0.05) / (min(a, b) + 0.05)
    w, h = {"og": (1200, 630), "square": (1080, 1080)}[i["format"]]
    out = {"width": w, "height": h, "contrast_ratio": float(q2(str(ratio)))}
    if ratio < 4.5:
        return dict(out, render="no", reason="contrast below 4.5:1 (WCAG 1.4.3)", svg="", svg_sha256="")
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="%s"/>'
           '<text x="%d" y="%d" font-family="Inter, Arial, sans-serif" font-size="%d" font-weight="700" fill="%s">%s</text>'
           '<text x="%d" y="%d" font-family="Inter, Arial, sans-serif" font-size="%d" font-weight="800" fill="%s">%s</text></svg>'
           % (w, h, w, h, w, h, bg, w // 15, h * 2 // 5, h // 10, fg, esc(title), w // 15, h * 7 // 10, h // 5, fg, esc(value)))
    return dict(out, render="yes", reason="ok", svg=svg, svg_sha256=hashlib.sha256(svg.encode("utf-8")).hexdigest())

INPUT_SPEC = {"title": {"kind": "text"}, "value": {"kind": "text"}, "foreground": {"kind": "text"}, "background": {"kind": "text"}, "format": {"kind": "choice", "choices": ["og", "square"]}}
NOTE = "Exact text, no image model. Turning the SVG into PNG or PDF is a separate, supervised headless-browser step."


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
    result = dict(social_card(dict(data)))
    result["note"] = NOTE
    return result
