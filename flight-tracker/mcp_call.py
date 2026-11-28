#!/usr/bin/env python3
"""Call a google-flights-mcp tool over stdio. Usage: mcp_call.py <tool> '<json args>'"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def _env():
    import glob
    e = dict(os.environ)
    e.setdefault("GFM_CURRENCY", "BRL")
    pk = glob.glob(os.path.expanduser("~/.npm/_npx/*/node_modules/google-flights-mcp"))
    if pk: e["GFM_PKG_DIR"] = pk[0]
    if e.get("HTTPS_PROXY") or e.get("https_proxy"):
        e["NODE_USE_ENV_PROXY"] = "1"
        if os.path.exists("/root/.ccr/ca-bundle.crt"): e["NODE_EXTRA_CA_CERTS"] = "/root/.ccr/ca-bundle.crt"
    e["NODE_OPTIONS"] = (e.get("NODE_OPTIONS", "") + " --require " + os.path.join(HERE, "proxy-preload.cjs")).strip()
    return e

def call(tool, args, timeout=180):
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "cli", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args}},
    ]
    p = subprocess.Popen(["npx", "-y", "google-flights-mcp"], env=_env(), stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    for m in msgs:
        p.stdin.write(json.dumps(m) + "\n"); p.stdin.flush()
    try:
        for line in p.stdout:
            try: m = json.loads(line)
            except ValueError: continue
            if m.get("id") == 2:
                if "error" in m: raise RuntimeError(m["error"])
                return "\n".join(c.get("text", "") for c in m["result"].get("content", []))
    finally:
        p.kill()

def call_retry(tool, args, tries=4):
    import time
    out = ""
    for i in range(tries):
        out = call(tool, args) or ""
        if not out.startswith("Error:"):
            return out
        time.sleep(3 + 4 * i)
    return out

if __name__ == "__main__":
    print(call_retry(sys.argv[1], json.loads(sys.argv[2])))
