#!/usr/bin/env python3
"""Search configured routes, keep price history in prices.json, report drops.

Exit code 0 always; prints a JSON summary on the last line (key "dropped": bool).
Value score = price_brl + value_brl_per_hour * total_hours (lower is better).
"""
import json, os, sys, datetime
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mcp_call import call_retry
from parse_results import parse

cfg = json.load(open(os.path.join(HERE, "config.json")))
os.environ["GFM_CURRENCY"] = cfg.get("currency", "BRL")
hist_path = os.path.join(HERE, "prices.json")
history = json.load(open(hist_path)) if os.path.exists(hist_path) else []

def search(origin):
    args = {"origin": origin, "destination": cfg["destination"], "departureDate": cfg["departureDate"],
            "cabinClass": cfg["cabinClass"], "adults": cfg["adults"], "maxStops": 2, "maxResults": 20, "sortBy": "best"}
    return origin, call_retry("search_flights", args)

def allowed(f):
    c = f["connections"]
    hubs, dom = set(cfg["allowed_hubs"]), set(cfg["allowed_domestic_connections"])
    return bool(c) and any(x in hubs for x in c) and all(x in hubs or x in dom for x in c)

with ThreadPoolExecutor(4) as ex:
    raw = dict(ex.map(search, cfg["origins"]))

flights, errors = [], {}
for o, text in raw.items():
    if text.startswith("Error"):
        errors[o] = text; continue
    flights += [f for f in parse(text, o) if allowed(f)]

def score(f): return f["price"] + cfg["value_brl_per_hour"] * f["minutes"] / 60
def brief(f):
    return {"origin": f["origin"], "price": f["price"], "duration": f["duration"],
            "via": "-".join(f["connections"]), "airlines": ",".join(f["airlines"]),
            "flights": " / ".join(f"{s['flight']} {s['from']} {s['dep'][:16]} -> {s['to']} {s['arr'][:16]}" for s in f["segments"])}

now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes")
snap = {"checked_at": now, "currency": cfg.get("currency", "BRL"), "errors": errors}
if flights:
    snap["cheapest"] = brief(min(flights, key=lambda f: (f["price"], f["minutes"])))
    snap["best_value"] = brief(min(flights, key=score))
    snap["per_origin"] = {o: brief(min([f for f in flights if f["origin"] == o], key=lambda f: (f["price"], f["minutes"])))
                          for o in cfg["origins"] if any(f["origin"] == o for f in flights)}

prev = next((h for h in reversed(history) if h.get("cheapest") and h.get("currency") == snap["currency"]), None)
drops = []
if prev and flights:
    if snap["cheapest"]["price"] < prev["cheapest"]["price"]:
        drops.append(f"Mais barato geral: R$ {prev['cheapest']['price']} -> R$ {snap['cheapest']['price']}")
    for o, b in snap["per_origin"].items():
        p = prev.get("per_origin", {}).get(o)
        if p and b["price"] < p["price"]:
            drops.append(f"{o}: R$ {p['price']} -> R$ {b['price']}")
snap["drops"] = drops
history.append(snap)
json.dump(history, open(hist_path, "w"), indent=2, ensure_ascii=False)

print(json.dumps({"dropped": bool(drops), "first_run": prev is None, **snap}, ensure_ascii=False, indent=2))
