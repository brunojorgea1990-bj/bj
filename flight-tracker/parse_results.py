#!/usr/bin/env python3
"""Parse search_flights text output into structured itineraries."""
import re

HUBS = {"LHR": "Londres", "LGW": "Londres", "STN": "Londres", "LCY": "Londres",
        "IST": "Istambul", "SAW": "Istambul", "DXB": "Dubai", "DWC": "Dubai"}
SEG = re.compile(r"^\s+(\S+ \S+): (\w{3}) (\S+ \S+) -> (\w{3}) (\S+ \S+) \((.+?)\)")
HEAD = re.compile(r"^Flight \d+: (?:R\$|\$)([\d,.]+) \| (.+?) \| (\d+) stop")

def parse(text, origin):
    flights, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            cur = {"origin": origin, "price": int(re.sub(r"[^\d]", "", m[1])), "duration": m[2],
                   "stops": int(m[3]), "segments": []}
            flights.append(cur); continue
        m = SEG.match(line)
        if m and cur is not None:
            cur["segments"].append({"flight": m[1], "from": m[2], "dep": m[3], "to": m[4], "arr": m[5], "dur": m[6]})
    for f in flights:
        conns = [s["to"] for s in f["segments"][:-1]]
        f["connections"] = conns
        f["airlines"] = sorted({s["flight"].split()[0] for s in f["segments"]})
        f["via_allowed_hub"] = bool(conns) and all(c in HUBS for c in conns) or (not conns)
        f["minutes"] = sum(int(h or 0) * 60 + int(mm or 0) for h, mm in re.findall(r"(?:(\d+)h)?\s*(?:(\d+)m)?", f["duration"]) if h or mm)
    return flights
